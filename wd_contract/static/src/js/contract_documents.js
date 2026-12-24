/** @odoo-module **/

import { AttachmentList } from "@mail/core/common/attachment_list";
import { Component, onWillStart, onWillUpdateProps, useRef, useState } from "@odoo/owl";
import { Dialog } from "@web/core/dialog/dialog";
import { Dropdown } from "@web/core/dropdown/dropdown";
import { useDropdownState } from "@web/core/dropdown/dropdown_hooks";
import { DropdownItem } from "@web/core/dropdown/dropdown_item";
import { registry } from "@web/core/registry";
import { useService } from "@web/core/utils/hooks";
import { standardFieldProps } from "@web/views/fields/standard_field_props";
import { _t } from "@web/core/l10n/translation";

// 复用 Odoo Chatter 附件卡片，由已安装的 ONLYOFFICE 扩展提供文件图标按钮。
class ContractDocumentActionMenu extends Component {
    static components = { Dropdown, DropdownItem };
    static props = ["attachment", "onChangeType"];
    static template = "wd_contract.ContractDocumentActionMenu";

    setup() {
        this.dropdownState = useDropdownState();
    }
}

// 仅合同档案卡片提供 documentId，因此此扩展不会给 Chatter 普通附件增加操作菜单。
AttachmentList.components = { ...AttachmentList.components, ContractDocumentActionMenu };

class ContractAttachmentList extends AttachmentList {
    static components = { ...AttachmentList.components, ContractDocumentActionMenu };
    static props = [...AttachmentList.props, "onChangeType"];

    setup() {
        super.setup(...arguments);
        // 档案卡片只允许浏览/下载，禁用原生附件卡片的删除分支。
        this.attachment = { isDeletable: false };
    }
}

class ContractDocumentDialog extends Component {
    static components = { Dialog };
    static props = ["close", "mode", "title", "documentTypes", "defaultType", "onSubmit"];
    static template = "wd_contract.ContractDocumentDialog";

    setup() {
        this.fileInput = useRef("fileInput");
        this.selectedFiles = [];
        this.state = useState({
            documentType: this.props.defaultType,
            fileNames: [],
            submitting: false,
        });
    }

    onFilesSelected(event) {
        this.selectedFiles = Array.from(event.target.files || []);
        this.state.fileNames = this.selectedFiles.map((file) => file.name);
        event.target.value = "";
    }

    async submit() {
        this.state.submitting = true;
        let completed = false;
        try {
            completed = await this.props.onSubmit(this.state.documentType, this.selectedFiles);
        } finally {
            this.state.submitting = false;
        }
        if (completed) {
            this.props.close();
        }
    }
}

export class ContractDocumentGallery extends Component {
    static components = { ContractAttachmentList };
    static props = { ...standardFieldProps };
    static template = "wd_contract.ContractDocumentGallery";

    setup() {
        this.orm = useService("orm");
        this.action = useService("action");
        this.dialog = useService("dialog");
        this.notification = useService("notification");
        this.state = useState({
            folders: [],
            canUpload: false,
            canChangeDocumentType: false,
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
            this.state.canChangeDocumentType = payload.can_change_document_type;
            this.state.canManage = payload.can_manage;
        } catch {
            this.state.folders = [];
            this.state.canUpload = false;
            this.state.canChangeDocumentType = false;
            this.state.canManage = false;
            this.state.failed = true;
        } finally {
            this.state.loading = false;
        }
    }

    get visibleFolders() {
        return this.state.folders.filter((folder) => folder.count > 0);
    }

    openUploadDialog() {
        if (!this.state.canUpload) {
            return;
        }
        // 上传对话框一次选择分类和多个文件，新文件默认进入 Other。
        this.dialog.add(ContractDocumentDialog, {
            mode: "upload",
            title: _t("Upload Contract Documents"),
            documentTypes: this.state.folders,
            defaultType: "other",
            onSubmit: (documentType, files) => this.uploadFiles(documentType, files),
        });
    }

    async uploadFiles(documentType, files) {
        if (!this.state.canUpload || !files.length) {
            return false;
        }
        this.state.loading = true;
        try {
            const values = await Promise.all(
                files.map(async (file) => ({
                    contract_id: this.props.record.resId,
                    name: file.name,
                    document_type: documentType,
                    file_name: file.name,
                    file_data: await this.readFile(file),
                }))
            );
            await this.orm.create("wd.contract.document", values);
            this.notification.add(_t("Files uploaded successfully."), { type: "success" });
            await this.loadFolders();
            return true;
        } catch {
            this.notification.add(_t("The files could not be uploaded. Check your contract access and try again."), {
                type: "danger",
            });
            this.state.loading = false;
            return false;
        }
    }

    openChangeTypeDialog(attachment) {
        if (!this.state.canChangeDocumentType || !attachment.canChangeDocumentType) {
            return;
        }
        // 签署原件分类不可作为移动目标；服务端仍独立执行同一安全校验。
        this.dialog.add(ContractDocumentDialog, {
            mode: "change_type",
            title: _t("Change Document Type"),
            documentTypes: this.state.folders.filter((folder) => folder.key !== "signed_original"),
            defaultType: attachment.document_type,
            onSubmit: (documentType) => this.changeDocumentType(attachment.documentId, documentType),
        });
    }

    async changeDocumentType(documentId, documentType) {
        if (!this.state.canChangeDocumentType) {
            return false;
        }
        try {
            // 只调用受控分类方法；模型不接受普通 write/RPC 改分类。
            await this.orm.call("wd.contract.document", "action_change_document_type", [
                [documentId],
                documentType,
            ]);
            this.notification.add(_t("Document type updated."), { type: "success" });
            await this.loadFolders();
            return true;
        } catch {
            this.notification.add(_t("The document type could not be changed."), { type: "danger" });
            return false;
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
