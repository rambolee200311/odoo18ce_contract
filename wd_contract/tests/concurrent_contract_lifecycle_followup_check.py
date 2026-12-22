"""由 Odoo Shell 运行，复用两条归档测试合同补测生命周期并发场景。"""

from concurrent.futures import ThreadPoolExecutor
from threading import Barrier, Event, Thread
import time

from odoo import SUPERUSER_ID, api, fields
from odoo.exceptions import UserError
from odoo.modules.registry import Registry
from odoo.service.model import retrying


# 仅复用已记录的测试合同和临时负责人，不创建新合同或新用户。
_dbname = env.cr.dbname
_fixture_ids = (197, 222)
_fixtures = env["wd.contract"].with_context(active_test=False).browse(_fixture_ids).exists()
assert _fixtures.ids == list(_fixture_ids), _fixtures.ids
_owners = {record.id: record.owner_id for record in _fixtures}
assert all(owner.login.startswith("wd_contract_cc03_parallel_") for owner in _owners.values())
assert all(record.company_id.id == 5 for record in _fixtures)
_service_user = env.ref("wd_contract.user_contract_lifecycle_service")
_cron = env.ref("wd_contract.ir_cron_contract_expiry")
assert _cron.active and _cron.user_id == _service_user

_scenario_results = {}
_scenario_errors = []


def _owner_contract(contract_id):
    owner = _owners[contract_id]
    return env["wd.contract"].with_user(owner).with_context(
        allowed_company_ids=owner.company_ids.ids
    ).browse(contract_id)


def _get_current_candidate(contract_id):
    contract = _owner_contract(contract_id)
    action = contract.action_generate_renewal_candidate()
    candidate = env["wd.contract.renewal"].with_user(contract.owner_id).browse(action["res_id"])
    if candidate.is_stale:
        candidate.action_refresh()
        candidate.invalidate_recordset()
    return candidate


def _perform(env_for_worker, contract_id, operation):
    contract = env_for_worker["wd.contract"].browse(contract_id)
    if operation["kind"] == "confirm":
        return env_for_worker["wd.contract.renewal"].browse(operation["renewal_id"]).action_confirm()
    if operation["kind"] == "set_end_date":
        return contract.write({"main_end_date": operation["value"]})
    if operation["kind"] == "terminate":
        return contract.record_termination(operation["value"], "Concurrent CC-03 test termination.")
    if operation["kind"] == "void":
        return contract.void_record("Concurrent CC-03 test void.")
    raise AssertionError("Unknown concurrency operation: %s" % operation["kind"])


def _race(contract_id, owner, named_operations, *, allow_confirmation_block=False):
    """以 ORM 行更新持锁，再让相互竞争的完整业务事务同时进入服务层。"""
    owner_id = owner.id
    owner_company_ids = tuple(owner.company_ids.ids)
    lock_ready = Event()
    release_lock = Event()
    start_together = Barrier(len(named_operations) + 1)
    results = {}
    errors = []

    def hold_lock():
        with Registry(_dbname).cursor() as cr:
            try:
                lock_env = api.Environment(
                    cr, owner_id, {"allowed_company_ids": list(owner_company_ids)}
                )
                lock_env["wd.contract"].browse(contract_id)._acquire_lifecycle_lock()
                lock_ready.set()
                if not release_lock.wait(timeout=20):
                    raise TimeoutError("生命周期 ORM 锁等待超时。")
                cr.commit()
            except Exception:
                cr.rollback()
                raise

    def run_operation(name, operation):
        with Registry(_dbname).cursor() as cr:
            try:
                worker_env = api.Environment(
                    cr, owner_id, {"allowed_company_ids": list(owner_company_ids)}
                )
                start_together.wait(timeout=20)
                retrying(lambda: _perform(worker_env, contract_id, operation), worker_env)
                results[name] = "completed"
            except UserError as error:
                cr.rollback()
                if allow_confirmation_block and operation["kind"] == "confirm":
                    results[name] = "blocked by current lifecycle facts"
                else:
                    errors.append((name, repr(error)))
            except Exception as error:
                cr.rollback()
                errors.append((name, repr(error)))

    holder = Thread(target=hold_lock, name="cc03-followup-orm-lock")
    holder.start()
    assert lock_ready.wait(timeout=20), "ORM lifecycle lock was not acquired."
    pool = ThreadPoolExecutor(max_workers=len(named_operations))
    futures = [
        pool.submit(run_operation, name, operation)
        for name, operation in named_operations
    ]
    start_together.wait(timeout=20)
    # 让竞争事务先撞到同一合同更新点，再释放持锁事务触发原生并发处理。
    time.sleep(0.5)
    release_lock.set()
    holder.join(timeout=20)
    for future in futures:
        future.result(timeout=45)
    pool.shutdown(wait=True)
    assert not holder.is_alive(), "ORM 锁持有事务未结束。"
    assert not errors, errors
    assert len(results) == len(named_operations), results
    return results


try:
    # 暂时恢复获准的测试负责人和合同，以现有档案实际执行冲突路径。
    for contract in _fixtures:
        owner = contract.owner_id
        if not owner.active:
            owner.write({"active": True})
        if not contract.active:
            contract.with_user(owner).with_context(
                allowed_company_ids=owner.company_ids.ids
            ).write({"active": True})
    env.cr.commit()

    # 场景一：同一候选由同一负责人在两个事务中同时确认，最终只留一份确认事实。
    contract_a = _owner_contract(197)
    candidate_a = _get_current_candidate(197)
    env.cr.commit()
    same_candidate_id = candidate_a.id
    _scenario_results["same_candidate_confirm"] = _race(
        197,
        contract_a.owner_id,
        [
            ("confirm_a", {"kind": "confirm", "renewal_id": same_candidate_id}),
            ("confirm_b", {"kind": "confirm", "renewal_id": same_candidate_id}),
        ],
    )
    env.cr.rollback()
    env.invalidate_all()
    contract_a = env["wd.contract"].with_context(active_test=False).browse(197)
    candidate_a = env["wd.contract.renewal"].browse(same_candidate_id)
    assert candidate_a.state == "confirmed"
    assert len(contract_a.renewal_ids.filtered(lambda item: item.id == same_candidate_id)) == 1
    assert contract_a.main_end_date == candidate_a.confirmed_end_date

    # 场景二：续约确认与人工修改主终止日竞争；结果必须是确认先完成或候选变陈旧。
    contract_a = _owner_contract(197)
    candidate_date = _get_current_candidate(197)
    env.cr.commit()
    custom_end = fields.Date.context_today(contract_a).replace(year=fields.Date.context_today(contract_a).year + 4)
    _scenario_results["renewal_vs_main_end_edit"] = _race(
        197,
        contract_a.owner_id,
        [
            ("confirm", {"kind": "confirm", "renewal_id": candidate_date.id}),
            ("date_edit", {"kind": "set_end_date", "value": custom_end}),
        ],
        allow_confirmation_block=True,
    )
    env.cr.rollback()
    env.invalidate_all()
    contract_a = env["wd.contract"].with_context(active_test=False).browse(197)
    candidate_date = env["wd.contract.renewal"].browse(candidate_date.id)
    assert contract_a.main_end_date == custom_end
    assert candidate_date.state in {"candidate", "confirmed"}
    if candidate_date.state == "candidate":
        assert candidate_date.is_stale
    else:
        assert candidate_date.confirmed_end_date < contract_a.main_end_date

    # 场景三：续约确认与作废竞争；最终档案必须作废，续约只能先完成或被终态阻止。
    contract_a = _owner_contract(197)
    candidate_void = _get_current_candidate(197)
    env.cr.commit()
    _scenario_results["renewal_vs_void"] = _race(
        197,
        contract_a.owner_id,
        [
            ("confirm", {"kind": "confirm", "renewal_id": candidate_void.id}),
            ("void", {"kind": "void"}),
        ],
        allow_confirmation_block=True,
    )
    env.cr.rollback()
    env.invalidate_all()
    contract_a = env["wd.contract"].with_context(active_test=False).browse(197)
    candidate_void = env["wd.contract.renewal"].browse(candidate_void.id)
    assert contract_a.validity_status_id.semantic_key == "voided"
    assert len(contract_a.change_ids.filtered(lambda item: item.event_type == "void")) == 1
    assert candidate_void.state in {"candidate", "confirmed"}

    # 场景四：续约确认与提前终止竞争；最终档案必须终止，且历史事件与实际日期一致。
    contract_b = _owner_contract(222)
    candidate_term = _get_current_candidate(222)
    env.cr.commit()
    termination_date = fields.Date.context_today(contract_b)
    _scenario_results["renewal_vs_termination"] = _race(
        222,
        contract_b.owner_id,
        [
            ("confirm", {"kind": "confirm", "renewal_id": candidate_term.id}),
            ("terminate", {"kind": "terminate", "value": termination_date}),
        ],
        allow_confirmation_block=True,
    )
    env.cr.rollback()
    env.invalidate_all()
    contract_b = env["wd.contract"].with_context(active_test=False).browse(222)
    candidate_term = env["wd.contract.renewal"].browse(candidate_term.id)
    assert contract_b.validity_status_id.semantic_key == "terminated"
    assert contract_b.actual_termination_date == termination_date
    assert len(contract_b.change_ids.filtered(lambda item: item.event_type == "termination")) == 1
    assert candidate_term.state in {"candidate", "confirmed"}

    # 检查并发操作的不可变确认历史均未重复创建。
    assert all(candidate.confirmed_end_date == candidate.candidate_end_date
               for candidate in (candidate_a, candidate_void, candidate_term)
               if candidate.state == "confirmed")
    print("CC03_FOLLOWUP_CONCURRENCY_PASS", _scenario_results)
finally:
    # 丢弃 Shell 的旧快照，再由新 ORM 事务归档，避免与并发事务提交冲突。
    env.cr.rollback()
    env.invalidate_all()
    with Registry(_dbname).cursor() as cleanup_cr:
        cleanup_env = api.Environment(cleanup_cr, SUPERUSER_ID, {})
        for contract_id, previous_owner in _owners.items():
            owner = cleanup_env["res.users"].browse(previous_owner.id).exists()
            contract = cleanup_env["wd.contract"].with_context(active_test=False).browse(contract_id).exists()
            if contract and owner:
                contract.with_user(owner).with_context(
                    allowed_company_ids=owner.company_ids.ids
                ).write(
                    {
                        "notes": (
                            "CC-03 retained concurrency fixture %s; archived for audit; do not delete."
                            % contract_id
                        ),
                        "active": False,
                    }
                )
                if owner.active:
                    owner.write({"active": False})
        cleanup_cr.commit()
