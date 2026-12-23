from datetime import timedelta
import uuid

from odoo import fields
from odoo.exceptions import AccessError
from odoo.tests import TransactionCase, tagged
from .common import get_fixed_test_company


@tagged("post_install", "-at_install")
class TestContractWorkbench(TransactionCase):
    """覆盖固定卡片 Domain、近期事项、权限及同域列表跳转。"""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        # 仅复用正式确认的 CO01、EUR、合同分类及状态主数据。
        cls.company = get_fixed_test_company(cls.env, "BeeSmart Logistics B.V.")
        cls.company_b = get_fixed_test_company(cls.env, "World Depot B.V.")
        cls.owner_group = cls.env.ref("wd_contract.group_contract_owner")
        cls.owner = cls._make_user("owner")
        cls.other_owner = cls._make_user("other_owner")
        cls.category = cls.env.ref("wd_contract.category_customer_logistics")

    @classmethod
    def _make_user(cls, name):
        login = "wd_contract_cc08_%s_%s" % (name, uuid.uuid4().hex[:8])
        partner_defaults = {}
        if "autopost_bills" in cls.env["res.partner"]._fields:
            partner_defaults["default_autopost_bills"] = cls.env["res.partner"].default_get(
                ["autopost_bills"]
            ).get("autopost_bills", "ask")
        return cls.env["res.users"].with_context(no_reset_password=True, **partner_defaults).create(
            {
                "name": "CC-08 %s" % name,
                "login": login,
                "email": "%s@example.invalid" % login,
                "company_id": cls.company.id,
                "company_ids": [(6, 0, [cls.company.id])],
                "groups_id": [(6, 0, [cls.env.ref("base.group_user").id, cls.owner_group.id])],
            }
        )

    def _model(self, user=None):
        return self.env["wd.contract"].with_user(user or self.owner).with_context(
            allowed_company_ids=(user or self.owner).company_ids.ids
        )

    def _today(self):
        warning_model = self.env["wd.contract.warning"].with_user(self.owner).with_context(
            allowed_company_ids=self.owner.company_ids.ids
        )
        contract = self._model().new({"company_id": self.company.id})
        return warning_model._company_today(contract)

    def _create_contract(self, label, end_date, owner=None, **overrides):
        user = owner or self.owner
        values = {
            "name": "CC-08 %s" % label,
            "company_id": self.company.id,
            "owner_id": user.id,
            "category_id": self.category.id,
            "partner_name": "CC-08 Counterparty %s" % label,
            "currency_id": self.env.ref("base.EUR").id,
            "signature_status_id": self.env.ref("wd_contract.status_signature_unsigned").id,
            "current_start_date": end_date - timedelta(days=90),
            "main_end_date": end_date,
            "renewal_interval": 1,
            "renewal_unit": "months",
            "warning_advance_days": 7,
        }
        values.update(overrides)
        contract = self._model(user).create(values)
        contract.register()
        contract.set_business_status(
            "validity", self.env.ref("wd_contract.status_validity_valid").id, "CC-08 test fixture."
        )
        return contract

    def _expire_contract(self):
        service_user = self.env.ref("wd_contract.user_contract_lifecycle_service")
        cron = self.env.ref("wd_contract.ir_cron_contract_expiry")
        model = self.env["wd.contract"].with_user(service_user).with_context(
            allowed_company_ids=[self.company.id], cron_id=cron.id
        )
        model._cron_mark_expired_contracts()

    def test_workbench_cards_share_domain_and_keep_warning_and_risk_overdue_distinct(self):
        today = self._today()
        near_contract = self._create_contract("near", today + timedelta(days=7))
        too_far_contract = self._create_contract("too far", today + timedelta(days=8))
        overdue_warning_contract = self._create_contract("warning overdue", today - timedelta(days=2))
        risk_overdue_contract = self._create_contract("risk overdue", today + timedelta(days=50))
        renewal_contract = self._create_contract("renewal candidate", today + timedelta(days=45))
        voided_contract = self._create_contract("voided", today + timedelta(days=60))
        voided_contract.void_record("Test-only void reason.")
        hidden_contract = self._create_contract("other owner", today + timedelta(days=4), owner=self.other_owner)

        warning_model = self.env["wd.contract.warning"].with_user(self.owner).with_context(
            allowed_company_ids=self.owner.company_ids.ids
        )
        warning_model.create(
            {
                "contract_id": overdue_warning_contract.id,
                "warning_type": "contract_date",
                "title": "CC-08 manual overdue warning",
                "due_date": today - timedelta(days=1),
            }
        )

        risk_model = self.env["wd.contract.risk"].with_user(self.owner).with_context(
            allowed_company_ids=self.owner.company_ids.ids
        )
        risk_model.create(
            {
                "contract_id": risk_overdue_contract.id,
                "title": "CC-08 overdue test risk",
                "description": "Synthetic test fact.",
                "risk_category": "other",
                "risk_level": "low",
                "responsible_user_id": self.owner.id,
                "target_date": today - timedelta(days=1),
            }
        )
        renewal_contract.action_generate_renewal_candidate()
        self._expire_contract()

        model = self._model()
        payload = model.workbench_get_data({})
        card_counts = {card["key"]: card["count"] for card in payload["cards"]}
        domains = model._workbench_domains({})

        self.assertEqual(len(payload["cards"]), 9)
        self.assertEqual(card_counts["all_contracts"], 6)
        self.assertEqual(card_counts["expiring_contracts"], 1)
        self.assertEqual(card_counts["expired_contracts"], 1)
        self.assertEqual(card_counts["voided_contracts"], 1)
        self.assertEqual(card_counts["renewal_pending"], 1)
        # CC-05 逾期卡片只计 pending 且已逾期 warning；风险逾期仅在近期事项展示。
        self.assertEqual(card_counts["overdue_warnings"], 1)
        self.assertEqual(model.search_count(domains["overdue_warnings"]), 1)
        self.assertEqual(model.search(domains["overdue_warnings"]).ids, overdue_warning_contract.ids)
        self.assertEqual(card_counts["performance_risks"], 1)
        self.assertNotIn(hidden_contract.id, model.search(domains["all_contracts"]).ids)
        self.assertIn(near_contract.id, model.search(domains["expiring_contracts"]).ids)
        self.assertNotIn(too_far_contract.id, model.search(domains["expiring_contracts"]).ids)

        recent_risks = [item for item in payload["recent_items"] if item["item_type"] == "risk"]
        self.assertEqual(len(recent_risks), 1)
        self.assertEqual(recent_risks[0]["contract_id"], risk_overdue_contract.id)
        self.assertTrue(recent_risks[0]["is_overdue"])

        list_action = model.workbench_open_card("overdue_warnings", {})
        self.assertEqual(list_action["domain"], domains["overdue_warnings"])
        self.assertEqual(list_action["res_model"], "wd.contract")
        # OWL Action Service 需要显式视图序列才能执行工作台卡片跳转。
        self.assertEqual(list_action["views"], [[False, "list"], [False, "form"]])

    def test_company_and_main_end_filters_are_applied_to_every_card_domain(self):
        today = self._today()
        in_range = self._create_contract("in date range", today + timedelta(days=12))
        outside_range = self._create_contract("outside date range", today + timedelta(days=30))
        filters = {
            "company_id": str(self.company.id),
            "category_id": str(self.category.id),
            "owner_id": str(self.owner.id),
            "date_from": fields.Date.to_string(today + timedelta(days=10)),
            "date_to": fields.Date.to_string(today + timedelta(days=20)),
        }
        model = self._model()
        domains = model._workbench_domains(filters)
        payload = model.workbench_get_data(filters)
        card_counts = {card["key"]: card["count"] for card in payload["cards"]}

        self.assertEqual(card_counts["all_contracts"], 1)
        self.assertEqual(model.search(domains["all_contracts"]).ids, in_range.ids)
        self.assertNotIn(outside_range.id, model.search(domains["all_contracts"]).ids)
        action = model.workbench_open_card("all_contracts", filters)
        self.assertEqual(action["domain"], domains["all_contracts"])
        self.assertEqual(action["context"], {"active_test": True})

    def test_company_filter_cannot_expand_the_current_users_allowed_company_scope(self):
        model = self._model()
        with self.assertRaises(AccessError):
            model.workbench_get_data({"company_id": str(self.company_b.id)})

    def test_archived_contract_is_excluded_from_all_cards(self):
        contract = self._create_contract("archived", self._today() + timedelta(days=9))
        contract.action_archive()
        payload = self._model().workbench_get_data({})
        all_contracts = next(card for card in payload["cards"] if card["key"] == "all_contracts")
        self.assertFalse(self._model().search([("id", "=", contract.id), ("active", "=", True)]))
        self.assertEqual(all_contracts["count"], 0)
