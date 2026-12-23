/** @odoo-module **/

import { patch } from "@web/core/utils/patch";
import { BaseImportModel } from "@base_import/import_model";

// 只把批次 action context 传给原生 transient wizard，其余上传/解析/映射/Test UI 均由 Odoo 原生实现。
patch(BaseImportModel.prototype, {
    async init() {
        [this.importTemplates, this.id] = await Promise.all([
            this.orm.call(this.resModel, "get_import_templates", [], {
                context: this.context,
            }),
            this.orm.call(
                "base_import.import",
                "create",
                [{ res_model: this.resModel }],
                { context: this.context }
            ),
        ]);
    },
});
