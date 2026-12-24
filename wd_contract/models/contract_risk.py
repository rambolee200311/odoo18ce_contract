from odoo import api, fields, models
from odoo.exceptions import AccessError, UserError, ValidationError
from odoo.osv import expression


_RISK_TRANSITION_CAPABILITY = object()


class WdContractRisk(models.Model):
    _name = "wd.contract.risk"
    _description = "Contract Performance Risk"
    _inherit = ["mail.thread", "mail.activity.mixin"]
    _check_company_auto = True
    _order = "target_date, discovered_date desc, id desc"

    _sql_constraints = [
        ("title_nonempty", "CHECK (btrim(title) <> '')", "A risk title is required."),
    ]

    contract_id = fields.Many2one(
        "wd.contract", string="Contract", required=True, ondelete="restrict", index=True, check_company=True
    )
    company_id = fields.Many2one(
        "res.company", string="Company", related="contract_id.company_id", store=True, readonly=True, index=True
    )
    title = fields.Char(string="Risk Title", required=True, tracking=True)
    description = fields.Text(string="Verified Facts", required=True, tracking=True)
    source_reference = fields.Char(string="Source Clause or Evidence", tracking=True)
    source_document_id = fields.Many2one(
        "wd.contract.document", string="Source Contract File", ondelete="restrict", check_company=True
    )
    discovered_date = fields.Date(
        string="Discovered Date", required=True, default=lambda self: fields.Date.context_today(self), tracking=True
    )
    risk_category = fields.Selection(
        [
            ("performance_period", "Performance Period"),
            ("service_sla", "Service Standard / SLA"),
            ("settlement_payment", "Settlement or Payment Terms"),
            ("goods_authority", "Goods, Inventory or Operational Authority"),
            ("liability_insurance", "Liability, Insurance or Indemnity"),
            ("other", "Other"),
        ],
        string="Category",
        required=True,
        tracking=True,
    )
    risk_level = fields.Selection(
        [("low", "Low"), ("medium", "Medium"), ("high", "High")],
        string="Internal Priority",
        required=True,
        default="medium",
        tracking=True,
        help="Internal work priority only; it is not a legal conclusion.",
    )
    responsible_user_id = fields.Many2one(
        "res.users", string="Primary Risk Responsible", required=True, tracking=True, ondelete="restrict",
        default=lambda self: self._default_responsible_user_id(),
    )
    # 风险可以有多名协作责任人；保留原主责任人字段，避免迁移和丢失既有历史值。
    additional_responsible_user_ids = fields.Many2many(
        "res.users", "wd_contract_risk_responsible_rel", "risk_id", "user_id",
        string="Additional Risk Responsible Persons",
    )
    next_action = fields.Text(string="Next Action", tracking=True)
    target_date = fields.Date(string="Target Date", tracking=True, index=True)
    state = fields.Selection(
        [
            ("pending", "Pending"),
            ("in_progress", "In Progress"),
            ("resolved", "Resolved"),
            ("closed", "Closed"),
        ],
        string="Handling Status",
        required=True,
        default="pending",
        readonly=True,
        tracking=True,
        index=True,
    )
    resolution_note = fields.Text(string="Resolution Note", tracking=True)
    closure_note = fields.Text(string="Closure Reason", tracking=True)
    resolved_by = fields.Many2one("res.users", string="Resolved By", readonly=True, copy=False)
    resolved_at = fields.Datetime(string="Resolved At", readonly=True, copy=False)
    closed_by = fields.Many2one("res.users", string="Closed By", readonly=True, copy=False)
    closed_at = fields.Datetime(string="Closed At", readonly=True, copy=False)
    is_open = fields.Boolean(string="Open Risk", compute="_compute_overdue")
    is_overdue = fields.Boolean(string="Handling Overdue", compute="_compute_overdue", search="_search_is_overdue")

    @api.model
    def _default_responsible_user_id(self):
        contract_id = self.env.context.get("default_contract_id")
        contract = self.env["wd.contract"].browse(contract_id).exists() if contract_id else self.env["wd.contract"]
        return contract.owner_id.id if contract else self.env.uid

    @api.depends("state", "target_date", "company_id")
    def _compute_overdue(self):
        # 风险逾期只用于进度提示，不改变合同状态或风险处理状态。
        for record in self:
            record.is_open = record.state in ("pending", "in_progress")
            tz_name = record.company_id.partner_id.tz or record.env.user.tz or "UTC"
            today = fields.Date.context_today(record.with_context(tz=tz_name))
            record.is_overdue = bool(record.is_open and record.target_date and record.target_date < today)

    @api.model
    def _search_is_overdue(self, operator, value):
        # 责任人只提供跟进安排；逾期搜索按合同公司日期和未解决状态计算。
        overdue_domains = []
        for company in self.env.user.company_ids:
            tz_name = company.partner_id.tz or self.env.user.tz or "UTC"
            today = fields.Date.context_today(self.with_context(tz=tz_name))
            overdue_domains.append(
                [
                    "&", ("company_id", "=", company.id),
                    "&", ("state", "in", ("pending", "in_progress")),
                    ("target_date", "<", today),
                ]
            )
        domain = expression.OR(overdue_domains) if overdue_domains else [("id", "=", 0)]
        if operator in ("=", "=="):
            return domain if value else expression.NOT(domain)
        if operator == "!=":
            return expression.NOT(domain) if value else domain
        return [("id", "=", 0)]

    @api.model
    def _check_actor_can_manage(self, contract):
        """写权限来自既有合同角色和父合同权限，责任人字段不参与授权。"""
        contract.check_access("write")
        is_admin = self.env.user.has_group("wd_contract.group_contract_admin")
        is_contract_owner = (
            self.env.user.has_group("wd_contract.group_contract_owner") and contract.owner_id == self.env.user
        )
        if not (is_admin or is_contract_owner):
            raise AccessError(self.env._("Risk changes require existing write access to the contract."))
        if contract.company_id not in self.env.user.company_ids:
            raise AccessError(self.env._("You cannot manage risks outside your allowed companies."))

    @api.model
    def _check_responsible_eligible(self, contract, user):
        """风险责任配置只接受本公司的合同业务用户；只读访问由合同共享同步器处理。"""
        self.env["wd.contract.share"]._check_relationship_recipient(contract, user)

    @api.model_create_multi
    def create(self, vals_list):
        self.check_access("create")
        prepared = []
        for incoming in vals_list:
            vals = dict(incoming)
            protected = {"state", "company_id", "resolved_by", "resolved_at", "closed_by", "closed_at"}
            if protected & set(vals):
                raise AccessError(self.env._("Risk lifecycle and audit fields are set only by controlled actions."))
            vals["state"] = "pending"
            contract = self.env["wd.contract"].browse(vals.get("contract_id")).exists()
            if not contract:
                raise ValidationError(self.env._("A contract is required for each performance risk."))
            self._check_actor_can_manage(contract)
            responsible = self.env["res.users"].browse(vals.get("responsible_user_id") or contract.owner_id.id).exists()
            vals["responsible_user_id"] = responsible.id
            self._check_responsible_eligible(contract, responsible)
            # 多对多命令在 ORM 写入后解析，再统一校验和同步。
            source_document = self.env["wd.contract.document"].browse(vals.get("source_document_id")).exists()
            if source_document:
                source_document.check_access("read")
                if source_document.contract_id != contract:
                    raise ValidationError(self.env._("A source file must belong to the same contract as the risk."))
            prepared.append(vals)
        risks = super().create(prepared)
        for risk in risks:
            responsible_users = risk.responsible_user_id | risk.additional_responsible_user_ids
            for responsible in responsible_users:
                self._check_responsible_eligible(risk.contract_id, responsible)
        risks.mapped("contract_id")._sync_related_person_access()
        return risks

    def write(self, vals):
        self.check_access("write")
        transition_capability = self.env.context.get("_wd_contract_risk_transition") is _RISK_TRANSITION_CAPABILITY
        # 风险始终归属于创建时的合同，避免普通 ORM/RPC 改挂以绕过来源合同权限。
        protected = {"contract_id", "company_id", "state", "resolved_by", "resolved_at", "closed_by", "closed_at"}
        if protected & set(vals) and not transition_capability:
            raise AccessError(self.env._("Risk lifecycle and company fields require a controlled action."))
        for record in self:
            self._check_actor_can_manage(record.contract_id)
            contract = self.env["wd.contract"].browse(vals.get("contract_id", record.contract_id.id)).exists()
            responsible_id = vals.get("responsible_user_id", record.responsible_user_id.id)
            responsible = self.env["res.users"].browse(responsible_id).exists()
            self._check_responsible_eligible(contract, responsible)
            if "source_document_id" in vals and vals["source_document_id"]:
                source_document = self.env["wd.contract.document"].browse(vals["source_document_id"]).exists()
                source_document.check_access("read")
                if source_document.contract_id != contract:
                    raise ValidationError(self.env._("A source file must belong to the same contract as the risk."))
            if record.state in ("resolved", "closed") and not transition_capability:
                raise UserError(self.env._("A resolved or closed risk cannot be reopened or edited."))
        result = super().write(vals)
        for record in self:
            responsible_users = record.responsible_user_id | record.additional_responsible_user_ids
            for responsible in responsible_users:
                self._check_responsible_eligible(record.contract_id, responsible)
        self.mapped("contract_id")._sync_related_person_access()
        return result

    def unlink(self):
        self.check_access("unlink")
        raise UserError(self.env._("Performance risk history cannot be deleted."))

    def _transition(self, state, **values):
        self.ensure_one()
        self.check_access("write")
        self._check_actor_can_manage(self.contract_id)
        if self.state in ("resolved", "closed"):
            raise UserError(self.env._("A resolved or closed risk cannot be changed."))
        values["state"] = state
        return self.with_context(_wd_contract_risk_transition=_RISK_TRANSITION_CAPABILITY).write(values)

    def action_start(self):
        self.ensure_one()
        if self.state != "pending":
            raise UserError(self.env._("Only a pending risk can be started."))
        return self._transition("in_progress")

    def action_resolve(self, resolution_note):
        self.ensure_one()
        note = (resolution_note or "").strip()
        if not note:
            raise ValidationError(self.env._("A resolution note is required."))
        return self._transition(
            "resolved", resolution_note=note, resolved_by=self.env.user.id, resolved_at=fields.Datetime.now()
        )

    def action_resolve_from_form(self):
        # 表单按钮只提交责任人整理好的人工处置结论，绝不自动推断风险已解决。
        self.ensure_one()
        return self.action_resolve(self.resolution_note)

    def action_close(self, closure_note):
        self.ensure_one()
        note = (closure_note or "").strip()
        if not note:
            raise ValidationError(self.env._("A closure reason is required."))
        return self._transition("closed", closure_note=note, closed_by=self.env.user.id, closed_at=fields.Datetime.now())

    def action_close_from_form(self):
        # 关闭理由留空时由模型校验拒绝，确保风险历史有明确结论。
        self.ensure_one()
        return self.action_close(self.closure_note)

    @api.model
    def _check_owner_transfer_preserves_risk_read(self, contract, outgoing_owner):
        """负责人转移不能靠责任人字段隐式保留旧负责人的合同访问权。"""
        risks = self.search(
            [
                ("contract_id", "=", contract.id),
                "|",
                ("responsible_user_id", "=", outgoing_owner.id),
                ("additional_responsible_user_ids", "in", outgoing_owner.ids),
            ]
        )
        if not risks:
            return
        active_share = self.env["wd.contract.share"].search_count(
            [
                ("contract_id", "=", contract.id),
                ("user_id", "=", outgoing_owner.id),
                ("revoked_at", "=", False),
            ]
        )
        is_company_admin = bool(
            outgoing_owner.groups_id & self.env.ref("wd_contract.group_contract_admin")
            and contract.company_id in outgoing_owner.company_ids
        )
        if not active_share and not is_company_admin:
            raise ValidationError(
                self.env._(
                    "Transfer blocked: the current owner is responsible for a risk and would lose contract read access. "
                    "Keep an independently authorized read grant or reassign the risk to a user who already has access."
                )
            )
