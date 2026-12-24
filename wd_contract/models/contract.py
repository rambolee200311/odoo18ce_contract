from odoo import api, fields, models
from odoo.exceptions import AccessError, UserError, ValidationError
from odoo.tools import html_escape
from odoo.addons.mail.models.mail_activity_mixin import MailActivityMixin


# 仅受控档案服务持有这些进程内令牌；普通 RPC 无法伪造对象身份。
_REGISTRATION_CAPABILITY = object()
_OWNER_TRANSFER_CAPABILITY = object()
_LIFECYCLE_CAPABILITY = object()
_CONTRACT_IMPORT_CAPABILITY = object()
_ARCHIVE_ACTIVITY_SUMMARIES = (
    "Complete contract archive information",
    "补全合同档案信息",
    "Contractarchief aanvullen",
)


class WdContract(models.Model):
    _name = "wd.contract"
    _description = "Contract"
    _inherit = ["mail.thread", "mail.activity.mixin"]
    _check_company_auto = True
    _order = "id desc"

    _sql_constraints = [
        ("code_uniq", "unique(code)", "The contract number must be globally unique."),
        ("import_row_uniq", "unique(import_batch_id, import_row_key)", "An import source row has already created a contract."),
        ("import_identity_uniq", "unique(company_id, import_identity_key)", "A matching imported contract already exists in this company."),
    ]

    # 档案字段只保存用户提供或确认的事实；日期与条款缺失时不自动推断。
    name = fields.Char(string="Contract Name", tracking=True)
    # 编号由 create() 的全局序列生成；模型元数据不可标为必填，否则前端会在服务端赋值前阻止草稿保存。
    code = fields.Char(string="Contract Number", required=False, readonly=True, copy=False, index=True)
    company_id = fields.Many2one(
        "res.company", string="Company", required=True, index=True, default=lambda self: self.env.company
    )
    owner_id = fields.Many2one(
        "res.users", string="Contract Owner", required=True, index=True, tracking=True,
        default=lambda self: self.env.user,
    )
    category_id = fields.Many2one("wd.contract.category", string="Category", ondelete="restrict", index=True)
    partner_name = fields.Char(string="Counterparty Name")
    partner_id = fields.Many2one(
        "res.partner", string="Counterparty Contact", ondelete="restrict", check_company=True
    )
    commercial_partner_id = fields.Many2one(
        "res.partner", string="Commercial Entity", related="partner_id.commercial_partner_id", store=True, readonly=True
    )
    currency_id = fields.Many2one(
        "res.currency", string="Currency", default=lambda self: self._default_eur_currency()
    )
    amount = fields.Monetary(string="Amount", currency_field="currency_id", tracking=True)
    original_contract_number = fields.Char(string="Original Contract Number", tracking=True)
    signature_date = fields.Date(string="Signing Date", tracking=True)
    effective_date = fields.Date(string="Effective Date", tracking=True)
    original_start_date = fields.Date(string="Original Start Date", tracking=True)
    original_end_date = fields.Date(string="Original End Date", tracking=True)
    current_start_date = fields.Date(string="Current Period Start Date", tracking=True)
    main_end_date = fields.Date(string="Main End Date", tracking=True)
    actual_termination_date = fields.Date(string="Actual Termination Date", readonly=True, tracking=True)
    # ORM 行更新作为生命周期操作的轻量串行点；不承载业务含义，也不显示给用户。
    lifecycle_revision = fields.Integer(string="Lifecycle Revision", default=0, readonly=True, copy=False)
    renewal_method = fields.Char(string="Renewal Method", tracking=True)
    renewal_interval = fields.Integer(string="Renewal Interval", tracking=True)
    renewal_unit = fields.Char(string="Renewal Unit", tracking=True)
    notice_clause_text = fields.Text(string="Renewal Notice Clause", tracking=True)
    # 合同约定的不续约通知截止日是经人工核实的合同事实，与系统提醒提前期独立。
    renewal_notice_deadline = fields.Date(string="Contractual Non-Renewal Notice Deadline", tracking=True)
    warning_advance_days = fields.Integer(string="Expiry Reminder Lead Days", default=False, tracking=True)
    alert_recipient_ids = fields.Many2many(
        "res.users", "wd_contract_alert_recipient_rel", "contract_id", "user_id",
        string="Additional Alert Recipients",
    )
    # 三类只读人员展示均由已有负责人、预警接收人和风险记录汇总，不持久化重复关系。
    warning_recipient_ids = fields.Many2many(
        "res.users", compute="_compute_personnel_relations", string="Warning Recipients", readonly=True
    )
    risk_responsible_ids = fields.Many2many(
        "res.users", compute="_compute_personnel_relations", string="Risk Responsible Persons", readonly=True
    )
    related_person_ids = fields.Many2many(
        "res.users", compute="_compute_personnel_relations", string="Contract Related People", readonly=True
    )
    settlement_terms = fields.Text(string="Settlement and Payment Terms", tracking=True)
    summary = fields.Text(string="Contract Summary", tracking=True)
    notes = fields.Text(string="Internal Notes", tracking=True)
    registration_state = fields.Selection(
        [("draft", "Draft"), ("registered", "Registered")],
        string="Archive Status",
        default="draft",
        required=True,
        readonly=True,
        copy=False,
        tracking=True,
    )
    signature_status_id = fields.Many2one(
        "wd.contract.status", string="Signature Status", required=True, ondelete="restrict", tracking=True,
        default=lambda self: self._default_status("signature"),
    )
    validity_status_id = fields.Many2one(
        "wd.contract.status", string="Validity Status", required=True, ondelete="restrict", tracking=True,
        default=lambda self: self._default_status("validity"),
    )
    fulfillment_status_id = fields.Many2one(
        "wd.contract.status", string="Fulfillment Status", required=True, ondelete="restrict", tracking=True,
        default=lambda self: self._default_status("fulfillment"),
    )
    share_ids = fields.One2many("wd.contract.share", "contract_id", string="Read-only Shares", copy=False)
    warning_ids = fields.One2many("wd.contract.warning", "contract_id", string="Warning Items", copy=False)
    risk_ids = fields.One2many("wd.contract.risk", "contract_id", string="Performance Risks", copy=False)
    active = fields.Boolean(string="Active", default=True, index=True)
    # 导入来源只允许专用批次服务写入；唯一约束保护同批行和并发重复导入。
    import_batch_id = fields.Many2one("wd.contract.import.batch", string="Import Batch", readonly=True, copy=False, index=True)
    import_row_key = fields.Char(string="Import Row Key", readonly=True, copy=False, index=True)
    import_identity_key = fields.Char(string="Import Identity Key", readonly=True, copy=False, index=True)

    _REGISTRATION_REQUIRED_FIELDS = (
        "name", "category_id", "company_id", "partner_name", "owner_id", "currency_id", "signature_status_id"
    )
    _ARCHIVE_COMPLETENESS_FIELDS = {
        "signature_date", "effective_date", "original_start_date", "original_end_date", "main_end_date"
    }

    @api.model
    def _default_eur_currency(self):
        # 新档案默认引用既有 EUR 币种记录，不创建或修改币种主数据。
        return self.env["res.currency"].search([("name", "=", "EUR"), ("active", "=", True)], limit=1)

    @api.model
    def _default_status(self, dimension):
        # 三个状态字段分别选取各自维度的预置默认值，绝不混用状态语义。
        return self.env["wd.contract.status"].search(
            [("dimension", "=", dimension), ("is_default", "=", True), ("active", "=", True)], limit=1
        )

    @api.constrains("signature_status_id", "validity_status_id", "fulfillment_status_id")
    def _check_status_dimensions(self):
        # Many2one 引用必须与各自状态维度相符，避免 RPC 跨维度写入状态。
        expected = {
            "signature_status_id": "signature",
            "validity_status_id": "validity",
            "fulfillment_status_id": "fulfillment",
        }
        for record in self:
            for field_name, dimension in expected.items():
                status = record[field_name]
                if status and status.dimension != dimension:
                    raise ValidationError(self.env._("A contract status must match its field dimension."))

    @api.constrains("warning_advance_days")
    def _check_warning_advance_days(self):
        for record in self:
            if record.warning_advance_days is not False and record.warning_advance_days < 0:
                raise ValidationError(self.env._("The expiry reminder lead days cannot be negative."))

    @api.depends(
        "owner_id", "alert_recipient_ids", "risk_ids.responsible_user_id", "risk_ids.additional_responsible_user_ids"
    )
    def _compute_personnel_relations(self):
        # 人员展示从预警接收配置和风险责任字段汇总，不再维护重复的相关人关系表。
        for record in self:
            warning_people = record.owner_id | record.alert_recipient_ids
            # 风险责任集合默认包含合同负责人；其他成员由该合同的风险记录责任字段聚合。
            risk_people = record.owner_id
            for risk in record.risk_ids:
                risk_people |= risk.responsible_user_id | risk.additional_responsible_user_ids
            record.warning_recipient_ids = warning_people
            record.risk_responsible_ids = risk_people
            record.related_person_ids = warning_people | risk_people

    def _get_related_users(self):
        """返回合同负责人、有效预警接收人及全部风险责任人的去重并集。"""
        self.ensure_one()
        users = self.owner_id | self.alert_recipient_ids
        risks = self.env["wd.contract.risk"].search([("contract_id", "=", self.id)])
        users |= risks.mapped("responsible_user_id") | risks.mapped("additional_responsible_user_ids")
        return users

    def _sync_related_person_access(self, prospective_owner_id=False):
        """同步合同相关人的只读授权；不改变业务角色组或合同写权限。"""
        for contract in self:
            contract.check_access("read")
            # 仅当前负责人或公司合同管理员可维护合同共享授权。
            self.env["wd.contract.share"]._check_grant_authority(contract)
            owner = (
                self.env["res.users"].browse(prospective_owner_id).exists()
                if prospective_owner_id
                else contract.owner_id
            )
            desired = contract.alert_recipient_ids
            risks = self.env["wd.contract.risk"].search([("contract_id", "=", contract.id)])
            desired |= risks.mapped("responsible_user_id") | risks.mapped("additional_responsible_user_ids")
            desired |= owner
            desired -= owner

            share_model = self.env["wd.contract.share"]
            relation_shares = share_model.search(
                [
                    ("contract_id", "=", contract.id),
                    ("revoked_at", "=", False),
                    ("relationship_managed", "=", True),
                ]
            )
            for share in relation_shares:
                if share.user_id not in desired:
                    share_model._revoke_relationship_read(share)
            for recipient in desired:
                active = share_model.search(
                    [
                        ("contract_id", "=", contract.id),
                        ("user_id", "=", recipient.id),
                        ("revoked_at", "=", False),
                    ],
                    limit=1,
                )
                if not active:
                    share_model._grant_relationship_read(contract, recipient)
        return True

    @api.constrains("alert_recipient_ids", "company_id")
    def _check_alert_recipient_access(self):
        # 接收人必须是获准公司内的合同业务用户；读取权由受控共享同步器提供。
        eligible_roles = self.env.ref("wd_contract.group_contract_admin") | self.env.ref(
            "wd_contract.group_contract_owner"
        ) | self.env.ref("wd_contract.group_contract_reader")
        for record in self:
            for recipient in record.alert_recipient_ids:
                if (
                    not recipient.active
                    or record.company_id not in recipient.company_ids
                    or not (recipient.groups_id & eligible_roles)
                ):
                    raise ValidationError(
                        self.env._("Each alert recipient must be active, have a contract role, and access the contract company.")
                    )

    @api.model_create_multi
    def create(self, vals_list):
        self.check_access("create")
        prepared = []
        allowed_company_ids = self.env.user.company_ids.ids
        is_admin = self.env.user.has_group("wd_contract.group_contract_admin")
        import_capability = self.env.context.get("_wd_contract_import_capability") is _CONTRACT_IMPORT_CAPABILITY
        for incoming in vals_list:
            vals = dict(incoming)
            if "actual_termination_date" in vals or "lifecycle_revision" in vals:
                raise AccessError(self.env._("Lifecycle dates and internal revision are set only by controlled services."))
            supplied_code = vals.pop("code", False)
            if supplied_code:
                raise AccessError(self.env._("Contract numbers are generated by the system."))
            if not import_capability and vals.get("registration_state", "draft") != "draft":
                raise AccessError(self.env._("A contract must be created as a draft."))
            # 导入不接受注册状态输入；不论来源状态一律创建为草稿。
            if import_capability:
                vals.pop("registration_state", None)
            company_id = vals.get("company_id") or self.env.company.id
            if company_id not in allowed_company_ids:
                raise AccessError(self.env._("You cannot create a contract outside your allowed companies."))
            owner_id = vals.get("owner_id") or self.env.uid
            if owner_id != self.env.uid and not is_admin:
                raise AccessError(self.env._("Only a contract administrator may assign another owner at creation."))
            owner = self.env["res.users"].browse(owner_id).exists()
            if not owner or not owner.active or company_id not in owner.company_ids.ids:
                raise ValidationError(self.env._("The contract owner must have access to the selected company."))
            owner_has_business_role = bool(
                owner.groups_id & self.env.ref("wd_contract.group_contract_admin")
                or owner.groups_id & self.env.ref("wd_contract.group_contract_owner")
            )
            if not owner_has_business_role:
                raise ValidationError(self.env._("The contract owner must have an administrator or owner role."))
            import_fields = {"import_batch_id", "import_row_key", "import_identity_key"}
            if not import_capability and any(vals.get(field_name) for field_name in import_fields):
                raise AccessError(self.env._("Contract import source identifiers are assigned by the import service."))
            if import_capability:
                # capability 仅由已授权的批次执行器在服务端上下文中设置，RPC 不能伪造对象令牌。
                batch_id = self.env.context.get("_wd_contract_import_batch_id")
                row_key = self.env.context.get("_wd_contract_import_row_key")
                dryrun = self.env.context.get("_wd_contract_import_dryrun")
                if (not batch_id or not row_key) and not dryrun:
                    raise AccessError(self.env._("An imported contract must retain its batch and source row."))
                if not dryrun:
                    vals["import_batch_id"] = batch_id
                    vals["import_row_key"] = row_key
                vals["import_identity_key"] = self._make_import_identity_key(vals, company_id)
                self._check_import_duplicate(vals, company_id)
                # 导入缺币种或未知币种必须留空待核实，不能套普通建档 EUR 默认值。
                if not vals.get("currency_id"):
                    vals["currency_id"] = False
            vals["company_id"] = company_id
            vals["owner_id"] = owner_id
            vals["registration_state"] = "draft"
            vals["code"] = self.env["ir.sequence"].next_by_code("wd.contract")
            if not vals["code"]:
                raise UserError(self.env._("The contract number sequence is not configured."))
            # 创建时只允许初始状态；已签署/有效/已到期/终止/作废等事实须走受控操作。
            initial_keys = {
                "signature_status_id": {"unsigned"},
                "validity_status_id": {"verification", "pending_effective"},
                "fulfillment_status_id": {"not_started", "verification"},
            }
            for field_name, allowed_keys in initial_keys.items():
                status_id = vals.get(field_name)
                if status_id:
                    status = self.env["wd.contract.status"].browse(status_id).exists()
                    if status and status.dimension != field_name.removesuffix("_status_id"):
                        raise ValidationError(self.env._("A contract status must match its field dimension."))
                    if import_capability and field_name == "signature_status_id":
                        allowed_keys = {"unsigned", "signed"}
                    if not status or status.semantic_key not in allowed_keys:
                        raise AccessError(self.env._("Set non-initial business statuses through the controlled lifecycle action."))
            prepared.append(vals)
        contracts = super().create(prepared)
        if any(record.alert_recipient_ids for record in contracts):
            contracts._sync_related_person_access()
        return contracts

    @api.model
    def _normalize_import_identity_text(self, value):
        # 源编号/名称的匹配只规整大小写与空白，不改写保存的原始合同事实。
        return " ".join(str(value or "").strip().casefold().split())

    @api.model
    def _make_import_identity_key(self, vals, company_id):
        import hashlib

        source_number = self._normalize_import_identity_text(vals.get("original_contract_number"))
        if source_number:
            identity = "number:%s" % source_number
        else:
            partner = self.env["res.partner"].browse(vals.get("partner_id")).exists() if vals.get("partner_id") else False
            counterparty = partner.commercial_partner_id.id if partner else self._normalize_import_identity_text(vals.get("partner_name"))
            name = self._normalize_import_identity_text(vals.get("name"))
            signature_date = vals.get("signature_date") or ""
            if not counterparty or not name or not signature_date:
                return False
            identity = "exact:%s:%s:%s:%s" % (company_id, counterparty, name, signature_date)
        return hashlib.sha256(identity.encode("utf-8")).hexdigest()

    @api.model
    def _check_import_duplicate(self, vals, company_id):
        # SRS 两级疑似重复规则先人工可见；并发导入再由 import_identity_key 唯一约束兜底。
        contracts = self.with_context(active_test=False).search([("company_id", "=", company_id)])
        source_number = self._normalize_import_identity_text(vals.get("original_contract_number"))
        name = self._normalize_import_identity_text(vals.get("name"))
        signature_date = vals.get("signature_date") or False
        partner = self.env["res.partner"].browse(vals.get("partner_id")).exists() if vals.get("partner_id") else False
        counterparty = partner.commercial_partner_id.id if partner else self._normalize_import_identity_text(vals.get("partner_name"))
        for contract in contracts:
            existing_number = self._normalize_import_identity_text(contract.original_contract_number)
            if source_number and existing_number == source_number:
                raise ValidationError(self.env._("A contract with this original number already exists in the company; review the row before importing."))
            if source_number or existing_number or not (name and signature_date and counterparty):
                continue
            existing_partner = contract.partner_id.commercial_partner_id.id if contract.partner_id else self._normalize_import_identity_text(contract.partner_name)
            if (
                contract.signature_date == signature_date
                and self._normalize_import_identity_text(contract.name) == name
                and existing_partner == counterparty
            ):
                raise ValidationError(self.env._("A contract with the same company, counterparty, name, and signing date already exists."))

    def _get_registration_missing_fields(self, proposed_vals=None):
        """Validate seven registration facts using current or proposed ORM values."""
        self.ensure_one()
        proposed_vals = proposed_vals or {}
        labels = {
            "name": "Contract Name",
            "category_id": "Category",
            "company_id": "Company",
            "partner_name": "Counterparty Name",
            "owner_id": "Contract Owner",
            "currency_id": "Currency",
            "signature_status_id": "Signature Status",
        }
        missing = []
        for field_name in self._REGISTRATION_REQUIRED_FIELDS:
            field = self._fields[field_name]
            raw_value = proposed_vals.get(field_name, self[field_name])
            if field.type == "many2one":
                if hasattr(raw_value, "_name"):
                    value = raw_value
                else:
                    value = self.env[field.comodel_name].browse(raw_value).exists() if raw_value else False
            else:
                value = raw_value
            is_missing = not value
            if field_name in ("name", "partner_name"):
                is_missing = not str(value or "").strip()
            elif field_name == "category_id" and value:
                is_missing = not value.active
            elif field_name == "currency_id" and value:
                is_missing = not value.active
            elif field_name == "owner_id" and value:
                is_missing = (
                    not value.active
                    or self.company_id.id not in value.company_ids.ids
                    or not bool(
                        value.groups_id & self.env.ref("wd_contract.group_contract_admin")
                        or value.groups_id & self.env.ref("wd_contract.group_contract_owner")
                    )
                )
            elif field_name == "signature_status_id" and value:
                is_missing = not value.active or value.dimension != "signature"
            if is_missing:
                missing.append(self.env._(labels[field_name]))
        return missing

    def register(self):
        """Register a complete draft; registration and its single follow-up are atomic."""
        self.ensure_one()
        self.check_access("write")
        if not (
            self.env.user.has_group("wd_contract.group_contract_admin")
            or (
                self.env.user.has_group("wd_contract.group_contract_owner")
                and self.owner_id == self.env.user
            )
        ):
            raise AccessError(self.env._("Only the assigned contract owner or a contract administrator may register."))
        if self.registration_state == "registered":
            return True
        missing = self._get_registration_missing_fields()
        if missing:
            raise ValidationError(
                self.env._("Complete these required fields before registration: %s", ", ".join(missing))
            )
        self.with_context(_wd_contract_registration_capability=_REGISTRATION_CAPABILITY).write(
            {"registration_state": "registered"}
        )
        # 用带作者与时间的 Chatter 事件明确留痕，避免登记审计依赖客户端 tracking 汇总时机。
        self.message_post(body=self.env._("Contract archive registered."), subtype_xmlid="mail.mt_note")
        self._sync_archive_completion_activity(create_if_missing=True)
        return True

    def _get_archive_completeness_missing(self):
        """Return date/attachment gaps without inferring any contract facts."""
        self.ensure_one()
        missing = []
        date_labels = {
            "signature_date": "Signing date",
            "effective_date": "Effective date",
            "original_start_date": "Original start date",
            "original_end_date": "Original end date",
            "main_end_date": "Main end date",
        }
        for field_name, label in date_labels.items():
            if not self[field_name]:
                missing.append(self.env._(label))
        attachments = self.message_ids.mapped("attachment_ids")
        if not attachments:
            attachments = self.env["ir.attachment"].search(
                [("res_model", "=", self._name), ("res_id", "=", self.id)], limit=1
            )
        if not attachments:
            # 正式档案文件存于 wd.contract.document.file_data，不挂在合同本身的 chatter 附件关系上。
            # 该模型创建时已强制要求文件内容；只检查当前用户可读的档案记录，不读取文件字节或使用 sudo。
            attachments = self.env["wd.contract.document"].search(
                [("contract_id", "=", self.id)], limit=1
            )
        if not attachments:
            missing.append(self.env._("Contract attachment"))
        return missing

    def _find_archive_completion_activities(self):
        self.ensure_one()
        model = self.env["ir.model"]._get(self._name)
        activity_type = self.env.ref("mail.mail_activity_data_todo")
        return self.env["mail.activity"].search(
            [
                ("res_model_id", "=", model.id),
                ("res_id", "=", self.id),
                ("activity_type_id", "=", activity_type.id),
                ("summary", "in", list(_ARCHIVE_ACTIVITY_SUMMARIES)),
            ],
            order="id",
        )

    def _sync_archive_completion_activity(self, create_if_missing=False):
        """Keep one open activity for missing facts; its completion feedback is the history."""
        activity_model = self.env["mail.activity"]
        model = self.env["ir.model"]._get(self._name)
        activity_type = self.env.ref("mail.mail_activity_data_todo")
        for contract in self:
            if contract.registration_state != "registered":
                continue
            missing = contract._get_archive_completeness_missing()
            activities = contract._find_archive_completion_activities()
            activity = activities[:1]
            if len(activities) > 1:
                # 兼容历史重复数据：保留最早的一条，其余以活动反馈方式留痕后完成。
                (activities - activity).action_feedback(
                    feedback=self.env._("Duplicate archive follow-ups were consolidated into the existing activity.")
                )
            labels = "<li>%s</li>" % "</li><li>".join(html_escape(item) for item in missing)
            note = (
                "<p>%s</p><ul>%s</ul>"
                % (
                    html_escape(self.env._("Verify the following archive information, or complete this activity with a note when an item is not applicable.")),
                    labels,
                )
            ) if missing else html_escape(self.env._("No archive information is currently missing. Complete this activity to confirm the review."))
            if activity:
                activity.write({"note": note, "user_id": contract.owner_id.id})
            elif missing and create_if_missing:
                activity_model.create(
                    {
                        "activity_type_id": activity_type.id,
                        "res_model_id": model.id,
                        "res_id": contract.id,
                        "user_id": contract.owner_id.id,
                        "summary": self.env._(_ARCHIVE_ACTIVITY_SUMMARIES[0]),
                        "date_deadline": fields.Date.context_today(self),
                        "note": note,
                    }
                )
        return True

    def change_owner(self, new_owner_id):
        """Transfer ownership with server validation and reassign the existing open follow-up."""
        self.ensure_one()
        self.check_access("write")
        is_admin = self.env.user.has_group("wd_contract.group_contract_admin")
        is_current_owner = (
            self.env.user.has_group("wd_contract.group_contract_owner") and self.owner_id == self.env.user
        )
        if not (is_admin or is_current_owner):
            raise AccessError(self.env._("Only the assigned contract owner or a contract administrator may transfer ownership."))
        target = self.env["res.users"].browse(new_owner_id).exists()
        valid_target = bool(
            target
            and target.active
            and self.company_id.id in target.company_ids.ids
            and (
                target.groups_id & self.env.ref("wd_contract.group_contract_owner")
                or target.groups_id & self.env.ref("wd_contract.group_contract_admin")
            )
        )
        if not valid_target:
            raise ValidationError(self.env._("The new owner must be active, have a contract business role, and access this company."))
        old_owner = self.owner_id
        if target == old_owner:
            return True
        # 与预警 Cron 共享合同级 ORM 串行点，避免交接与提醒派发同时改写待办。
        self._acquire_lifecycle_lock()
        # 在负责人仍有授权能力时预先同步新旧负责人及其他职责人员的只读访问。
        self._sync_related_person_access(prospective_owner_id=target.id)
        # 该校验继续覆盖历史主责任字段；上面的受控关系共享使仍承担责任的旧负责人不会失去读取权。
        self.env["wd.contract.risk"]._check_owner_transfer_preserves_risk_read(self, old_owner)
        # 在旧负责人仍有合同写权时转交同一 warning Activity；不新建重复待办。
        self.env["wd.contract.warning"]._transfer_open_activities(self, target)
        activities = self._find_archive_completion_activities()
        if activities:
            # 先在原负责人仍可访问合同期间交接活动，兼容 mail.activity 的订阅回调权限检查。
            activities[:1].write({"user_id": target.id})
            (activities[1:]).action_feedback(
                feedback=self.env._("Duplicate archive follow-ups were consolidated during owner transfer.")
            )
            self.message_post(
                body=self.env._("The open archive completion activity was reassigned from %s to %s.",
                                html_escape(old_owner.name), html_escape(target.name)),
                subtype_xmlid="mail.mt_note",
            )
        self.with_context(_wd_contract_owner_transfer_capability=_OWNER_TRANSFER_CAPABILITY).write(
            {"owner_id": target.id}
        )
        return True

    def action_open_owner_transfer(self):
        """Open the transient owner chooser after checking access on the target contract."""
        self.ensure_one()
        self.check_access("write")
        allowed_actor = self.env.user.has_group("wd_contract.group_contract_admin") or (
            self.env.user.has_group("wd_contract.group_contract_owner") and self.owner_id == self.env.user
        )
        if not allowed_actor:
            raise AccessError(self.env._("Only the assigned contract owner or a contract administrator may transfer ownership."))
        return {
            "type": "ir.actions.act_window",
            "name": self.env._("Transfer Contract Owner"),
            "res_model": "wd.contract.owner.transfer.wizard",
            "view_mode": "form",
            "target": "new",
            "context": {"default_contract_id": self.id},
        }

    def write(self, vals):
        # 普通 ORM/RPC 不得改变编号/公司/负责人或登记状态；已登记档案持续校验七项必填。
        protected_fields = {
            "code", "company_id", "owner_id", "signature_status_id", "validity_status_id",
            "fulfillment_status_id", "current_start_date", "actual_termination_date", "lifecycle_revision",
            "import_batch_id", "import_row_key", "import_identity_key",
        }
        registration_capability = self.env.context.get("_wd_contract_registration_capability") is _REGISTRATION_CAPABILITY
        owner_transfer_capability = self.env.context.get("_wd_contract_owner_transfer_capability") is _OWNER_TRANSFER_CAPABILITY
        lifecycle_capability = self.env.context.get("_wd_contract_lifecycle_capability") is _LIFECYCLE_CAPABILITY
        if self.env.user.has_group("wd_contract.group_contract_lifecycle_service") and not lifecycle_capability:
            raise AccessError(self.env._("The lifecycle service user may only perform scheduled lifecycle updates."))
        if "registration_state" in vals and not (
            registration_capability
            and set(vals) == {"registration_state"}
            and vals["registration_state"] == "registered"
            and all(record.registration_state == "draft" for record in self)
        ):
            raise AccessError(self.env._("Use the controlled registration action to change archive status."))
        if protected_fields & set(vals) and not (
            owner_transfer_capability and set(vals) == {"owner_id"}
        ) and not lifecycle_capability:
            raise AccessError(self.env._("Protected contract and lifecycle fields require a controlled operation."))
        warning_lock_fields = {
            "main_end_date", "renewal_notice_deadline", "warning_advance_days", "alert_recipient_ids",
            "validity_status_id", "registration_state", "active",
        }
        if warning_lock_fields & set(vals) and not lifecycle_capability and not owner_transfer_capability:
            # 预警来源日期、收件权限及生命周期变更与定时计算共享同一 ORM 行串行点。
            for contract in self.sorted("id"):
                contract._acquire_lifecycle_lock()
            self.invalidate_recordset(["lifecycle_revision", "current_start_date", "main_end_date"])
        watched_warning_fields = {
            "main_end_date", "validity_status_id", "renewal_notice_deadline", "warning_advance_days",
            "alert_recipient_ids", "active", "registration_state", "owner_id",
        }
        # 仅递增并发锁版本号不会改动档案必填项，也不应要求 Cron 用户读取负责人权限细节。
        lock_only_write = lifecycle_capability and set(vals) == {"lifecycle_revision"}
        if not lock_only_write:
            for record in self.filtered(lambda item: item.registration_state == "registered"):
                missing = record._get_registration_missing_fields(vals)
                if missing:
                    raise ValidationError(
                        self.env._("Registered contracts must retain all seven required fields: %s", ", ".join(missing))
                    )
        if vals.get("active") is False:
            # Odoo 18 邮件活动 mixin 的 write 会 sudo 删除所有活动；这里只绕过该破坏性副作用。
            # 其余字段仍走完整继承链，active 则由 ACL/记录规则保护的基础 ORM write 保存。
            other_values = {key: value for key, value in vals.items() if key != "active"}
            if other_values:
                super().write(other_values)
            result = super(MailActivityMixin, self).write({"active": False})
        else:
            result = super().write(vals)
        if "alert_recipient_ids" in vals and not owner_transfer_capability:
            # 预警接收人是合同相关人；其查看授权与配置在同一事务中增删并留审计。
            self._sync_related_person_access()
        if watched_warning_fields & set(vals) and not owner_transfer_capability:
            # 日期、权限接收人及生命周期事实变化后，基于同一事项行同步未完成提醒与待办。
            self.env["wd.contract.warning"]._sync_warning_dates(self)
        if not owner_transfer_capability and self._ARCHIVE_COMPLETENESS_FIELDS & set(vals):
            self.filtered(lambda item: item.registration_state == "registered")._sync_archive_completion_activity(
                create_if_missing=True
            )
        return result

    def unlink(self):
        # 合同档案及全局编号按基线保留，业务角色只能归档或作废。
        self.check_access("unlink")
        raise UserError(self.env._("Contract records cannot be deleted."))

    def toggle_active(self):
        """Preserve Odoo archive semantics without the mail mixin's activity deletion."""
        # MailActivityMixin.toggle_active 会删除记录上的所有待办；合同归档要求保留活动历史。
        # 直接对 active 做权限受控的 ORM write，仍由本模型 ACL、记录规则和 write 校验兜底。
        self.check_access("write")
        to_archive = self.filtered("active")
        if to_archive:
            to_archive.write({"active": False})
        to_restore = self - to_archive
        if to_restore:
            to_restore.write({"active": True})
        return True
