/** @odoo-module **/

import { expect, test } from "@odoo/hoot";
import { animationFrame } from "@odoo/hoot-mock";
import { contains, mountWithCleanup } from "@web/../tests/web_test_helpers";
import { patchTranslations } from "@web/../tests/_framework/translation_test_helpers";
import { ContractDocumentGallery } from "../js/contract_documents";

test("contract document gallery displays every populated type and hides empty types", async () => {
    // 使用模拟的档案响应确认首页会一次展示全部非空分类，而非要求逐个点击文件夹。
    patchTranslations();
    const dialogCalls = [];
    const env = {
        services: {
            orm: {
                async call(model, method) {
                    expect(model).toBe("wd.contract");
                    expect(method).toBe("get_document_gallery");
                    return {
                        can_upload: true,
                        can_manage: true,
                        folders: [
                            { key: "signed_original", name: "Signed Original", count: 2, attachments: [] },
                            { key: "amendment", name: "Amendment", count: 1, attachments: [] },
                            { key: "draft", name: "Draft", count: 0, attachments: [] },
                        ],
                    };
                },
            },
            action: { async doAction() {} },
            dialog: { add(component, props) { dialogCalls.push({ component, props }); } },
            notification: { add() {} },
            ui: { isSmall: false },
            fileViewer: { open() {} },
        },
    };

    await mountWithCleanup(ContractDocumentGallery, {
        env,
        props: {
            id: "document-gallery",
            name: "document_ids",
            readonly: false,
            type: "one2many",
            record: { resId: 323 },
        },
        noMainContainer: true,
    });
    await animationFrame();

    const groups = document.querySelectorAll(".o_wd_contract_documents__group");
    expect(groups.length).toBe(2);
    expect(groups[0].textContent).toContain("Signed Original");
    expect(groups[1].textContent).toContain("Amendment");
    expect(document.querySelector(".o_wd_contract_documents__groups").textContent).not.toContain("Draft");
    expect(document.querySelectorAll(".o_wd_contract_documents__actions .btn-primary").length).toBe(1);
    await contains(".o_wd_contract_documents__actions .btn-primary").click();
    expect(dialogCalls.length).toBe(1);
    expect(dialogCalls[0].props.mode).toBe("upload");
    expect(dialogCalls[0].props.defaultType).toBe("other");
});
