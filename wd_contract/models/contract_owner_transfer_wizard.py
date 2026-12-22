from odoo import fields, models


class WdContractOwnerTransferWizard(models.TransientModel):
    _name = "wd.contract.owner.transfer.wizard"
    _description = "Contract Owner Transfer"

    # 该向导只承载一次性输入；负责人历史由合同 chatter 跟踪，不保存第二份业务记录。
    contract_id = fields.Many2one("wd.contract", string="Contract", required=True, readonly=True)
    new_owner_id = fields.Many2one("res.users", string="New Contract Owner", required=True)

    def action_confirm(self):
        # 最终授权和公司范围仍由合同模型受控方法复核，不信任向导/RPC 参数。
        self.ensure_one()
        self.contract_id.change_owner(self.new_owner_id.id)
        return {"type": "ir.actions.act_window_close"}
