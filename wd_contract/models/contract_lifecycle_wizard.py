from odoo import fields, models
from odoo.exceptions import AccessError, ValidationError


class WdContractLifecycleWizard(models.TransientModel):
    _name = "wd.contract.lifecycle.wizard"
    _description = "Contract Lifecycle Action"

    contract_id = fields.Many2one("wd.contract", required=True, readonly=True)
    operation = fields.Selection(
        [
            ("status", "Update a Business Status"),
            ("restore_expired", "Restore an Expired Contract"),
            ("termination", "Record Early Termination"),
            ("void", "Void a Contract Record"),
            ("supplement", "Record a Supplement"),
        ],
        required=True,
        default="status",
    )
    status_dimension = fields.Selection(
        [("signature", "Signature"), ("validity", "Validity"), ("fulfillment", "Fulfillment")]
    )
    status_id = fields.Many2one("wd.contract.status", domain="[('dimension', '=', status_dimension), ('active', '=', True)]")
    all_signatories_confirmed = fields.Boolean(string="All Required Signatories Have Signed")
    event_date = fields.Date(default=fields.Date.context_today, string="Event Date")
    description = fields.Text(string="Description")
    reason = fields.Text(string="Reason")
    attachment_ids = fields.Many2many(
        "ir.attachment",
        string="Evidence Attachments",
        domain="[('res_model', '=', 'wd.contract'), ('res_id', '=', contract_id)]",
    )

    def action_confirm(self):
        self.ensure_one()
        contract = self.contract_id
        if not contract.exists():
            raise ValidationError(self.env._("The contract no longer exists."))
        contract._check_lifecycle_actor()
        if self.operation == "status":
            if not self.status_dimension or not self.status_id:
                raise ValidationError(self.env._("Select a status dimension and status."))
            contract.set_business_status(
                self.status_dimension,
                self.status_id.id,
                self.reason,
                all_signatories_confirmed=self.all_signatories_confirmed,
                attachment_ids=self.attachment_ids.ids,
            )
        elif self.operation == "restore_expired":
            contract.restore_expired(self.reason, self.attachment_ids.ids)
        elif self.operation == "termination":
            if not self.event_date:
                raise ValidationError(self.env._("An actual termination date is required."))
            contract.record_termination(self.event_date, self.reason, self.attachment_ids.ids)
        elif self.operation == "void":
            contract.void_record(self.reason, self.event_date, self.attachment_ids.ids)
        elif self.operation == "supplement":
            if not self.event_date or not (self.description or "").strip():
                raise ValidationError(self.env._("A supplement date and description are required."))
            contract.record_supplement(self.event_date, self.description, self.attachment_ids.ids)
        else:
            raise AccessError(self.env._("This lifecycle operation is not available."))
        return {"type": "ir.actions.act_window_close"}
