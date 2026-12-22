"""通过 Odoo Shell 执行，使用独立 ORM 游标检查并发创建合同的编号唯一性。"""

from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
import uuid

from odoo import SUPERUSER_ID, api
from odoo.modules.registry import Registry


# 该脚本由 `odoo-bin shell` 的 `env` 执行上下文加载，不作为模块自动导入。
_dbname = env.cr.dbname
_worker_count = 4
_company_id = 5
_internal_group_id = env.ref("base.group_user").id
_owner_group_id = env.ref("wd_contract.group_contract_owner").id
_barrier = Barrier(_worker_count)


def _next_contract_number(worker_id):
    # 各 worker 独立建立临时负责人并实际调用合同 create；事务回滚只留下合法编号空号。
    with Registry(_dbname).cursor() as _cr:
        try:
            _worker_env = api.Environment(_cr, SUPERUSER_ID, {})
            _login = "wd_contract_parallel_%s_%s" % (worker_id, uuid.uuid4().hex[:8])
            _owner = _worker_env["res.users"].with_context(no_reset_password=True).create(
                {
                    "name": "CC-01 Parallel Owner %s" % worker_id,
                    "login": _login,
                    "email": "%s@example.invalid" % _login,
                    "company_id": _company_id,
                    "company_ids": [(6, 0, [_company_id])],
                    "groups_id": [(6, 0, [_internal_group_id, _owner_group_id])],
                }
            )
            _barrier.wait(timeout=20)
            _contract = _worker_env["wd.contract"].with_user(_owner).with_context(
                allowed_company_ids=[_company_id], ir_sequence_date="2026-12-22"
            ).create({"name": "Concurrent contract fixture %s" % worker_id, "company_id": _company_id})
            return _contract.code
        finally:
            _cr.rollback()


with ThreadPoolExecutor(max_workers=_worker_count) as _pool:
    _numbers = list(_pool.map(_next_contract_number, range(_worker_count)))

assert len(set(_numbers)) == _worker_count, "并发建档产生重复合同编号。"
assert all(_number.startswith("CT202612") for _number in _numbers), _numbers
print("CONCURRENT_CONTRACT_CREATE_PASS", sorted(_numbers))

# 主 Odoo Shell 连接只读复核，不提交任何业务数据。
env.cr.rollback()
