from markupsafe import Markup

from odoo import api, fields, models
from odoo.exceptions import AccessError, UserError, ValidationError


_DOCUMENT_TYPE_CHANGE_CAPABILITY = object()

_DOCUMENT_IMMUTABLE_FIELDS = {
    "contract_id",
    "previous_document_id",
    "version_number",
    "is_signed_original",
    "file_data",
    "file_name",
}


class WdContractDocument(models.Model):
    _name = "wd.contract.document"
    _description = "Contract Document"
    _order = "contract_id, previous_document_id, version_number desc, id desc"
    _check_company_auto = True
    _sql_constraints = [
        ("previous_version_uniq", "unique(previous_document_id, version_number)", "A document version already exists."),
    ]

    contract_id = fields.Many2one(
        "wd.contract", string="Contract", required=True, ondelete="restrict", index=True, check_company=True
    )
    company_id = fields.Many2one(
        "res.company", string="Company", related="contract_id.company_id", store=True, readonly=True, index=True
    )
    name = fields.Char(string="Document Name", required=True)
    document_type = fields.Selection(
        [
            ("draft", "Draft"),
            ("signed_original", "Signed Original"),
            ("amendment", "Amendment"),
            ("notice", "Notice"),
            ("supporting", "Supporting Document"),
            ("other", "Other"),
        ],
        string="Document Type",
        required=True,
        default="other",
        index=True,
    )
    previous_document_id = fields.Many2one(
        "wd.contract.document", string="Previous Version", ondelete="restrict", index=True
    )
    version_ids = fields.One2many("wd.contract.document", "previous_document_id", string="Next Versions")
    version_number = fields.Integer(string="Version", required=True, readonly=True, default=1, index=True)
    is_signed_original = fields.Boolean(string="Signed Original", readonly=True, copy=False)
    file_name = fields.Char(string="File Name", required=True)
    file_data = fields.Binary(string="File", required=True, attachment=True, copy=False)
    uploaded_by = fields.Many2one(
        "res.users", string="Uploaded By", required=True, readonly=True, default=lambda self: self.env.user
    )
    uploaded_at = fields.Datetime(string="Uploaded At", required=True, readonly=True, default=fields.Datetime.now)
    notes = fields.Text(string="Notes")

    @api.model_create_multi
    def create(self, vals_list):
        # 文件首次写入必须和有写权限的父合同在同一业务记录中完成，之后通过新版本保留历史。
        prepared = []
        for incoming in vals_list:
            vals = dict(incoming)
            contract = self.env["wd.contract"].browse(vals.get("contract_id")).exists()
            if not contract:
                raise ValidationError(self.env._("A document must belong to an existing contract."))
            contract.check_access("write")
            if contract.company_id not in self.env.user.company_ids:
                raise AccessError(self.env._("You cannot add a document outside your allowed companies."))
            if not vals.get("file_data") or not vals.get("file_name"):
                raise ValidationError(self.env._("Upload a file and provide its file name."))
            previous = self.browse(vals.get("previous_document_id")).exists()
            if previous and previous.contract_id != contract:
                raise ValidationError(self.env._("A document version must belong to the same contract."))
            if previous:
                previous.check_access("read")
                vals["version_number"] = previous.version_number + 1
            else:
                vals["version_number"] = 1
            vals["uploaded_by"] = self.env.uid
            vals["uploaded_at"] = fields.Datetime.now()
            vals["is_signed_original"] = vals.get("document_type") == "signed_original"
            vals.pop("company_id", None)
            prepared.append(vals)
        self.check_access("create")
        return super().create(prepared)

    def write(self, vals):
        # 版本、父合同、签署原件标记和文件字节均不可通过普通 write/RPC 改写。
        self.check_access("write")
        type_change_capability = (
            self.env.context.get("_wd_contract_document_type_change_capability")
            is _DOCUMENT_TYPE_CHANGE_CAPABILITY
        )
        if "document_type" in vals and (
            not type_change_capability or set(vals) != {"document_type"}
        ):
            raise AccessError(self.env._("Use the controlled action to change a document type."))
        if _DOCUMENT_IMMUTABLE_FIELDS.intersection(vals):
            raise AccessError(self.env._("Create a new document version instead of changing its file or identity."))
        for document in self:
            document.contract_id.check_access("write")
            if document.is_signed_original or vals.get("document_type") == "signed_original":
                raise AccessError(self.env._("Signed original documents are read-only."))
        return super().write(vals)

    def action_change_document_type(self, document_type):
        """受控调整文件分类并在合同 Chatter 留存操作者、时间和分类变化。"""
        self.ensure_one()
        self.check_access("write")
        contract = self.contract_id
        contract.check_access("write")
        allowed_actor = self.env.user.has_group("wd_contract.group_contract_admin") or (
            self.env.user.has_group("wd_contract.group_contract_owner") and contract.owner_id == self.env.user
        )
        if not allowed_actor:
            raise AccessError(self.env._("Only the assigned contract owner or a contract administrator may change document types."))
        selection = dict(self.fields_get(["document_type"])["document_type"]["selection"])
        if document_type not in selection:
            raise ValidationError(self.env._("Choose an allowed document type."))
        if document_type == "signed_original":
            raise AccessError(self.env._("A document cannot be moved into the signed original category."))
        if self.is_signed_original:
            raise AccessError(self.env._("Signed original documents are read-only."))
        if self.document_type == document_type:
            return True

        old_label = selection[self.document_type]
        new_label = selection[document_type]
        self.with_context(
            _wd_contract_document_type_change_capability=_DOCUMENT_TYPE_CHANGE_CAPABILITY
        ).write({"document_type": document_type})
        # 复用合同 Chatter 保存审计事件，不新增文件审计模型或版本副本。
        message = self.env._("Document type changed for %s: %s → %s.") % (
            self.file_name,
            old_label,
            new_label,
        )
        contract.message_post(body=Markup("<p>%s</p>") % message, subtype_xmlid="mail.mt_note")
        return True

    def unlink(self):
        # 合同文件及其版本是档案证据；只允许新增版本，不物理删除。
        self.check_access("unlink")
        raise UserError(self.env._("Contract document history cannot be deleted."))

    def action_add_version(self):
        self.ensure_one()
        self.check_access("read")
        self.contract_id.check_access("write")
        return {
            "type": "ir.actions.act_window",
            "name": self.env._("New Document Version"),
            "res_model": "wd.contract.document",
            "view_mode": "form",
            "target": "current",
            "context": {
                "default_contract_id": self.contract_id.id,
                "default_name": self.name,
                "default_document_type": self.document_type,
                "default_previous_document_id": self.id,
            },
        }

    def _get_file_attachment(self):
        self.ensure_one()
        self.check_access("read")
        self.contract_id.check_access("read")
        attachment = self.env["ir.attachment"].search(
            [
                ("res_model", "=", self._name),
                ("res_id", "=", self.id),
                ("res_field", "=", "file_data"),
            ],
            limit=1,
        )
        if not attachment or attachment.public:
            raise AccessError(self.env._("This contract document is not available."))
        return attachment

class WdContractDocumentContract(models.Model):
    _inherit = "wd.contract"

    document_ids = fields.One2many("wd.contract.document", "contract_id", string="Documents", copy=False)

    def action_open_documents(self):
        self.ensure_one()
        self.check_access("read")
        return {
            "type": "ir.actions.act_window",
            "name": self.env._("Contract Documents"),
            "res_model": "wd.contract.document",
            # 直接返回给 OWL action service 的动作必须带显式视图序列。
            "views": [[False, "list"], [False, "form"]],
            "view_mode": "list,form",
            "domain": [("contract_id", "=", self.id)],
            "context": {"default_contract_id": self.id},
            "target": "current",
        }

    def get_document_gallery(self):
        """为合同主页文件夹提供当前用户可读的附件卡片数据。"""
        self.ensure_one()
        self.check_access("read")
        document_model = self.env["wd.contract.document"]
        selection = dict(document_model.fields_get(["document_type"])["document_type"]["selection"])
        can_change_type = self.env.user.has_group("wd_contract.group_contract_admin") or (
            self.env.user.has_group("wd_contract.group_contract_owner") and self.owner_id == self.env.user
        )
        try:
            if can_change_type:
                self.check_access("write")
        except AccessError:
            can_change_type = False
        documents = document_model.search(
            [("contract_id", "=", self.id)], order="document_type, name, version_number desc, id desc"
        )
        folders = {
            key: {"key": key, "name": label, "count": 0, "attachments": []}
            for key, label in selection.items()
        }
        for document in documents:
            document.check_access("read")
            attachment = document._get_file_attachment()
            extension = (document.file_name.rsplit(".", 1)[-1] if "." in document.file_name else "").lower()
            folders[document.document_type]["count"] += 1
            folders[document.document_type]["attachments"].append(
                {
                    "id": attachment.id,
                    "name": document.file_name,
                    "filename": document.file_name,
                    "extension": extension,
                    "mimetype": attachment.mimetype or "application/octet-stream",
                    "isImage": bool(attachment.mimetype and attachment.mimetype.startswith("image/")),
                    "isViewable": True,
                    "isDeletable": False,
                    "documentId": document.id,
                    "canChangeDocumentType": can_change_type and not document.is_signed_original,
                    "document_type": document.document_type,
                    "uploading": False,
                    "type": "binary",
                    "downloadUrl": f"/web/content/{attachment.id}?download=true",
                    "urlRoute": f"/web/content/{attachment.id}",
                    "urlQueryParams": {},
                    "accessToken": False,
                }
            )
        return {
            "folders": list(folders.values()),
            "can_upload": can_change_type,
            "can_change_document_type": can_change_type,
            # 只读共享用户仍可浏览归档列表；是否可新增文件单独由写权限控制。
            "can_manage": True,
        }


class IrAttachment(models.Model):
    _inherit = "ir.attachment"

    def _wd_contract_document_is_protected(self):
        # callback 使用用户上下文直接写附件；用 ORM 识别合同文档，不依赖插件端隐藏编辑按钮。
        doc_ids = self.filtered(lambda item: item.res_model == "wd.contract.document").mapped("res_id")
        if not doc_ids:
            return False
        return bool(self.env["wd.contract.document"].sudo().browse(doc_ids).exists())

    def write(self, vals):
        if self._wd_contract_document_is_protected():
            raise AccessError(self.env._("Contract file attachments are immutable; create a new version."))
        return super().write(vals)

    def unlink(self):
        if self._wd_contract_document_is_protected():
            raise AccessError(self.env._("Contract file attachments cannot be deleted."))
        return super().unlink()
