from datetime import timedelta

from dateutil.relativedelta import relativedelta

from odoo import api, fields, models
from odoo.exceptions import AccessError, UserError, ValidationError

from .contract import _LIFECYCLE_CAPABILITY


# 以下 capability 只在本进程的受控服务中传递，客户端上下文无法伪造对象身份。
_RENEWAL_CREATE_CAPABILITY = object()
_RENEWAL_CONFIRM_CAPABILITY = object()
_CHANGE_CREATE_CAPABILITY = object()
_CONTRACT_LIFECYCLE_CRON = object()


class WdContractRenewal(models.Model):
    _name = "wd.contract.renewal"
    _description = "Contract Renewal"
    _order = "source_end_date desc, id desc"
    _check_company_auto = True

    _sql_constraints = [
        (
            "contract_source_period_uniq",
            "unique(contract_id, source_end_date)",
            "Only one renewal candidate or history is allowed for a source period.",
        ),
    ]

    contract_id = fields.Many2one("wd.contract", required=True, ondelete="restrict", index=True, check_company=True)
    company_id = fields.Many2one(related="contract_id.company_id", store=True, readonly=True, index=True)
    state = fields.Selection(
        [("candidate", "Candidate"), ("confirmed", "Confirmed")],
        default="candidate",
        required=True,
        readonly=True,
        index=True,
    )
    source_start_date = fields.Date(string="Source Period Start")
    source_end_date = fields.Date(string="Source Period End", required=True, index=True)
    interval_snapshot = fields.Integer(string="Renewal Interval", required=True)
    unit_snapshot = fields.Char(string="Renewal Unit", required=True)
    candidate_start_date = fields.Date(string="Candidate Start", required=True)
    candidate_end_date = fields.Date(string="Candidate End", required=True)
    confirmed_start_date = fields.Date(string="Confirmed Period Start", readonly=True)
    confirmed_end_date = fields.Date(string="Confirmed Period End", readonly=True)
    requested_by = fields.Many2one("res.users", required=True, default=lambda self: self.env.user, readonly=True)
    requested_at = fields.Datetime(required=True, default=fields.Datetime.now, readonly=True)
    confirmed_by = fields.Many2one("res.users", readonly=True)
    confirmed_at = fields.Datetime(readonly=True)
    confirmation_note = fields.Text(readonly=True)
    is_stale = fields.Boolean(compute="_compute_is_stale")

    @api.depends(
        "state", "source_start_date", "source_end_date", "interval_snapshot", "unit_snapshot",
        "contract_id.current_start_date", "contract_id.main_end_date", "contract_id.renewal_interval",
        "contract_id.renewal_unit",
    )
    def _compute_is_stale(self):
        for record in self:
            contract = record.contract_id
            record.is_stale = bool(
                record.state != "candidate"
                or record.source_start_date != contract.current_start_date
                or record.source_end_date != contract.main_end_date
                or record.interval_snapshot != contract.renewal_interval
                or self._normalize_unit(record.unit_snapshot) != self._normalize_unit(contract.renewal_unit)
            )

    @api.model
    def _normalize_unit(self, unit):
        # 兼容档案中常见的单复数写法，内部计算只使用三个日历单位。
        aliases = {"days": "day", "months": "month", "years": "year"}
        return aliases.get((unit or "").strip().lower(), (unit or "").strip().lower())

    @api.constrains("source_end_date", "candidate_start_date", "candidate_end_date", "interval_snapshot")
    def _check_candidate_dates(self):
        for record in self:
            if record.interval_snapshot <= 0:
                raise ValidationError(self.env._("The renewal interval must be a positive integer."))
            if record.candidate_start_date <= record.source_end_date:
                raise ValidationError(self.env._("A renewal period must start after its source period."))
            if record.candidate_end_date < record.candidate_start_date:
                raise ValidationError(self.env._("The candidate end date must not precede its start date."))

    @api.model_create_multi
    def create(self, vals_list):
        if self.env.context.get("_wd_contract_renewal_create") is not _RENEWAL_CREATE_CAPABILITY:
            raise AccessError(self.env._("Renewal records must be created through the contract renewal action."))
        return super().create(vals_list)

    def write(self, vals):
        self.check_access("write")
        protected = {
            "contract_id", "company_id", "state", "source_start_date", "source_end_date", "interval_snapshot",
            "unit_snapshot", "confirmed_start_date", "confirmed_end_date", "requested_by", "requested_at",
            "confirmed_by", "confirmed_at", "confirmation_note",
        }
        if self.env.context.get("_wd_contract_renewal_confirm") is _RENEWAL_CONFIRM_CAPABILITY:
            if any(record.state != "candidate" for record in self):
                raise UserError(self.env._("A confirmed renewal history cannot be changed."))
            allowed = {"state", "confirmed_start_date", "confirmed_end_date", "confirmed_by", "confirmed_at", "confirmation_note"}
            if set(vals) - allowed:
                raise AccessError(self.env._("Only renewal confirmation metadata may be written by the confirmation service."))
            return super().write(vals)
        if self.env.context.get("_wd_contract_renewal_refresh") is _RENEWAL_CREATE_CAPABILITY:
            if any(record.state != "candidate" for record in self):
                raise UserError(self.env._("A confirmed renewal history cannot be refreshed."))
            allowed = {
                "source_start_date", "source_end_date", "interval_snapshot", "unit_snapshot",
                "candidate_start_date", "candidate_end_date",
            }
            if set(vals) - allowed:
                raise AccessError(self.env._("Only candidate snapshots may be refreshed."))
            for record in self:
                record.contract_id._check_lifecycle_actor()
            return super().write(vals)
        if protected & set(vals):
            raise AccessError(self.env._("Renewal history and source snapshots are protected."))
        if any(record.state != "candidate" for record in self):
            raise UserError(self.env._("A confirmed renewal history cannot be changed."))
        for record in self:
            record.contract_id._check_lifecycle_actor()
            if record.is_stale:
                raise UserError(self.env._("Refresh the stale renewal candidate before editing it."))
        if set(vals) - {"candidate_start_date", "candidate_end_date"}:
            raise AccessError(self.env._("Only candidate dates may be edited before confirmation."))
        return super().write(vals)

    def unlink(self):
        self.check_access("unlink")
        raise UserError(self.env._("Renewal candidates and history cannot be deleted."))

    def action_refresh(self):
        self.ensure_one()
        return self.contract_id.action_generate_renewal_candidate(renewal_id=self.id, refresh=True)

    def action_confirm(self):
        self.ensure_one()
        return self.contract_id.confirm_renewal(self)


class WdContractChange(models.Model):
    _name = "wd.contract.change"
    _description = "Contract Change Event"
    _order = "event_date desc, id desc"
    _check_company_auto = True

    contract_id = fields.Many2one("wd.contract", required=True, ondelete="restrict", index=True, check_company=True)
    company_id = fields.Many2one(related="contract_id.company_id", store=True, readonly=True, index=True)
    event_type = fields.Selection(
        [("supplement", "Supplement"), ("termination", "Early Termination"), ("void", "Void")],
        required=True,
        readonly=True,
        index=True,
    )
    event_date = fields.Date(required=True, readonly=True, index=True)
    description = fields.Text(required=True, readonly=True)
    reason = fields.Text(readonly=True)
    status_before_key = fields.Char(readonly=True)
    status_after_key = fields.Char(readonly=True)
    actor_id = fields.Many2one("res.users", required=True, default=lambda self: self.env.user, readonly=True)
    occurred_at = fields.Datetime(required=True, default=fields.Datetime.now, readonly=True)
    attachment_ids = fields.Many2many(
        "ir.attachment",
        "wd_contract_change_attachment_rel",
        "change_id",
        "attachment_id",
        string="Evidence Attachments",
        readonly=True,
    )

    @api.model_create_multi
    def create(self, vals_list):
        if self.env.context.get("_wd_contract_change_create") is not _CHANGE_CREATE_CAPABILITY:
            raise AccessError(self.env._("Contract change events must be recorded through a controlled action."))
        return super().create(vals_list)

    def write(self, vals):
        self.check_access("write")
        raise UserError(self.env._("Formal contract change events are immutable."))

    def unlink(self):
        self.check_access("unlink")
        raise UserError(self.env._("Formal contract change events cannot be deleted."))


class WdContractLifecycle(models.Model):
    _inherit = "wd.contract"

    renewal_ids = fields.One2many("wd.contract.renewal", "contract_id", string="Renewal History", readonly=True)
    change_ids = fields.One2many("wd.contract.change", "contract_id", string="Change History", readonly=True)

    _LIFECYCLE_FIELDS = {
        "signature": "signature_status_id",
        "validity": "validity_status_id",
        "fulfillment": "fulfillment_status_id",
    }

    def action_open_lifecycle_wizard(self):
        self.ensure_one()
        self.check_access("write")
        user = self.env.user
        if not (user.has_group("wd_contract.group_contract_admin") or (
            user.has_group("wd_contract.group_contract_owner") and self.owner_id == user
        )):
            raise AccessError(self.env._("Only the assigned contract owner or an administrator may open lifecycle actions."))
        return {
            "type": "ir.actions.act_window",
            "name": self.env._("Record Lifecycle Action"),
            "res_model": "wd.contract.lifecycle.wizard",
            "view_mode": "form",
            "target": "new",
            "context": {"default_contract_id": self.id},
        }

    def _check_lifecycle_actor(self):
        self.ensure_one()
        self.check_access("write")
        user = self.env.user
        is_admin = user.has_group("wd_contract.group_contract_admin")
        is_owner = user.has_group("wd_contract.group_contract_owner") and self.owner_id == user
        is_service = user.has_group("wd_contract.group_contract_lifecycle_service")
        if not (is_admin or is_owner or is_service):
            raise AccessError(self.env._("Only an assigned contract owner or authorized administrator may manage lifecycle facts."))
        if self.company_id not in user.company_ids:
            raise AccessError(self.env._("The lifecycle operator must have access to the contract company."))
        if self.registration_state != "registered" and not is_service:
            raise UserError(self.env._("Lifecycle operations require a registered contract."))
        return True

    def _acquire_lifecycle_lock(self):
        """用仅此合同的 ORM 更新串行化日期、续约确认与到期转换，然后刷新快照。"""
        self.ensure_one()
        self.check_access("write")
        new_revision = self.lifecycle_revision + 1
        self.with_context(_wd_contract_lifecycle_capability=_LIFECYCLE_CAPABILITY).write(
            {"lifecycle_revision": new_revision}
        )
        self.invalidate_recordset(
            ["lifecycle_revision", "current_start_date", "main_end_date", "renewal_interval", "renewal_unit",
             "validity_status_id", "signature_status_id", "fulfillment_status_id", "actual_termination_date"]
        )
        return self

    def _lifecycle_status(self, dimension, semantic_key):
        return self.env["wd.contract.status"].search(
            [("dimension", "=", dimension), ("semantic_key", "=", semantic_key), ("active", "=", True)], limit=1
        )

    def _validate_evidence_attachments(self, attachment_ids):
        attachments = self.env["ir.attachment"].browse(attachment_ids).exists()
        if set(attachments.ids) != set(attachment_ids):
            raise ValidationError(self.env._("One or more evidence attachments no longer exist."))
        attachments.check_access("read")
        if any(attachment.res_model != "wd.contract" or attachment.res_id != self.id for attachment in attachments):
            raise AccessError(self.env._("Evidence attachments must already belong to this contract."))
        return attachments

    def _post_lifecycle_note(self, message, attachments=None):
        self.ensure_one()
        self.message_post(
            body=message,
            attachment_ids=(attachments or self.env["ir.attachment"]).ids,
            subtype_xmlid="mail.mt_note",
        )

    def _set_lifecycle_status(self, dimension, status, reason, allow_expired_restore=False, attachments=None):
        self.ensure_one()
        self._check_lifecycle_actor()
        if not (reason or "").strip():
            raise ValidationError(self.env._("A reason is required for a status change."))
        if status.dimension != dimension or not status.active:
            raise ValidationError(self.env._("Select an active status from the same dimension."))
        field_name = self._LIFECYCLE_FIELDS[dimension]
        self._acquire_lifecycle_lock()
        current = self[field_name]
        current_key = current.semantic_key
        new_key = status.semantic_key
        if dimension == "validity":
            if current_key in {"terminated", "voided"}:
                raise UserError(self.env._("Terminated or voided contracts cannot be restored through ordinary status maintenance."))
            if new_key in {"expired", "terminated", "voided"}:
                raise UserError(self.env._("Use the dedicated expiry, termination, or void action for this status."))
            if current_key == "expired" and new_key == "valid" and not allow_expired_restore:
                raise UserError(self.env._("Use the controlled expired-contract recovery action."))
        elif dimension == "signature" and new_key == "signed":
            if not self.env.context.get("_wd_contract_all_signatories_confirmed"):
                raise ValidationError(self.env._("Confirm that every required signatory has signed before setting this status."))
        if current == status:
            return True
        self.with_context(_wd_contract_lifecycle_capability=_LIFECYCLE_CAPABILITY).write({field_name: status.id})
        self._post_lifecycle_note(
            self.env._("%s status changed from %s to %s. Reason: %s", dimension.title(), current.name, status.name, reason),
            attachments,
        )
        return True

    def set_business_status(self, dimension, status_id, reason, all_signatories_confirmed=False, attachment_ids=None):
        self.ensure_one()
        if dimension not in self._LIFECYCLE_FIELDS:
            raise ValidationError(self.env._("The selected status dimension is invalid."))
        status = self.env["wd.contract.status"].browse(status_id).exists()
        if not status:
            raise ValidationError(self.env._("The selected status no longer exists."))
        attachments = self._validate_evidence_attachments(attachment_ids or [])
        context = {"_wd_contract_all_signatories_confirmed": bool(all_signatories_confirmed)}
        return self.with_context(**context)._set_lifecycle_status(dimension, status, reason, attachments=attachments)

    def restore_expired(self, reason, attachment_ids=None):
        self.ensure_one()
        self._check_lifecycle_actor()
        self._acquire_lifecycle_lock()
        if self.validity_status_id.semantic_key != "expired":
            raise UserError(self.env._("Only an expired contract can be restored to valid."))
        valid_status = self._lifecycle_status("validity", "valid")
        if not valid_status:
            raise ValidationError(self.env._("An active Valid status is required to restore this contract."))
        attachments = self._validate_evidence_attachments(attachment_ids or [])
        return self._set_lifecycle_status(
            "validity", valid_status, reason, allow_expired_restore=True, attachments=attachments
        )

    @api.model
    def _renewal_end_date(self, start_date, interval, unit):
        normalized = WdContractRenewal._normalize_unit(self.env["wd.contract.renewal"], unit)
        if interval <= 0 or normalized not in {"day", "month", "year"}:
            raise ValidationError(self.env._("Enter a positive renewal interval using days, months, or years."))
        delta = {"day": {"days": interval}, "month": {"months": interval}, "year": {"years": interval}}[normalized]
        return start_date + relativedelta(**delta) - timedelta(days=1)

    def action_generate_renewal_candidate(self, renewal_id=None, refresh=False):
        self.ensure_one()
        self._check_lifecycle_actor()
        if not self.main_end_date:
            raise UserError(self.env._("A verified main end date is required to calculate a renewal candidate."))
        if self.validity_status_id.semantic_key in {"terminated", "voided"}:
            raise UserError(self.env._("A terminated or voided contract cannot receive a renewal candidate."))
        if self.current_start_date and self.current_start_date > self.main_end_date:
            raise ValidationError(self.env._("The current period start date conflicts with its end date."))
        if self.original_start_date and self.original_end_date and self.original_start_date > self.original_end_date:
            raise ValidationError(self.env._("The original period dates conflict; verify them before renewal."))
        unit = WdContractRenewal._normalize_unit(self.env["wd.contract.renewal"], self.renewal_unit)
        end_date = self._renewal_end_date(self.main_end_date + timedelta(days=1), self.renewal_interval, unit)
        start_date = self.main_end_date + timedelta(days=1)
        renewal_model = self.env["wd.contract.renewal"]
        if renewal_id:
            renewal = renewal_model.browse(renewal_id).exists()
            if not renewal or renewal.contract_id != self or renewal.state != "candidate":
                raise AccessError(self.env._("The renewal candidate is not available for this contract."))
            renewal.check_access("write")
            if refresh:
                renewal.with_context(_wd_contract_renewal_refresh=_RENEWAL_CREATE_CAPABILITY).write(
                    {
                        "source_start_date": self.current_start_date,
                        "source_end_date": self.main_end_date,
                        "interval_snapshot": self.renewal_interval,
                        "unit_snapshot": unit,
                        "candidate_start_date": start_date,
                        "candidate_end_date": end_date,
                    }
                )
        else:
            renewal = renewal_model.search(
                [("contract_id", "=", self.id), ("source_end_date", "=", self.main_end_date)], limit=1
            )
            if not renewal:
                renewal = renewal_model.with_context(_wd_contract_renewal_create=_RENEWAL_CREATE_CAPABILITY).create(
                    {
                        "contract_id": self.id,
                        "source_start_date": self.current_start_date,
                        "source_end_date": self.main_end_date,
                        "interval_snapshot": self.renewal_interval,
                        "unit_snapshot": unit,
                        "candidate_start_date": start_date,
                        "candidate_end_date": end_date,
                    }
                )
        # 新候选/刷新候选立即落到同一业务事项提醒，不等待下次 Cron 才出现待办。
        self.env["wd.contract.warning"]._sync_warning_dates(self)
        return {
            "type": "ir.actions.act_window",
            "name": self.env._("Renewal Candidate"),
            "res_model": "wd.contract.renewal",
            "view_mode": "form",
            "res_id": renewal.id,
            "target": "current",
        }

    def confirm_renewal(self, renewal):
        self.ensure_one()
        renewal.ensure_one()
        if renewal.contract_id != self:
            raise AccessError(self.env._("The renewal candidate does not belong to this contract."))
        self._check_lifecycle_actor()
        self._acquire_lifecycle_lock()
        renewal.invalidate_recordset()
        self.invalidate_recordset()
        if renewal.state == "confirmed":
            return True
        if renewal.is_stale:
            raise UserError(self.env._("The renewal candidate is stale. Refresh it before confirmation."))
        if self.validity_status_id.semantic_key in {"terminated", "voided"}:
            raise UserError(self.env._("A terminated or voided contract cannot be renewed."))
        if renewal.candidate_start_date <= renewal.source_end_date or renewal.candidate_end_date < renewal.candidate_start_date:
            raise ValidationError(self.env._("The renewal candidate dates are not valid."))
        if renewal.confirmed_by or renewal.confirmed_at:
            raise UserError(self.env._("The renewal candidate has inconsistent confirmation history."))
        now = fields.Datetime.now()
        # 先标记同事务内的历史确认，再改当前周期；失败时 Odoo 回滚两者。
        renewal.with_context(_wd_contract_renewal_confirm=_RENEWAL_CONFIRM_CAPABILITY).write(
            {
                "state": "confirmed",
                "confirmed_start_date": renewal.candidate_start_date,
                "confirmed_end_date": renewal.candidate_end_date,
                "confirmed_by": self.env.uid,
                "confirmed_at": now,
            }
        )
        self.with_context(_wd_contract_lifecycle_capability=_LIFECYCLE_CAPABILITY).write(
            {"current_start_date": renewal.candidate_start_date, "main_end_date": renewal.candidate_end_date}
        )
        # 候选提醒与新周期期限提醒在同一 ORM 事务内对齐，不留重复待办。
        self.env["wd.contract.warning"]._sync_warning_dates(self)
        self._post_lifecycle_note(
            self.env._("Renewal period confirmed by %s: %s to %s.", self.env.user.name,
                       fields.Date.to_string(renewal.candidate_start_date), fields.Date.to_string(renewal.candidate_end_date))
        )
        return True

    def record_supplement(self, event_date, description, attachment_ids=None):
        self.ensure_one()
        self._check_lifecycle_actor()
        if not event_date or not (description or "").strip():
            raise ValidationError(self.env._("A supplement date and description are required."))
        if fields.Date.to_date(event_date) > fields.Date.context_today(self):
            raise ValidationError(self.env._("A supplement event date cannot be in the future."))
        attachments = self._validate_evidence_attachments(attachment_ids or [])
        self._create_change_event(
            "supplement", event_date, description.strip(), reason="", attachments=attachments,
            before_key=self.validity_status_id.semantic_key, after_key=self.validity_status_id.semantic_key,
        )
        self._post_lifecycle_note(self.env._("Supplement recorded: %s", description.strip()), attachments)
        return True

    def record_termination(self, event_date, reason, attachment_ids=None):
        self.ensure_one()
        self._check_lifecycle_actor()
        if not (reason or "").strip() or not event_date:
            raise ValidationError(self.env._("An actual termination date and reason are required."))
        if fields.Date.to_date(event_date) > fields.Date.context_today(self):
            raise ValidationError(self.env._("The actual termination date cannot be in the future."))
        attachments = self._validate_evidence_attachments(attachment_ids or [])
        self._acquire_lifecycle_lock()
        before = self.validity_status_id
        if before.semantic_key in {"terminated", "voided"}:
            raise UserError(self.env._("This contract is already terminated or voided."))
        if self.main_end_date and fields.Date.to_date(event_date) >= self.main_end_date:
            raise ValidationError(self.env._("A termination on or after the main end date is not an early termination."))
        target = self._lifecycle_status("validity", "terminated")
        if not target:
            raise ValidationError(self.env._("An active Terminated status is required."))
        self._create_change_event("termination", event_date, reason.strip(), reason.strip(), attachments,
                                  before.semantic_key, target.semantic_key)
        self.with_context(_wd_contract_lifecycle_capability=_LIFECYCLE_CAPABILITY).write(
            {"actual_termination_date": event_date, "validity_status_id": target.id}
        )
        self._post_lifecycle_note(self.env._("Contract recorded as terminated on %s. Reason: %s", event_date, reason.strip()), attachments)
        return True

    def void_record(self, reason, event_date=None, attachment_ids=None):
        self.ensure_one()
        self._check_lifecycle_actor()
        if not (reason or "").strip():
            raise ValidationError(self.env._("A void reason is required."))
        event_date = fields.Date.to_date(event_date) if event_date else fields.Date.context_today(self)
        if event_date > fields.Date.context_today(self):
            raise ValidationError(self.env._("A void event date cannot be in the future."))
        attachments = self._validate_evidence_attachments(attachment_ids or [])
        self._acquire_lifecycle_lock()
        before = self.validity_status_id
        if before.semantic_key in {"terminated", "voided"}:
            raise UserError(self.env._("This contract is already terminated or voided."))
        target = self._lifecycle_status("validity", "voided")
        if not target:
            raise ValidationError(self.env._("An active Voided status is required."))
        self._create_change_event("void", event_date, reason.strip(), reason.strip(), attachments,
                                  before.semantic_key, target.semantic_key)
        self.with_context(_wd_contract_lifecycle_capability=_LIFECYCLE_CAPABILITY).write(
            {"validity_status_id": target.id}
        )
        self._post_lifecycle_note(self.env._("Contract record voided. Reason: %s", reason.strip()), attachments)
        return True

    def _create_change_event(self, event_type, event_date, description, reason, attachments, before_key, after_key):
        self.ensure_one()
        return self.env["wd.contract.change"].with_context(
            _wd_contract_change_create=_CHANGE_CREATE_CAPABILITY
        ).create(
            {
                "contract_id": self.id,
                "event_type": event_type,
                "event_date": event_date,
                "description": description,
                "reason": reason,
                "status_before_key": before_key,
                "status_after_key": after_key,
                "actor_id": self.env.uid,
                "attachment_ids": [(6, 0, attachments.ids)],
            }
        )

    @api.model
    def _cron_mark_expired_contracts(self):
        """每日仅依据已确认主终止日更新有效状态；候选续约本身不构成延期。"""
        service_user = self.env.ref("wd_contract.user_contract_lifecycle_service", raise_if_not_found=False)
        cron_id = self.env.ref("wd_contract.ir_cron_contract_expiry", raise_if_not_found=False)
        if not service_user or self.env.uid != service_user.id:
            raise AccessError(self.env._("Contract expiry must run as the configured lifecycle service user."))
        if not cron_id or self.env.context.get("cron_id") != cron_id.id:
            raise AccessError(self.env._("Contract expiry must be invoked by the configured scheduled action."))
        if not self.env.user.has_group("wd_contract.group_contract_lifecycle_service"):
            raise AccessError(self.env._("The cron user lacks the contract lifecycle service role."))
        today = fields.Date.context_today(self)
        expired_status = self._lifecycle_status("validity", "expired")
        if not expired_status:
            raise ValidationError(self.env._("An active Expired status is required for the scheduled update."))
        candidates = self.with_context(active_test=False).search(
            [
                ("registration_state", "=", "registered"),
                ("main_end_date", "<", today),
                ("validity_status_id.semantic_key", "=", "valid"),
            ],
            order="id",
        )
        for contract in candidates:
            contract._check_lifecycle_actor()
            contract._acquire_lifecycle_lock()
            # 获取 ORM 行串行点后重新检查，避免续约确认并发时使用旧的日期快照。
            if (
                contract.registration_state != "registered"
                or not contract.main_end_date
                or contract.main_end_date >= today
                or contract.validity_status_id.semantic_key != "valid"
                or contract._has_structural_date_conflict()
            ):
                continue
            contract.with_context(_wd_contract_lifecycle_capability=_LIFECYCLE_CAPABILITY).write(
                {"validity_status_id": expired_status.id}
            )
            contract._post_lifecycle_note(
                self.env._("Automatically marked expired because the confirmed main end date %s has passed.",
                           fields.Date.to_string(contract.main_end_date))
            )
        return True

    def _has_structural_date_conflict(self):
        self.ensure_one()
        return bool(
            (self.current_start_date and self.main_end_date and self.current_start_date > self.main_end_date)
            or (self.original_start_date and self.original_end_date and self.original_start_date > self.original_end_date)
        )
