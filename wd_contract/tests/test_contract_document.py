import base64
import json
import uuid
from io import BytesIO
from urllib.parse import urlencode
from unittest.mock import patch

from odoo.exceptions import AccessError, UserError, ValidationError
from odoo.tests import HttpCase, TransactionCase, tagged
from .common import get_fixed_test_company


@tagged("post_install", "-at_install")
class TestContractDocument(TransactionCase):
    """检查合同文件版本、父合同权限和附件不可变边界。"""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        # 测试仅引用固定测试公司、EUR、分类及合同业务组，不改动主数据。
        cls.company = get_fixed_test_company(cls.env, "BeeSmart Logistics B.V.")
        cls.group_owner = cls.env.ref("wd_contract.group_contract_owner")
        cls.group_reader = cls.env.ref("wd_contract.group_contract_reader")
        cls.owner = cls._make_user("owner", [cls.group_owner])
        cls.reader = cls._make_user("reader", [cls.group_reader])
        cls.contract = cls._contract_model(cls.env, cls.owner).create(
            {
                "name": "CC-04 document fixture",
                "company_id": cls.company.id,
                "owner_id": cls.owner.id,
                "category_id": cls.env.ref("wd_contract.category_customer_logistics").id,
                "partner_name": "Document Test Counterparty",
                "currency_id": cls.env.ref("base.EUR").id,
                "signature_status_id": cls.env.ref("wd_contract.status_signature_unsigned").id,
            }
        )

    @classmethod
    def _make_user(cls, key, roles):
        login = "wd_contract_cc04_%s_%s" % (key, uuid.uuid4().hex[:8])
        return cls.env["res.users"].with_context(no_reset_password=True).create(
            {
                "name": "CC-04 %s" % key,
                "login": login,
                "password": "CC04-test-password",
                "email": "%s@example.invalid" % login,
                "company_id": cls.company.id,
                "company_ids": [(6, 0, [cls.company.id])],
                "groups_id": [(6, 0, [cls.env.ref("base.group_user").id] + [role.id for role in roles])],
            }
        )

    @staticmethod
    def _contract_model(env, user):
        return env["wd.contract"].with_user(user).with_context(allowed_company_ids=user.company_ids.ids)

    def _create_document(self, **overrides):
        values = {
            "contract_id": self.contract.id,
            "name": "Signed agreement",
            "document_type": "signed_original",
            "file_name": "agreement.pdf",
            "file_data": base64.b64encode(b"%PDF-1.7\nfixture bytes"),
        }
        values.update(overrides)
        return self.env["wd.contract.document"].with_user(self.owner).create(values)

    def test_document_menu_is_attached_to_contract_root(self):
        # 回归首次安装时菜单加载顺序，保证文件菜单始终挂在合同应用下。
        root_menu = self.env.ref("wd_contract.menu_wd_contract_root")
        document_menu = self.env.ref("wd_contract.menu_wd_contract_documents")
        workbench_action = self.env.ref("wd_contract.action_wd_contract_workbench")

        self.assertEqual(document_menu.parent_id, root_menu)
        self.assertEqual(root_menu.action, workbench_action)

    def test_contract_archive_action_returns_explicit_view_sequence(self):
        # 回归合同主页直接打开档案时 OWL 对动作 views 执行 map 报错的问题。
        action = self._contract_model(self.env, self.owner).browse(self.contract.id).action_open_documents()

        self.assertEqual(action["type"], "ir.actions.act_window")
        self.assertEqual(action["res_model"], "wd.contract.document")
        self.assertEqual(action["views"], [[False, "list"], [False, "form"]])
        self.assertEqual(action["domain"], [("contract_id", "=", self.contract.id)])

    def test_signed_original_is_immutable_through_model_and_attachment_orm(self):
        document = self._create_document()
        self.assertTrue(document.is_signed_original)
        self.assertEqual(document.version_number, 1)
        attachment = document._get_file_attachment()
        original = attachment.raw
        original_checksum = attachment.checksum

        with self.assertRaises(AccessError):
            document.with_user(self.owner).write({"file_data": base64.b64encode(b"replacement")})
        with self.assertRaises(AccessError):
            attachment.with_user(self.owner).write({"raw": b"replacement"})
        with self.assertRaises(AccessError):
            attachment.with_user(self.owner).unlink()
        with self.assertRaises(UserError):
            document.with_user(self.owner).unlink()

        self.assertEqual(attachment.raw, original)
        self.assertEqual(attachment.checksum, original_checksum)

    def test_new_version_keeps_original_bytes_and_requires_same_contract(self):
        original = self._create_document()
        newer = self._create_document(
            name="Updated signed agreement",
            file_name="agreement-v2.pdf",
            document_type="amendment",
            is_signed_original=False,
            previous_document_id=original.id,
            file_data=base64.b64encode(b"%PDF-1.7\nrevision bytes"),
        )
        self.assertEqual(newer.version_number, 2)
        self.assertEqual(newer.previous_document_id, original)
        self.assertNotEqual(newer._get_file_attachment().id, original._get_file_attachment().id)
        self.assertEqual(original._get_file_attachment().raw, b"%PDF-1.7\nfixture bytes")
        gallery = self._contract_model(self.env, self.owner).browse(self.contract.id).get_document_gallery()
        original_folder = next(item for item in gallery["folders"] if item["key"] == "signed_original")
        amendment_folder = next(item for item in gallery["folders"] if item["key"] == "amendment")
        self.assertEqual(original_folder["count"], 1)
        self.assertEqual(amendment_folder["count"], 1)
        self.assertEqual(original_folder["attachments"][0]["id"], original._get_file_attachment().id)
        self.assertEqual(amendment_folder["attachments"][0]["id"], newer._get_file_attachment().id)

        other = self._contract_model(self.env, self.owner).create({"name": "Other contract"})
        with self.assertRaises(ValidationError):
            self._create_document(contract_id=other.id, previous_document_id=original.id)

    def test_owner_changes_document_type_with_chatter_audit_without_new_version(self):
        document = self._create_document(document_type="draft", is_signed_original=False)
        attachment_id = document._get_file_attachment().id
        initial_version = document.version_number

        with self.assertRaises(AccessError):
            document.with_user(self.owner).write({"document_type": "amendment"})

        self.assertTrue(document.with_user(self.owner).action_change_document_type("amendment"))
        self.assertEqual(document.document_type, "amendment")
        self.assertEqual(document.version_number, initial_version)
        self.assertEqual(document._get_file_attachment().id, attachment_id)
        audit_message = self.contract.message_ids.filtered(
            lambda message: "Document type changed" in (message.body or "")
        )[:1]
        self.assertTrue(audit_message)
        self.assertEqual(audit_message.author_id, self.owner.partner_id)
        self.assertIn("Draft", audit_message.body)
        self.assertIn("Amendment", audit_message.body)
        self.assertIn("agreement.pdf", audit_message.body)

    def test_shared_reader_cannot_change_type_and_signed_original_is_protected(self):
        document = self._create_document(document_type="draft", is_signed_original=False)
        original = self._create_document(
            name="Signed agreement original",
            document_type="signed_original",
            file_name="signed-original.pdf",
        )
        share = self.env["wd.contract.share"].with_user(self.owner).grant_read(self.contract.id, self.reader.id)
        reader_gallery = self._contract_model(self.env, self.reader).browse(self.contract.id).get_document_gallery()
        self.assertFalse(reader_gallery["can_upload"])
        self.assertFalse(reader_gallery["can_change_document_type"])
        reader_cards = [card for folder in reader_gallery["folders"] for card in folder["attachments"]]
        self.assertFalse(next(card for card in reader_cards if card["documentId"] == document.id)["canChangeDocumentType"])
        with self.assertRaises(AccessError):
            document.with_user(self.reader).action_change_document_type("amendment")
        with self.assertRaises(AccessError):
            original.with_user(self.owner).action_change_document_type("other")
        with self.assertRaises(AccessError):
            document.with_user(self.owner).action_change_document_type("signed_original")
        self.assertEqual(original.document_type, "signed_original")
        self.assertTrue(original.is_signed_original)
        self.env["wd.contract.share"].with_user(self.owner).revoke_read(share.id)

    def test_shared_reader_can_read_gallery_attachment_but_cannot_create(self):
        document = self._create_document(document_type="draft", is_signed_original=False)
        share = self.env["wd.contract.share"].with_user(self.owner).grant_read(self.contract.id, self.reader.id)
        reader_document = self.env["wd.contract.document"].with_user(self.reader).browse(document.id)
        reader_document.check_access("read")
        attachment = reader_document._get_file_attachment()
        attachment.check_access("read")
        gallery = self._contract_model(self.env, self.reader).browse(self.contract.id).get_document_gallery()
        cards = [card for folder in gallery["folders"] for card in folder["attachments"]]
        self.assertIn(attachment.id, {card["id"] for card in cards})
        self.assertFalse(gallery["can_upload"])
        self.assertFalse(gallery["can_change_document_type"])
        self.assertFalse(cards[0]["canChangeDocumentType"])
        self.assertTrue(gallery["can_manage"])
        with self.assertRaises(AccessError):
            self.env["wd.contract.document"].with_user(self.reader).create(
                {
                    "contract_id": self.contract.id,
                    "name": "Unauthorized file",
                    "file_name": "unauthorized.pdf",
                    "file_data": base64.b64encode(b"no"),
                }
            )
        self.env["wd.contract.share"].with_user(self.owner).revoke_read(share.id)
        with self.assertRaises(AccessError):
            reader_document.check_access("read")

    def test_unshared_and_cross_company_document_reads_are_denied(self):
        document = self._create_document(document_type="draft", is_signed_original=False)
        reader_document = self.env["wd.contract.document"].with_user(self.reader).browse(document.id)
        with self.assertRaises(AccessError):
            reader_document.check_access("read")

        other_company = get_fixed_test_company(self.env, "World Depot B.V.")
        login = "wd_contract_cc04_foreign_%s" % uuid.uuid4().hex[:8]
        foreign_user = self.env["res.users"].with_context(no_reset_password=True).create(
            {
                "name": "CC-04 foreign-company owner",
                "login": login,
                "password": "CC04-test-password",
                "email": "%s@example.invalid" % login,
                "company_id": other_company.id,
                "company_ids": [(6, 0, [other_company.id])],
                "groups_id": [
                    (6, 0, [self.env.ref("base.group_user").id, self.group_owner.id])
                ],
            }
        )
        foreign_document = self.env["wd.contract.document"].with_user(foreign_user).with_context(
            allowed_company_ids=[other_company.id]
        ).browse(document.id)
        with self.assertRaises(AccessError):
            foreign_document.check_access("read")

    def test_document_labels_are_translated_to_chinese_and_dutch(self):
        fields_to_check = ["name", "document_type", "file_name", "file_data", "uploaded_by", "uploaded_at"]
        zh = self.env["wd.contract.document"].with_context(lang="zh_CN").fields_get(fields_to_check)
        nl = self.env["wd.contract.document"].with_context(lang="nl_NL").fields_get(fields_to_check)
        self.assertEqual(zh["name"]["string"], "文件名称")
        self.assertEqual(zh["document_type"]["string"], "文件类型")
        self.assertEqual(zh["file_data"]["string"], "文件")
        self.assertEqual(nl["name"]["string"], "Documentnaam")
        self.assertEqual(nl["document_type"]["string"], "Documenttype")
        self.assertEqual(nl["file_data"]["string"], "Bestand")


@tagged("post_install", "-at_install")
class TestOnlyOfficeContractAttachmentCallback(HttpCase):
    """通过真实路由验证现有插件 callback 不会覆盖合同附件。"""

    def test_existing_callback_rejects_contract_attachment_mutation(self):
        plugin = self.env["ir.module.module"].search([("name", "=", "onlyoffice_odoo")], limit=1)
        if not plugin or plugin.state != "installed":
            self.skipTest("The existing ONLYOFFICE plugin is not installed in this database.")
        if "onlyoffice.odoo" not in self.env.registry.models:
            self.skipTest("The existing ONLYOFFICE callback route is unavailable.")

        company = get_fixed_test_company(self.env, "BeeSmart Logistics B.V.")
        owner_group = self.env.ref("wd_contract.group_contract_owner")
        login = "wd_contract_cc04_http_%s" % uuid.uuid4().hex[:8]
        user = self.env["res.users"].with_context(no_reset_password=True).create(
            {
                "name": "CC-04 callback owner",
                "login": login,
                "password": "CC04-test-password",
                "email": "%s@example.invalid" % login,
                "company_id": company.id,
                "company_ids": [(6, 0, [company.id])],
                "groups_id": [(6, 0, [self.env.ref("base.group_user").id, owner_group.id])],
            }
        )
        contract = self.env["wd.contract"].with_user(user).with_context(
            allowed_company_ids=user.company_ids.ids
        ).create({"name": "CC-04 callback fixture", "company_id": company.id, "owner_id": user.id})
        document = self.env["wd.contract.document"].with_user(user).create(
            {
                "contract_id": contract.id,
                "name": "Callback protected PDF",
                "document_type": "draft",
                "file_name": "callback-protected.pdf",
                "file_data": base64.b64encode(b"%PDF-1.7\noriginal callback bytes"),
            }
        )
        attachment = document._get_file_attachment().sudo()
        original = attachment.raw
        checksum = attachment.checksum

        from odoo.addons.onlyoffice_odoo.utils import config_utils, jwt_utils

        internal_secret = uuid.uuid4().hex + uuid.uuid4().hex
        internal_token = jwt_utils.encode_payload(
            self.env, {"id": user.id}, internal_secret
        )
        # 使用本测试专属密钥验证回调令牌，避免依赖目标库的真实 ONLYOFFICE 密钥配置。
        save_token = jwt_utils.encode_payload(
            self.env,
            {"status": 2, "url": "https://onlyoffice.invalid/changed.pdf"},
            internal_secret,
        )
        from odoo.addons.onlyoffice_odoo.controllers import controllers as onlyoffice_controllers

        query = urlencode({"oo_security_token": internal_token})
        payload = json.dumps({"token": save_token}).encode("utf-8")
        # Only the external file fetch is stubbed; Odoo routes, ACL and attachment ORM guard execute normally.
        with (
            patch.object(config_utils, "get_internal_jwt_secret", return_value=internal_secret),
            patch.object(config_utils, "get_jwt_secret", return_value=internal_secret),
            patch.object(onlyoffice_controllers, "onlyoffice_urlopen", return_value=BytesIO(b"tampered bytes")),
        ):
            self.authenticate(user.login, "CC04-test-password")
            response = self.url_open(
                "/onlyoffice/editor/callback/%s?%s" % (attachment.id, query),
                data=payload,
                headers={"Content-Type": "application/json"},
            )
        self.assertEqual(response.status_code, 500)
        response_data = response.json()
        self.assertEqual(response_data.get("error"), 1)
        self.assertIn("immutable", str(response_data.get("message", "")).lower())
        self.assertEqual(attachment.raw, original)
        self.assertEqual(attachment.checksum, checksum)
