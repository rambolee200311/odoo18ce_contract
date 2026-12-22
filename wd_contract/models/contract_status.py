import uuid

from odoo import SUPERUSER_ID, api, fields, models
from odoo.exceptions import UserError, ValidationError


class WdContractStatus(models.Model):
    _name = "wd.contract.status"
    _description = "Contract Status"
    _order = "dimension, sequence, name, id"

    _sql_constraints = [
        (
            "dimension_semantic_key_uniq",
            "unique(dimension, semantic_key)",
            "A semantic key must be unique within its status dimension.",
        ),
    ]

    dimension = fields.Selection(
        [
            ("signature", "Signature"),
            ("validity", "Validity"),
            ("fulfillment", "Fulfillment"),
        ],
        string="Dimension",
        required=True,
        index=True,
    )
    semantic_key = fields.Char(string="Semantic Key", required=True, readonly=True, copy=False, index=True)
    name = fields.Char(string="Name", required=True, translate=True)
    sequence = fields.Integer(string="Sequence", default=10)
    active = fields.Boolean(string="Active", default=True)
    is_default = fields.Boolean(string="Default for Dimension", default=False)
    workbench_group_key = fields.Selection(
        [
            ("valid_contracts", "Valid Contracts"),
            ("expired_contracts", "Expired Contracts"),
            ("pending_signature", "Pending Signature"),
            ("voided_contracts", "Voided Contracts"),
        ],
        string="Fixed Workbench Group",
        help="Maps this status to a fixed status-driven workbench group; other groups are derived queries.",
    )

    @api.model_create_multi
    def create(self, vals_list):
        # 系统语义 key 只允许模块数据加载时写入；用户新增状态时由服务端生成不可变 key。
        can_load_system_key = self.env.uid == SUPERUSER_ID and self.env.context.get("install_mode")
        prepared = []
        for incoming in vals_list:
            vals = dict(incoming)
            if not can_load_system_key or not vals.get("semantic_key"):
                vals["semantic_key"] = "custom_%s" % uuid.uuid4().hex
            prepared.append(vals)
        records = super().create(prepared)
        records._check_default_uniqueness()
        records._check_workbench_mapping()
        return records

    def write(self, vals):
        # 维度与语义 key 是程序查询边界，界面/RPC 不得重解释既有状态。
        self.check_access("write")
        if {"dimension", "semantic_key"} & set(vals):
            can_load_system_key = self.env.uid == SUPERUSER_ID and self.env.context.get("install_mode")
            if not can_load_system_key:
                raise UserError(self.env._("Status dimension and semantic key are immutable."))
        if vals.get("active") is False:
            # 只读引用计数保护跨公司完整性，不返回被其他公司隔离的合同数据。
            referenced = self.env["wd.contract"].with_user(SUPERUSER_ID).search_count(
                [
                    "|",
                    ("signature_status_id", "in", self.ids),
                    "|",
                    ("validity_status_id", "in", self.ids),
                    ("fulfillment_status_id", "in", self.ids),
                ]
            )
            if referenced:
                raise UserError(self.env._("Migrate contracts to another status before archiving this status."))
        if vals.get("is_default"):
            for dimension in self.mapped("dimension"):
                others = self.search(
                    [
                        ("dimension", "=", dimension),
                        ("is_default", "=", True),
                        ("id", "not in", self.ids),
                    ]
                )
                if others:
                    # 在本次已授权的默认值切换事务中清除旧默认，避免外部直写能清空唯一默认值。
                    super(WdContractStatus, others).write({"is_default": False})
        elif vals.get("is_default") is False and self.filtered("is_default"):
            raise UserError(self.env._("Choose another default status before clearing this default."))
        result = super().write(vals)
        self._check_default_uniqueness()
        self._check_workbench_mapping()
        return result

    def _check_default_uniqueness(self):
        for record in self.filtered("is_default"):
            if not record.active:
                raise ValidationError(self.env._("The default status must remain active."))
            duplicate = self.search(
                [
                    ("dimension", "=", record.dimension),
                    ("is_default", "=", True),
                    ("id", "!=", record.id),
                ],
                limit=1,
            )
            if duplicate:
                raise ValidationError(self.env._("Only one default status is allowed per dimension."))

    @api.constrains("dimension", "workbench_group_key")
    def _check_workbench_mapping(self):
        # 固定卡片映射只能来自对应状态维度，避免把业务查询条件混成新状态。
        valid_mappings = {
            "signature": {False, "pending_signature"},
            "validity": {False, "valid_contracts", "expired_contracts", "voided_contracts"},
            "fulfillment": {False},
        }
        for record in self:
            if record.workbench_group_key not in valid_mappings.get(record.dimension, set()):
                raise ValidationError(self.env._("This status cannot map to the selected workbench group."))

    def unlink(self):
        # 被档案引用或充当默认值的状态必须先迁移/替换，不允许删除历史语义。
        self.check_access("unlink")
        if any(record.is_default for record in self):
            raise UserError(self.env._("A default status cannot be deleted."))
        referenced = self.env["wd.contract"].with_user(SUPERUSER_ID).search_count(
            [
                "|",
                ("signature_status_id", "in", self.ids),
                "|",
                ("validity_status_id", "in", self.ids),
                ("fulfillment_status_id", "in", self.ids),
            ]
        )
        if referenced:
            raise UserError(self.env._("A status used by a contract cannot be deleted; archive it instead."))
        return super().unlink()
