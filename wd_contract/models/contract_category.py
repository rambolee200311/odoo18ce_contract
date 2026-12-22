from odoo import api, fields, models
from odoo.exceptions import UserError, ValidationError


class WdContractCategory(models.Model):
    _name = "wd.contract.category"
    _description = "Contract Category"
    _parent_name = "parent_id"
    _parent_store = True
    _order = "sequence, name, id"

    name = fields.Char(string="Name", required=True, translate=True)
    parent_id = fields.Many2one(
        "wd.contract.category", string="Parent Category", index=True, ondelete="restrict"
    )
    parent_path = fields.Char(index=True)
    sequence = fields.Integer(string="Sequence", default=10)
    active = fields.Boolean(string="Active", default=True)
    default_warning_days = fields.Integer(
        string="Default Warning Days",
        default=30,
        help="Default calendar-day warning lead time for contracts in this category.",
    )
    business_skill_code = fields.Char(
        string="Business Skill Code",
        help="Optional identifier reserved for a later Agent integration; it is not invoked in CC-01.",
    )

    @api.constrains("default_warning_days")
    def _check_default_warning_days(self):
        # 预警提前天数不能为负数；本 CC 只存配置，不计算或发送预警。
        if any(record.default_warning_days < 0 for record in self):
            raise ValidationError(self.env._("Default warning days must be zero or greater."))

    def _get_effective_warning_days(self):
        # Odoo Integer 会将空值归一为 0；此处把 0/未设类别配置解释为系统默认 30 天。
        if not self:
            return 30
        self.ensure_one()
        return self.default_warning_days or 30

    def unlink(self):
        # 已被合同引用的分类只能停用，保留历史档案含义。
        self.check_access("unlink")
        if self.env["wd.contract"].search_count([("category_id", "in", self.ids)]):
            raise UserError(self.env._("A category used by a contract cannot be deleted; archive it instead."))
        return super().unlink()
