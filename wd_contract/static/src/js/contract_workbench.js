/** @odoo-module **/

import { Component, onWillStart, useState } from "@odoo/owl";
import { registry } from "@web/core/registry";
import { useService } from "@web/core/utils/hooks";
import { standardActionServiceProps } from "@web/webclient/actions/action_service";
import { _t } from "@web/core/l10n/translation";

const FILTER_STORAGE_KEY = "wd_contract.workbench.filters";

const CARD_LABELS = {
    all_contracts: _t("All Contracts"),
    valid_contracts: _t("Valid Contracts"),
    expiring_contracts: _t("Expiring Soon"),
    expired_contracts: _t("Expired"),
    pending_signature: _t("Pending Signature"),
    voided_contracts: _t("Voided"),
    renewal_pending: _t("Renewal Confirmation Due"),
    overdue_warnings: _t("Overdue Items"),
    performance_risks: _t("Performance Risks"),
};

const CARD_TONES = {
    all_contracts: "neutral",
    valid_contracts: "positive",
    expiring_contracts: "warning",
    expired_contracts: "danger",
    pending_signature: "info",
    voided_contracts: "neutral",
    renewal_pending: "warning",
    overdue_warnings: "danger",
    performance_risks: "danger",
};

export class ContractWorkbench extends Component {
    static props = { ...standardActionServiceProps };
    static template = "wd_contract.ContractWorkbench";

    setup() {
        this.orm = useService("orm");
        this.action = useService("action");
        this.state = useState({
            filters: this._restoreFilters(),
            options: { companies: [], categories: [], owners: [] },
            cards: [],
            recentItems: [],
            loading: true,
            error: false,
        });
        onWillStart(() => this.loadData());
    }

    _restoreFilters() {
        const defaults = { company_id: "", category_id: "", owner_id: "", date_from: "", date_to: "" };
        try {
            const saved = JSON.parse(sessionStorage.getItem(FILTER_STORAGE_KEY) || "{}");
            return { ...defaults, ...saved };
        } catch {
            return defaults;
        }
    }

    _saveFilters() {
        try {
            sessionStorage.setItem(FILTER_STORAGE_KEY, JSON.stringify(this.state.filters));
        } catch {
            // 浏览器禁用会话存储时仍保留当前组件内的筛选状态。
        }
    }

    async loadData() {
        this.state.loading = true;
        this.state.error = false;
        try {
            const payload = await this.orm.call("wd.contract", "workbench_get_data", [this.state.filters]);
            this.state.cards = payload.cards;
            this.state.options = payload.options;
            this.state.recentItems = payload.recent_items;
        } catch {
            // 错误状态不显示未过滤的结果，也不回退成全库计数。
            this.state.cards = [];
            this.state.options = { companies: [], categories: [], owners: [] };
            this.state.recentItems = [];
            this.state.error = true;
        } finally {
            this.state.loading = false;
        }
    }

    onFilterChange(field, event) {
        // 先从原生控件同步字段值，再保存会话筛选，确保返回工作台时恢复完整筛选组合。
        if (field && event?.target) {
            this.state.filters[field] = event.target.value;
        }
        this._saveFilters();
        return this.loadData();
    }

    clearFilters() {
        this.state.filters = { company_id: "", category_id: "", owner_id: "", date_from: "", date_to: "" };
        try {
            sessionStorage.removeItem(FILTER_STORAGE_KEY);
        } catch {
            // 清除会话存储失败时，上面的组件状态仍已清空。
        }
        return this.loadData();
    }

    refresh() {
        this._saveFilters();
        return this.loadData();
    }

    async openCard(cardKey) {
        try {
            this._saveFilters();
            const action = await this.orm.call("wd.contract", "workbench_open_card", [cardKey, this.state.filters]);
            return this.action.doAction(action, { onClose: () => this.loadData() });
        } catch {
            this.state.error = true;
            return false;
        }
    }

    async openContract(contractId) {
        return this.action.doAction(
            {
                type: "ir.actions.act_window",
                res_model: "wd.contract",
                res_id: contractId,
                views: [[false, "form"]],
                target: "current",
            },
            { onClose: () => this.loadData() }
        );
    }

    cardLabel(key) {
        return CARD_LABELS[key] || key;
    }

    cardTone(key) {
        return CARD_TONES[key] || "neutral";
    }

    optionSelected(value, selectedValue) {
        // 服务端选项在会话恢复后到达；比较字符串 ID，确保原生下拉控件也恢复显示值。
        return Boolean(selectedValue) && String(value) === String(selectedValue);
    }

    itemTypeLabel(key) {
        return key === "risk" ? _t("Performance Risk") : _t("Warning");
    }

    deadlineLabel(item) {
        if (item.is_overdue) {
            const days = Math.abs(item.days_until_due);
            return `${_t("Overdue")} · ${days} ${days === 1 ? _t("day") : _t("days")}`;
        }
        if (!item.days_until_due) {
            return _t("Due today");
        }
        return `${item.days_until_due} ${item.days_until_due === 1 ? _t("day") : _t("days")}`;
    }
}

registry.category("actions").add("wd_contract.contract_workbench", ContractWorkbench);
