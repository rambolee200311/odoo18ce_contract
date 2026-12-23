/** @odoo-module **/

import { expect, test } from "@odoo/hoot";
import { animationFrame } from "@odoo/hoot-mock";
import { contains, mountWithCleanup } from "@web/../tests/web_test_helpers";
import { patchTranslations } from "@web/../tests/_framework/translation_test_helpers";
import { ContractWorkbench } from "../js/contract_workbench";

const cardKeys = [
    "all_contracts",
    "valid_contracts",
    "expiring_contracts",
    "expired_contracts",
    "pending_signature",
    "voided_contracts",
    "renewal_pending",
    "overdue_warnings",
    "performance_risks",
];

function workbenchPayload() {
    return {
        cards: cardKeys.map((key, index) => ({ key, count: index })),
        options: {
            companies: [{ id: 5, name: "CO01" }],
            categories: [{ id: 11, name: "Customer Logistics" }],
            owners: [{ id: 21, name: "Contract Owner" }],
        },
        recent_items: [],
    };
}

test("workbench renders nine cards, preserves session filters, refreshes on return and clears filters", async () => {
    // 加载 Odoo 的英文原文翻译上下文，避免依赖当前用户语言和服务器翻译包。
    patchTranslations();
    sessionStorage.removeItem("wd_contract.workbench.filters");
    const dataCalls = [];
    const openCardCalls = [];
    const actionCalls = [];

    const env = {
        services: {
            orm: {
                async call(model, method, args) {
                    expect(model).toBe("wd.contract");
                    if (method === "workbench_get_data") {
                        dataCalls.push(args[0]);
                        return workbenchPayload();
                    }
                    if (method === "workbench_open_card") {
                        openCardCalls.push(args);
                        return {
                            type: "ir.actions.act_window",
                            res_model: "wd.contract",
                            domain: [["id", "in", [44]]],
                            target: "current",
                        };
                    }
                    throw new Error(`Unexpected workbench RPC: ${method}`);
                },
            },
            action: {
                async doAction(action, options) {
                    actionCalls.push({ action, options });
                    return true;
                },
            },
        },
    };

    // Client Action 要求标准 action prop；测试中提供最小 action 描述即可。
    await mountWithCleanup(ContractWorkbench, {
        env,
        props: { action: {} },
        noMainContainer: true,
    });
    await animationFrame();

    expect(document.querySelectorAll(".o_wd_contract_workbench__card").length).toBe(9);
    expect(dataCalls.length).toBe(1);
    await contains(".o_wd_contract_workbench__filters select").select("5");
    await animationFrame();
    expect(dataCalls.length).toBe(2);
    expect(dataCalls[1].company_id).toBe("5");
    expect(sessionStorage.getItem("wd_contract.workbench.filters").includes('"company_id":"5"')).toBe(true);

    // 多个筛选连续变更时，必须将完整组合保存到会话，供进入列表后返回工作台恢复。
    await contains(".o_wd_contract_workbench__filters select").nth(1).select("11");
    await animationFrame();
    expect(dataCalls.length).toBe(3);
    expect(dataCalls[2].company_id).toBe("5");
    expect(dataCalls[2].category_id).toBe("11");
    expect(sessionStorage.getItem("wd_contract.workbench.filters")).toContain('"company_id":"5"');
    expect(sessionStorage.getItem("wd_contract.workbench.filters")).toContain('"category_id":"11"');
    expect(document.querySelectorAll(".o_wd_contract_workbench__filters select")[0].value).toBe("5");
    expect(document.querySelectorAll(".o_wd_contract_workbench__filters select")[1].value).toBe("11");

    await contains(".o_wd_contract_workbench__card:nth-child(8)").click();
    await animationFrame();
    expect(openCardCalls.length).toBe(1);
    expect(openCardCalls[0][0]).toBe("overdue_warnings");
    expect(openCardCalls[0][1].company_id).toBe("5");
    expect(openCardCalls[0][1].category_id).toBe("11");
    expect(actionCalls.length).toBe(1);

    await actionCalls[0].options.onClose();
    await animationFrame();
    expect(dataCalls.length).toBe(4);
    expect(dataCalls[3].company_id).toBe("5");
    expect(dataCalls[3].category_id).toBe("11");
    expect(document.querySelectorAll(".o_wd_contract_workbench__filters select")[0].value).toBe("5");
    expect(document.querySelectorAll(".o_wd_contract_workbench__filters select")[1].value).toBe("11");

    await contains("button:contains(Clear Filters)").click();
    await animationFrame();
    expect(dataCalls.length).toBe(5);
    expect(dataCalls[4].company_id).toBe("");
    expect(dataCalls[4].category_id).toBe("");
    expect(sessionStorage.getItem("wd_contract.workbench.filters")).toBe(null);
});
