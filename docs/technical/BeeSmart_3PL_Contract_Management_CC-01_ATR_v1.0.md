# BeeSmart 3PL Contract Management — CC-01 自动化测试报告（ATR）v1.0

| 项目 | 结果 |
|---|---|
| 工作包 | [CC-01 v1.0](BeeSmart_3PL_Contract_Management_CC-01_v1.0.md) |
| 目标数据库 | `odoo18ce_contract` |
| Odoo 运行时 | `18.0+e-20250619`（EE；Python 3.11.18） |
| 模块 | `wd_contract` `18.0.1.0.0` |
| 最终自动化结果 | **PASS：13 tests，0 failures，0 errors** |
| CE 运行证据 | 静态依赖检查通过；真实 CE runtime 验证保留为 CC-09 门禁 |

## 1. 执行命令与结果

在项目 Compose 目录使用项目级 override，先停止常驻 Odoo，再执行目标库模块升级和测试，最后恢复服务。关键命令：

```sh
docker compose -f compose.yaml \
  -f /Users/lijianqiang/Documents/odoo18ce_contract/compose.ipcc03-l2.override.yaml \
  run --rm --no-deps odoo -d odoo18ce_contract -u wd_contract \
  --test-enable --test-tags /wd_contract --stop-after-init
```

有统计日志的最终完整运行结果：

```text
wd_contract: 13 tests 0.52s 1896 queries
0 failed, 0 error(s) of 11 post-tests
UPGRADE_TEST_EXIT=0 RESTORE_EXIT=0
```

Odoo 的统计日志记为 13 tests，加载日志显示 11 个 post-install 测试方法；失败和错误均为 0。测试期间 Compose 报告既有 orphan/探针容器，本次未清理。

早期迭代中，测试发现无共享记录的阅读者查询应返回空记录集，以及 `unlink` 应先遵守 Odoo ACL 检查；修复后最终套件全通过。首轮安装另曾因 PO 缺少 Odoo 模块注释失败，已补齐并通过后续安装/升级；该项是翻译加载问题，不计入测试失败数。第一次把并发 worker 放入 `TransactionCase` 时，独立游标未能在测试运行器内返回；该次运行被超时终止，one-shot 容器停止且常驻服务恢复。确认无已提交测试业务记录后，将并发检查移到独立 Odoo Shell ORM 脚本并成功通过。

## 2. 覆盖与结果

| 测试领域 | 验证范围 | 结果 |
|---|---|---|
| 初始化数据与国际化 | 7 个分类、13 个状态；三维默认值；中文、荷兰语字段标签 | PASS |
| 合同默认值和编号 | EUR 默认、草稿状态、三个状态维度、全局唯一编号格式 | PASS |
| 月份边界编号 | 以 2026-12-31 和 2027-01-01 的 Odoo 日期上下文创建合同，编号分别匹配 `CT202612` / `CT202701` | PASS |
| 并发编号唯一性 | 独立 Odoo Shell ORM 测试脚本用 4 个独立事务并发创建实际合同，编号均不同；合同和用户回滚 | PASS |
| 预置配置升级保护 | 管理员编辑分类名称/排序/提醒天数；真实模块升级后值保留；测试后恢复原值 | PASS |
| 分类预警默认解析 | 新分类默认30；覆盖17解析为17；Odoo Integer 空值归一为0后回退30；无分类回退30 | PASS |
| 基础 ACL 和公司隔离 | 无业务角色拒绝；管理员、负责人和阅读者的记录访问；公司全局域 | PASS |
| 共享授权与撤销 | 受控 grant/revoke；直接 ORM create/write/unlink、伪造上下文拒绝；撤销留痕且失去访问 | PASS |
| 共享对象约束 | 授权操作者、合同和接收人公司访问及业务角色校验 | PASS |
| 关键字段服务端保护 | `code`、`company_id`、`owner_id` 的 create/write/RPC 风格改写拒绝；创建指派校验 | PASS |
| 状态模型约束 | 维度和语义 key 不可变；跨维度引用、错误卡片映射、默认值或被引用状态违规停用/删除拒绝 | PASS |
| 多业务组权限并集 | Admin+Owner、Owner+Reader、Admin+Reader、三组全有；授权并集仍受 `company_ids` 全局规则限制 | PASS |
| 测试数据回滚 | 测试用户和合同使用事务测试数据；安装后持久合同、共享记录数为 0 | PASS |

### 权限矩阵实测摘要

- Admin：可读取及维护获准公司内合同；共享变更走 `grant_read()` / `revoke_read()`；不能越过用户公司范围。
- Owner：可读本人负责或明确共享的合同；只可写本人负责合同；可对本人负责合同建立/撤销只读共享。
- Reader：仅可读明确共享给本人的合同；无创建、修改及共享管理能力。
- 无合同业务组及单独的 Odoo 系统管理员：没有合同记录访问权。
- 多组用户的组 ACL/组规则按 Odoo 规则取授权并集；全局公司规则仍限制最终记录范围。
- 分享模型的 ACL 提供 Odoo 方法执行前所需的最小 create/write 权限；模型重载拒绝直接 CRUD。服务方法经过操作者、目标合同、接收人和公司校验后，用进程内私有 capability 执行 ORM 写入，不使用 `sudo()`。

## 3. 静态和组件检查

| 检查 | 命令/方法 | 结果 |
|---|---|---|
| Python 语法 | `python3 -m compileall -q wd_contract` | PASS |
| 中文 PO | `msgfmt --check -o /dev/null wd_contract/i18n/zh_CN.po` | PASS |
| 荷兰语 PO | `msgfmt --check -o /dev/null wd_contract/i18n/nl_NL.po` | PASS |
| XML 结构 | Python `ElementTree` 解析 `wd_contract` 下 8 个 XML | PASS |
| 补丁空白检查 | `git diff --check` | PASS |
| 安装/升级 | 目标库 Odoo 模块安装及重复升级 | PASS |

升级后的 Odoo Shell ORM 只读核对：模块 `installed`；分类 7、状态 13；签署/有效/履约三维各有 1 个启用默认状态；合同 0、共享 0；基线公司 ID 5/6/7 和 EUR ID 125 均保持原值。数据库核对脚本使用 ORM 并回滚事务。

并发建档实测输出：

```text
CONCURRENT_CONTRACT_CREATE_PASS ['CT20261200045', 'CT20261200046', 'CT20261200047', 'CT20261200048']
```

测试脚本为 `wd_contract/tests/concurrent_contract_creation_check.py`，通过 Odoo Shell ORM 使用四个独立游标并发建立临时负责人及草稿合同，生成编号后回滚事务；未提交业务记录。配置保留验证后，分类 `Customer Logistics Service` 已通过 ORM 恢复为排序 10、预警 30 天。

## 4. 未覆盖和阶段边界

- 本 CC 不运行完整浏览器端业务 E2E；按实施计划安排在 CC-09。
- Odoo 18 `Integer` 会将空值归一为 `0`；本 CC 的分类解析 helper 将 `0` 视为未配置并回退系统默认30天。当前类别级 `0` 不作为显式零天提醒覆盖；若后续业务需要，应在 UAT 决策后调整字段表示。
- 当前开发 runtime 是 EE build。核心依赖清单及源码静态检查未发现 Enterprise 依赖，但不能据此声称 CE runtime 实测；CC-09 必须在真实 Odoo 18 CE 环境完成安装、升级和核心回归。
- Agent、Business API/Skill、Office Engine、ONLYOFFICE、AI、模板、文档版本及工作台后续能力不属于 CC-01 测试范围。

## 5. 结论

CC-01 所需自动化及组件级验证均通过，**ATR 结论：PASS**。EE 运行证据不能替代 CC-09 的 CE runtime 门禁。

---

**报告结束 — CC-01 ATR v1.0**
