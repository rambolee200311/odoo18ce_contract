/** @odoo-module **/

import { AttachmentList } from "@mail/core/common/attachment_list";
import { Component, onWillStart, onWillUpdateProps, useState } from "@odoo/owl";
import { registry } from "@web/core/registry";
import { useService } from "@web/core/utils/hooks";
import { standardFieldProps } from "@web/views/fields/standard_field_props";
import { _t } from "@web/core/l10n/translation";

// 复用 Odoo Chatter 附件卡片，由已安装的 ONLYOFFICE 扩展提供文件图标按钮。
class ContractAttachmentList extends AttachmentList {
    setup() {
        super.setup(...arguments);
        // 档案卡片只允许浏览/下载，禁用原生附件卡片的删除分支。
        this.attachment = { isDeletable: false };
    }
}

export class ContractDocumentGallery extends Component {
    static components = { ContractAttachmentList };
    static props = { ...standardFieldProps };
    static template = "wd_contract.ContractDocumentGallery";

    setup() {
        this.orm = useService("orm");
        this.action = useService("action");
        this.notification = useService("notification");
        this.state = useState({
            folders: [],
            activeFolder: false,
            canUpload: false,
            canManage: false,
            loading: true,
            failed: false,
        });
        onWillStart(() => this.loadFolders(this.props.record.resId));
        onWillUpdateProps((nextProps) => {
            if (nextProps.record.resId !== this.props.record.resId) {
                return this.loadFolders(nextProps.record.resId);
            }
        });
    }

    async loadFolders(contractId = this.props.record.resId) {
        if (!contractId) {
            this.state.folders = [];
            this.state.canUpload = false;
            this.state.canManage = false;
            this.state.loading = false;
            return;
        }
        this.state.loading = true;
        this.state.failed = false;
        try {
            const payload = await this.orm.call("wd.contract", "get_document_gallery", [
                [contractId],
            ]);
            this.state.folders = payload.folders;
            this.state.canUpload = payload.can_upload;
            this.state.canManage = payload.can_manage;
            if (!this.state.folders.some((folder) => folder.key === this.state.activeFolder)) {
                this.state.activeFolder =
                    this.state.folders.find((folder) => folder.count > 0)?.key ||
                    this.state.folders[0]?.key ||
                    false;
            }
        } catch {
            this.state.folders = [];
            this.state.canUpload = false;
            this.state.canManage = false;
            this.state.failed = true;
        } finally {
            this.state.loading = false;
        }
    }

    get activeFolder() {
        return this.state.folders.find((folder) => folder.key === this.state.activeFolder);
    }

    selectFolder(key) {
        this.state.activeFolder = key;
    }

    async onFilesSelected(event) {
        const files = Array.from(event.target.files || []);
        event.target.value = "";
        if (!files.length || !this.activeFolder) {
            return;
        }
        this.state.loading = true;
        try {
            const values = await Promise.all(
                files.map(async (file) => ({
                    contract_id: this.props.record.resId,
                    name: file.name,
                    document_type: this.activeFolder.key,
                    file_name: file.name,
                    file_data: await this.readFile(file),
                }))
            );
            await this.orm.create("wd.contract.document", values);
            this.notification.add(_t("Files uploaded to the selected folder."), { type: "success" });
            await this.loadFolders();
        } catch {
            this.notification.add(_t("The files could not be uploaded. Check your contract access and try again."), {
                type: "danger",
            });
            this.state.loading = false;
        }
    }

    readFile(file) {
        return new Promise((resolve, reject) => {
            const reader = new FileReader();
            reader.onload = () => resolve(String(reader.result).split(",")[1]);
            reader.onerror = () => reject(reader.error);
            reader.readAsDataURL(file);
        });
    }

    async manageArchive() {
        const action = await this.orm.call("wd.contract", "action_open_documents", [
            [this.props.record.resId],
        ]);
        return this.action.doAction(action);
    }

    retry() {
        return this.loadFolders();
    }

    keepAttachment() {
        // 签署件和历史文件只能通过新版本维护，卡片中不提供删除操作。
        return false;
    }

    fileCount(folder) {
        return folder.count === 1 ? _t("1 file") : `${folder.count} ${_t("files")}`;
    }
}

registry.category("fields").add("wd_contract_documents", {
    component: ContractDocumentGallery,
    supportedTypes: ["one2many"],
});
