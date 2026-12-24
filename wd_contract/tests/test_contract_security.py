import base64
import re
import uuid

from lxml import etree
from odoo.exceptions import AccessError, UserError, ValidationError
from odoo.tests import TransactionCase, tagged
from .common import get_fixed_test_company


@tagged("post_install", "-at_install")
class TestContractSecurity(TransactionCase):
    """验证档案服务端边界、ORM ACL、共享审计和组合角色规则。"""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        # 按固定基线业务名称查找，远程清洁库不依赖本地记录 ID。
        cls.company_a = get_fixed_test_company(cls.env, "BeeSmart Logistics B.V.")
        cls.company_b = get_fixed_test_company(cls.env, "World Depot B.V.")

        cls.group_admin = cls.env.ref("wd_contract.group_contract_admin")
        cls.group_owner = cls.env.ref("wd_contract.group_contract_owner")
        cls.group_reader = cls.env.ref("wd_contract.group_contract_reader")
        cls.group_internal = cls.env.ref("base.group_user")

        cls.admin_a = cls._make_user("admin_a", [cls.company_a], [cls.group_admin])
        cls.admin_multi = cls._make_user("admin_multi", [cls.company_a, cls.company_b], [cls.group_admin])
        cls.owner_a = cls._make_user("owner_a", [cls.company_a], [cls.group_owner])
        cls.owner_a_new = cls._make_user("owner_a_new", [cls.company_a], [cls.group_owner])
        cls.owner_b = cls._make_user("owner_b", [cls.company_b], [cls.group_owner])
        cls.reader_a = cls._make_user("reader_a", [cls.company_a], [cls.group_reader])
        cls.no_contract_role = cls._make_user("no_contract_role", [cls.company_a], [])
        # 使用独立的纯技术管理员夹具，不依赖实际 base.user_admin 是否另有业务角色。
        cls.technical_admin_only = cls._make_user(
            "technical_admin_only", [cls.company_a], [cls.env.ref("base.group_system")]
        )
        cls.combo_owner_reader = cls._make_user(
            "combo_owner_reader", [cls.company_a, cls.company_b], [cls.group_owner, cls.group_reader]
        )
        cls.combo_admin_owner = cls._make_user(
            "combo_admin_owner", [cls.company_a], [cls.group_admin, cls.group_owner]
        )
        cls.combo_admin_reader = cls._make_user(
            "combo_admin_reader", [cls.company_a], [cls.group_admin, cls.group_reader]
        )
        cls.combo_all = cls._make_user(
            "combo_all", [cls.company_a], [cls.group_admin, cls.group_owner, cls.group_reader]
        )

        cls.contract_a = cls._contract_model(cls.env, cls.owner_a).create(
            {"name": "Security fixture A", "company_id": cls.company_a.id}
        )
        cls.contract_b = cls._contract_model(cls.env, cls.owner_b).create(
            {"name": "Security fixture B", "company_id": cls.company_b.id}
        )

    @classmethod
    def _make_user(cls, key, companies, roles):
        login = "wd_contract_%s_%s" % (key, uuid.uuid4().hex[:8])
        group_ids = [cls.group_internal.id] + [group.id for group in roles]
        # Enterprise 扩展可能要求伙伴默认值；CE 中没有该字段时不添加 EE 依赖。
        partner_defaults = {}
        if "autopost_bills" in cls.env["res.partner"]._fields:
            partner_defaults["default_autopost_bills"] = cls.env["res.partner"].default_get(
                ["autopost_bills"]
            ).get("autopost_bills", "ask")
        return cls.env["res.users"].with_context(no_reset_password=True, **partner_defaults).create(
            {
                "name": "CC-01 %s" % key,
                "login": login,
                "email": "%s@example.invalid" % login,
                "company_id": companies[0].id,
                "company_ids": [(6, 0, [company.id for company in companies])],
                "groups_id": [(6, 0, group_ids)],
            }
        )

    @staticmethod
    def _contract_model(env, user):
        return env["wd.contract"].with_user(user).with_context(allowed_company_ids=user.company_ids.ids)

    @staticmethod
    def _share_model(env, user):
        return env["wd.contract.share"].with_user(user).with_context(allowed_company_ids=user.company_ids.ids)

    def _complete_contract(self, user=None, **overrides):
        # 只复用已确认的 CO01/EUR/预置分类与状态，不新增或修改任何主数据。
        user = user or self.owner_a
        values = {
            "name": "CC-02 complete archive fixture",
            "company_id": self.company_a.id,
            "owner_id": user.id,
            "category_id": self.env.ref("wd_contract.category_customer_logistics").id,
            "partner_name": "Example Counterparty Ltd.",
            "currency_id": self.env.ref("base.EUR").id,
            "signature_status_id": self.env.ref("wd_contract.status_signature_unsigned").id,
        }
        values.update(overrides)
        return self._contract_model(self.env, user).create(values)

    def test_server_generated_contract_number_is_not_client_required(self):
        # 编号仍由 ORM 强制生成，但新建表单不得在服务端生成前阻止保存。
        self.assertFalse(self.env["wd.contract"]._fields["code"].required)
        self.assertTrue(self.contract_a.code)
        view = self.env["wd.contract"].get_view(
            view_id=self.env.ref("wd_contract.view_wd_contract_form").id,
            view_type="form",
        )
        root = etree.fromstring(view["arch"].encode())
        code_field = root.xpath("//field[@name='code']")[0]
        self.assertEqual(code_field.get("required"), "0")

    def test_initial_reference_data_and_english_chinese_dutch_labels(self):
        statuses = self.env["wd.contract.status"].search([])
        categories = self.env["wd.contract.category"].search([])
        self.assertEqual(len(statuses), 13)
        self.assertEqual(len(categories), 7)
        for dimension in ("signature", "validity", "fulfillment"):
            self.assertEqual(statuses.filtered(lambda item: item.dimension == dimension and item.is_default).__len__(), 1)
        self.assertEqual(
            self.env["wd.contract"].with_context(lang="zh_CN").fields_get(["name"])["name"]["string"],
            "合同名称",
        )
        self.assertEqual(
            self.env["wd.contract"].with_context(lang="nl_NL").fields_get(["name"])["name"]["string"],
            "Contractnaam",
        )
        # CC-02 新增档案与负责人向导字段应在两个目标语言中可见且已翻译。
        zh_fields = self.env["wd.contract"].with_context(lang="zh_CN").fields_get(
            ["original_contract_number", "signature_date", "main_end_date", "renewal_method", "settlement_terms"]
        )
        self.assertEqual(zh_fields["original_contract_number"]["string"], "原合同编号")
        self.assertEqual(zh_fields["signature_date"]["string"], "签订日期")
        self.assertEqual(zh_fields["main_end_date"]["string"], "主终止日期")
        self.assertEqual(zh_fields["renewal_method"]["string"], "续约方式")
        self.assertEqual(zh_fields["settlement_terms"]["string"], "结算及付款条件")
        nl_fields = self.env["wd.contract"].with_context(lang="nl_NL").fields_get(
            ["original_contract_number", "signature_date", "main_end_date", "renewal_method", "settlement_terms"]
        )
        self.assertEqual(nl_fields["original_contract_number"]["string"], "Oorspronkelijk contractnummer")
        self.assertEqual(nl_fields["signature_date"]["string"], "Ondertekeningsdatum")
        self.assertEqual(nl_fields["main_end_date"]["string"], "Hoofdeinddatum")
        self.assertEqual(nl_fields["renewal_method"]["string"], "Verlengingsmethode")
        self.assertEqual(nl_fields["settlement_terms"]["string"], "Afwikkelings- en betalingsvoorwaarden")
        nl_wizard_fields = self.env["wd.contract.owner.transfer.wizard"].with_context(lang="nl_NL").fields_get(
            ["new_owner_id"]
        )
        self.assertEqual(nl_wizard_fields["new_owner_id"]["string"], "Nieuwe contracteigenaar")

    def test_contract_creation_assigns_global_number_and_eur_defaults(self):
        contract_a = self._contract_model(self.env, self.owner_a).browse(self.contract_a.id)
        contract_b = self._contract_model(self.env, self.owner_b).browse(self.contract_b.id)
        self.assertRegex(contract_a.code, re.compile(r"^CT\d{11}$"))
        self.assertNotEqual(contract_a.code, contract_b.code)
        self.assertEqual(contract_a.currency_id.name, "EUR")
        self.assertEqual(contract_a.owner_id, self.owner_a)
        self.assertEqual(contract_a.registration_state, "draft")
        self.assertEqual(contract_a.signature_status_id.semantic_key, "unsigned")
        self.assertEqual(contract_a.validity_status_id.semantic_key, "verification")
        self.assertEqual(contract_a.fulfillment_status_id.semantic_key, "not_started")

    def test_contract_number_prefix_tracks_month_boundary(self):
        december = self._contract_model(self.env, self.owner_a).with_context(
            ir_sequence_date="2026-12-31"
        ).create({"name": "December boundary fixture", "company_id": self.company_a.id})
        january = self._contract_model(self.env, self.owner_a).with_context(
            ir_sequence_date="2027-01-01"
        ).create({"name": "January boundary fixture", "company_id": self.company_a.id})

        self.assertRegex(december.code, re.compile(r"^CT202612\d{5,}$"))
        self.assertRegex(january.code, re.compile(r"^CT202701\d{5,}$"))
        self.assertNotEqual(december.code, january.code)

    def test_category_warning_days_default_empty_fallback_and_noupdate_metadata(self):
        categories = self.env["wd.contract.category"]
        seeded = self.env.ref("wd_contract.category_customer_logistics")
        xml_data = self.env["ir.model.data"].search(
            [("module", "=", "wd_contract"), ("name", "=", "category_customer_logistics")], limit=1
        )
        self.assertTrue(xml_data.noupdate)
        self.assertEqual(seeded.default_warning_days, 30)
        # 管理员可以编辑预置分类；noupdate 应保留这些用户值供真实模块升级验证。
        edited = seeded.with_user(self.admin_a)
        edited.write({"name": "User Edited Category", "sequence": 73, "default_warning_days": 17})
        self.assertEqual((edited.name, edited.sequence, edited.default_warning_days), ("User Edited Category", 73, 17))

        custom = categories.create({"name": "Warning fallback fixture"})
        self.assertEqual(custom.default_warning_days, 30)
        self.assertEqual(custom._get_effective_warning_days(), 30)
        custom.write({"default_warning_days": 17})
        self.assertEqual(custom._get_effective_warning_days(), 17)
        custom.write({"default_warning_days": False})
        self.assertEqual(custom.default_warning_days, 0)
        self.assertEqual(custom._get_effective_warning_days(), 30)
        self.assertEqual(categories._get_effective_warning_days(), 30)

    def test_contract_access_is_company_limited_and_role_scoped(self):
        owner_model = self._contract_model(self.env, self.owner_a)
        self.assertIn(self.contract_a.id, owner_model.search([]).ids)
        self.assertNotIn(self.contract_b.id, owner_model.search([]).ids)

        admin_model = self._contract_model(self.env, self.admin_a)
        self.assertIn(self.contract_a.id, admin_model.search([]).ids)
        self.assertNotIn(self.contract_b.id, admin_model.search([]).ids)

        self.assertEqual(self._contract_model(self.env, self.reader_a).search([]).ids, [])
        with self.assertRaises(AccessError):
            self._contract_model(self.env, self.no_contract_role).search([])
        # 纯技术管理员只有系统组时不应自动取得合同业务 ACL。
        with self.assertRaises(AccessError):
            self._contract_model(self.env, self.technical_admin_only).search([])

    def test_share_service_and_direct_orm_crud_are_separated(self):
        shares = self._share_model(self.env, self.owner_a)
        with self.assertRaises(AccessError):
            shares.create({"contract_id": self.contract_a.id, "user_id": self.reader_a.id})

        grant = shares.grant_read(self.contract_a.id, self.reader_a.id)
        self.assertEqual(grant.contract_id, self.contract_a)
        self.assertEqual(grant.company_id, self.company_a)
        self.assertEqual(grant.granted_by, self.owner_a)
        self.assertTrue(grant.granted_at)
        self.assertEqual(shares.grant_read(self.contract_a.id, self.reader_a.id), grant)

        with self.assertRaises(AccessError):
            shares.browse(grant.id).write({"revoked_by": self.owner_a.id, "revoked_at": grant.granted_at})
        with self.assertRaises(AccessError):
            shares.with_context(_wd_contract_share_capability=True).browse(grant.id).write(
                {"revoked_by": self.owner_a.id, "revoked_at": grant.granted_at}
            )
        with self.assertRaises(AccessError):
            shares.browse(grant.id).unlink()

        reader_contracts = self._contract_model(self.env, self.reader_a)
        self.assertIn(self.contract_a.id, reader_contracts.search([]).ids)
        with self.assertRaises(AccessError):
            reader_contracts.browse(self.contract_a.id).write({"name": "Reader cannot edit"})

        self.assertTrue(shares.revoke_read(grant.id))
        self.assertEqual(grant.revoked_by, self.owner_a)
        self.assertTrue(grant.revoked_at)
        self.assertNotIn(self.contract_a.id, reader_contracts.search([]).ids)
        self.assertEqual(shares.browse(grant.id).revoked_by, self.owner_a)

    def test_share_checks_authority_and_recipient_company(self):
        owner_shares = self._share_model(self.env, self.owner_a)
        with self.assertRaises(AccessError):
            owner_shares.grant_read(self.contract_b.id, self.reader_a.id)
        with self.assertRaises(AccessError):
            owner_shares.grant_read(self.contract_a.id, self.owner_b.id)
        with self.assertRaises(AccessError):
            self._share_model(self.env, self.reader_a).grant_read(self.contract_a.id, self.owner_b.id)

    def test_protected_contract_fields_cannot_be_changed_by_write_or_rpc(self):
        for user in (self.owner_a, self.admin_a):
            contract = self._contract_model(self.env, user).browse(self.contract_a.id)
            for field_name, value in (
                ("code", "CT20990100001"),
                ("company_id", self.company_b.id),
                ("owner_id", self.owner_b.id),
            ):
                with self.subTest(user=user.login, field=field_name):
                    with self.assertRaises(AccessError):
                        contract.write({field_name: value})
                    with self.assertRaises(AccessError):
                        contract.with_context(rpc=True).write({field_name: value})
        with self.assertRaises(AccessError):
            self._contract_model(self.env, self.owner_a).create(
                {"name": "Forged number", "company_id": self.company_a.id, "code": "CT20990100002"}
            )
        with self.assertRaises(AccessError):
            self._contract_model(self.env, self.owner_a).create({"name": "Out of scope", "company_id": self.company_b.id})
        with self.assertRaises(AccessError):
            self._contract_model(self.env, self.owner_a).create(
                {"name": "Forged owner", "company_id": self.company_a.id, "owner_id": self.owner_b.id}
            )

    def test_admin_cannot_reassign_owner_to_user_without_company_access(self):
        admin_contracts = self._contract_model(self.env, self.admin_a)
        with self.assertRaises(ValidationError):
            admin_contracts.create(
                {"name": "Invalid owner company", "company_id": self.company_a.id, "owner_id": self.owner_b.id}
            )

    def test_status_dimension_and_semantic_key_are_stable(self):
        status = self.env.ref("wd_contract.status_signature_unsigned")
        with self.assertRaises(UserError):
            status.with_user(self.admin_a).write({"semantic_key": "voided"})
        with self.assertRaises(UserError):
            status.with_user(self.admin_a).write({"dimension": "validity"})
        with self.assertRaises(ValidationError):
            self._contract_model(self.env, self.admin_a).create(
                {
                    "name": "Wrong dimension",
                    "company_id": self.company_a.id,
                    "signature_status_id": self.env.ref("wd_contract.status_validity_valid").id,
                }
            )
        with self.assertRaises(ValidationError):
            self.env["wd.contract.status"].with_user(self.admin_a).create(
                {
                    "dimension": "signature",
                    "name": "Invalid mapping",
                    "workbench_group_key": "voided_contracts",
                }
            )
        with self.assertRaises(UserError):
            status.with_user(self.admin_a).write({"active": False})
        with self.assertRaises(UserError):
            status.with_user(self.admin_a).write({"is_default": False})

    def test_overlapping_business_roles_union_access_but_not_companies(self):
        self._share_model(self.env, self.admin_multi).grant_read(self.contract_a.id, self.combo_owner_reader.id)
        self._share_model(self.env, self.admin_multi).grant_read(self.contract_b.id, self.combo_owner_reader.id)

        owner_reader = self._contract_model(self.env, self.combo_owner_reader)
        self.assertIn(self.contract_a.id, owner_reader.search([]).ids)
        self.assertIn(self.contract_b.id, owner_reader.search([]).ids)
        with self.assertRaises(AccessError):
            owner_reader.browse(self.contract_a.id).write({"name": "Shared write denied"})
        with self.assertRaises(AccessError):
            owner_reader.browse(self.contract_b.id).write({"name": "Shared write denied"})
        own_contract = owner_reader.create({"name": "Combo owned record", "company_id": self.company_a.id})
        own_contract.write({"name": "Owner write allowed"})

        for user in (self.combo_admin_owner, self.combo_admin_reader, self.combo_all):
            visible = self._contract_model(self.env, user).search([]).ids
            self.assertIn(self.contract_a.id, visible)
            self.assertNotIn(self.contract_b.id, visible)
        # 管理员与负责人/阅读者组的权限取并集，但全局 company_ids 规则仍排除 CO02。
        self._contract_model(self.env, self.combo_admin_owner).browse(self.contract_a.id).write(
            {"name": "Union within company"}
        )

    def test_registration_requires_seven_fields_and_is_idempotent(self):
        # 七项逐字段输入都进入同一服务端校验；失败不得登记或生成待办。
        draft = self._contract_model(self.env, self.owner_a).create(
            {"name": "Incomplete archive draft", "company_id": self.company_a.id}
        )
        missing_probes = {
            "name": False,
            "category_id": False,
            "company_id": False,
            "partner_name": " ",
            "owner_id": False,
            "currency_id": False,
            "signature_status_id": False,
        }
        for field_name, missing_value in missing_probes.items():
            with self.subTest(required_field=field_name):
                self.assertTrue(draft._get_registration_missing_fields({field_name: missing_value}))
        missing = draft._get_registration_missing_fields(missing_probes)
        self.assertEqual(len(missing), 7)
        with self.assertRaises(ValidationError):
            draft.register()
        self.assertEqual(draft.registration_state, "draft")
        self.assertFalse(draft._find_archive_completion_activities())

        draft.write(
            {
                "category_id": self.env.ref("wd_contract.category_customer_logistics").id,
                "partner_name": "Example Counterparty Ltd.",
            }
        )
        self.assertTrue(draft.register())
        self.assertEqual(draft.registration_state, "registered")
        registration_messages = self.env["mail.message"].browse(draft.message_ids.ids)
        registration_event = registration_messages.filtered(
            lambda message: "Contract archive registered." in (message.body or "")
        )
        self.assertTrue(registration_event)
        self.assertEqual(registration_event[-1].author_id, self.owner_a.partner_id)
        self.assertTrue(registration_event[-1].date)
        activity = draft._find_archive_completion_activities()
        self.assertEqual(len(activity), 1)
        self.assertTrue(draft.register())
        self.assertEqual(draft._find_archive_completion_activities().ids, activity.ids)

    def test_registered_contract_write_cannot_clear_required_fields_or_forge_state(self):
        # 普通 ORM 与 RPC 上下文均不能清空登记必填或伪造登记状态。
        contract = self._complete_contract()
        contract.register()

        for field_name in ("name", "category_id", "partner_name", "currency_id", "signature_status_id"):
            with self.subTest(field=field_name):
                expected = AccessError if field_name == "signature_status_id" else ValidationError
                with self.assertRaises(expected):
                    contract.write({field_name: False})
                with self.assertRaises(expected):
                    contract.with_context(rpc=True).write({field_name: False})
        for field_name in ("company_id", "owner_id"):
            with self.subTest(field=field_name):
                with self.assertRaises(AccessError):
                    contract.write({field_name: False})
        with self.assertRaises(AccessError):
            contract.write({"registration_state": "draft"})
        with self.assertRaises(AccessError):
            contract.with_context(rpc=True).write({"registration_state": "registered"})

        contract.write({"summary": "Updated while preserving the seven required fields."})
        self.assertEqual(contract.registration_state, "registered")

    def test_archive_completion_activity_is_single_summarized_and_keeps_na_feedback(self):
        # 缺项汇总在同一待办中更新；不适用说明沿用 Odoo 活动完成反馈留痕。
        contract = self._complete_contract()
        contract.register()
        activities = contract._find_archive_completion_activities()
        self.assertEqual(len(activities), 1)
        activity = activities
        self.assertEqual(activity.user_id, self.owner_a)
        for missing_item in ("Signing date", "Effective date", "Original start date", "Contract attachment"):
            self.assertIn(missing_item, activity.note)

        contract.write(
            {
                "signature_date": "2026-11-01",
                "effective_date": "2026-11-01",
                "original_start_date": "2026-11-01",
                "original_end_date": "2027-10-31",
                "main_end_date": "2027-10-31",
            }
        )
        refreshed = contract._find_archive_completion_activities()
        self.assertEqual(refreshed.ids, activity.ids)
        self.assertNotIn("Signing date", refreshed.note)
        self.assertIn("Contract attachment", refreshed.note)

        activity.action_feedback(feedback="Confirmed that the source attachment is not applicable.")
        self.assertFalse(contract._find_archive_completion_activities())
        self.assertTrue(
            contract.message_ids.filtered(
                lambda message: "source attachment is not applicable" in (message.body or "")
            )
        )

    def test_formal_contract_document_satisfies_archive_attachment_check(self):
        # 正式档案附件关联到 wd.contract.document，不能被误报为合同附件缺失。
        contract = self._complete_contract()
        self.assertIn("Contract attachment", contract._get_archive_completeness_missing())

        self.env["wd.contract.document"].with_user(self.owner_a).with_context(
            allowed_company_ids=self.owner_a.company_ids.ids
        ).create(
            {
                "contract_id": contract.id,
                "name": "Archive checklist fixture",
                "document_type": "other",
                "file_name": "archive-checklist.pdf",
                "file_data": base64.b64encode(b"%PDF-1.7\nCC-09 archive checklist fixture"),
            }
        )

        self.assertNotIn("Contract attachment", contract._get_archive_completeness_missing())
        contract.register()
        activity = contract._find_archive_completion_activities()
        self.assertEqual(len(activity), 1)
        self.assertNotIn("Contract attachment", activity.note)

    def test_owner_transfer_reassigns_open_activity_without_creating_share(self):
        # 转交原活动并保留历史；旧负责人不得因转移自动获得共享授权。
        contract = self._complete_contract()
        contract.register()
        activity = contract._find_archive_completion_activities()
        original_activity_id = activity.id

        with self.assertRaises(ValidationError):
            contract.with_user(self.owner_a).change_owner(self.owner_b.id)
        self.assertEqual(contract.owner_id, self.owner_a)

        contract.with_user(self.owner_a).change_owner(self.owner_a_new.id)
        admin_contract = self._contract_model(self.env, self.admin_a).browse(contract.id)
        self.assertEqual(admin_contract.owner_id, self.owner_a_new)
        reassigned = admin_contract._find_archive_completion_activities()
        self.assertEqual(reassigned.ids, [original_activity_id])
        self.assertEqual(reassigned.user_id, self.owner_a_new)
        self.assertFalse(self.env["wd.contract.share"].search([("contract_id", "=", contract.id)]))
        self.assertIn(contract.id, self._contract_model(self.env, self.owner_a_new).search([]).ids)
        self.assertNotIn(contract.id, self._contract_model(self.env, self.owner_a).search([]).ids)
        self.assertTrue(
            admin_contract.message_ids.filtered(
                lambda message: "open archive completion activity was reassigned" in (message.body or "")
            )
        )
        audit_messages = self.env["mail.message"].browse(admin_contract.message_ids.ids)
        owner_change = audit_messages.filtered(
            lambda message: "activity was reassigned from" in (message.body or "")
        )
        self.assertTrue(owner_change)
        self.assertEqual(owner_change[-1].author_id, self.owner_a.partner_id)
        self.assertTrue(owner_change[-1].date)

    def test_archive_and_restore_only_toggle_active_and_keep_history_and_shares(self):
        # 原生归档/恢复只切 active；状态、授权及审计记录应完全保留。
        contract = self._complete_contract()
        contract.register()
        grant = self._share_model(self.env, self.owner_a).grant_read(contract.id, self.reader_a.id)
        before = {
            "registration_state": contract.registration_state,
            "signature_status_id": contract.signature_status_id.id,
            "validity_status_id": contract.validity_status_id.id,
            "fulfillment_status_id": contract.fulfillment_status_id.id,
            "share_ids": contract.share_ids.ids,
            "message_ids": contract.message_ids.ids,
            "activity_ids": contract._find_archive_completion_activities().ids,
        }

        contract.action_archive()
        self.assertFalse(contract.active)
        archived_contract = self._contract_model(self.env, self.owner_a).with_context(active_test=False).browse(contract.id)
        with self.assertRaises(AccessError):
            archived_contract.with_user(self.reader_a).action_unarchive()
        archived_contract.action_unarchive()
        self.assertTrue(contract.active)
        after = {
            "registration_state": contract.registration_state,
            "signature_status_id": contract.signature_status_id.id,
            "validity_status_id": contract.validity_status_id.id,
            "fulfillment_status_id": contract.fulfillment_status_id.id,
            "share_ids": contract.share_ids.ids,
            "message_ids": contract.message_ids.ids,
            "activity_ids": contract._find_archive_completion_activities().ids,
        }
        self.assertEqual(after, before)
        self.assertEqual(contract.share_ids.ids, [grant.id])
