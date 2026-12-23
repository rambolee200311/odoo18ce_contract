import base64
import json
import uuid
from unittest.mock import patch

from odoo.exceptions import AccessError, UserError, ValidationError
from odoo.tests import TransactionCase, tagged

from odoo.addons.wd_contract.models.contract_ai_run import WdContractAiRun


@tagged("post_install", "-at_install")
class TestContractAiRun(TransactionCase):
    """覆盖候选归一、单次确认、权限隔离和 Agent 工具执行前拦截。"""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        # 测试只引用固定测试公司、EUR、分类和业务组；临时合同、用户及附件由事务回滚。
        cls.company = cls.env["res.company"].browse(5).exists()
        if not cls.company:
            raise AssertionError("The confirmed CO01 test company must exist.")
        cls.owner_group = cls.env.ref("wd_contract.group_contract_owner")
        cls.reader_group = cls.env.ref("wd_contract.group_contract_reader")
        cls.owner = cls._make_user("owner", [cls.owner_group])
        cls.reader = cls._make_user("reader", [cls.reader_group])
        cls.category = cls.env.ref("wd_contract.category_customer_logistics")

    @classmethod
    def _make_user(cls, key, roles):
        login = "wd_contract_cc06_%s_%s" % (key, uuid.uuid4().hex[:8])
        return cls.env["res.users"].with_context(no_reset_password=True).create({
            "name": "CC-06 %s" % key,
            "login": login,
            "password": "CC06-test-password",
            "email": "%s@example.invalid" % login,
            "company_id": cls.company.id,
            "company_ids": [(6, 0, [cls.company.id])],
            "groups_id": [(6, 0, [cls.env.ref("base.group_user").id] + [role.id for role in roles])],
        })

    @staticmethod
    def _contract_model(env, user):
        return env["wd.contract"].with_user(user).with_context(allowed_company_ids=user.company_ids.ids)

    def _make_contract_and_document(self, name="Existing contract title"):
        contract = self._contract_model(self.env, self.owner).create({
            "name": name,
            "company_id": self.company.id,
            "owner_id": self.owner.id,
            "category_id": self.category.id,
            "partner_name": "Existing counterparty",
            "currency_id": self.env.ref("base.EUR").id,
            "signature_status_id": self.env.ref("wd_contract.status_signature_unsigned").id,
        })
        document = self.env["wd.contract.document"].with_user(self.owner).with_context(
            allowed_company_ids=self.owner.company_ids.ids
        ).create({
            "contract_id": contract.id,
            "name": "CC-06 source PDF",
            "document_type": "draft",
            "file_name": "cc06-source.pdf",
            "file_data": base64.b64encode(b"%PDF-1.7 synthetic test bytes"),
        })
        return contract, document

    def _run_with_response(self, document, response):
        # 用 Agent 响应替身隔离 Provider，真实 Provider 行为不在自动化测试中伪装为已验证。
        with patch.object(WdContractAiRun, "_run_agent", return_value=response):
            document.with_user(self.owner).with_context(
                allowed_company_ids=self.owner.company_ids.ids
            ).action_extract_with_ai()
        return document.contract_id.ai_run_ids.sorted("id")[-1]

    def test_normalizer_ignores_irrelevant_fields_and_marks_local_errors(self):
        response = json.dumps({
            "schema_version": "1.0",
            "ignored_top_level": {"admin": True},
            "candidate_data": [
                {"field_key": "name", "value": "Extracted title", "status": "extracted", "ignored": 1},
                {"field_key": "signature_date", "value": 20270101, "status": "extracted"},
                {"field_key": "unknown_rpc_field", "value": "bad", "status": "extracted"},
                {"field_key": "partner_name", "status": "extracted"},
            ],
            "contract_summary": "Summary",
            "attention_notes": ["Check the date", 17],
            "source_references": [{"document_id": 9999, "page": 2, "clause": "3.1", "quote": "Text"}],
        })
        normalized = self.env["wd.contract.ai.run"]._normalize_response(response)
        candidates = {row["field_key"]: row for row in normalized["candidate_data"]}
        self.assertEqual(candidates["name"]["value"], "Extracted title")
        self.assertEqual(candidates["signature_date"]["status"], "unclear")
        self.assertEqual(candidates["partner_name"]["status"], "missing")
        self.assertNotIn("unknown_rpc_field", candidates)
        self.assertNotIn("document_id", normalized["source_references"][0])
        self.assertTrue(any("signature_date" in note for note in normalized["attention_notes"]))

    def test_global_schema_errors_are_rejected(self):
        run_model = self.env["wd.contract.ai.run"]
        with self.assertRaises(ValidationError):
            run_model._normalize_response("not json")
        with self.assertRaises(ValidationError):
            run_model._normalize_response('{"schema_version":"2.0","candidate_data":[]}')
        with self.assertRaises(ValidationError):
            run_model._normalize_response('{"schema_version":"1.0","candidate_data":[]}')

    def test_user_must_explicitly_confirm_overwrite_and_snapshot_is_immutable(self):
        contract, document = self._make_contract_and_document()
        result = self._run_with_response(document, json.dumps({
            "schema_version": "1.0",
            "candidate_data": [{"field_key": "name", "value": "AI title", "status": "extracted"}],
            "contract_summary": "Summary",
        }))
        self.assertEqual(result.state, "review")
        self.assertEqual(result.current_values_snapshot["name"], "Existing contract title")
        self.assertEqual(result.review_values["name"], "AI title")
        with self.assertRaises(UserError):
            result.action_confirm()
        self.assertEqual(contract.name, "Existing contract title")

        result.write({"overwrite_existing": True})
        result.action_confirm()
        self.assertEqual(contract.name, "AI title")
        self.assertEqual(result.state, "confirmed")
        self.assertEqual(result.confirmed_snapshot["before"]["name"], "Existing contract title")
        self.assertEqual(result.confirmed_snapshot["after"]["name"], "AI title")
        self.assertEqual(result.confirmed_snapshot["confirmed_by"], self.owner.id)
        with self.assertRaises(UserError):
            result.action_confirm()
        with self.assertRaises(AccessError):
            result.write({"confirmed_snapshot": {}})
        with self.assertRaises(AccessError):
            result.unlink()

    def test_user_can_apply_only_selected_candidate_fields(self):
        contract, document = self._make_contract_and_document()
        result = self._run_with_response(document, json.dumps({
            "schema_version": "1.0",
            "candidate_data": [
                {"field_key": "name", "value": "Replacement title", "status": "extracted"},
                {"field_key": "partner_name", "value": "New counterparty", "status": "extracted"},
            ],
        }))
        # 普通标签字段通过 inverse 回存 JSON，清空字段表示本次不写该值。
        result.write({"review_name": False, "review_partner_name": "Corrected counterparty"})
        self.assertNotIn("name", result.review_values)
        self.assertEqual(result.review_values["partner_name"], "Corrected counterparty")
        result.write({"overwrite_existing": True})
        result.action_confirm()
        self.assertEqual(contract.name, "Existing contract title")
        self.assertEqual(contract.partner_name, "Corrected counterparty")
        self.assertEqual(result.confirmed_snapshot["before"]["partner_name"], "Existing counterparty")

    def test_invalid_type_or_field_fails_without_partial_contract_write(self):
        contract, document = self._make_contract_and_document()
        result = self._run_with_response(document, json.dumps({
            "schema_version": "1.0",
            "candidate_data": [{"field_key": "name", "value": "AI title", "status": "extracted"}],
        }))
        result.write({"review_values": {"name": "Changed", "owner_id": self.owner.id}})
        with self.assertRaises(ValidationError):
            result.action_confirm()
        self.assertEqual(contract.name, "Existing contract title")
        self.assertEqual(result.state, "review")

        result.write({"review_values": {"name": "Changed", "signature_date": "31-12-2026"}})
        with self.assertRaises(ValidationError):
            result.action_confirm()
        self.assertEqual(contract.name, "Existing contract title")

    def test_stale_review_cannot_overwrite_a_concurrent_contract_change(self):
        contract, document = self._make_contract_and_document()
        result = self._run_with_response(document, json.dumps({
            "schema_version": "1.0",
            "candidate_data": [{"field_key": "name", "value": "AI title", "status": "extracted"}],
        }))
        contract.write({"name": "User updated title"})
        result.write({"overwrite_existing": True})
        with self.assertRaises(UserError):
            result.action_confirm()
        self.assertEqual(contract.name, "User updated title")
        self.assertEqual(result.state, "review")

    def test_reader_without_share_cannot_read_or_create_ai_run(self):
        contract, document = self._make_contract_and_document()
        reader_contract = self._contract_model(self.env, self.reader).browse(contract.id)
        with self.assertRaises(AccessError):
            reader_contract.check_access("read")
        runs = self.env["wd.contract.ai.run"].with_user(self.reader).with_context(
            allowed_company_ids=self.reader.company_ids.ids
        ).search([("contract_id", "=", contract.id)])
        self.assertFalse(runs)
        with self.assertRaises(AccessError):
            self.env["wd.contract.ai.run"].with_user(self.reader).create({
                "contract_id": contract.id,
                "source_document_id": document.id,
                "source_checksum": document._get_file_attachment().checksum,
            })

    def test_provider_file_interpreter_is_allowed_but_odoo_function_is_blocked(self):
        executed = []

        def runtime_events():
            # Provider 侧代码解释器只读本次上传附件，不连接 Odoo 业务数据。
            yield "tool", {"name": "code_interpreter", "status": "running"}
            executed.append("provider_file_interpreter")
            yield "tool", {"name": "code_interpreter", "status": "completed"}
            yield "tool", {"name": "business_api__write", "status": "running"}
            # Runtime 会在该位置调用 _execute_tool；关闭生成器后不应执行到这里。
            executed.append("odoo_business_function")
            yield "complete", {"text": "should never be reached"}

        with self.assertRaises(UserError):
            self.env["wd.contract.ai.run"]._consume_agent_events(runtime_events())
        self.assertEqual(executed, ["provider_file_interpreter"])

    def test_failed_run_is_retained_and_a_retry_is_a_new_record(self):
        contract, document = self._make_contract_and_document()
        response = "not a JSON response"
        failed = self._run_with_response(document, response)
        self.assertEqual(failed.state, "failed")
        self.assertTrue(failed.error_message)
        self.assertEqual(contract.name, "Existing contract title")

        next_response = json.dumps({
            "schema_version": "1.0",
            "candidate_data": [{"field_key": "name", "value": "Reviewed title", "status": "extracted"}],
        })
        retry = self._run_with_response(document, next_response)
        self.assertNotEqual(failed, retry)
        self.assertEqual(failed.state, "failed")
        self.assertEqual(retry.state, "review")
        self.assertEqual(len(contract.ai_run_ids), 2)
