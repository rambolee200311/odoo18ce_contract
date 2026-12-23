"""共享的固定测试主数据查找函数。"""


def get_fixed_test_company(env, name):
    # 远程 CE 使用独立数据库 ID；测试夹具按已确认公司名称查找，不依赖本地记录 ID。
    company = env["res.company"].search([("name", "=", name)], limit=1)
    if not company:
        raise AssertionError("The confirmed test company %r must exist." % name)
    return company
