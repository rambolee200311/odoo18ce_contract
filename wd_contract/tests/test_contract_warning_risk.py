from datetime import timedelta
import uuid
from unittest.mock import patch

from odoo import fields
from odoo.exceptions import AccessError, ValidationError
from odoo.tests import TransactionCase, tagged
from .common import get_fixed_test_company


@tagged("post_install", "-at_install")
class TestContractWarningAndRisk(TransactionCase):
    """验证业务事项去重、日期语义、人工风险及父合同权限边界。"""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        # 测试只复用批准的 CO01、EUR、分类与状态；用户和业务记录由事务测试临时创建。
        cls.company = get_fixed_test_company(cls.env, "BeeSmart Logistics B.V.")
        cls.group_admin = cls.env.ref("wd_contract.group_contract_admin")
        cls.group_owner = cls.env.ref("wd_contract.group_contract_owner")
        cls.group_reader = cls.env.ref("wd_contract.group_contract_reader")
        cls.owner = cls._make_user("owner", [cls.group_owner])
        cls.new_owner = cls._make_user("new_owner", [cls.group_owner])
        cls.admin = cls._make_user("admin", [cls.group_admin])
        cls.reader = cls._make_user("reader", [cls.group_reader])
        cls.no_role = cls._make_user("no_role", [])

    @classmethod
    def _make_user(cls, name, roles):
        login = "wd_contract_cc05_%s_%s" % (name, uuid.uuid4().hex[:8])
        partner_defaults = {}
        if "autopost_bills" in cls.env["res.partner"]._fields:
            partner_defaults["default_autopost_bills"] = cls.env["res.partner"].default_get(
                ["autopost_bills"]
            ).get("autopost_bills", "ask")
        return cls.env["res.users"].with_context(no_reset_password=True, **partner_defaults).create(
            {
                "name": "CC-05 %s" % name,
                "login": login,
                "email": "%s@example.invalid" % login,
                "company_id": cls.company.id,
                "company_ids": [(6, 0, [cls.company.id])],
                "groups_id": [(6, 0, [cls.env.ref("base.group_user").id] + [group.id for group in roles])],
            }
        )

    @staticmethod
    def _contract_model(env, user):
        return env["wd.contract"].with_user(user).with_context(allowed_company_ids=user.company_ids.ids)

    @staticmethod
    def _warning_model(env, user):
        return env["wd.contract.warning"].with_user(user).with_context(allowed_company_ids=user.company_ids.ids)

    def _create_registered_contract(self, **overrides):
        today = fields.Date.context_today(self.env["wd.contract"].with_context(tz=self.company.partner_id.tz or "UTC"))
        values = {
            "name": "CC-05 warning fixture",
            "company_id": self.company.id,
            "owner_id": self.owner.id,
            "category_id": self.env.ref("wd_contract.category_customer_logistics").id,
            "partner_name": "Warning Test Counterparty",
            "currency_id": self.env.ref("base.EUR").id,
            "signature_status_id": self.env.ref("wd_contract.status_signature_unsigned").id,
            "current_start_date": today - timedelta(days=10),
            "main_end_date": today + timedelta(days=10),
        }
        values.update(overrides)
        contract = self._contract_model(self.env, self.owner).create(values)
        contract.register()
        contract.set_business_status(
            "validity", self.env.ref("wd_contract.status_validity_valid").id, "Verified for warning test."
        )
        return contract

    def _todo_count(self, warning):
        todo = self.env.ref("mail.mail_activity_data_todo")
        model_id = self.env["ir.model"]._get("wd.contract.warning").id
        return self.env["mail.activity"].search_count(
            [
                ("res_model_id", "=", model_id),
                ("res_id", "=", warning.id),
                ("activity_type_id", "=", todo.id),
            ]
        )

    def _inbox_notifications(self, warning):
        messages = self.env["mail.message"].search(
            [
                ("model", "=", "wd.contract.warning"),
                ("res_id", "=", warning.id),
                ("message_type", "=", "user_notification"),
            ]
        )
        return self.env["mail.notification"].search([("mail_message_id", "in", messages.ids)])

    def test_one_business_item_reuses_one_activity_across_reminder_milestones(self):
        today = fields.Date.context_today(self.env["wd.contract"].with_context(tz=self.company.partner_id.tz or "UTC"))
        contract = self._create_registered_contract(
            main_end_date=today + timedelta(days=4), warning_advance_days=2
        )
        warning = self._warning_model(self.env, self.owner).search(
            [("contract_id", "=", contract.id), ("warning_type", "=", "expiry")]
        )
        self.assertEqual(len(warning), 1)
        self.assertEqual(self._todo_count(warning), 1)
        contract.write({"alert_recipient_ids": [(6, 0, [self.reader.id])]})
        share = self.env["wd.contract.share"].search(
            [("contract_id", "=", contract.id), ("user_id", "=", self.reader.id), ("revoked_at", "=", False)],
            limit=1,
        )
        self.assertTrue(share.relationship_managed)
        warning_model = self._warning_model(self.env, self.owner)
        warning._process_notifications(today=contract.main_end_date - timedelta(days=2))
        warning.invalidate_recordset()
        self.assertTrue(warning.advance_notified_at)
        self.assertFalse(warning.due_notified_at)
        self.assertEqual(self._todo_count(warning), 1)
        warning._process_notifications(today=contract.main_end_date)
        warning.invalidate_recordset()
        self.assertTrue(warning.due_notified_at)
        self.assertEqual(self._todo_count(warning), 1)
        notifications = self._inbox_notifications(warning)
        self.assertEqual(len(notifications), 4)
        self.assertEqual(set(notifications.mapped("notification_type")), {"inbox"})
        self.assertEqual(
            set(notifications.mapped("res_partner_id").ids),
            {self.owner.partner_id.id, self.reader.partner_id.id},
        )
        self.assertEqual(
            warning_model.search_count([("contract_id", "=", contract.id), ("source_key", "=", warning.source_key)]),
            1,
        )
        contract.write({"alert_recipient_ids": [(5, 0, 0)]})
        share.invalidate_recordset()
        self.assertTrue(share.revoked_at)
        with self.assertRaises(AccessError):
            contract.with_user(self.reader).with_context(
                allowed_company_ids=self.reader.company_ids.ids
            ).check_access("read")

    def test_nonrenewal_deadline_is_independent_from_expiry_lead_and_manual_item_survives_sync(self):
        today = fields.Date.context_today(self.env["wd.contract"])
        notice_date = today + timedelta(days=3)
        contract = self._create_registered_contract(
            main_end_date=today + timedelta(days=50), renewal_notice_deadline=notice_date,
            warning_advance_days=0,
        )
        warnings = self._warning_model(self.env, self.owner).search([("contract_id", "=", contract.id)])
        expiry = warnings.filtered(lambda item: item.warning_type == "expiry")
        notice = warnings.filtered(lambda item: item.warning_type == "renewal_notice")
        self.assertEqual(expiry.advance_days, 30)
        self.assertEqual(notice.due_date, notice_date)
        notice._process_notifications(today=notice_date - timedelta(days=1))
        self.assertFalse(notice.due_notified_at)
        notice._process_notifications(today=notice_date)
        self.assertTrue(notice.due_notified_at)
        notice_notifications = self._inbox_notifications(notice)
        self.assertEqual(set(notice_notifications.mapped("notification_type")), {"inbox"})

        manual = self._warning_model(self.env, self.owner).create(
            {
                "contract_id": contract.id,
                "warning_type": "contract_date",
                "title": "Manually verified obligation",
                "description": "Confirmed from the agreement by the owner.",
                "due_date": today + timedelta(days=8),
            }
        )
        contract.write({"renewal_notice_deadline": today + timedelta(days=4)})
        self.assertEqual(manual.state, "pending")

    def test_contract_date_change_preserves_old_warning_and_creates_one_new_item(self):
        today = fields.Date.context_today(self.env["wd.contract"])
        contract = self._create_registered_contract(main_end_date=today + timedelta(days=20))
        model = self._warning_model(self.env, self.owner)
        old = model.search([("contract_id", "=", contract.id), ("warning_type", "=", "expiry")])
        contract.write({"main_end_date": today + timedelta(days=45)})
        warnings = model.search([("contract_id", "=", contract.id), ("warning_type", "=", "expiry")])
        self.assertEqual(len(warnings), 2)
        self.assertEqual(old.state, "cancelled")
        self.assertEqual(old.system_cancel_reason, "source_changed")
        self.assertEqual(len(warnings.filtered(lambda item: item.state == "pending")), 1)
        self.assertEqual(warnings.filtered(lambda item: item.state == "pending").due_date, today + timedelta(days=45))

    def test_warning_todo_transfers_once_with_contract_owner(self):
        contract = self._create_registered_contract()
        warning = self._warning_model(self.env, self.owner).search(
            [("contract_id", "=", contract.id), ("warning_type", "=", "expiry")]
        )
        self.assertEqual(self._todo_count(warning), 1)
        contract.change_owner(self.new_owner.id)
        activities = self.env["mail.activity"].search(
            [
                ("res_model_id", "=", self.env["ir.model"]._get("wd.contract.warning").id),
                ("res_id", "=", warning.id),
            ]
        )
        self.assertEqual(len(activities), 1)
        self.assertEqual(activities.user_id, self.new_owner)
        self.assertEqual(contract.owner_id, self.new_owner)

    def test_warning_and_risk_due_today_are_not_overdue_until_next_company_day(self):
        today = fields.Date.context_today(self.env["wd.contract"].with_context(tz=self.company.partner_id.tz or "UTC"))
        contract = self._create_registered_contract()
        warning = self._warning_model(self.env, self.owner).create(
            {
                "contract_id": contract.id,
                "warning_type": "contract_date",
                "title": "Due today",
                "description": "A verified action date.",
                "due_date": today,
            }
        )
        risk = self.env["wd.contract.risk"].with_user(self.owner).create(
            {
                "contract_id": contract.id,
                "title": "Risk due today",
                "description": "A human recorded target date.",
                "risk_category": "other",
                "responsible_user_id": self.owner.id,
                "target_date": today,
            }
        )
        self.assertFalse(warning.is_overdue)
        self.assertFalse(risk.is_overdue)
        warning.write({"due_date": today - timedelta(days=1)})
        risk.write({"target_date": today - timedelta(days=1)})
        self.assertTrue(warning.is_overdue)
        self.assertTrue(risk.is_overdue)
        self.assertEqual(
            self._warning_model(self.env, self.owner).search_count([("id", "=", warning.id), ("is_overdue", "=", True)]),
            1,
        )

    def test_warning_cron_catches_up_after_missed_due_day_without_duplicate_delivery(self):
        today = fields.Date.context_today(self.env["wd.contract"].with_context(tz=self.company.partner_id.tz or "UTC"))
        contract = self._create_registered_contract(main_end_date=today - timedelta(days=2))
        warning_model = self._warning_model(self.env, self.owner)
        warning = warning_model.search(
            [("contract_id", "=", contract.id), ("warning_type", "=", "expiry")]
        )
        self.assertEqual(len(warning), 1)
        self.assertFalse(warning.due_notified_at)

        # 模拟 Cron 连续漏跑后再次扫描；逾期事项仍会被全量扫描补发一次截止提醒。
        cron = self.env.ref("wd_contract.ir_cron_contract_warnings")
        service_user = self.env.ref("wd_contract.user_contract_lifecycle_service")
        scheduled_model = self.env["wd.contract.warning"].with_user(service_user).with_context(
            allowed_company_ids=service_user.company_ids.ids, cron_id=cron.id
        )
        scheduled_model._cron_process_warnings()
        warning.invalidate_recordset()
        self.assertTrue(warning.due_notified_at)
        self.assertFalse(warning.advance_notified_at)
        self.assertEqual(self._todo_count(warning), 1)
        first_delivery_count = len(self._inbox_notifications(warning))
        self.assertGreater(first_delivery_count, 0)

        scheduled_model._cron_process_warnings()
        warning.invalidate_recordset()
        self.assertEqual(len(self._inbox_notifications(warning)), first_delivery_count)
        self.assertEqual(warning_model.search_count([("contract_id", "=", contract.id)]), 1)
        self.assertEqual(self._todo_count(warning), 1)

    def test_failed_inbox_delivery_rolls_back_milestone_and_can_retry(self):
        today = fields.Date.context_today(self.env["wd.contract"])
        contract = self._create_registered_contract(main_end_date=today + timedelta(days=10))
        warning = self._warning_model(self.env, self.owner).search(
            [("contract_id", "=", contract.id), ("warning_type", "=", "expiry")]
        )
        self.assertEqual(self._todo_count(warning), 1)

        # 模拟 Odoo Inbox 投递在里程碑写入前失败；事务回滚后同一事项可再次处理。
        with self.assertRaises(RuntimeError):
            with self.cr.savepoint():
                with patch.object(
                    type(warning),
                    "_notify_thread_by_inbox",
                    side_effect=RuntimeError("simulated internal notification failure"),
                ):
                    warning._process_notifications(today=contract.main_end_date)
        warning.invalidate_recordset()
        self.assertFalse(warning.due_notified_at)
        self.assertEqual(len(self._inbox_notifications(warning)), 0)
        self.assertEqual(self._todo_count(warning), 1)

        warning._process_notifications(today=contract.main_end_date)
        warning.invalidate_recordset()
        self.assertTrue(warning.due_notified_at)
        self.assertEqual(len(self._inbox_notifications(warning)), 1)
        self.assertEqual(self._todo_count(warning), 1)

    def test_risk_assignment_grants_read_only_and_reassignment_revokes_managed_access(self):
        contract = self._create_registered_contract()
        risk_model = self.env["wd.contract.risk"].with_user(self.owner).with_context(
            allowed_company_ids=self.owner.company_ids.ids
        )
        values = {
            "contract_id": contract.id,
            "title": "Missed service milestone",
            "description": "A verified service obligation was not completed on the agreed date.",
            "risk_category": "service_sla",
            "responsible_user_id": self.reader.id,
        }
        risk = risk_model.create(values)
        contract.with_user(self.reader).with_context(
            allowed_company_ids=self.reader.company_ids.ids
        ).check_access("read")
        with self.assertRaises(AccessError):
            risk.with_user(self.reader).write({"next_action": "Unauthorized change"})
        share = self.env["wd.contract.share"].search(
            [("contract_id", "=", contract.id), ("user_id", "=", self.reader.id), ("revoked_at", "=", False)],
            limit=1,
        )
        self.assertTrue(share.relationship_managed)
        with self.assertRaises(ValidationError):
            self.env["wd.contract.share"].with_user(self.admin).revoke_read(share.id)
        risk.write({"responsible_user_id": self.owner.id})
        share.invalidate_recordset()
        self.assertTrue(share.revoked_at)
        with self.assertRaises(AccessError):
            contract.with_user(self.reader).with_context(
                allowed_company_ids=self.reader.company_ids.ids
            ).check_access("read")
        self.assertEqual(risk.responsible_user_id, self.owner)

    def test_contract_owner_is_default_risk_responsible_without_risk_records(self):
        contract = self._create_registered_contract()

        # 合同负责人默认属于风险责任人集合，即使尚未登记任何风险，也应在主页显示。
        self.assertFalse(contract.risk_ids)
        self.assertEqual(contract.risk_responsible_ids, self.owner)
        self.assertEqual(contract.related_person_ids, self.owner)

    def test_warning_and_risk_people_union_keeps_read_access_until_last_relation_is_removed(self):
        contract = self._create_registered_contract()
        contract.write({"alert_recipient_ids": [(6, 0, [self.reader.id])]})
        risk = self.env["wd.contract.risk"].with_user(self.owner).create(
            {
                "contract_id": contract.id,
                "title": "Shared service risk",
                "description": "The owner assigned a second reader to help track this verified issue.",
                "risk_category": "service_sla",
                "responsible_user_id": self.owner.id,
                "additional_responsible_user_ids": [(4, self.reader.id)],
            }
        )
        contract.invalidate_recordset(["warning_recipient_ids", "risk_responsible_ids", "related_person_ids"])
        self.assertEqual(set(contract.warning_recipient_ids.ids), {self.owner.id, self.reader.id})
        self.assertEqual(set(contract.risk_responsible_ids.ids), {self.owner.id, self.reader.id})
        self.assertEqual(set(contract.related_person_ids.ids), {self.owner.id, self.reader.id})
        self.assertEqual(
            self.env["wd.contract.share"].search_count(
                [("contract_id", "=", contract.id), ("user_id", "=", self.reader.id), ("revoked_at", "=", False)]
            ),
            1,
        )

        contract.write({"alert_recipient_ids": [(5, 0, 0)]})
        share = self.env["wd.contract.share"].search(
            [("contract_id", "=", contract.id), ("user_id", "=", self.reader.id), ("revoked_at", "=", False)],
            limit=1,
        )
        self.assertTrue(share)
        risk.write({"additional_responsible_user_ids": [(5, 0, 0)]})
        share.invalidate_recordset()
        self.assertTrue(share.revoked_at)

    def test_independent_manual_share_survives_removal_from_personnel_relationships(self):
        contract = self._create_registered_contract()
        contract.write({"alert_recipient_ids": [(6, 0, [self.reader.id])]})
        share_model = self.env["wd.contract.share"].with_user(self.admin)
        share = share_model.grant_read(contract.id, self.reader.id)
        self.assertFalse(share.relationship_managed)
        contract.write({"alert_recipient_ids": [(5, 0, 0)]})
        share.invalidate_recordset()
        self.assertFalse(share.revoked_at)
        contract.with_user(self.reader).with_context(
            allowed_company_ids=self.reader.company_ids.ids
        ).check_access("read")

    def test_owner_transfer_preserves_read_only_for_outgoing_owner_with_risk_role(self):
        contract = self._create_registered_contract()
        self.env["wd.contract.risk"].with_user(self.owner).create(
            {
                "contract_id": contract.id,
                "title": "Owner transfer relation",
                "description": "The outgoing owner remains assigned to a historical risk.",
                "risk_category": "other",
                "responsible_user_id": self.owner.id,
            }
        )
        contract.with_user(self.owner).change_owner(self.new_owner.id)
        self.assertEqual(contract.owner_id, self.new_owner)
        share = self.env["wd.contract.share"].search(
            [("contract_id", "=", contract.id), ("user_id", "=", self.owner.id), ("revoked_at", "=", False)],
            limit=1,
        )
        self.assertTrue(share.relationship_managed)
        contract.with_user(self.owner).with_context(
            allowed_company_ids=self.owner.company_ids.ids
        ).check_access("read")
        with self.assertRaises(AccessError):
            contract.with_user(self.owner).with_context(
                allowed_company_ids=self.owner.company_ids.ids
            ).write({"notes": "Related people remain read-only."})

    def test_risk_history_stays_open_through_termination_void_and_archive(self):
        today = fields.Date.context_today(self.env["wd.contract"])
        contract = self._create_registered_contract(main_end_date=today + timedelta(days=100))
        risk = self.env["wd.contract.risk"].with_user(self.owner).create(
            {
                "contract_id": contract.id,
                "title": "Manual fulfilment risk",
                "description": "The owner confirmed an unresolved operational issue.",
                "risk_category": "performance_period",
                "responsible_user_id": self.owner.id,
            }
        )
        contract.record_termination(today, "The parties executed early termination.")
        self.assertEqual(risk.state, "pending")
        self.assertTrue(risk.is_open)
        terminated_warning = self._warning_model(self.env, self.owner).search(
            [("contract_id", "=", contract.id), ("warning_type", "=", "expiry")]
        )
        self.assertEqual(terminated_warning.state, "cancelled")
        self.assertEqual(terminated_warning.system_cancel_reason, "contract_terminated")
        contract.toggle_active()
        self.assertEqual(risk.state, "pending")
        archived = self._create_registered_contract(main_end_date=today + timedelta(days=100))
        archived_risk = self.env["wd.contract.risk"].with_user(self.owner).create(
            {
                "contract_id": archived.id,
                "title": "Risk retained after archive",
                "description": "This risk remains manually open through archive and restore.",
                "risk_category": "other",
                "responsible_user_id": self.owner.id,
            }
        )
        archived_warning = self._warning_model(self.env, self.owner).search(
            [("contract_id", "=", archived.id), ("warning_type", "=", "expiry")]
        )
        archived_warning._process_notifications(today=archived.main_end_date - timedelta(days=30))
        previous_advance_marker = archived_warning.advance_notified_at
        self.assertTrue(previous_advance_marker)
        archived.toggle_active()
        self.assertEqual(archived_warning.state, "cancelled")
        self.assertEqual(archived_warning.system_cancel_reason, "contract_archived")
        archived.toggle_active()
        self.assertEqual(archived_warning.state, "pending")
        self.assertTrue(archived_warning.cancelled_at)
        self.assertTrue(archived_warning.reactivated_at)
        self.assertEqual(archived_warning.advance_notified_at, previous_advance_marker)
        self.assertEqual(archived_risk.state, "pending")
        voided = self._create_registered_contract(main_end_date=today + timedelta(days=100))
        void_risk = self.env["wd.contract.risk"].with_user(self.owner).create(
            {
                "contract_id": voided.id,
                "title": "Manual voided-contract risk",
                "description": "This pre-existing risk remains a manual history item.",
                "risk_category": "other",
                "responsible_user_id": self.owner.id,
            }
        )
        voided.void_record("The contract record was entered in error.")
        self.assertEqual(void_risk.state, "pending")
        void_warning = self._warning_model(self.env, self.owner).search(
            [("contract_id", "=", voided.id), ("warning_type", "=", "expiry")]
        )
        self.assertEqual(void_warning.state, "cancelled")
        self.assertEqual(void_warning.system_cancel_reason, "contract_voided")

    def test_renewal_confirmation_handles_candidate_warning_and_keeps_status_rules(self):
        today = fields.Date.context_today(self.env["wd.contract"])
        contract = self._create_registered_contract(
            main_end_date=today + timedelta(days=30), renewal_interval=1, renewal_unit="month"
        )
        action = contract.action_generate_renewal_candidate()
        candidate = self.env["wd.contract.renewal"].with_user(self.owner).with_context(
            allowed_company_ids=self.owner.company_ids.ids
        ).browse(action["res_id"])
        candidate_warning = self._warning_model(self.env, self.owner).search(
            [("contract_id", "=", contract.id), ("warning_type", "=", "renewal_candidate")]
        )
        self.assertEqual(len(candidate_warning), 1)
        contract.write({"main_end_date": today + timedelta(days=35)})
        self.assertEqual(candidate_warning.state, "cancelled")
        candidate.action_refresh()
        refreshed_warnings = self._warning_model(self.env, self.owner).search(
            [("contract_id", "=", contract.id), ("warning_type", "=", "renewal_candidate")]
        )
        self.assertEqual(len(refreshed_warnings), 1)
        self.assertEqual(refreshed_warnings, candidate_warning)
        self.assertEqual(candidate_warning.state, "pending")
        candidate.action_confirm()
        self.assertEqual(contract.validity_status_id.semantic_key, "valid")
        self.assertEqual(candidate_warning.state, "done")

    def test_risk_labels_are_translated_and_service_user_has_no_risk_access(self):
        fields_zh = self.env["wd.contract.risk"].with_context(lang="zh_CN").fields_get(
            ["title", "description", "risk_category", "risk_level", "responsible_user_id", "state"]
        )
        self.assertEqual(fields_zh["title"]["string"], "风险标题")
        self.assertEqual(fields_zh["description"]["string"], "已核实事实")
        self.assertEqual(
            dict(fields_zh["risk_category"]["selection"])["service_sla"], "服务标准 / SLA"
        )
        warning_zh = self.env["wd.contract.warning"].with_context(lang="zh_CN").fields_get(
            ["source_key", "warning_type", "due_date", "advance_notified_at", "outcome_note"]
        )
        self.assertEqual(warning_zh["source_key"]["string"], "业务事项键")
        self.assertEqual(dict(warning_zh["warning_type"]["selection"])["expiry"], "合同到期日")
        fields_nl = self.env["wd.contract"].with_context(lang="nl_NL").fields_get(
            ["renewal_notice_deadline"]
        )
        self.assertEqual(
            fields_nl["renewal_notice_deadline"]["string"],
            "Contractuele uiterste datum voor kennisgeving van niet-verlenging",
        )
        warning_nl = self.env["wd.contract.warning"].with_context(lang="nl_NL").fields_get(
            ["source_key", "warning_type", "due_date"]
        )
        self.assertEqual(warning_nl["source_key"]["string"], "Sleutel van het bedrijfsitem")
        self.assertEqual(dict(warning_nl["warning_type"]["selection"])["expiry"], "Contracteinddatum")
        service_user = self.env.ref("wd_contract.user_contract_lifecycle_service")
        with self.assertRaises(AccessError):
            self.env["wd.contract.risk"].with_user(service_user).check_access("create")

    def test_warning_cron_identity_and_company_scope_are_explicit(self):
        cron = self.env.ref("wd_contract.ir_cron_contract_warnings")
        service_user = self.env.ref("wd_contract.user_contract_lifecycle_service")
        self.assertEqual(cron.user_id, service_user)
        # Cron 可依环境门禁启停；本测试验证其业务身份与授权，不约束 HVR 的真实调度开关。
        self.assertTrue(service_user.has_group("wd_contract.group_contract_lifecycle_service"))
        self.assertFalse(service_user.has_group("base.group_system"))
        self.assertIn(self.company, service_user.company_ids)
        warning_model = self.env["wd.contract.warning"].with_user(service_user).with_context(
            allowed_company_ids=service_user.company_ids.ids
        )
        self.assertEqual(cron.user_id, service_user)
        with self.assertRaises(AccessError):
            warning_model.with_context(cron_id=cron.id + 999)._check_scheduled_actor()
        with self.assertRaises(AccessError):
            self._warning_model(self.env, self.owner).with_context(cron_id=cron.id)._check_scheduled_actor()
        warning_model.with_context(cron_id=cron.id)._check_scheduled_actor()
