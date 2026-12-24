import csv
from io import StringIO
import uuid

from odoo.exceptions import AccessError, UserError
from odoo.tests import TransactionCase, tagged
from .common import get_fixed_test_company


@tagged("post_install", "-at_install")
class TestContractImportBatch(TransactionCase):
    """验证 CC-07 原生导入适配、草稿事实、逐行重试与批次权限。"""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        # 仅引用已确认 CO01 公司与业务角色；测试用户均为事务内临时记录。
        cls.company = get_fixed_test_company(cls.env, "BeeSmart Logistics B.V.")
        cls.group_admin = cls.env.ref("wd_contract.group_contract_admin")
        cls.group_owner = cls.env.ref("wd_contract.group_contract_owner")
        cls.group_internal = cls.env.ref("base.group_user")
        cls.owner = cls._make_user("owner", [cls.group_owner])
        cls.other_owner = cls._make_user("other_owner", [cls.group_owner])
        cls.admin = cls._make_user("admin", [cls.group_admin])
        cls.no_role = cls._make_user("no_role", [])

    @classmethod
    def _make_user(cls, key, groups):
        login = "wd_contract_cc07_%s_%s" % (key, uuid.uuid4().hex[:8])
        return cls.env["res.users"].with_context(no_reset_password=True).create(
            {
                "name": "CC-07 %s" % key,
                "login": login,
                "password": "CC07-test-password",
                "email": "%s@example.invalid" % login,
                "company_id": cls.company.id,
                "company_ids": [(6, 0, [cls.company.id])],
                "groups_id": [(6, 0, [cls.group_internal.id] + [group.id for group in groups])],
            }
        )

    def _batch(self, user=None):
        user = user or self.owner
        return self.env["wd.contract.import.batch"].with_user(user).with_context(
            allowed_company_ids=user.company_ids.ids
        ).create({"name": "CC-07 import fixture", "company_id": self.company.id})

    def _csv(self, rows):
        output = StringIO()
        writer = csv.writer(output)
        writer.writerow(
            ["Contract Name", "Counterparty", "Original Number", "Signature Semantic", "Currency Code", "Owner"]
        )
        writer.writerows(rows)
        return output.getvalue().encode("utf-8")

    def _run_native_import(self, batch, user, file_bytes, dryrun=False):
        fields_mapping = [
            "name", "partner_name", "original_contract_number", "signature_status_id",
            "currency_id", "owner_id",
        ]
        columns = ["contract name", "counterparty", "original number", "signature status", "currency code", "owner"]
        options = {
            "has_headers": True,
            "separator": ",",
            "quoting": '"',
            "skip": 0,
            "date_format": "%Y-%m-%d",
            "datetime_format": "%Y-%m-%d %H:%M:%S",
            "float_thousand_separator": ",",
            "float_decimal_separator": ".",
            "import_set_empty_fields": [],
        }
        wizard = self.env["base_import.import"].with_user(user).with_context(
            allowed_company_ids=user.company_ids.ids,
            wd_contract_import_batch_id=batch.id,
        ).create({"res_model": "wd.contract"})
        wizard.write({"file": file_bytes, "file_name": "cc07-fixture.csv", "file_type": "text/csv"})
        preview = wizard.parse_preview(options)
        self.assertNotIn("error", preview)
        return wizard.execute_import(fields_mapping, columns, options, dryrun=dryrun)

    def test_batch_action_opens_native_import_with_batch_context(self):
        batch = self._batch()
        action = batch.action_open_native_import()
        self.assertEqual(action["tag"], "import")
        self.assertEqual(action["params"]["context"]["active_model"], "wd.contract")
        self.assertEqual(action["params"]["context"]["wd_contract_import_batch_id"], batch.id)

    def test_native_import_creates_all_history_as_draft_and_preserves_signing_fact(self):
        batch = self._batch()
        result = self._run_native_import(
            batch,
            self.owner,
            self._csv([["Signed historical record", "Fixture Counterparty", "CC07-HIST-SIGNED", "Signed", "EUR", self.owner.name]]),
        )
        self.assertFalse(result.get("messages"))
        imported = self.env["wd.contract"].with_user(self.owner).search(
            [("original_contract_number", "=", "CC07-HIST-SIGNED")], limit=1
        )
        self.assertTrue(imported)
        self.assertEqual(imported.registration_state, "draft")
        self.assertEqual(imported.signature_status_id.semantic_key, "signed")
        self.assertEqual(imported.import_batch_id, batch)
        self.assertEqual(imported.import_row_key, "CSV:00000002")
        self.assertFalse(imported.warning_ids)
        self.assertEqual(batch.success_count, 1)

    def test_missing_historical_signature_fact_is_not_defaulted(self):
        batch = self._batch()
        result = self._run_native_import(
            batch,
            self.owner,
            self._csv([["Missing signature fixture", "Fixture Counterparty", "CC07-SIGNATURE-MISSING", "", "EUR", self.owner.name]]),
        )
        self.assertTrue(result.get("messages"))
        row = batch.row_results["CSV:00000002"]
        self.assertEqual(row["status"], "failed")
        self.assertTrue(row.get("message"))
        # 原生 Import 客户端使用 rows 范围渲染失败行；缺少它会在浏览器端崩溃。
        self.assertEqual(result["messages"][0]["rows"], {"from": 0, "to": 0})
        self.assertEqual(result["messages"][0]["record"], 0)
        self.assertEqual(result["messages"][0]["priority"], "error")
        self.assertFalse(self.env["wd.contract"].with_user(self.owner).search(
            [("original_contract_number", "=", "CC07-SIGNATURE-MISSING")]
        ))

    def test_unknown_currency_stays_empty_and_source_value_is_retained_for_review(self):
        batch = self._batch()
        self._run_native_import(
            batch,
            self.owner,
            self._csv([["Unknown currency fixture", "Fixture Counterparty", "CC07-CURRENCY-UNKNOWN", "Unsigned", "ZZZ", self.owner.name]]),
        )
        imported = self.env["wd.contract"].with_user(self.owner).search(
            [("original_contract_number", "=", "CC07-CURRENCY-UNKNOWN")], limit=1
        )
        self.assertTrue(imported)
        self.assertFalse(imported.currency_id)
        self.assertEqual(imported.registration_state, "draft")
        row = batch.row_results["CSV:00000002"]
        self.assertIn("ZZZ", row["currency_note"])
        self.assertEqual(row["status"], "succeeded")

    def test_corrected_file_retries_same_failed_row_without_duplicate_or_overwrite(self):
        batch = self._batch()
        first = self._csv([["Retry fixture", "Fixture Counterparty", "CC07-RETRY-ONE", "not-a-status", "EUR", self.owner.name]])
        self._run_native_import(batch, self.owner, first)
        first_row = batch.row_results["CSV:00000002"]
        self.assertEqual(first_row["status"], "failed")
        first_fingerprint = batch.source_fingerprint
        self.assertFalse(self.env["wd.contract"].with_user(self.owner).search([("original_contract_number", "=", "CC07-RETRY-ONE")]))

        corrected = self._csv([["Retry fixture corrected", "Fixture Counterparty", "CC07-RETRY-ONE", "Signed", "EUR", self.owner.name]])
        self._run_native_import(batch, self.owner, corrected)
        row = batch.row_results["CSV:00000002"]
        imported = self.env["wd.contract"].with_user(self.owner).search(
            [("original_contract_number", "=", "CC07-RETRY-ONE")]
        )
        self.assertEqual(len(imported), 1)
        self.assertEqual(row["status"], "succeeded")
        self.assertEqual(row["attempts"], 2)
        self.assertEqual(row["first_fingerprint"], first_fingerprint)
        self.assertNotEqual(batch.source_fingerprint, first_fingerprint)
        self.assertEqual(row["last_fingerprint"], batch.source_fingerprint)
        self.assertEqual(imported.name, "Retry fixture corrected")
        self.assertEqual(imported.signature_status_id.semantic_key, "signed")

    def test_successful_row_is_skipped_and_never_overwritten_by_changed_file(self):
        batch = self._batch()
        original = self._csv([["Successful fixture", "Fixture Counterparty", "CC07-SUCCESS-ONE", "Unsigned", "EUR", self.owner.name]])
        self._run_native_import(batch, self.owner, original)
        corrected = self._csv([["Changed successful fixture", "Changed Counterparty", "CC07-SUCCESS-ONE", "Signed", "ZZZ", self.owner.name]])
        self._run_native_import(batch, self.owner, corrected)
        row = batch.row_results["CSV:00000002"]
        imported = self.env["wd.contract"].with_user(self.owner).search(
            [("original_contract_number", "=", "CC07-SUCCESS-ONE")]
        )
        self.assertEqual(len(imported), 1)
        self.assertEqual(row["status"], "succeeded")
        self.assertEqual(row["last_action"], "skipped")
        self.assertEqual(row["attempts"], 1)
        self.assertEqual(imported.name, "Successful fixture")
        self.assertEqual(imported.signature_status_id.semantic_key, "unsigned")
        self.assertEqual(imported.currency_id.name, "EUR")

    def test_batch_attachment_is_limited_to_initiator_and_company_admin(self):
        batch = self._batch()
        self._run_native_import(
            batch,
            self.owner,
            self._csv([["Attachment ACL fixture", "Fixture Counterparty", "CC07-ATTACH-ACL", "Unsigned", "EUR", self.owner.name]]),
            dryrun=True,
        )
        attachment = self.env["ir.attachment"].search(
            [("res_model", "=", "wd.contract.import.batch"), ("res_id", "=", batch.id), ("res_field", "=", "source_file")],
            limit=1,
        )
        self.assertTrue(attachment)
        attachment.with_user(self.owner).check("read")
        attachment.with_user(self.admin).with_context(allowed_company_ids=self.admin.company_ids.ids).check("read")
        with self.assertRaises(AccessError):
            batch.with_user(self.other_owner).with_context(allowed_company_ids=self.other_owner.company_ids.ids).check_access("read")
        with self.assertRaises(AccessError):
            attachment.with_user(self.other_owner).with_context(allowed_company_ids=self.other_owner.company_ids.ids).check("read")
        with self.assertRaises(AccessError):
            self.env["wd.contract.import.batch"].with_user(self.no_role).create({"name": "Unauthorized batch", "company_id": self.company.id})
        with self.assertRaises(UserError):
            batch.with_user(self.owner).unlink()

    def test_batch_access_does_not_grant_linked_contract_read_access(self):
        batch = self._batch(user=self.owner)
        # 公司管理员处理发起人的批次并将合同责任人映射给另一名负责人。
        result = self._run_native_import(
            batch,
            self.admin,
            self._csv([["Independent ACL fixture", "Fixture Counterparty", "CC07-INDEPENDENT-ACL", "Unsigned", "EUR", self.other_owner.name]]),
        )
        self.assertFalse(result.get("messages"), result)
        batch.with_user(self.owner).with_context(allowed_company_ids=self.owner.company_ids.ids).check_access("read")
        imported = self.env["wd.contract"].with_user(self.admin).search(
            [("original_contract_number", "=", "CC07-INDEPENDENT-ACL")], limit=1
        )
        self.assertEqual(imported.owner_id, self.other_owner, batch.row_results)
        with self.assertRaises(AccessError):
            imported.with_user(self.owner).with_context(allowed_company_ids=self.owner.company_ids.ids).check_access("read")
