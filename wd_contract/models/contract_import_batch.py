import base64
import hashlib
import json
from html import escape
import time

from odoo import api, fields, models
from odoo.exceptions import AccessError, UserError, ValidationError

from .contract import _CONTRACT_IMPORT_CAPABILITY


_IMPORT_BATCH_CAPABILITY = object()
_BATCH_PROTECTED_FIELDS = {
    "company_id", "initiator_id", "source_file", "source_file_name", "source_fingerprint",
    "fingerprint_history", "mapping_summary", "import_options", "row_results", "state",
    "started_at", "finished_at", "last_attempt_at",
}


class WdContractImportBatch(models.Model):
    _name = "wd.contract.import.batch"
    _description = "Contract Import Batch"
    _order = "create_date desc, id desc"
    _check_company_auto = True

    name = fields.Char(string="Batch", required=True, default=lambda self: self.env._("New Import Batch"))
    company_id = fields.Many2one("res.company", string="Target Company", required=True, default=lambda self: self.env.company, index=True)
    initiator_id = fields.Many2one("res.users", string="Initiated By", required=True, readonly=True, default=lambda self: self.env.user, index=True)
    source_file = fields.Binary(string="Source File", attachment=True, readonly=True, copy=False)
    source_file_name = fields.Char(string="Source File Name", readonly=True, copy=False)
    source_fingerprint = fields.Char(string="Current File Fingerprint", readonly=True, copy=False, index=True)
    fingerprint_history = fields.Json(string="File Fingerprint History", readonly=True, copy=False, default=list)
    mapping_summary = fields.Json(string="Field Mapping", readonly=True, copy=False, default=dict)
    import_options = fields.Json(string="Import Options", readonly=True, copy=False, default=dict)
    row_results = fields.Json(string="Row Results", readonly=True, copy=False, default=dict)
    state = fields.Selection(
        [("draft", "Draft"), ("partial", "Needs Review"), ("done", "Completed")],
        string="Status", default="draft", required=True, readonly=True, index=True,
    )
    started_at = fields.Datetime(string="First Run", readonly=True, copy=False)
    finished_at = fields.Datetime(string="Last Run", readonly=True, copy=False)
    last_attempt_at = fields.Datetime(string="Last Attempt", readonly=True, copy=False)
    success_count = fields.Integer(string="Imported", compute="_compute_counts")
    failed_count = fields.Integer(string="Failed", compute="_compute_counts")
    skipped_count = fields.Integer(string="Skipped", compute="_compute_counts")
    result_preview = fields.Html(string="Row Results", compute="_compute_result_preview", sanitize=True)

    @api.model_create_multi
    def create(self, vals_list):
        self.check_access("create")
        prepared = []
        for incoming in vals_list:
            vals = dict(incoming)
            company = self.env["res.company"].browse(vals.get("company_id") or self.env.company.id).exists()
            if not company or company not in self.env.user.company_ids:
                raise AccessError(self.env._("You cannot create an import batch for this company."))
            if not self._user_can_import(company):
                raise AccessError(self.env._("A contract owner or company contract administrator may initiate an import."))
            for field_name in _BATCH_PROTECTED_FIELDS - {"company_id", "initiator_id"}:
                vals.pop(field_name, None)
            vals.update({"company_id": company.id, "initiator_id": self.env.uid, "state": "draft"})
            prepared.append(vals)
        return super().create(prepared)

    @api.model
    def _user_can_import(self, company):
        # System Administrator 不因技术组身份自动取得合同批次访问权。
        user = self.env.user
        return bool(
            company and company in user.company_ids
            and (user.has_group("wd_contract.group_contract_admin") or user.has_group("wd_contract.group_contract_owner"))
        )

    def _check_batch_access(self, operation="read"):
        self.ensure_one()
        self.check_access(operation)
        if self.company_id not in self.env.user.company_ids:
            raise AccessError(self.env._("You cannot access an import batch outside your allowed companies."))
        is_initiator = self.initiator_id.id == self.env.uid
        is_company_admin = self.env.user.has_group("wd_contract.group_contract_admin")
        if not (is_initiator or is_company_admin):
            raise AccessError(self.env._("Only the batch initiator or a company contract administrator may access this batch."))
        if not self._user_can_import(self.company_id):
            raise AccessError(self.env._("You do not have a contract import role."))

    def write(self, vals):
        self.check_access("write")
        internal = self.env.context.get("_wd_contract_import_batch_capability") is _IMPORT_BATCH_CAPABILITY
        if _BATCH_PROTECTED_FIELDS.intersection(vals) and not internal:
            raise AccessError(self.env._("Import source and audit fields can only be changed by the controlled importer."))
        for batch in self:
            batch._check_batch_access("write")
        return super().write(vals)

    def unlink(self):
        self.check_access("unlink")
        raise UserError(self.env._("Import audit batches cannot be deleted."))

    @api.depends("row_results")
    def _compute_counts(self):
        for batch in self:
            rows = (batch.row_results or {}).values()
            batch.success_count = sum(1 for row in rows if row.get("status") == "succeeded")
            batch.failed_count = sum(1 for row in rows if row.get("status") in ("failed", "duplicate"))
            batch.skipped_count = sum(1 for row in rows if row.get("last_action") == "skipped")

    @api.depends("row_results")
    def _compute_result_preview(self):
        for batch in self:
            rows = (batch.row_results or {}).values()
            if not rows:
                batch.result_preview = "<p>%s</p>" % escape(self.env._("No import rows have been processed."))
                continue
            table = ["<table class='table table-sm table-striped'><thead><tr>"]
            for label in ("Source Row", "Status", "Record", "Attempts", "Details"):
                table.append("<th>%s</th>" % escape(self.env._(label)))
            table.append("</tr></thead><tbody>")
            for row in sorted(rows, key=lambda item: (item.get("sheet", ""), item.get("source_row", 0), item.get("row_key", ""))):
                status_label = {
                    "succeeded": self.env._("Imported"),
                    "failed": self.env._("Failed"),
                    "duplicate": self.env._("Possible Duplicate"),
                }.get(row.get("status"), row.get("status", ""))
                values = (
                    "%s / %s" % (row.get("sheet") or "CSV", row.get("source_row", "")),
                    status_label,
                    self.env._("Created") if row.get("contract_id") else "",
                    row.get("attempts", 0),
                    row.get("message") or row.get("currency_note") or "",
                )
                table.append("<tr>%s</tr>" % "".join("<td>%s</td>" % escape(str(value)) for value in values))
            table.append("</tbody></table>")
            batch.result_preview = "".join(table)

    def action_open_native_import(self):
        self.ensure_one()
        self._check_batch_access("write")
        return {
            "type": "ir.actions.client",
            "name": self.env._("Import Contracts"),
            "tag": "import",
            "params": {
                "active_model": "wd.contract",
                "context": {"wd_contract_import_batch_id": self.id, "active_model": "wd.contract"},
            },
        }

    def action_retry_failed(self):
        self.ensure_one()
        self._check_batch_access("write")
        if not self.failed_count:
            raise UserError(self.env._("This batch has no failed rows to retry."))
        return self.action_open_native_import()

    def _write_import_audit(self, values):
        self.ensure_one()
        self.with_context(_wd_contract_import_batch_capability=_IMPORT_BATCH_CAPABILITY).write(values)

    def _record_source_snapshot(self, wizard, fields_mapping, columns, options):
        self.ensure_one()
        self._check_batch_access("write")
        raw_file = wizard.file or b""
        if isinstance(raw_file, str):
            raw_file = raw_file.encode("utf-8")
        fingerprint = hashlib.sha256(raw_file).hexdigest()
        history = list(self.fingerprint_history or [])
        if not any(item.get("fingerprint") == fingerprint for item in history):
            history.append({"fingerprint": fingerprint, "file_name": wizard.file_name or "", "uploaded_at": fields.Datetime.to_string(fields.Datetime.now())})
        # 原生 transient 的 file 是解析器使用的原始 bytes；持久 Binary 由 Odoo 附件层保存 base64。
        encoded_file = base64.b64encode(raw_file)
        safe_options = {key: value for key, value in options.items() if key not in ("fallback_values", "name_create_enabled_fields")}
        audit_values = {
            "source_file": encoded_file,
            "source_file_name": wizard.file_name or "",
            "source_fingerprint": fingerprint,
            "fingerprint_history": history,
            "mapping_summary": {"fields": fields_mapping, "columns": columns},
            "import_options": safe_options,
        }
        # Odoo filestore 按内容哈希写文件；两个批次首次并发保存相同新文件时，后写事务可能读到先写事务的未完成文件。
        # 仅对此明确的存储碰撞做有限重试；其他附件错误保持原样失败，不引入通用重试框架。
        collision_message = self.env._("The attachment collides with an existing file.")
        for attempt, delay in enumerate((0, 0.02, 0.08, 0.25)):
            if delay:
                time.sleep(delay)
            try:
                with self.env.cr.savepoint():
                    self._write_import_audit(audit_values)
                break
            except UserError as error:
                if collision_message not in str(error) or attempt == 3:
                    raise
                self.invalidate_recordset([
                    "source_file", "source_file_name", "source_fingerprint", "fingerprint_history",
                    "mapping_summary", "import_options",
                ])
        return fingerprint

    def _acquire_import_lock(self):
        self.ensure_one()
        self._check_batch_access("write")
        # 一次受控 ORM UPDATE 为同一批次的并发执行串行；随后失效缓存读取已提交的行 JSON。
        self._write_import_audit({"last_attempt_at": fields.Datetime.now()})
        self.invalidate_recordset(["row_results", "source_fingerprint", "fingerprint_history"])

    def _process_native_rows(self, wizard, fields_mapping, columns, options):
        self.ensure_one()
        self._check_batch_access("write")
        self._acquire_import_lock()
        contract_model = self.env["wd.contract"]
        contract_model.check_access("create")
        if self.company_id not in self.env.user.company_ids:
            raise AccessError(self.env._("You cannot import contracts outside your allowed companies."))
        fingerprint = self._record_source_snapshot(wizard, fields_mapping, columns, options)
        row_results = dict(self.row_results or {})
        data, import_fields = wizard._convert_import_data(fields_mapping, options)
        data = wizard._parse_import_data(data, import_fields, options)
        import_fields, data = wizard._handle_multi_mapping(import_fields, data)
        if options.get("fallback_values"):
            data = wizard._handle_fallback_values(import_fields, data, options["fallback_values"])
        # 原生 Import 的分段 offset 指向规范化后的非空数据行序列。
        offset = int(options.get("skip", 0) or 0)
        header_offset = 1 if options.get("has_headers") else 0
        limit = options.get("limit")
        data = data[:limit] if limit else data
        sheet_name = options.get("sheet") or "CSV"
        started_at = self.started_at or fields.Datetime.now()
        current_keys = set()
        processed = 0
        for local_index, raw_row in enumerate(data):
            source_row = offset + local_index + header_offset + 1
            row_key = "%s:%08d" % (sheet_name, source_row)
            current_keys.add(row_key)
            previous = row_results.get(row_key, {})
            if previous.get("status") == "succeeded":
                row_results[row_key] = dict(previous, last_action="skipped", last_seen_fingerprint=fingerprint)
                processed += 1
                continue
            row = list(raw_row)
            row_fields = list(import_fields)
            currency_note = False
            try:
                self._validate_source_company(row_fields, row, self.company_id)
                self._validate_source_signature_fact(row_fields, row)
                row, row_fields, currency_note = self._normalize_source_currency(row_fields, row)
                with self.env.cr.savepoint():
                    result = self._load_one_contract_row(row_fields, row, row_key, options)
                    if result.get("ids"):
                        created = contract_model.browse(result["ids"][0])
                        row_results[row_key] = {
                            "row_key": row_key, "sheet": sheet_name, "source_row": source_row,
                            "status": "succeeded", "contract_id": created.id,
                            "attempts": int(previous.get("attempts", 0)) + 1,
                            "first_fingerprint": previous.get("first_fingerprint") or fingerprint,
                            "last_fingerprint": fingerprint, "currency_note": currency_note or False,
                        }
                    else:
                        message = self._format_import_error(result.get("messages") or [])
                        state = "duplicate" if "already exists" in message.casefold() else "failed"
                        row_results[row_key] = {
                            "row_key": row_key, "sheet": sheet_name, "source_row": source_row,
                            "status": state, "message": message, "attempts": int(previous.get("attempts", 0)) + 1,
                            "first_fingerprint": previous.get("first_fingerprint") or fingerprint,
                            "last_fingerprint": fingerprint, "currency_note": currency_note or False,
                        }
            except Exception as error:
                message = str(error)[:1000]
                state = "duplicate" if "already exists" in message.casefold() or "matching imported contract" in message.casefold() else "failed"
                row_results[row_key] = {
                    "row_key": row_key, "sheet": sheet_name, "source_row": source_row,
                    "status": state, "message": message, "attempts": int(previous.get("attempts", 0)) + 1,
                    "first_fingerprint": previous.get("first_fingerprint") or fingerprint,
                    "last_fingerprint": fingerprint, "currency_note": currency_note or False,
                }
            processed += 1
        # 本次修正版未包含的旧失败行保留原记录，不因新文件而误标成功/删除。
        attempted = [row_results[key] for key in current_keys]
        has_failures = any(row.get("status") in ("failed", "duplicate") for row in row_results.values())
        state = "partial" if has_failures else "done"
        finished_at = fields.Datetime.now()
        self._write_import_audit({
            "row_results": row_results,
            "state": state,
            "started_at": started_at,
            "finished_at": finished_at,
        })
        return {
            "ids": [row.get("contract_id") for row in attempted if row.get("contract_id") and row.get("status") == "succeeded" and row.get("last_action") != "skipped"],
            "messages": [
                {
                    "type": "error",
                    "priority": "error",
                    "message": row.get("message"),
                    # base_import 客户端按数据行索引显示失败；rows 是前端分组错误所需的完整范围。
                    "record": int(row.get("source_row", 1)) - header_offset - 1,
                    "rows": {
                        "from": int(row.get("source_row", 1)) - header_offset - 1,
                        "to": int(row.get("source_row", 1)) - header_offset - 1,
                    },
                }
                for row in attempted if row.get("status") in ("failed", "duplicate")
            ],
            "nextrow": offset + processed,
        }

    def _validate_source_company(self, fields_mapping, row, company):
        # 批次公司为唯一目标公司；文件中若映射公司列，值必须指向该公司。
        company_indexes = [index for index, field_name in enumerate(fields_mapping) if field_name and field_name.split("/")[0] == "company_id"]
        if not company_indexes:
            return
        allowed = {str(company.id).casefold(), (company.name or "").strip().casefold()}
        for index in company_indexes:
            value = str(row[index] or "").strip().casefold()
            if value and value not in allowed:
                raise ValidationError(self.env._("Every imported row must belong to the batch target company."))
        # 公司由批次选择，不把公司列传给原生 name_create/关系导入。
        for index in reversed(company_indexes):
            fields_mapping.pop(index)
            row.pop(index)

    def _validate_source_signature_fact(self, fields_mapping, row):
        # 历史签署事实不得被新档案的默认“未签署”替代；缺列或空值须由用户补齐后重试。
        indexes = [
            index for index, field_name in enumerate(fields_mapping)
            if field_name and field_name.split("/")[0] == "signature_status_id"
        ]
        if not indexes or not any(str(row[index] or "").strip() for index in indexes):
            raise ValidationError(self.env._("Source signature status is missing; provide the historical fact before importing."))

    def _normalize_source_currency(self, fields_mapping, row):
        indexes = [index for index, field_name in enumerate(fields_mapping) if field_name and field_name.split("/")[0] == "currency_id"]
        if not indexes:
            return row, fields_mapping, self.env._("Currency is not mapped; the draft will require currency verification.")
        raw_value = next((str(row[index] or "").strip() for index in indexes if str(row[index] or "").strip()), "")
        currency = self.env["res.currency"].search([("name", "=", raw_value.upper()), ("active", "=", True)], limit=1) if raw_value else False
        if currency:
            for index in indexes:
                row[index] = currency.name
            return row, fields_mapping, False
        note = self.env._("Unknown or blank source currency '%s' was preserved for review; the contract currency remains empty.", raw_value or "")
        for index in reversed(indexes):
            fields_mapping.pop(index)
            row.pop(index)
        return row, fields_mapping, note

    def _load_one_contract_row(self, import_fields, row, row_key, options):
        self.ensure_one()
        # 姓名相似匹配只报错转人工，不允许原生导入器自动新建联系人。
        context = {
            "allowed_company_ids": [self.company_id.id],
            "default_company_id": self.company_id.id,
            "default_currency_id": False,
            "import_file": True,
            "name_create_enabled_fields": {},
            "import_set_empty_fields": options.get("import_set_empty_fields", []),
            "_wd_contract_import_capability": _CONTRACT_IMPORT_CAPABILITY,
            "_wd_contract_import_batch_id": self.id,
            "_wd_contract_import_row_key": row_key,
        }
        contract = self.env["wd.contract"].with_user(self.env.user).with_context(**context)
        result = contract.load(import_fields, [row])
        return result

    @api.model
    def _format_import_error(self, messages):
        # 只将原生导入错误文本留作行审计，不复制整行合同数据到日志。
        return "\n".join(str(item.get("message") or item.get("type") or "Import failed") for item in messages)[:1000]


class BaseImportContractBatch(models.TransientModel):
    _inherit = "base_import.import"

    contract_batch_id = fields.Many2one("wd.contract.import.batch", string="Contract Import Batch", readonly=True)

    @api.model_create_multi
    def create(self, vals_list):
        batch_id = self.env.context.get("wd_contract_import_batch_id")
        prepared = []
        for incoming in vals_list:
            vals = dict(incoming)
            if batch_id:
                if vals.get("res_model") != "wd.contract":
                    raise AccessError(self.env._("A contract batch can only use the native importer for contracts."))
                batch = self.env["wd.contract.import.batch"].browse(batch_id).exists()
                if not batch:
                    raise AccessError(self.env._("The requested contract import batch is not available."))
                batch._check_batch_access("write")
                vals["contract_batch_id"] = batch.id
            elif vals.get("contract_batch_id"):
                raise AccessError(self.env._("A contract batch must be bound by its controlled action."))
            prepared.append(vals)
        return super().create(prepared)

    def write(self, vals):
        if "contract_batch_id" in vals or "res_model" in vals:
            raise AccessError(self.env._("The native import target and batch binding cannot be changed."))
        for wizard in self.filtered("contract_batch_id"):
            wizard.contract_batch_id._check_batch_access("write")
        return super().write(vals)

    def parse_preview(self, options, count=10):
        for wizard in self.filtered("contract_batch_id"):
            wizard.contract_batch_id._check_batch_access("write")
        return super().parse_preview(options, count=count)

    def execute_import(self, fields, columns, options, dryrun=False):
        batch = self.contract_batch_id
        if not batch:
            return super().execute_import(fields, columns, options, dryrun=dryrun)
        batch._check_batch_access("write")
        safe_options = dict(options)
        # 关闭 Many2one name_create，避免不确定主体在导入中被静默新建。
        safe_options["name_create_enabled_fields"] = {}
        if dryrun:
            batch._record_source_snapshot(self, fields, columns, safe_options)
            # Odoo 原生 Test 仍负责完整字段解析和 ORM 预执行，事务由 base_import 回滚。
            wizard = self.with_context(
                _wd_contract_import_capability=_CONTRACT_IMPORT_CAPABILITY,
                _wd_contract_import_dryrun=True,
                _wd_contract_import_batch_id=batch.id,
            )
            return super(BaseImportContractBatch, wizard).execute_import(fields, columns, safe_options, dryrun=True)
        return batch._process_native_rows(self, fields, columns, safe_options)
