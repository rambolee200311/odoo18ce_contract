"""由 Odoo Shell 运行，使用独立 ORM 事务竞争续约确认与自动到期。"""

from concurrent.futures import ThreadPoolExecutor
from datetime import date
from threading import Barrier, Event, Thread
import time
import uuid

from odoo import api, fields
from odoo.modules.registry import Registry
from odoo.service.model import retrying


# 固定复用确认基线，不创建或修改公司、分类、币种、状态等主数据。
_dbname = env.cr.dbname
_company = env["res.company"].browse(5).exists()
assert _company, "确认基线公司 CO01 必须存在。"
_owner_group = env.ref("wd_contract.group_contract_owner")
_service_user = env.ref("wd_contract.ir_cron_contract_expiry").user_id
_cron = env.ref("wd_contract.ir_cron_contract_expiry")
assert _cron.active and _cron.user_id == _service_user
assert set(_service_user.company_ids.ids) == {5, 6, 7}
assert not _service_user.has_group("base.group_system")

_login = "wd_contract_cc03_parallel_%s" % uuid.uuid4().hex[:10]
_partner_defaults = {}
if "autopost_bills" in env["res.partner"]._fields:
    _partner_defaults["default_autopost_bills"] = env["res.partner"].default_get(
        ["autopost_bills"]
    ).get("autopost_bills", "ask")
_owner = env["res.users"].with_context(
    no_reset_password=True, **_partner_defaults
).create(
    {
        "name": "CC-03 Parallel Lifecycle Owner",
        "login": _login,
        "email": "%s@example.invalid" % _login,
        "company_id": _company.id,
        "company_ids": [(6, 0, [_company.id])],
        "groups_id": [(6, 0, [env.ref("base.group_user").id, _owner_group.id])],
    }
)
_today = fields.Date.context_today(env["wd.contract"])
_contract = env["wd.contract"].with_user(_owner).with_context(
    allowed_company_ids=[_company.id]
).create(
    {
        "name": "CC-03 ORM concurrency fixture",
        "company_id": _company.id,
        "owner_id": _owner.id,
        "category_id": env.ref("wd_contract.category_customer_logistics").id,
        "partner_name": "CC-03 concurrency test counterparty",
        "currency_id": env.ref("base.EUR").id,
        "current_start_date": date(_today.year, 1, 1),
        "main_end_date": date(_today.year, 11, 30),
        "original_start_date": date(_today.year, 1, 1),
        "original_end_date": date(_today.year, 11, 30),
        "renewal_interval": 1,
        "renewal_unit": "year",
    }
)
_contract.register()
_contract.set_business_status(
    "validity",
    env.ref("wd_contract.status_validity_valid").id,
    "Concurrency fixture based on verified test dates.",
)
_candidate_action = _contract.action_generate_renewal_candidate()
_renewal_id = _candidate_action["res_id"]
_contract_id = _contract.id
_owner_id = _owner.id
_service_uid = _service_user.id
_service_company_ids = tuple(_service_user.company_ids.ids)
_cron_id = _cron.id
env.cr.commit()

# 持锁事务仅通过生命周期方法的 ORM 更新取得合同记录锁。
_lock_ready = Event()
_release_lock = Event()
_start_together = Barrier(3)
_results = {}
_errors = []


def _hold_orm_lock():
    with Registry(_dbname).cursor() as _cr:
        try:
            _lock_env = api.Environment(_cr, _owner_id, {"allowed_company_ids": [_company.id]})
            _lock_contract = _lock_env["wd.contract"].browse(_contract_id)
            _lock_contract._acquire_lifecycle_lock()
            _lock_ready.set()
            if not _release_lock.wait(timeout=20):
                raise TimeoutError("生命周期 ORM 锁等待超时。")
            _cr.commit()
        except Exception:
            _cr.rollback()
            raise


def _run_renewal_confirmation():
    with Registry(_dbname).cursor() as _cr:
        try:
            _worker_env = api.Environment(_cr, _owner_id, {"allowed_company_ids": [_company.id]})
            _start_together.wait(timeout=20)
            def _confirm():
                _worker_env["wd.contract.renewal"].browse(_renewal_id).action_confirm()

            retrying(_confirm, _worker_env)
            _results["renewal"] = "confirmed"
        except Exception as _error:
            _cr.rollback()
            _errors.append(("renewal", repr(_error)))


def _run_expiry_job():
    with Registry(_dbname).cursor() as _cr:
        try:
            _worker_env = api.Environment(
                _cr, _service_uid, {"allowed_company_ids": list(_service_company_ids)}
            )
            _start_together.wait(timeout=20)
            def _expire():
                _worker_env["wd.contract"].with_context(cron_id=_cron_id)._cron_mark_expired_contracts()

            retrying(_expire, _worker_env)
            _results["expiry"] = "ran-as-configured-cron-user"
        except Exception as _error:
            _cr.rollback()
            _errors.append(("expiry", repr(_error)))


_holder = Thread(target=_hold_orm_lock, name="cc03-orm-lock-holder")
_holder.start()
assert _lock_ready.wait(timeout=20), "ORM lifecycle lock was not acquired."
_pool = ThreadPoolExecutor(max_workers=2)
_renewal_future = _pool.submit(_run_renewal_confirmation)
_expiry_future = _pool.submit(_run_expiry_job)
_start_together.wait(timeout=20)
# 两个操作已同时到达调用边界，持锁事务短暂保持记录忙碌以形成真实竞争。
time.sleep(0.5)
_release_lock.set()
_holder.join(timeout=20)
_renewal_future.result(timeout=40)
_expiry_future.result(timeout=40)
_pool.shutdown(wait=True)
assert not _holder.is_alive(), "ORM 锁持有事务未结束。"
assert not _errors, _errors

# 主事务失效 ORM 缓存后核对允许的并发结果及审计身份。
_contract.invalidate_recordset(
    ["current_start_date", "main_end_date", "validity_status_id", "lifecycle_revision", "message_ids"]
)
_renewal = env["wd.contract.renewal"].browse(_renewal_id)
_renewal.invalidate_recordset()
assert _renewal.state == "confirmed"
assert _contract.main_end_date == _renewal.confirmed_end_date
assert _contract.current_start_date == _renewal.confirmed_start_date
assert _contract.main_end_date >= _today
assert _contract.validity_status_id.semantic_key in {"valid", "expired"}
assert len(_contract.renewal_ids) == 1
if _contract.validity_status_id.semantic_key == "expired":
    _expiry_notes = _contract.message_ids.filtered(
        lambda _message: "Automatically marked expired" in (_message.body or "")
    )
    assert _expiry_notes and _expiry_notes[-1].author_id == _service_user.partner_id
else:
    assert _contract.validity_status_id.semantic_key == "valid"

# 使用标准 active 归档并停用临时测试负责人；保留审计与已确认续约历史。
_contract.with_user(_owner).write({"active": False})
_owner.write({"active": False})
env.cr.commit()
print(
    "CONCURRENT_CONTRACT_LIFECYCLE_PASS",
    {
        "contract_id": _contract_id,
        "renewal_id": _renewal_id,
        "renewal_confirmed": _renewal.state,
        "validity_status": _contract.validity_status_id.semantic_key,
        "main_end_date": str(_contract.main_end_date),
        "archived": not _contract.active,
        "owner_user_id": _owner_id,
        "service_user_id": _service_uid,
        "operations": _results,
    },
)
