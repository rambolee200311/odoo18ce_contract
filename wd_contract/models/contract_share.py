from odoo import api, fields, models
from odoo.exceptions import AccessError, UserError, ValidationError


# 只有本进程内的受控服务代码持有该对象；JSON/RPC 调用者不能伪造对象身份。
_SHARE_CAPABILITY_KEY = "_wd_contract_share_capability"
_SHARE_WRITE_CAPABILITY = object()
_SHARE_CREATE_FIELDS = {"contract_id", "user_id", "granted_by", "granted_at"}
_SHARE_REVOKE_FIELDS = {"revoked_by", "revoked_at"}


class WdContractShare(models.Model):
    _name = "wd.contract.share"
    _description = "Contract Read-only Share"
    _order = "granted_at desc, id desc"

    contract_id = fields.Many2one("wd.contract", string="Contract", required=True, ondelete="restrict", index=True)
    user_id = fields.Many2one("res.users", string="Shared With", required=True, ondelete="restrict", index=True)
    company_id = fields.Many2one(
        "res.company", string="Company", related="contract_id.company_id", store=True, readonly=True, index=True
    )
    granted_by = fields.Many2one("res.users", string="Granted By", required=True, readonly=True, ondelete="restrict")
    granted_at = fields.Datetime(string="Granted At", required=True, readonly=True, default=fields.Datetime.now)
    revoked_by = fields.Many2one("res.users", string="Revoked By", readonly=True, ondelete="restrict")
    revoked_at = fields.Datetime(string="Revoked At", readonly=True)

    @api.model
    def grant_read(self, contract_id, user_id):
        """Grant read-only access after validating the current caller and recipient."""
        contract = self.env["wd.contract"].browse(contract_id).exists()
        recipient = self.env["res.users"].browse(user_id).exists()
        if not contract or not recipient or not recipient.active:
            raise ValidationError(self.env._("Select an existing contract and active user."))
        contract.check_access("read")
        self._check_grant_authority(contract)
        if contract.company_id not in recipient.company_ids:
            raise AccessError(self.env._("The recipient must have access to the contract company."))
        eligible_roles = self.env.ref("wd_contract.group_contract_admin") | self.env.ref(
            "wd_contract.group_contract_owner"
        ) | self.env.ref("wd_contract.group_contract_reader")
        if not (recipient.groups_id & eligible_roles):
            raise AccessError(self.env._("The recipient must have a contract business role."))
        if recipient.id == self.env.uid:
            raise ValidationError(self.env._("You already have direct access to this contract."))
        existing = self.search(
            [("contract_id", "=", contract.id), ("user_id", "=", recipient.id), ("revoked_at", "=", False)],
            limit=1,
        )
        if existing:
            return existing
        values = {
            "contract_id": contract.id,
            "user_id": recipient.id,
            "granted_by": self.env.uid,
            "granted_at": fields.Datetime.now(),
        }
        return self.with_context(**{_SHARE_CAPABILITY_KEY: _SHARE_WRITE_CAPABILITY}).create(values)

    def revoke_read(self, share_id):
        """Revoke one grant while preserving its server-authored audit record."""
        share = self.browse(share_id).exists()
        if not share:
            raise ValidationError(self.env._("The share record no longer exists."))
        share.check_access("read")
        self._check_grant_authority(share.contract_id)
        if share.revoked_at:
            return False
        # 风险责任字段不授予权限；若该共享是责任人的唯一合同读取来源，先完成人工改派。
        dependent_risks = self.env["wd.contract.risk"].search_count(
            [
                ("contract_id", "=", share.contract_id.id),
                ("responsible_user_id", "=", share.user_id.id),
            ]
        )
        independent_share = self.search_count(
            [
                ("id", "!=", share.id), ("contract_id", "=", share.contract_id.id),
                ("user_id", "=", share.user_id.id), ("revoked_at", "=", False),
            ]
        )
        is_owner = share.contract_id.owner_id == share.user_id
        is_admin = bool(
            share.user_id.groups_id & self.env.ref("wd_contract.group_contract_admin")
            and share.contract_id.company_id in share.user_id.company_ids
        )
        if dependent_risks and not (independent_share or is_owner or is_admin):
            raise ValidationError(
                self.env._(
                    "This read grant is required by an assigned performance risk. Reassign the risk to an existing reader before revoking it."
                )
            )
        return share.with_context(**{_SHARE_CAPABILITY_KEY: _SHARE_WRITE_CAPABILITY}).write(
            {"revoked_by": self.env.uid, "revoked_at": fields.Datetime.now()}
        )

    def _check_grant_authority(self, contract):
        # 共享只能由管理员或该合同负责人管理，且操作人必须仍有该公司的访问权。
        if contract.company_id not in self.env.user.company_ids:
            raise AccessError(self.env._("You cannot share a contract outside your allowed companies."))
        is_admin = self.env.user.has_group("wd_contract.group_contract_admin")
        is_owner = contract.owner_id == self.env.user and self.env.user.has_group("wd_contract.group_contract_owner")
        if not (is_admin or is_owner):
            raise AccessError(self.env._("Only the contract administrator or owner may manage read-only shares."))

    @api.model_create_multi
    def create(self, vals_list):
        # ACL 允许受控方法进行 ORM 写入；普通 RPC/ORM create 必须被本层拒绝。
        self.check_access("create")
        if self.env.context.get(_SHARE_CAPABILITY_KEY) is not _SHARE_WRITE_CAPABILITY:
            raise AccessError(self.env._("Use the controlled grant_read service to create a share."))
        if any(set(vals) - _SHARE_CREATE_FIELDS for vals in vals_list):
            raise AccessError(self.env._("Share audit fields are assigned by the server."))
        return super().create(vals_list)

    def write(self, vals):
        # 受控写入只可填写撤销人/时间，不能改换合同、接收人或授权来源。
        self.check_access("write")
        if self.env.context.get(_SHARE_CAPABILITY_KEY) is not _SHARE_WRITE_CAPABILITY:
            raise AccessError(self.env._("Use the controlled revoke_read service to update a share."))
        if not vals or set(vals) - _SHARE_REVOKE_FIELDS or not vals.get("revoked_by") or not vals.get("revoked_at"):
            raise AccessError(self.env._("Only server-authored revocation fields may be written."))
        return super().write(vals)

    def unlink(self):
        # 撤销通过保留审计记录完成，物理删除永远不作为授权管理操作。
        self.check_access("unlink")
        raise UserError(self.env._("Share audit records cannot be deleted."))
