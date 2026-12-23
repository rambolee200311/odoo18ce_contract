"""通过 Odoo Shell/ORM 独立事务并发执行两份相同合同导入。"""

from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
import csv
from io import StringIO
import uuid

from odoo import api
from odoo.modules.registry import Registry


_target_db = "odoo18ce_contract"
assert env.cr.dbname == _target_db, "CC-07 concurrent check must target odoo18ce_contract."
_company = env["res.company"].browse(5).exists()
_owner_group = env.ref("wd_contract.group_contract_owner")
assert _company and _owner_group
_owner = env["res.users"].search([
    ("active", "=", True), ("company_ids", "in", _company.id), ("groups_id", "in", _owner_group.id)
], limit=1)
assert _owner and _company in _owner.company_ids
_fields = ["name", "partner_name", "original_contract_number", "signature_status_id", "currency_id"]
_columns = ["contract name", "counterparty", "original number", "signature status", "currency code"]
_options = {
    "has_headers": True,
    "separator": ",",
    "quoting": '"',
    "skip": 0,
    "date_format": "%Y-%m-%d",
    "datetime_format": "%Y-%m-%d %H:%M:%S",
    "float_thousand_separator": ",",
    "float_decimal_separator": ".",
    "import_set_empty_fields": [],
}
_source_number = "CC07-RACE-%s" % uuid.uuid4().hex[:10]
def _payload_for(batch_id):
    # 两批重复导入使用完全相同的字节，覆盖 Odoo filestore 的同内容并发保存边界。
    _csv = StringIO()
    _writer = csv.writer(_csv)
    _writer.writerow(_columns)
    _writer.writerow(["Concurrent fixture", "Synthetic Counterparty", _source_number, "Unsigned", "EUR"])
    return _csv.getvalue().encode("utf-8")


# 创建两条持久批次后提交，使两个 worker 能用独立 ORM 游标并发领取同一身份。
_batch_model = env["wd.contract.import.batch"].with_user(_owner).with_context(allowed_company_ids=[_company.id])
_batches = _batch_model.create([
    {"name": "CC-07 concurrent import A", "company_id": _company.id},
    {"name": "CC-07 concurrent import B", "company_id": _company.id},
])
_batch_ids = _batches.ids
env.cr.commit()
_barrier = Barrier(2)


def _run_import(batch_id):
    # 各 worker 仅经 Odoo ORM 创建 transient、上传原生 CSV 并执行 base_import 集成路径。
    with Registry(_target_db).cursor() as _cr:
        _worker_env = api.Environment(_cr, _owner.id, {"allowed_company_ids": [_company.id]})
        _batch = _worker_env["wd.contract.import.batch"].browse(batch_id)
        _wizard = _worker_env["base_import.import"].with_context(
            allowed_company_ids=[_company.id], wd_contract_import_batch_id=batch_id
        ).create({"res_model": "wd.contract"})
        _wizard.write({"file": _payload_for(batch_id), "file_name": "cc07-race-%s.csv" % batch_id, "file_type": "text/csv"})
        _barrier.wait(timeout=30)
        _result = _wizard.execute_import(_fields, _columns, dict(_options), dryrun=False)
        _cr.commit()
        _batch.invalidate_recordset(["row_results", "state"])
        _row = _batch.row_results.get("CSV:00000002", {})
        return {"batch_id": batch_id, "status": _row.get("status"), "contract_id": _row.get("contract_id"), "message_count": len(_result.get("messages", []))}


with ThreadPoolExecutor(max_workers=2) as _pool:
    _results = list(_pool.map(_run_import, _batch_ids))

# 只用 ORM 查询本次临时唯一编号，断言并发请求最多创建一条合同。
env.cr.rollback()
_count = env["wd.contract"].with_user(_owner).with_context(allowed_company_ids=[_company.id]).search_count(
    [("company_id", "=", _company.id), ("original_contract_number", "=", _source_number)]
)
_statuses = sorted(result["status"] for result in _results)
assert _count == 1, {"count": _count, "results": _results}
assert _statuses.count("succeeded") == 1 and len(_statuses) == 2, _results
assert any(status in ("duplicate", "failed") for status in _statuses), _results
print("CC07_CONCURRENT_IMPORT_PASS", {"batch_ids": _batch_ids, "statuses": _statuses, "contract_count": _count})
