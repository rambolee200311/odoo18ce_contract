# CC-02 v1.0 实施记录（IHR）

## 1. 实施结论

**CC-02 v1.0：PASS，用户已批准并于 2026-12-22 正式关闭。** 本次仅执行冻结的合同档案、登记、负责人转移、档案补充活动和归档/恢复范围；未提前实现 CC-03，也未执行浏览器 HVR。

自动化验收详情见 [CC-02 ATR v1.0](BeeSmart_3PL_Contract_Management_CC-02_ATR_v1.0.md)。

## 2. 时间线与环境操作

2026-12-22（Asia/Shanghai）在一次性实施授权下操作：

1. 阅读并遵循通用 `odoo-docker-dev` Skill 与项目 Docker 开发指南；核对项目级只读源码挂载和目标数据库 `odoo18ce_contract`。
2. 将冻结 CC-02 工作包 v0.1 评审稿整理冻结为 v1.0；当时 AGENTS 项目状态同步为“冻结、执行中”。
3. 检查 Odoo 8070 服务为 `Up`；停止常驻 `odoo` 服务，防止和 one-shot 进程同时访问同一数据库/Filestore。
4. 使用 Odoo 官方 CLI 对 `odoo18ce_contract` 执行 `-u wd_contract` 并运行 `/wd_contract` 全套自动测试。多轮实现与测试断言问题均修正后，最终运行退出码为 0，18 tests、0 failures、0 errors。
5. 使用 Odoo Shell ORM 只读复核模块版本、测试残留、预置数据与公司，然后回滚只读 Shell 事务。
6. 恢复原 Compose 服务 `odoo`。容器状态 `Up`；授权宿主 HTTP 探测登录页为 `303`，符合启用多数据库选择器的预期。

环境未使用 `down`、`--remove-orphans`、容器重建、数据库删除/恢复、卷删除或 Docker 配置修改。Compose 提示旧的一次性/探针容器为 orphan；本次未对这些既有容器采取操作。

## 3. 实际交付与修改文件

### 冻结工作包及项目记录

- `docs/technical/BeeSmart_3PL_Contract_Management_CC-02_v1.0.md`：冻结工作包，载明七项必填持续约束、唯一档案补充活动、负责人活动移交、不适用反馈及归档/恢复边界。
- `AGENTS.md`：实施期间状态曾更新为 CC-02 v1.0 冻结、执行中；测试完成后记录 PASS。用户于 2026-12-22 批准 ATR/IHR 并正式关闭 CC-02，项目状态现为 PASS。
- `docs/technical/BeeSmart_3PL_Contract_Management_CC-02_ATR_v1.0.md`：本次独立自动化测试报告。
- `docs/technical/BeeSmart_3PL_Contract_Management_CC-02_IHR_v1.0.md`：本次独立实施记录。

### 模块源码

- `wd_contract/models/contract.py`：增加档案事实字段和正式登记七项验证；登记后普通 ORM/RPC 仍验证字段；只允许受控登记/负责人转移；缺项唯一活动同步；活动负责人转移；标准归档保留活动；登记及转交使用 Chatter 事件记录操作者和时间。
- `wd_contract/models/contract_owner_transfer_wizard.py`：仅新增 Odoo `TransientModel` 负责人选择向导；不新增持久业务模型。
- `wd_contract/models/__init__.py`：导入该临时向导。
- `wd_contract/security/ir.model.access.csv`：为 Admin/Owner 授予临时向导必要 ACL；合同主模型权限沿用 CC-01。
- `wd_contract/views/contract_views.xml`、`wd_contract/views/owner_transfer_wizard_views.xml`：档案字段、登记/转交/归档/恢复操作及向导界面；所有操作仍由服务端方法验证。
- `wd_contract/__manifest__.py`：版本升为 `18.0.2.0.0`，声明 LGPL-3，并载入向导视图；没有新增第三方/Enterprise 依赖。
- `wd_contract/i18n/zh_CN.po`、`wd_contract/i18n/nl_NL.po`：新增字段、视图、提示和活动文本译文及 Odoo 字段/视图引用。
- `wd_contract/tests/test_contract_security.py`：新增 5 项 CC-02 自动化测试；保留并运行全部 CC-01 回归。

## 4. 关键实现与源码核验

### 登记和必填约束

- 七项登记事实为合同名称、分类、我方公司、对方主体名称、负责人、币种、有效启用的签署状态。
- `register()` 仅允许可访问记录的当前负责人或合同管理员；登记失败不更改状态；重复登记幂等。
- `write()` 对登记后的合同以更新后数据复核七项必填，阻止普通写入清空字段；`registration_state` 只能通过进程内 capability 对象触发草稿→已登记的唯一变更。普通 JSON/RPC 上下文不能伪造对象身份。
- `code`、`company_id` 继续受普通写保护；`owner_id` 只允许由受控 `change_owner()` 变更。新负责人必须启用、可访问合同公司并拥有合同 Owner/Admin 组。

### 负责人转移与 Odoo Mail Activity 权限

源码核查发现 Odoo 18 的 `mail.activity.write(user_id=...)` 在写后会为新负责人订阅合同。若先更新合同 owner，原负责人可能因公司/负责人 Record Rule 失去合同访问权，核心回调随后失败。因此实现顺序为：当前负责人仍可访问时，先将现有补充活动指派给已验证的新负责人、由核心机制完成订阅并记录交接消息，再受控变更合同 owner。整个动作在同一 ORM 事务内；失败时整体回滚。未创建 share，也未使用 `sudo()`。

### Odoo 原生归档与活动保留

源码核查发现 Odoo 18 `mail.activity.mixin.write()` 在写 `active=False` 时会以 `sudo()` 删除该记录上的所有 `mail.activity`。直接使用 mixin 默认行为会违反本 CC 保留活动/历史约束。

合同模型在已执行 ACL/Record Rule 和七项校验后，仅对 `active=False` 的单字段写入绕过这一删除副作用，使用基础 ORM `write()` 改变 `active`。如果同一请求还含其他字段，其他字段先走完整继承链，再仅写 `active`。普通 `write()` 权限检查仍生效；没有调用 `sudo()`，也未改变签署/有效/履约状态、登记状态、共享、消息或活动。标准 `action_archive()` / `action_unarchive()` 仍走 Odoo active 语义和当前用户写权限。

## 5. 自动测试与调整轨迹

最终命令和用例统计见 ATR。前三轮失败/错误为真实实现发现：

1. 首轮：活动转交发生在 owner 写入后，引发 Odoo 活动回调访问错误；归档调用 Odoo mail mixin 会删除待办。将转交活动移到 owner 更新之前，并审查 mixin 行为。
2. 第二轮：发现删除活动发生在 mixin 的 `write()`，仅覆盖 `toggle_active()` 无效。补充精准的 `active=False` ORM 写分支，保留权限和数据完整性。
3. 第三轮：新增字段 `msgid` 缺少 Odoo model-field 引用，运行时字段仍显示英文。补齐 PO 元数据引用并通过实际 `fields_get()` 中荷译文断言。
4. 为直接断言 Chatter 字段，测试先遇到 `tracking_value_ids` 的 Odoo 字段组限制；改用测试框架管理员环境读取，不扩大产品用户权限。随后验证确认 `tracking=True` 本身未产生稳定可查的跟踪行，因此登记增加显式 Chatter 事件，负责人转交本来就有前后值事件。
5. 最终轮：Odoo 汇总 `wd_contract: 18 tests 0.89s 2969 queries`；16 post-tests；0 failed、0 error；退出码 0。简体中文/荷兰语新增字段和向导翻译断言、七项逐项缺失候选，以及登记/负责人变更事件作者时间断言通过。

本机静态检查：`compileall`、XML `ElementTree` 解析、两种语言 `msgfmt --check`、重复 `msgid` 和 `git diff --check` 均通过。

## 6. 数据影响与边界复核

数据库操作均显式指定 `odoo18ce_contract`；模块升级仅写入授权范围内的 `wd_contract` 模型/字段/临时模型 ACL/视图/翻译元数据。自动化测试通过 Odoo 测试事务；最终 Shell 查询只使用 ORM 并回滚。

最终只读 ORM 结果：

| 项目 | 结果 |
|---|---|
| `wd_contract` | `installed`，`18.0.2.0.0` |
| 合同记录（含归档） | 0 |
| `wd.contract.share` 记录 | 0 |
| 测试用户（登录名 `wd_contract_%`） | 0 |
| 预置分类/状态 | 7 / 13 |
| 负责人向导 | `wd.contract.owner.transfer.wizard`，`transient=True` |
| CO01/CO02/CO03 公司 ID 5/6/7 | 名称与执行前基线一致 |

没有新增/改动测试主数据，没有手工测试数据需要清理；未改变固定用户权限、EUR、共享 PostgreSQL 配置或其他项目。禁止的直接 SQL、`psql`、`psycopg2`、数据库直连及 `env.cr.execute()` 均未使用。

## 7. 异常处理与限制

- 首次 Shell ORM 复核尝试经 Compose 默认包装器传 `shell` 时得到 `odoo-bin server: unrecognized parameters: 'shell'`；未建立 Shell 会话、未访问/修改数据。随后在一次性容器中按环境入口的安全参数生成临时容器配置，并直接调用 `odoo-bin shell -c ... -d odoo18ce_contract --no-http`，ORM 查询成功。
- 服务 `up -d` 刚返回 `Started` 时，第一次沙盒内 curl 未连通；随后容器检查为 `Up` 且 8069 正在监听。使用授权宿主 HTTP 检查确认 `127.0.0.1:8070/web/login` 返回 `303`。该 `303` 是数据库选择器跳转，不是故障。
- 测试运行时为 EE 镜像；真实 CE runtime 验证保留到 CC-09。
- 没有执行模拟人工浏览器流程；这是中间 CC 的计划安排，不构成 CC-02 阻断。
- 没有安装 Agent/ONLYOFFICE/Office Engine 集成或修改依赖项目。

## 8. CC-03 READY/BLOCKED

**CC-03 READY。** 冻结 Implementation Plan 将 CC-02 列为 CC-03 前置；本次必需测试、权限、数据边界均通过，模块保持安装且服务恢复。CC-03 v0.1 Draft 已另行起草并提交评审；该 READY 不代表 CC-03 已获实施授权或已实施。
