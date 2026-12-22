from datetime import date, timedelta
import uuid
from unittest.mock import patch

from odoo import fields
from odoo.exceptions import AccessError, UserError, ValidationError
from odoo.tests import TransactionCase, tagged


@tagged("post_install", "-at_install")
class TestContractLifecycle(TransactionCase):
    """验证续约周期、生命周期事实、cron 权限及不可变审计。"""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        # 复用基线 CO01/CO02 与现有 EUR/分类/状态，不写入或调整主数据。
        cls.company_a = cls.env["res.company"].browse(5).exists()
        cls.company_b = cls.env["res.company"].browse(6).exists()
        if not cls.company_a or not cls.company_b:
            raise AssertionError("The confirmed CO01 and CO02 companies must exist.")
        cls.group_admin = cls.env.ref("wd_contract.group_contract_admin")
        cls.group_owner = cls.env.ref("wd_contract.group_contract_owner")
        cls.group_reader = cls.env.ref("wd_contract.group_contract_reader")
        cls.group_service = cls.env.ref("wd_contract.group_contract_lifecycle_service")
        cls.owner = cls._make_user("owner", cls.company_a, [cls.group_owner])
        cls.admin = cls._make_user("admin", cls.company_a, [cls.group_admin])
        cls.reader = cls._make_user("reader", cls.company_a, [cls.group_reader])

    @classmethod
    def _make_user(cls, key, company, groups):
        login = "wd_contract_cc03_%s_%s" % (key, uuid.uuid4().hex[:8])
        # Enterprise 扩展可能要求伙伴默认值；仅当当前运行时存在该字段时传入。
        partner_defaults = {}
        if "autopost_bills" in cls.env["res.partner"]._fields:
            partner_defaults["default_autopost_bills"] = cls.env["res.partner"].default_get(
                ["autopost_bills"]
            ).get("autopost_bills", "ask")
        return cls.env["res.users"].with_context(no_reset_password=True, **partner_defaults).create(
            {
                "name": "CC-03 %s" % key,
                "login": login,
                "email": "%s@example.invalid" % login,
                "company_id": company.id,
                "company_ids": [(6, 0, [company.id])],
                "groups_id": [(6, 0, [cls.env.ref("base.group_user").id] + [group.id for group in groups])],
            }
        )

    @staticmethod
    def _contract_model(env, user):
        return env["wd.contract"].with_user(user).with_context(allowed_company_ids=user.company_ids.ids)

    def _create_registered_contract(self, **overrides):
        values = {
            "name": "CC-03 lifecycle fixture",
            "company_id": self.company_a.id,
            "owner_id": self.owner.id,
            "category_id": self.env.ref("wd_contract.category_customer_logistics").id,
            "partner_name": "Lifecycle Test Counterparty",
            "currency_id": self.env.ref("base.EUR").id,
            "signature_status_id": self.env.ref("wd_contract.status_signature_unsigned").id,
            "current_start_date": date(2025, 1, 1),
            "main_end_date": date(2025, 12, 31),
            "original_start_date": date(2025, 1, 1),
            "original_end_date": date(2025, 12, 31),
            "renewal_interval": 1,
            "renewal_unit": "year",
        }
        values.update(overrides)
        contract = self._contract_model(self.env, self.owner).create(values)
        contract.register()
        return contract

    def _set_valid(self, contract):
        valid = self.env.ref("wd_contract.status_validity_valid")
        contract.set_business_status("validity", valid.id, "Verified from the signed agreement.")

    def _open_candidate(self, contract):
        action = contract.action_generate_renewal_candidate()
        return self.env["wd.contract.renewal"].with_user(self.owner).browse(action["res_id"])

    def test_month_end_candidate_is_idempotent_editable_and_confirmed_atomically(self):
        contract = self._create_registered_contract(
            current_start_date=date(2025, 1, 1), main_end_date=date(2026, 1, 31),
            renewal_interval=1, renewal_unit="month",
        )
        candidate = self._open_candidate(contract)
        self.assertEqual(candidate.candidate_start_date, date(2026, 2, 1))
        self.assertEqual(candidate.candidate_end_date, date(2026, 2, 28))
        self.assertEqual(contract.main_end_date, date(2026, 1, 31))
        self.assertEqual(self._open_candidate(contract).id, candidate.id)

        candidate.write({"candidate_end_date": date(2026, 3, 5)})
        candidate.action_confirm()
        self.assertEqual(contract.current_start_date, date(2026, 2, 1))
        self.assertEqual(contract.main_end_date, date(2026, 3, 5))
        self.assertEqual(contract.original_end_date, date(2025, 12, 31))
        self.assertEqual(candidate.state, "confirmed")
        self.assertEqual(candidate.confirmed_by, self.owner)
        self.assertTrue(candidate.confirmed_at)
        candidate.action_confirm()
        with self.assertRaises(UserError):
            candidate.write({"candidate_end_date": date(2026, 3, 6)})
        with self.assertRaises(UserError):
            candidate.unlink()

    def test_leap_year_calendar_candidate_boundary(self):
        contract = self._create_registered_contract(
            current_start_date=date(2023, 3, 1), main_end_date=date(2024, 2, 28),
            renewal_interval=1, renewal_unit="year",
        )
        candidate = self._open_candidate(contract)
        self.assertEqual(candidate.candidate_start_date, date(2024, 2, 29))
        self.assertEqual(candidate.candidate_end_date, date(2025, 2, 27))

    def test_missing_or_invalid_renewal_inputs_do_not_create_candidates(self):
        contract = self._create_registered_contract(renewal_interval=0, renewal_unit="year")
        with self.assertRaises(ValidationError):
            contract.action_generate_renewal_candidate()
        contract.write({"renewal_interval": 1, "renewal_unit": "fortnight"})
        with self.assertRaises(ValidationError):
            contract.action_generate_renewal_candidate()
        self.assertFalse(contract.renewal_ids)

    def test_changed_source_dates_make_candidate_stale_until_explicit_refresh(self):
        contract = self._create_registered_contract(main_end_date=date(2026, 12, 31))
        candidate = self._open_candidate(contract)
        contract.write({"main_end_date": date(2027, 1, 31)})
        self.assertTrue(candidate.is_stale)
        with self.assertRaises(UserError):
            candidate.action_confirm()
        refreshed_action = candidate.action_refresh()
        refreshed = self.env["wd.contract.renewal"].browse(refreshed_action["res_id"])
        self.assertEqual(refreshed.id, candidate.id)
        self.assertFalse(refreshed.is_stale)
        self.assertEqual(refreshed.source_end_date, date(2027, 1, 31))
        self.assertEqual(refreshed.candidate_start_date, date(2027, 2, 1))

    def test_unconfirmed_candidate_does_not_block_expiry_and_is_retained(self):
        contract = self._create_registered_contract(
            current_start_date=date(2019, 1, 1), main_end_date=date(2020, 1, 31)
        )
        self._set_valid(contract)
        candidate = self._open_candidate(contract)
        service_user = self.env.ref("wd_contract.ir_cron_contract_expiry").user_id
        self.assertIn(self.company_a, service_user.company_ids)
        cron = self.env.ref("wd_contract.ir_cron_contract_expiry")
        self.assertEqual(cron.user_id, service_user)
        self.assertFalse(service_user.has_group("base.group_system"))
        self._contract_model(self.env, service_user).with_context(cron_id=cron.id)._cron_mark_expired_contracts()

        self.assertEqual(contract.validity_status_id.semantic_key, "expired")
        self.assertEqual(candidate.state, "candidate")
        self.assertEqual(contract.main_end_date, date(2020, 1, 31))
        candidate.action_confirm()
        self.assertEqual(contract.main_end_date, candidate.confirmed_end_date)
        self.assertEqual(contract.validity_status_id.semantic_key, "expired")
        contract.restore_expired("Renewal facts were confirmed after expiry.")
        self.assertEqual(contract.validity_status_id.semantic_key, "valid")

    def test_cron_uses_normal_service_user_and_cannot_write_arbitrary_contract_fields(self):
        service_user = self.env.ref("wd_contract.ir_cron_contract_expiry").user_id
        self.assertNotEqual(service_user.id, self.env.ref("base.user_root").id)
        self.assertNotEqual(service_user.id, self.env.ref("base.user_admin").id)
        self.assertTrue(service_user.has_group("wd_contract.group_contract_lifecycle_service"))
        self.assertFalse(service_user.has_group("wd_contract.group_contract_admin"))
        self.assertFalse(service_user.has_group("base.group_system"))
        with self.assertRaises(AccessError):
            self.env["wd.contract"].with_context(cron_id=self.env.ref("wd_contract.ir_cron_contract_expiry").id)._cron_mark_expired_contracts()
        contract = self._create_registered_contract()
        with self.assertRaises(AccessError):
            self._contract_model(self.env, service_user).browse(contract.id).write({"name": "Unauthorized service write"})

    def test_lifecycle_field_labels_are_translated_into_chinese_and_dutch(self):
        # 检查本 CC 新增生命周期字段的基础界面翻译，确保三语交付不遗漏。
        contract_zh = self.env["wd.contract"].with_context(lang="zh_CN").fields_get(
            ["actual_termination_date", "renewal_ids", "change_ids"]
        )
        self.assertEqual(contract_zh["actual_termination_date"]["string"], "实际终止日期")
        self.assertEqual(contract_zh["renewal_ids"]["string"], "续约历史")
        self.assertEqual(contract_zh["change_ids"]["string"], "变更历史")
        renewal_nl = self.env["wd.contract.renewal"].with_context(lang="nl_NL").fields_get(
            ["candidate_start_date", "candidate_end_date", "confirmed_end_date"]
        )
        self.assertEqual(renewal_nl["candidate_start_date"]["string"], "Begindatum kandidaatperiode")
        self.assertEqual(renewal_nl["candidate_end_date"]["string"], "Einddatum kandidaatperiode")
        self.assertEqual(renewal_nl["confirmed_end_date"]["string"], "Einddatum bevestigde periode")

    def test_expired_status_can_be_restored_only_by_controlled_operation(self):
        contract = self._create_registered_contract(
            current_start_date=date(2019, 1, 1), main_end_date=date(2020, 1, 31)
        )
        self._set_valid(contract)
        expired = self.env.ref("wd_contract.status_validity_expired")
        with self.assertRaises(AccessError):
            contract.write({"validity_status_id": expired.id})
        cron = self.env.ref("wd_contract.ir_cron_contract_expiry")
        self._contract_model(self.env, cron.user_id).with_context(cron_id=cron.id)._cron_mark_expired_contracts()
        self.assertEqual(contract.validity_status_id.semantic_key, "expired")
        with self.assertRaises(UserError):
            contract.set_business_status("validity", self.env.ref("wd_contract.status_validity_valid").id,
                                         "Ordinary recovery is not allowed.")
        contract.restore_expired("The verified agreement confirms the current term remains valid.")
        self.assertEqual(contract.validity_status_id.semantic_key, "valid")

    def test_terminated_and_voided_are_not_restored_by_ordinary_status_action(self):
        terminated = self._create_registered_contract(main_end_date=date(2030, 12, 31))
        terminated.record_termination(date(2026, 1, 31), "Early termination was executed.")
        self.assertEqual(terminated.validity_status_id.semantic_key, "terminated")
        self.assertEqual(terminated.actual_termination_date, date(2026, 1, 31))
        termination_event = terminated.change_ids.filtered(lambda event: event.event_type == "termination")
        self.assertEqual(len(termination_event), 1)
        with self.assertRaises(UserError):
            terminated.set_business_status("validity", self.env.ref("wd_contract.status_validity_valid").id,
                                            "Cannot restore a terminated agreement.")
        with self.assertRaises(UserError):
            termination_event.write({"reason": "Changed after confirmation"})
        with self.assertRaises(UserError):
            termination_event.unlink()

        voided = self._create_registered_contract()
        with self.assertRaises(ValidationError):
            voided.void_record("")
        voided.void_record("The record was created in error.")
        self.assertEqual(voided.validity_status_id.semantic_key, "voided")
        with self.assertRaises(UserError):
            voided.set_business_status("validity", self.env.ref("wd_contract.status_validity_valid").id,
                                        "Cannot restore a voided record.")

    def test_supplement_event_is_immutable_and_does_not_change_contract_period(self):
        contract = self._create_registered_contract(main_end_date=date(2030, 12, 31))
        original_end = contract.main_end_date
        contract.record_supplement(date(2026, 2, 1), "Additional service terms were recorded.")
        event = contract.change_ids.filtered(lambda item: item.event_type == "supplement")
        self.assertEqual(len(event), 1)
        self.assertEqual(contract.main_end_date, original_end)
        self.assertEqual(contract.validity_status_id.semantic_key, "verification")
        with self.assertRaises(UserError):
            event.write({"description": "Rewrite history"})

    def test_audit_failure_rolls_back_renewal_and_change_as_one_transaction(self):
        # 审计消息失败属于操作失败；续约主档案与事件历史必须由 Odoo 事务整体回滚。
        contract = self._create_registered_contract(
            current_start_date=date(2025, 1, 1), main_end_date=date(2026, 12, 31)
        )
        candidate = self._open_candidate(contract)
        old_start, old_end = contract.current_start_date, contract.main_end_date
        with patch.object(type(contract), "_post_lifecycle_note", side_effect=UserError("audit failure")):
            with self.assertRaises(UserError):
                with self.env.cr.savepoint():
                    candidate.action_confirm()
        contract.invalidate_recordset(["current_start_date", "main_end_date"])
        candidate.invalidate_recordset()
        self.assertEqual((contract.current_start_date, contract.main_end_date), (old_start, old_end))
        self.assertEqual(candidate.state, "candidate")
        self.assertFalse(candidate.confirmed_by)

        event_count = len(contract.change_ids)
        today = fields.Date.context_today(contract)
        with patch.object(type(contract), "_post_lifecycle_note", side_effect=UserError("audit failure")):
            with self.assertRaises(UserError):
                with self.env.cr.savepoint():
                    contract.record_termination(today, "Verified test termination.")
        contract.invalidate_recordset(["validity_status_id", "actual_termination_date", "change_ids"])
        self.assertEqual(contract.validity_status_id.semantic_key, "verification")
        self.assertFalse(contract.actual_termination_date)
        self.assertEqual(len(contract.change_ids), event_count)

    def test_status_dimensions_and_signing_confirmation_are_separate(self):
        contract = self._create_registered_contract()
        signed = self.env.ref("wd_contract.status_signature_signed")
        with self.assertRaises(ValidationError):
            contract.set_business_status("signature", signed.id, "Signature verified.")
        contract.set_business_status(
            "signature", signed.id, "All required signatories completed signing.", all_signatories_confirmed=True
        )
        self.assertEqual(contract.signature_status_id.semantic_key, "signed")
        self.assertEqual(contract.validity_status_id.semantic_key, "verification")
        self.assertEqual(contract.fulfillment_status_id.semantic_key, "not_started")
        with self.assertRaises(AccessError):
            contract.with_user(self.reader).write({"fulfillment_status_id": self.env.ref("wd_contract.status_fulfillment_completed").id})

    def test_reader_cannot_create_or_confirm_renewal_or_record_change(self):
        contract = self._create_registered_contract(main_end_date=date(2030, 12, 31))
        reader_contract = self._contract_model(self.env, self.reader).browse(contract.id)
        with self.assertRaises(AccessError):
            reader_contract.action_generate_renewal_candidate()
        with self.assertRaises(AccessError):
            reader_contract.record_supplement(date(2026, 1, 1), "Unauthorized supplement.")
        with self.assertRaises(AccessError):
            self.env["wd.contract.renewal"].with_user(self.reader).create({"contract_id": contract.id})

    def test_expiry_boundaries_only_change_validity_status(self):
        today = fields.Date.context_today(self.env["wd.contract"])
        same_day = self._create_registered_contract(main_end_date=today)
        yesterday = self._create_registered_contract(main_end_date=today - timedelta(days=1))
        self._set_valid(same_day)
        self._set_valid(yesterday)
        service_user = self.env.ref("wd_contract.ir_cron_contract_expiry").user_id
        self.env["wd.contract"].with_user(service_user).with_context(
            allowed_company_ids=service_user.company_ids.ids,
            cron_id=self.env.ref("wd_contract.ir_cron_contract_expiry").id,
        )._cron_mark_expired_contracts()
        self.assertEqual(same_day.validity_status_id.semantic_key, "valid")
        self.assertEqual(yesterday.validity_status_id.semantic_key, "expired")
        expiry_note = yesterday.message_ids.filtered(
            lambda message: "Automatically marked expired" in (message.body or "")
        )
        self.assertTrue(expiry_note)
        self.assertEqual(expiry_note[-1].author_id, service_user.partner_id)
        for contract in (yesterday, same_day):
            self.assertEqual(contract.signature_status_id.semantic_key, "unsigned")
            self.assertEqual(contract.fulfillment_status_id.semantic_key, "not_started")

