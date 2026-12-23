from datetime import timedelta

from odoo import api, fields, models
from odoo.exceptions import AccessError, ValidationError


_WORKBENCH_CARD_KEYS = (
    "all_contracts",
    "valid_contracts",
    "expiring_contracts",
    "expired_contracts",
    "pending_signature",
    "voided_contracts",
    "renewal_pending",
    "overdue_warnings",
    "performance_risks",
)


class WdContractWorkbench(models.Model):
    _inherit = "wd.contract"

    @api.model
    def _workbench_prepare_filters(self, filters=None):
        """解析工作台共用筛选；公司范围始终取当前 Odoo 环境授权公司。"""
        self.check_access("read")
        filters = filters or {}
        company_ids = self.env.companies.ids
        domain = [("active", "=", True), ("company_id", "in", company_ids)]

        try:
            company_id = int(filters.get("company_id") or 0)
            category_id = int(filters.get("category_id") or 0)
            owner_id = int(filters.get("owner_id") or 0)
        except (TypeError, ValueError) as error:
            raise ValidationError(self.env._("A workbench filter contains an invalid record identifier.")) from error
        if company_id:
            if company_id not in company_ids:
                raise AccessError(self.env._("The selected company is outside your allowed companies."))
            domain.append(("company_id", "=", company_id))

        if category_id:
            category = self.env["wd.contract.category"].browse(category_id).exists()
            if not category:
                raise ValidationError(self.env._("Select an existing contract category."))
            category.check_access("read")
            domain.append(("category_id", "=", category.id))

        if owner_id:
            domain.append(("owner_id", "=", owner_id))

        for key, operator in (("date_from", ">="), ("date_to", "<=")):
            raw_value = filters.get(key) or False
            if raw_value:
                try:
                    date_value = fields.Date.to_date(raw_value)
                except (TypeError, ValueError) as error:
                    raise ValidationError(self.env._("Enter a valid contract end date range.")) from error
                if not date_value:
                    raise ValidationError(self.env._("Enter a valid contract end date range."))
                domain.append(("main_end_date", operator, date_value))
        date_from = fields.Date.to_date(filters["date_from"]) if filters.get("date_from") else False
        date_to = fields.Date.to_date(filters["date_to"]) if filters.get("date_to") else False
        if date_from and date_to and date_from > date_to:
            raise ValidationError(self.env._("The start date must not be after the end date."))
        return domain, company_ids

    @api.model
    def _workbench_domains(self, filters=None):
        """集中构造卡片 Domain；统计和列表跳转都调用此解析方法。"""
        base_domain, _company_ids = self._workbench_prepare_filters(filters)
        warning_model = self.env["wd.contract.warning"]
        risk_model = self.env["wd.contract.risk"]
        renewal_model = self.env["wd.contract.renewal"]
        change_model = self.env["wd.contract.change"]

        overdue_warning_contract_ids = warning_model.search([("is_overdue", "=", True)]).contract_id.ids
        open_risk_contract_ids = risk_model.search(
            [("state", "in", ("pending", "in_progress"))]
        ).contract_id.ids
        candidate_contract_ids = renewal_model.search([("state", "=", "candidate")]).contract_id.ids
        void_contract_ids = change_model.search(
            [("event_type", "=", "void"), ("reason", "!=", False)]
        ).contract_id.ids

        expiring_contract_ids = []
        effective_warning_contracts = self.search(
            base_domain
            + [
                ("registration_state", "=", "registered"),
                ("validity_status_id.semantic_key", "=", "valid"),
                ("main_end_date", "!=", False),
            ]
        )
        # 复用 CC-05 的公司业务日期和提前期解析，避免工作台另算期限。
        for contract in effective_warning_contracts:
            today = warning_model._company_today(contract)
            advance_days = warning_model._effective_advance_days(contract)
            if today <= contract.main_end_date <= today + timedelta(days=advance_days):
                expiring_contract_ids.append(contract.id)

        domains = {
            "all_contracts": list(base_domain),
            "valid_contracts": base_domain
            + [("registration_state", "=", "registered"), ("validity_status_id.semantic_key", "=", "valid")],
            "expiring_contracts": base_domain + [("id", "in", expiring_contract_ids)],
            "expired_contracts": base_domain + [("validity_status_id.semantic_key", "=", "expired")],
            "pending_signature": base_domain
            + [("registration_state", "=", "registered"), ("signature_status_id.semantic_key", "=", "unsigned")],
            "voided_contracts": base_domain
            + [("validity_status_id.semantic_key", "=", "voided"), ("id", "in", void_contract_ids)],
            "renewal_pending": base_domain + [("id", "in", candidate_contract_ids)],
            # CC-05 将逾期 warning 定义为 pending 且 due_date 早于公司业务日期。
            "overdue_warnings": base_domain + [("id", "in", overdue_warning_contract_ids)],
            "performance_risks": base_domain + [("id", "in", open_risk_contract_ids)],
        }
        return domains

    @api.model
    def _workbench_filter_options(self, company_ids):
        """筛选选项只从当前用户可读合同分组中取得，避免枚举无关用户。"""
        option_domain = [("active", "=", True), ("company_id", "in", company_ids)]
        category_rows = self.read_group(option_domain, ["category_id"], ["category_id"])
        owner_rows = self.read_group(option_domain, ["owner_id"], ["owner_id"])
        return {
            "companies": [{"id": company.id, "name": company.name} for company in self.env.companies],
            "categories": [
                {"id": row["category_id"][0], "name": row["category_id"][1]}
                for row in category_rows
                if row.get("category_id")
            ],
            "owners": [
                {"id": row["owner_id"][0], "name": row["owner_id"][1]}
                for row in owner_rows
                if row.get("owner_id")
            ],
        }

    @api.model
    def _workbench_recent_items(self, base_domain):
        """近期表仅列用户可见且可处理的 warning/risk，并复用各模型逾期规则。"""
        contracts = self.search(base_domain)
        contract_ids = set(contracts.ids)
        warning_model = self.env["wd.contract.warning"]
        risk_model = self.env["wd.contract.risk"]
        today_by_company = {}
        items = []

        warnings = warning_model.search(
            [("contract_id", "in", list(contract_ids)), ("state", "=", "pending")],
            order="due_date, id",
        )
        for warning in warnings:
            contract = warning.contract_id
            try:
                contract.check_access("read")
                warning.check_access("write")
                warning_model._check_contract_write(contract)
            except AccessError:
                continue
            today = today_by_company.setdefault(
                contract.company_id.id, warning_model._company_today(contract)
            )
            is_overdue = warning.is_overdue
            if not is_overdue and not (today <= warning.due_date <= today + timedelta(days=7)):
                continue
            items.append(
                self._workbench_item(
                    contract,
                    "warning",
                    warning.title,
                    warning.due_date,
                    is_overdue,
                    today,
                )
            )

        risks = risk_model.search(
            [("contract_id", "in", list(contract_ids)), ("state", "in", ("pending", "in_progress"))],
            order="target_date, id",
        )
        for risk in risks:
            contract = risk.contract_id
            try:
                contract.check_access("read")
                risk.check_access("write")
                risk_model._check_actor_can_manage(contract)
            except AccessError:
                continue
            if not risk.target_date:
                continue
            today = today_by_company.get(contract.company_id.id)
            if today is None:
                today = warning_model._company_today(contract)
                today_by_company[contract.company_id.id] = today
            is_overdue = risk.is_overdue
            if not is_overdue and not (today <= risk.target_date <= today + timedelta(days=7)):
                continue
            items.append(
                self._workbench_item(contract, "risk", risk.title, risk.target_date, is_overdue, today)
            )

        # 逾期在前；同组按截止日、合同编号和事项类型稳定排序。
        items.sort(
            key=lambda item: (
                0 if item["is_overdue"] else 1,
                item["due_date"],
                item["contract_code"],
                item["item_type"],
            )
        )
        return items

    @api.model
    def _workbench_item(self, contract, item_type, title, due_date, is_overdue, today):
        return {
            "contract_id": contract.id,
            "contract_code": contract.code,
            "contract_name": contract.name or contract.code,
            "item_type": item_type,
            "title": title,
            "due_date": fields.Date.to_string(due_date),
            "is_overdue": bool(is_overdue),
            "days_until_due": (due_date - today).days,
        }

    @api.model
    def workbench_get_data(self, filters=None):
        """为 OWL 默认首页提供权限过滤后的固定卡片和近期事项。"""
        domains = self._workbench_domains(filters)
        base_domain = domains["all_contracts"]
        _parsed_domain, company_ids = self._workbench_prepare_filters(filters)
        return {
            "cards": [
                {"key": key, "count": self.search_count(domains[key])}
                for key in _WORKBENCH_CARD_KEYS
            ],
            "options": self._workbench_filter_options(company_ids),
            "recent_items": self._workbench_recent_items(base_domain),
        }

    @api.model
    def workbench_open_card(self, card_key, filters=None):
        """从同一个 Domain 构造器生成列表动作，确保卡片计数与跳转条件一致。"""
        if card_key not in _WORKBENCH_CARD_KEYS:
            raise ValidationError(self.env._("This workbench card is not available."))
        domain = self._workbench_domains(filters)[card_key]
        # 普通业务用户不能读取 ir.actions.act_window；返回标准动作描述避免越权读取动作记录。
        return {
            "type": "ir.actions.act_window",
            "name": self.env._("Contract Workbench List"),
            "res_model": "wd.contract",
            # 客户端直接执行返回动作时必须给出标准视图序列，避免 OWL 无法解析卡片跳转。
            "views": [[False, "list"], [False, "form"]],
            "view_mode": "list,form",
            "domain": domain,
            "context": {"active_test": True},
            "target": "current",
        }
