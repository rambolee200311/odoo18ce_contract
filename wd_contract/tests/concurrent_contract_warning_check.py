"""通过 Odoo Shell 的独立 ORM 游标验证预警 Cron 并发去重。"""

from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta
from threading import Barrier
from unittest.mock import patch
import uuid

from odoo import SUPERUSER_ID, api, fields
from odoo.modules.registry import Registry
from odoo.service.model import retrying


# 仅创建专用测试合同/临时负责人；验收后归档并保留预警历史，不删除业务记录。
_dbname = env.cr.dbname
_company = env["res.company"].browse(5).exists()
assert _company, "Approved contract test company CO01 must exist."
_fixture_name = "CC-05 Warning Concurrency Dedup Fixture"
_contract = env["wd.contract"].sudo().with_context(active_test=False).search(
    [("name", "=", _fixture_name)], limit=1
)

if not _contract:
    _login = "cc05_warning_parallel_%s" % uuid.uuid4().hex[:10]
    _owner = env["res.users"].with_context(no_reset_password=True).create(
        {
            "name": "CC-05 Warning Concurrency Test Owner",
            "login": _login,
            "email": "%s@example.invalid" % _login,
            "company_id": _company.id,
            "company_ids": [(6, 0, [_company.id])],
            "groups_id": [
                (6, 0, [env.ref("base.group_user").id, env.ref("wd_contract.group_contract_owner").id])
            ],
        }
    )
    _today = fields.Date.context_today(env["wd.contract"])
    _contract_model = env["wd.contract"].with_user(_owner).with_context(
        allowed_company_ids=_owner.company_ids.ids
    )
    # 建立有效登记合同但暂缓警告同步，以便两个 Cron 事务竞争创建同一个来源事项。
    with patch.object(type(env["wd.contract.warning"]), "_sync_warning_dates", lambda model, contracts: True):
        _contract = _contract_model.create(
            {
                "name": _fixture_name,
                "company_id": _company.id,
                "owner_id": _owner.id,
                "category_id": env.ref("wd_contract.category_customer_logistics").id,
                "partner_name": "CC-05 Warning Concurrency Test Counterparty",
                "currency_id": env.ref("base.EUR").id,
                "signature_status_id": env.ref("wd_contract.status_signature_unsigned").id,
                "current_start_date": _today,
                "main_end_date": _today + timedelta(days=60),
            }
        )
        _contract.register()
        _contract.set_business_status(
            "validity", env.ref("wd_contract.status_validity_valid").id, "Concurrency test fixture."
        )
    assert not env["wd.contract.warning"].sudo().search_count([("contract_id", "=", _contract.id)])
else:
    _owner = _contract.owner_id
    if not _owner.active:
        _owner.write({"active": True})
    if not _contract.active:
        _contract.with_user(_owner).with_context(allowed_company_ids=_owner.company_ids.ids).toggle_active()

# 独立线程开始前提交测试夹具；后续所有读写仍经各自 Odoo ORM 环境。
env.cr.commit()
env.invalidate_all()
_contract = env["wd.contract"].sudo().with_context(active_test=False).search(
    [("name", "=", _fixture_name)], limit=1
)
_service = env.ref("wd_contract.user_contract_lifecycle_service")
_cron = env.ref("wd_contract.ir_cron_contract_warnings")
assert _contract.active and _contract.registration_state == "registered"
assert _contract.company_id == _company and _service.id != SUPERUSER_ID

_barrier = Barrier(2)
_failures = []


def _run_warning_cron(worker_name):
    with Registry(_dbname).cursor() as cr:
        try:
            worker_env = api.Environment(
                cr,
                _service.id,
                {
                    "allowed_company_ids": _service.company_ids.ids,
                    "cron_id": _cron.id,
                },
            )
            _barrier.wait(timeout=30)
            retrying(lambda: worker_env["wd.contract.warning"]._cron_process_warnings(), worker_env)
            cr.commit()
            return worker_name
        except Exception as error:
            cr.rollback()
            _failures.append((worker_name, repr(error)))
            raise


with ThreadPoolExecutor(max_workers=2) as _pool:
    _futures = [_pool.submit(_run_warning_cron, "cron-%s" % index) for index in (1, 2)]
    _results = [future.result(timeout=60) for future in _futures]

assert not _failures, _failures
# PostgreSQL 的 ORM 事务快照不会自动看到工作线程提交；回滚只读快照后再核验并发结果。
env.cr.rollback()
env.invalidate_all()
_contract = env["wd.contract"].sudo().with_context(active_test=False).search(
    [("name", "=", _fixture_name)], limit=1
)
_source_key = "expiry:%s" % fields.Date.to_string(_contract.main_end_date)
_warnings = env["wd.contract.warning"].sudo().search(
    [("contract_id", "=", _contract.id), ("source_key", "=", _source_key)]
)
_model_id = env["ir.model"]._get("wd.contract.warning").id
_todo_id = env.ref("mail.mail_activity_data_todo").id
_activities = env["mail.activity"].sudo().search(
    [
        ("res_model_id", "=", _model_id),
        ("res_id", "=", _warnings.id),
        ("activity_type_id", "=", _todo_id),
    ]
)
assert len(_warnings) == 1, _warnings.ids
assert _warnings.state == "pending"
assert len(_activities) == 1, _activities.ids

# 归档保留并取消唯一预警事项；临时负责人停用，测试合同/预警留档供审计。
_contract.with_user(_owner).with_context(allowed_company_ids=_owner.company_ids.ids).toggle_active()
_owner.write({"active": False})
env.cr.commit()
env.invalidate_all()
_retained_warning = env["wd.contract.warning"].sudo().search(
    [("contract_id", "=", _contract.id), ("source_key", "=", _source_key)]
)
assert len(_retained_warning) == 1 and _retained_warning.state == "cancelled"
print(
    "PASS concurrent_warning_dedup: contract=%s warning=%s activities=%s cron_workers=%s retained_state=%s"
    % (_contract.id, _retained_warning.id, len(_activities), _results, _retained_warning.state)
)
