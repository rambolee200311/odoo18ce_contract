import logging
import uuid
from datetime import timedelta

from odoo import api, fields, models
from odoo.exceptions import AccessError, UserError, ValidationError
from odoo.osv import expression


_logger = logging.getLogger(__name__)
_WARNING_SYNC_CAPABILITY = object()
_WARNING_STATE_CAPABILITY = object()
_WARNING_TYPES = {
    "expiry",
    "renewal_notice",
    "known_termination",
    "contract_date",
    "renewal_candidate",
}


class WdContractWarning(models.Model):
    # 一条记录表示一项业务待办，里程碑状态内聚保存，避免每次提醒新增重复待办。
    _name = "wd.contract.warning"
    _description = "Contract Warning Item"
    _inherit = ["mail.thread", "mail.activity.mixin"]
    _check_company_auto = True
    _order = "due_date, id"

    _sql_constraints = [
        (
            "contract_source_key_uniq",
            "unique(contract_id, source_key)",
            "A contract business warning item can only be recorded once.",
        ),
    ]

    contract_id = fields.Many2one(
        "wd.contract", string="Contract", required=True, ondelete="restrict", index=True, check_company=True
    )
    company_id = fields.Many2one(
        "res.company", string="Company", related="contract_id.company_id", store=True, readonly=True, index=True
    )
    source_key = fields.Char(string="Business Item Key", required=True, readonly=True, copy=False, index=True)
    warning_type = fields.Selection(
        [
            ("expiry", "Contract End Date"),
            ("renewal_notice", "Contractual Non-Renewal Notice Deadline"),
            ("known_termination", "Known Termination Date"),
            ("contract_date", "Other Contract Date"),
            ("renewal_candidate", "Renewal Candidate Confirmation"),
        ],
        string="Item Type",
        required=True,
        readonly=True,
        index=True,
        tracking=True,
    )
    title = fields.Char(string="Title", required=True, tracking=True)
    description = fields.Text(string="Details", tracking=True)
    due_date = fields.Date(string="Handling Deadline", required=True, index=True, tracking=True)
    advance_days = fields.Integer(string="Expiry Reminder Lead Days", readonly=True, copy=False)
    state = fields.Selection(
        [("pending", "Pending"), ("done", "Handled"), ("cancelled", "Cancelled")],
        string="State",
        required=True,
        default="pending",
        readonly=True,
        index=True,
        tracking=True,
    )
    outcome = fields.Selection(
        [("action_taken", "Action Taken"), ("no_action", "No Action Required"), ("other", "Other")],
        string="Handling Result",
        tracking=True,
    )
    outcome_note = fields.Text(string="Handling Note", tracking=True)
    cancel_reason = fields.Text(string="Cancellation Reason", tracking=True)
    system_cancel_reason = fields.Selection(
        [
            ("source_changed", "Source Date or Cycle Changed"),
            ("renewal_confirmed", "Renewal Candidate Confirmed"),
            ("contract_terminated", "Contract Terminated"),
            ("contract_voided", "Contract Voided"),
            ("contract_archived", "Contract Archived"),
        ],
        string="System Cancellation Cause",
        readonly=True,
        copy=False,
    )
    system_cancelled = fields.Boolean(string="Cancelled by System", readonly=True, copy=False)
    advance_notified_at = fields.Datetime(string="Advance Reminder Sent At", readonly=True, copy=False)
    due_notified_at = fields.Datetime(string="Deadline Reminder Sent At", readonly=True, copy=False)
    initial_notified_at = fields.Datetime(string="Initial Candidate Reminder Sent At", readonly=True, copy=False)
    followup_notified_at = fields.Datetime(string="Candidate Follow-up Sent At", readonly=True, copy=False)
    last_notification_error = fields.Char(string="Last Notification Error", readonly=True, copy=False)
    handled_by = fields.Many2one("res.users", string="Handled By", readonly=True, copy=False)
    handled_at = fields.Datetime(string="Handled At", readonly=True, copy=False)
    cancelled_by = fields.Many2one("res.users", string="Cancelled By", readonly=True, copy=False)
    cancelled_at = fields.Datetime(string="Cancelled At", readonly=True, copy=False)
    reactivated_by = fields.Many2one("res.users", string="Reactivated By", readonly=True, copy=False)
    reactivated_at = fields.Datetime(string="Reactivated At", readonly=True, copy=False)
    is_overdue = fields.Boolean(string="Overdue", compute="_compute_is_overdue", search="_search_is_overdue")

    @api.depends("state", "due_date", "company_id")
    def _compute_is_overdue(self):
        # 截止日当天仍可处理；次日才形成预警事项逾期。
        for record in self:
            tz_name = record.company_id.partner_id.tz or record.env.user.tz or "UTC"
            today = fields.Date.context_today(record.with_context(tz=tz_name))
            record.is_overdue = bool(record.state == "pending" and record.due_date and record.due_date < today)

    @api.model
    def _search_is_overdue(self, operator, value):
        # 依各公司时区生成查询域，确保列表和工作台共用同一逾期口径。
        overdue_domains = []
        for company in self.env.user.company_ids:
            tz_name = company.partner_id.tz or self.env.user.tz or "UTC"
            today = fields.Date.context_today(self.with_context(tz=tz_name))
            overdue_domains.append(
                ["&", ("company_id", "=", company.id), "&", ("state", "=", "pending"), ("due_date", "<", today)]
            )
        domain = expression.OR(overdue_domains) if overdue_domains else [("id", "=", 0)]
        if operator in ("=", "=="):
            return domain if value else expression.NOT(domain)
        if operator == "!=":
            return expression.NOT(domain) if value else domain
        return [("id", "=", 0)]

    @api.model
    def _is_service_actor(self):
        service_user = self.env.ref("wd_contract.user_contract_lifecycle_service", raise_if_not_found=False)
        return bool(service_user and self.env.uid == service_user.id)

    @api.model
    def _check_contract_write(self, contract):
        contract.check_access("write")
        if self._is_service_actor():
            cron_ids = {
                self.env.ref("wd_contract.ir_cron_contract_expiry", raise_if_not_found=False).id,
                self.env.ref("wd_contract.ir_cron_contract_warnings", raise_if_not_found=False).id,
            }
            if self.env.context.get("cron_id") not in cron_ids:
                raise AccessError(self.env._("The contract service user can only synchronize warnings from its scheduled actions."))
            return
        if not (
            self.env.user.has_group("wd_contract.group_contract_admin")
            or (
                self.env.user.has_group("wd_contract.group_contract_owner")
                and contract.owner_id == self.env.user
            )
        ):
            raise AccessError(self.env._("Warning management requires existing write access to the contract."))
        if contract.company_id not in self.env.user.company_ids:
            raise AccessError(self.env._("You cannot manage warnings outside your allowed companies."))

    @api.model
    def _user_can_read_contract(self, contract, user):
        if not user or not user.active or contract.company_id not in user.company_ids:
            return False
        try:
            contract.with_user(user).with_context(allowed_company_ids=user.company_ids.ids).check_access("read")
        except AccessError:
            return False
        return True

    @api.model
    def _get_authorized_recipients(self, contract):
        # 收件人是拥有现存合同读取权的内部用户；配置字段本身不授予访问权。
        recipients = self.env["res.users"]
        if contract.owner_id and self._user_can_read_contract(contract, contract.owner_id):
            recipients |= contract.owner_id
        for recipient in contract.alert_recipient_ids:
            if self._user_can_read_contract(contract, recipient):
                recipients |= recipient
        if not recipients:
            admin_group = self.env.ref("wd_contract.group_contract_admin")
            candidates = self.env["res.users"].search(
                [
                    ("active", "=", True),
                    ("company_ids", "in", contract.company_id.id),
                    ("groups_id", "in", admin_group.id),
                ]
            )
            recipients = candidates.filtered(lambda user: self._user_can_read_contract(contract, user))
        return recipients

    @api.model
    def _primary_handler(self, contract, recipients):
        if contract.owner_id in recipients:
            return contract.owner_id
        return recipients[:1]

    @api.model
    def _notification_activity_model_id(self):
        return self.env["ir.model"]._get(self._name).id

    def _open_activity(self):
        self.ensure_one()
        todo = self.env.ref("mail.mail_activity_data_todo")
        return self.env["mail.activity"].search(
            [
                ("res_model_id", "=", self._notification_activity_model_id()),
                ("res_id", "=", self.id),
                ("activity_type_id", "=", todo.id),
            ],
            order="id",
        )

    def _sync_single_activity(self, primary_user, create_if_missing=True):
        """同一 warning 只保留一条 Activity；变更负责人时转交，不另建待办。"""
        self.ensure_one()
        activities = self._open_activity()
        activity = activities[:1]
        duplicates = activities - activity
        if duplicates:
            duplicates.action_feedback(
                feedback=self.env._("Duplicate activities were consolidated under the existing warning item.")
            )
        if self.state != "pending" or not primary_user:
            if activity:
                activity.action_feedback(feedback=self.env._("The warning item is no longer pending."))
            return activity
        if activity:
            values = {"date_deadline": self.due_date, "summary": self.title}
            if activity.user_id != primary_user:
                values["user_id"] = primary_user.id
            activity.with_context(mail_activity_quick_update=True).write(values)
            return activity
        if not create_if_missing:
            return self.env["mail.activity"]
        return self.env["mail.activity"].with_context(mail_activity_quick_update=True).create(
            {
                "activity_type_id": self.env.ref("mail.mail_activity_data_todo").id,
                "res_model_id": self._notification_activity_model_id(),
                "res_id": self.id,
                "user_id": primary_user.id,
                "summary": self.title,
                "date_deadline": self.due_date,
                "note": self.description or self.title,
            }
        )

    def _dispatch_milestone(self, marker, recipients):
        self.ensure_one()
        if not recipients:
            message = self.env._("No authorized internal recipient is currently available.")
            _logger.warning("Contract warning %s could not be routed; it remains pending for retry.", self.id)
            self.with_context(_wd_contract_warning_state=_WARNING_STATE_CAPABILITY).write(
                {"last_notification_error": message}
            )
            return False
        primary = self._primary_handler(self.contract_id, recipients)
        self._sync_single_activity(primary)
        # Activity 创建时关闭自动提示，统一由这一条消息通知所有当前有合同读取权的内部收件人。
        self.message_notify(
            partner_ids=recipients.partner_id.ids,
            subject=self.title,
            body=self.description or self.title,
            model_description=self.env._("Contract Warning"),
            notify_author=True,
        )
        timestamp = fields.Datetime.now()
        self.with_context(_wd_contract_warning_state=_WARNING_STATE_CAPABILITY).write(
            {marker: timestamp, "last_notification_error": False}
        )
        return True

    def _notify_thread(self, message, msg_vals=False, **kwargs):
        """仅向仍可读合同的内部用户发送 Odoo Inbox 通知，不触发邮件或 Web Push。"""
        # Odoo Mail 默认遵循用户 Email/Inbox 偏好；本模块明确限定为站内收件箱，且每次重查父合同权限。
        self = self._fallback_lang()
        if not self:
            return []
        self.ensure_one()
        recipients_data = self._notify_get_recipients(message, msg_vals or {}, **kwargs)
        authorized_ids = set(self._get_authorized_recipients(self.contract_id).ids)
        inbox_recipients = [
            dict(recipient, notif="inbox")
            for recipient in recipients_data
            if recipient.get("uid") in authorized_ids and recipient.get("type") == "user" and not recipient.get("share")
        ]
        if not inbox_recipients:
            return []
        # 复用 Odoo 18 Mail 的原生 Inbox 投递路径；不调用邮件和 Web Push 通知分支。
        self._notify_thread_by_inbox(message, inbox_recipients, msg_vals=msg_vals, **kwargs)
        return inbox_recipients

    def _process_notifications(self, today=None):
        today = today or fields.Date.context_today(self)
        for warning in self:
            if warning.state != "pending":
                continue
            contract = warning.contract_id
            recipients = warning._get_authorized_recipients(contract)
            if warning.warning_type == "expiry":
                advance_days = max(warning.advance_days or 0, 0)
                advance_date = warning.due_date - timedelta(days=advance_days)
                if (
                    today >= advance_date
                    and today < warning.due_date
                    and not warning.advance_notified_at
                ):
                    warning._dispatch_milestone("advance_notified_at", recipients)
                if today >= warning.due_date and not warning.due_notified_at:
                    warning._dispatch_milestone("due_notified_at", recipients)
            elif warning.warning_type == "renewal_candidate":
                if not warning.initial_notified_at:
                    warning._dispatch_milestone("initial_notified_at", recipients)
                elif (
                    warning.due_date <= today
                    and fields.Date.to_date(warning.initial_notified_at) < today
                    and not warning.followup_notified_at
                ):
                    warning._dispatch_milestone("followup_notified_at", recipients)
            elif today >= warning.due_date and not warning.due_notified_at:
                # 合同通知截止/其他日期事项不套用期限提醒提前日。
                warning._dispatch_milestone("due_notified_at", recipients)

    @api.model
    def _expected_service_cron(self):
        return self.env.ref("wd_contract.ir_cron_contract_warnings", raise_if_not_found=False)

    @api.model
    def _check_scheduled_actor(self):
        service_user = self.env.ref("wd_contract.user_contract_lifecycle_service", raise_if_not_found=False)
        cron = self._expected_service_cron()
        if not service_user or self.env.uid != service_user.id:
            raise AccessError(self.env._("Warning calculation must run as the configured contract service user."))
        # Cron 的 user_id 由受控 ORM 配置在执行前绑定为本服务账号；运行时不读取需 Settings 权限的 ir.cron。
        if not cron or self.env.context.get("cron_id") != cron.id:
            raise AccessError(self.env._("Warning calculation must run from the configured scheduled action."))
        if not self.env.user.has_group("wd_contract.group_contract_lifecycle_service"):
            raise AccessError(self.env._("The scheduled user lacks the minimum contract service role."))

    @api.model
    def _effective_advance_days(self, contract):
        # Odoo Integer 的空值读为 0；零/空沿用分类或系统默认，正数才覆盖。
        if contract.warning_advance_days:
            return contract.warning_advance_days
        if contract.category_id:
            return contract.category_id._get_effective_warning_days()
        return 30

    @api.model
    def _company_today(self, contract):
        tz_name = contract.company_id.partner_id.tz or self.env.user.tz or "UTC"
        return fields.Date.context_today(contract.with_context(tz=tz_name))

    @api.model
    def _cancel_warning(self, warning, reason_key, reason_text):
        if warning.state != "pending":
            return
        values = {
            "state": "cancelled",
            "system_cancelled": True,
            "system_cancel_reason": reason_key,
            "cancel_reason": reason_text,
            "cancelled_by": self.env.user.id,
            "cancelled_at": fields.Datetime.now(),
            "last_notification_error": False,
        }
        warning.with_context(_wd_contract_warning_state=_WARNING_STATE_CAPABILITY).write(values)
        warning._sync_single_activity(False, create_if_missing=False)

    @api.model
    def _reactivate_archived_warning(self, warning):
        if warning.state != "cancelled" or not warning.system_cancelled:
            return False
        if warning.system_cancel_reason not in ("contract_archived", "source_changed"):
            return False
        warning.with_context(_wd_contract_warning_state=_WARNING_STATE_CAPABILITY).write(
            {
                "state": "pending",
                "system_cancelled": False,
                # 保留此前归档取消的原因和操作者/时间；Chatter 另记录本次恢复。
                "reactivated_by": self.env.uid,
                "reactivated_at": fields.Datetime.now(),
            }
        )
        recipients = warning._get_authorized_recipients(warning.contract_id)
        warning._sync_single_activity(warning._primary_handler(warning.contract_id, recipients))
        warning.message_post(
            body=self.env._("This warning item was restored because its contract was restored from archive."),
            subtype_xmlid="mail.mt_note",
        )
        return True

    @api.model
    def _ensure_system_warning(self, contract, source_key, warning_type, title, due_date, advance_days=0):
        warning = self.search(
            [("contract_id", "=", contract.id), ("source_key", "=", source_key)], limit=1
        )
        if warning and warning.state == "cancelled":
            self._reactivate_archived_warning(warning)
        if warning and warning.state == "cancelled":
            return warning
        values = {
            "contract_id": contract.id,
            "source_key": source_key,
            "warning_type": warning_type,
            "title": title,
            "due_date": due_date,
            "advance_days": advance_days,
        }
        if warning:
            if warning.state == "pending":
                # 恢复归档时日期事实可能未变；不对已提醒事项重复写同值，以保留里程碑审计。
                changed_values = {
                    field_name: value
                    for field_name, value in {"title": title, "due_date": due_date, "advance_days": advance_days}.items()
                    if warning[field_name] != value
                }
                if changed_values:
                    warning.with_context(_wd_contract_warning_state=_WARNING_STATE_CAPABILITY).write(changed_values)
                recipients = warning._get_authorized_recipients(contract)
                warning._sync_single_activity(warning._primary_handler(contract, recipients))
            return warning
        warning = self.with_context(_wd_contract_warning_sync=_WARNING_SYNC_CAPABILITY).create(values)
        recipients = warning._get_authorized_recipients(contract)
        if recipients:
            warning._sync_single_activity(warning._primary_handler(contract, recipients))
        else:
            warning.with_context(_wd_contract_warning_state=_WARNING_STATE_CAPABILITY).write(
                {"last_notification_error": self.env._("No authorized internal recipient is currently available.")}
            )
        return warning

    @api.model
    def _desired_system_items(self, contract):
        desired = {}
        terminal = contract.validity_status_id.semantic_key in ("terminated", "voided")
        if not contract.active or contract.registration_state != "registered" or terminal:
            return desired
        # 到期事项基于已确认的当前主终止日；expired 仍保留事项以供负责人处理。
        if contract.main_end_date and contract.validity_status_id.semantic_key in ("valid", "expired"):
            source_key = "expiry:%s" % fields.Date.to_string(contract.main_end_date)
            desired[source_key] = {
                "warning_type": "expiry",
                "title": self.env._("Contract end date requires attention"),
                "due_date": contract.main_end_date,
                "advance_days": self._effective_advance_days(contract),
            }
        if contract.renewal_notice_deadline:
            source_key = "renewal-notice:%s" % fields.Date.to_string(contract.renewal_notice_deadline)
            desired[source_key] = {
                "warning_type": "renewal_notice",
                "title": self.env._("Contractual non-renewal notice deadline"),
                "due_date": contract.renewal_notice_deadline,
                "advance_days": 0,
            }
        candidates = self.env["wd.contract.renewal"].search(
            [("contract_id", "=", contract.id), ("state", "=", "candidate")]
        )
        for candidate in candidates.filtered(lambda item: not item.is_stale):
            # 候选刷新仍是同一业务事项；稳定使用候选 ID，日期变化只更新原 warning。
            source_key = "renewal-candidate:%s" % candidate.id
            due_datetime = fields.Datetime.to_datetime(candidate.requested_at) + timedelta(days=7)
            due_date = fields.Date.to_date(due_datetime)
            desired[source_key] = {
                "warning_type": "renewal_candidate",
                "title": self.env._("Renewal period confirmation required"),
                "due_date": due_date,
                "advance_days": 0,
            }
        return desired

    @api.model
    def _sync_contract_warnings(self, contracts):
        """按当前合同事实复用/生成单事项记录，并以系统取消替代物理清理。"""
        for contract in contracts.sorted("id"):
            self._check_contract_write(contract)
            desired = self._desired_system_items(contract)
            if contract.active and contract.registration_state == "registered" and contract.validity_status_id.semantic_key not in ("terminated", "voided"):
                archived_or_revised = self.search(
                    [
                        ("contract_id", "=", contract.id), ("state", "=", "cancelled"),
                        ("system_cancelled", "=", True), ("system_cancel_reason", "in", ("contract_archived", "source_changed")),
                    ]
                )
                for warning in archived_or_revised:
                    if warning.source_key in desired or warning.warning_type in ("known_termination", "contract_date"):
                        self._reactivate_archived_warning(warning)
            existing = self.search([("contract_id", "=", contract.id), ("state", "=", "pending")])
            candidates = self.env["wd.contract.renewal"].search([("contract_id", "=", contract.id)])
            for warning in existing:
                if warning.warning_type in ("expiry", "renewal_notice", "renewal_candidate"):
                    if warning.source_key not in desired:
                        candidate_id = int(warning.source_key.split(":")[1]) if warning.warning_type == "renewal_candidate" else False
                        candidate = candidates.filtered(lambda item: item.id == candidate_id) if candidate_id else candidates
                        reason_key = "renewal_confirmed" if candidate and any(item.state == "confirmed" for item in candidate) else "source_changed"
                        if not contract.active:
                            reason_key = "contract_archived"
                        elif contract.validity_status_id.semantic_key == "voided":
                            reason_key = "contract_voided"
                        elif contract.validity_status_id.semantic_key == "terminated":
                            reason_key = "contract_terminated"
                        if reason_key == "renewal_confirmed":
                            # 确认候选后关闭的是候选提醒，不关闭也不改变合同履约风险。
                            warning.with_context(_wd_contract_warning_state=_WARNING_STATE_CAPABILITY).write(
                                {
                                    "state": "done",
                                    "outcome": "action_taken",
                                    "outcome_note": self.env._("The renewal period was confirmed by an authorized user."),
                                    "handled_by": self.env.uid,
                                    "handled_at": fields.Datetime.now(),
                                }
                            )
                            warning._sync_single_activity(False, create_if_missing=False)
                        else:
                            self._cancel_warning(
                                warning,
                                reason_key,
                                self.env._("The source contract date, cycle, or lifecycle fact changed; this reminder is retained as history."),
                            )
            if not contract.active or contract.registration_state != "registered":
                # 归档时手工日期事项也暂停；恢复时复用原记录，不重开用户终结的事项。
                for warning in existing.filtered(lambda item: item.state == "pending"):
                    self._cancel_warning(
                        warning,
                        "contract_archived",
                        self.env._("The contract was archived; the open reminder is retained for history."),
                    )
                continue
            if contract.validity_status_id.semantic_key in ("terminated", "voided"):
                for warning in existing.filtered(lambda item: item.state == "pending"):
                    key = "contract_voided" if contract.validity_status_id.semantic_key == "voided" else "contract_terminated"
                    self._cancel_warning(
                        warning,
                        key,
                        self.env._("The contract was voided or terminated; the open reminder is retained for history."),
                    )
                continue
            for source_key, item in desired.items():
                self._ensure_system_warning(contract, source_key, **item)
            pending = self.search([("contract_id", "=", contract.id), ("state", "=", "pending")])
            for warning in pending:
                recipients = warning._get_authorized_recipients(contract)
                warning._sync_single_activity(warning._primary_handler(contract, recipients))

    @api.model
    def _sync_warning_dates(self, contracts):
        """由合同受控写入入口调用；不改变合同或风险的业务状态。"""
        return self._sync_contract_warnings(contracts)

    @api.model
    def _transfer_open_activities(self, contract, new_owner):
        """在原负责人仍有写权时把已有待办转交给新的合同负责人。"""
        self._check_contract_write(contract)
        warnings = self.search([("contract_id", "=", contract.id), ("state", "=", "pending")])
        for warning in warnings:
            warning._sync_single_activity(new_owner)

    @api.model
    def _cron_process_warnings(self):
        self._check_scheduled_actor()
        contracts = self.env["wd.contract"].with_context(active_test=False).search(
            [
                ("registration_state", "=", "registered"),
                ("company_id", "in", self.env.user.company_ids.ids),
            ],
            order="id",
        )
        for contract in contracts:
            # 复用 CC-03 的 ORM 行串行点，避免日期/续约并发造成同一事项多建。
            contract._acquire_lifecycle_lock()
            self._sync_contract_warnings(contract)
            pending = self.search([("contract_id", "=", contract.id), ("state", "=", "pending")])
            pending._process_notifications(today=self._company_today(contract))

    @api.model_create_multi
    def create(self, vals_list):
        self.check_access("create")
        system_sync = self.env.context.get("_wd_contract_warning_sync") is _WARNING_SYNC_CAPABILITY
        prepared = []
        for incoming in vals_list:
            vals = dict(incoming)
            protected = {
                "company_id", "source_key", "state", "advance_notified_at", "due_notified_at",
                "initial_notified_at", "followup_notified_at", "handled_by", "handled_at",
                "cancelled_by", "cancelled_at", "reactivated_by", "reactivated_at",
                "system_cancelled", "system_cancel_reason",
            }
            if protected & set(vals) and not system_sync:
                raise AccessError(self.env._("Warning system and audit fields are managed by controlled operations."))
            contract = self.env["wd.contract"].browse(vals.get("contract_id")).exists()
            if not contract:
                raise ValidationError(self.env._("A contract is required for each warning item."))
            self._check_contract_write(contract)
            warning_type = vals.get("warning_type")
            if not system_sync and warning_type not in ("known_termination", "contract_date"):
                raise AccessError(self.env._("System warning types are created from verified contract facts."))
            if warning_type not in _WARNING_TYPES:
                raise ValidationError(self.env._("Select a supported contract warning type."))
            if not contract.active or contract.registration_state != "registered":
                raise ValidationError(self.env._("Warnings can only be created for active registered contracts."))
            if contract.validity_status_id.semantic_key in ("terminated", "voided"):
                raise ValidationError(self.env._("Warnings cannot be created for terminated or voided contracts."))
            if system_sync:
                vals["source_key"] = vals["source_key"]
            else:
                vals["source_key"] = "manual:%s" % uuid.uuid4().hex
                vals["advance_days"] = 0
            vals["state"] = "pending"
            prepared.append(vals)
        records = super().create(prepared)
        for warning in records:
            recipients = warning._get_authorized_recipients(warning.contract_id)
            if recipients:
                warning._sync_single_activity(warning._primary_handler(warning.contract_id, recipients))
            else:
                _logger.warning("Contract warning %s has no authorized recipient; it remains visible to administrators.", warning.id)
        return records

    def write(self, vals):
        self.check_access("write")
        state_capability = self.env.context.get("_wd_contract_warning_state") is _WARNING_STATE_CAPABILITY
        protected = {
            "contract_id", "company_id", "source_key", "warning_type", "state", "advance_days",
            "advance_notified_at", "due_notified_at", "initial_notified_at", "followup_notified_at",
            "system_cancel_reason", "system_cancelled", "handled_by", "handled_at", "cancelled_by", "cancelled_at",
            "reactivated_by", "reactivated_at", "last_notification_error",
        }
        if protected & set(vals) and not state_capability:
            raise AccessError(self.env._("Warning business identity, state and notification history require controlled services."))
        for warning in self:
            self._check_contract_write(warning.contract_id)
            if warning.state != "pending" and not state_capability:
                raise UserError(self.env._("A completed or cancelled warning cannot be edited."))
            if warning.source_key and not warning.source_key.startswith("manual:") and "due_date" in vals and not state_capability:
                raise AccessError(self.env._("System warning dates follow verified contract facts and cannot be edited directly."))
            if "due_date" in vals and any(
                warning[field_name]
                for field_name in ("advance_notified_at", "due_notified_at", "initial_notified_at", "followup_notified_at")
            ):
                raise UserError(self.env._("A notified warning date cannot be changed; cancel it and create a new verified date item."))
        result = super().write(vals)
        if {"title", "description", "due_date"} & set(vals):
            for warning in self.filtered(lambda record: record.state == "pending"):
                recipients = warning._get_authorized_recipients(warning.contract_id)
                warning._sync_single_activity(warning._primary_handler(warning.contract_id, recipients))
        return result

    def unlink(self):
        self.check_access("unlink")
        raise UserError(self.env._("Contract warning history cannot be deleted."))

    def action_handle(self, outcome, note=""):
        self.ensure_one()
        self.check_access("write")
        self._check_contract_write(self.contract_id)
        if self.state != "pending":
            raise UserError(self.env._("Only pending warning items can be handled."))
        if outcome not in ("action_taken", "no_action", "other"):
            raise ValidationError(self.env._("Choose a handling result."))
        note = (note or "").strip()
        if outcome == "other" and not note:
            raise ValidationError(self.env._("Add a note when the handling result is Other."))
        self.with_context(_wd_contract_warning_state=_WARNING_STATE_CAPABILITY).write(
            {
                "state": "done",
                "outcome": outcome,
                "outcome_note": note,
                "handled_by": self.env.user.id,
                "handled_at": fields.Datetime.now(),
                "last_notification_error": False,
            }
        )
        self._sync_single_activity(False, create_if_missing=False)
        self.message_post(
            body=self.env._("Warning item handled: %s", self.outcome_note or self.outcome),
            subtype_xmlid="mail.mt_note",
        )
        return True

    def action_handle_from_form(self):
        # 表单先保存处理结果草稿，再由受控按钮写入处理人、时间及最终状态。
        self.ensure_one()
        return self.action_handle(self.outcome, self.outcome_note)

    def action_cancel(self, reason):
        self.ensure_one()
        self.check_access("write")
        self._check_contract_write(self.contract_id)
        if self.state != "pending":
            raise UserError(self.env._("Only pending warning items can be cancelled."))
        reason = (reason or "").strip()
        if not reason:
            raise ValidationError(self.env._("A cancellation reason is required."))
        self.with_context(_wd_contract_warning_state=_WARNING_STATE_CAPABILITY).write(
            {
                "state": "cancelled",
                "cancel_reason": reason,
                "system_cancelled": False,
                "system_cancel_reason": False,
                "cancelled_by": self.env.user.id,
                "cancelled_at": fields.Datetime.now(),
            }
        )
        self._sync_single_activity(False, create_if_missing=False)
        self.message_post(body=self.env._("Warning item cancelled: %s", reason), subtype_xmlid="mail.mt_note")
        return True

    def action_cancel_from_form(self):
        # 取消原因可预先填写，但只有此受控按钮才能结束业务事项。
        self.ensure_one()
        return self.action_cancel(self.cancel_reason)
