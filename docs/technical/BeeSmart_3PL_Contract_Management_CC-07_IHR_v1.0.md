# BeeSmart 3PL Contract Management — CC-07 实施记录（IHR）v1.0

| 项目 | 值 |
|---|---|
| CC | CC-07 历史合同导入 |
| 日期 | 2026-12-23（Asia/Shanghai） |
| 目标环境 | Docker `bee-smart-ipcc03-l2-odoo-1`，`127.0.0.1:8070` |
| 目标数据库 | `odoo18ce_contract`（仅此库） |
| 模块 | `wd_contract`，版本 `18.0.7.0.0` |
| 结果 | **PASS — 实施和必需自动化/组件验证完成；用户于 2026-12-23 正式关闭 CC-07** |

## 1. 实施摘要

实现单一持久模型 `wd.contract.import.batch`，复用目标环境真实 Odoo 18 `base_import` 客户端、CSV/XLSX 解析、字段映射、预览、Test 与 ORM 导入。新增最小批次上下文传递，不另建通用导入引擎或逐行模型。历史导入合同一律登记为草稿；签署状态按用户映射事实保留；未登记的合同不启动生命周期或预警。缺失/未知币种留空并在批次行审计中保留待核实信息。

批次源文件只允许发起人或目标公司合同管理员读取；合同 ACL/Record Rules 仍单独校验。来源文件指纹与稳定行 ID 分开保存。成功行在新版本文件中跳过，失败行可在原批次修正后重试。针对 Odoo filestore 对同字节并发写入的短暂碰撞，仅增加本地有限重试，不创建通用重试框架。

历史签署状态必须由来源明确提供；缺列或空值的导入行失败并保留修正机会，不能套用一般建档的“未签署”默认状态。

## 2. 代码及配置变更

| 文件 | 变更 |
|---|---|
| `wd_contract/__manifest__.py` | 升级模块版本至 `18.0.7.0.0`；声明 CE 原生 `base_import` 依赖、导入页面 JS 资源及 ACL/规则/视图 |
| `wd_contract/models/contract_import_batch.py` | 新增唯一持久导入批次模型、源文件/指纹历史、JSON 行审计、受控访问、原生导入调用、失败行重试及同文件 filestore 碰撞有限重试 |
| `wd_contract/models/contract.py` | 添加导入批次/稳定行/重复身份来源字段及唯一约束；受控 ORM 导入强制草稿、保留来源签署事实、未知币种留空；正式登记仍要求币种 |
| `wd_contract/models/__init__.py` | 注册导入批次模型 |
| `wd_contract/security/ir.model.access.csv`、`wd_contract/security/contract_import_rules.xml` | 限定合同负责人/公司合同管理员访问批次；按公司过滤；禁止批次删除 |
| `wd_contract/views/contract_import_batch_views.xml`、`wd_contract/views/contract_menus.xml` | 提供批次、来源文件、行结果、重试操作及菜单 |
| `wd_contract/static/src/contract_import_context.js` | 把受控客户端动作的上下文传给 Odoo 原生 `base_import.import` transient |
| `wd_contract/i18n/zh_CN.po`、`wd_contract/i18n/nl_NL.po` | 为新增界面及提示补齐简体中文/荷兰语翻译 |
| `wd_contract/tests/test_contract_import_batch.py` | 新增 8 项导入、状态、签署事实缺失、币种、重试、成功行保护、权限、动作上下文及关联合同隔离测试 |
| `wd_contract/tests/concurrent_contract_import_check.py` | 新增 Odoo Shell 并发组件脚本；两个独立 ORM cursor、同批次内容、重复合同编号 |
| `wd_contract/tests/__init__.py` | 注册导入自动化测试 |
| `AGENTS.md` | 更新当前冻结基线、CC-06 正式 PASS、CC-07 验证状态和 CC-08 READY |
| SRS/BD/TDD/Implementation Plan v1.4/v1.4/v1.6/v1.5 与 CC-07 v1.0 | 同步已确认 U-25、原生导入边界和本次执行证据 |
| `docs/technical/BeeSmart_3PL_Contract_Management_CC-07_ATR_v1.0.md` | 独立自动化与组件验收报告 |

## 3. 测试数据库 ORM 影响

模块升级和回归只作用于 `odoo18ce_contract`。全量 Odoo 测试套件在各自事务内回滚；未修改固定测试主数据、用户组、基础配置、其他数据库、Provider、Docker 配置或真实合同。数据库访问由 Odoo ORM 完成，所有可持久测试合同/批次通过 Odoo Shell ORM 创建与核验，没有使用 psql、psycopg2 或直接 SQL。

并发验证产生并保留以下合成测试记录。导入批次模型禁止删除，故运行诊断记录亦保留：

| 批次 ID | 名称 | 状态/行结果 | 关联合同 | 说明 |
|---:|---|---|---|---|
| 25 | CC-07 concurrent import A | `done` / 1 成功 | 合同 1197，`CT20261201234` | 首轮相同文件竞态诊断的一侧完成 |
| 26 | CC-07 concurrent import B | `draft` / 0 行 | 无 | 首轮相同内容 filestore 碰撞后保留的空批次 |
| 27 | CC-07 concurrent import A | `partial` / 1 失败 | 无 | 后续不同源文件并发诊断的一侧；唯一性阻止重复 |
| 28 | CC-07 concurrent import B | `done` / 1 成功 | 合同 1198，`CT20261201235` | 后续不同源文件并发诊断的一侧 |
| 43 | CC-07 concurrent import A | `done` / 1 成功 | 合同 1307，`CT20261201346` | 前一轮同字节并发验证的一侧 |
| 44 | CC-07 concurrent import B | `partial` / 1 失败 | 无 | 前一轮同 SHA-256 文件经有限存储重试，重复身份校验拒绝创建 |
| 53 | CC-07 concurrent import A | `partial` / 1 失败 | 无 | 最终同字节并发验收；相同指纹重复行被拒绝 |
| 54 | CC-07 concurrent import B | `done` / 1 成功 | 合同 1363，`CT20261201403` | 最终并发验收唯一成功记录 |

合同 1197、1198、1307、1363 均为合成、未登记的草稿；记录未删除。最终并发对批次 53/54 的源文件 SHA-256 一致（`4b31ce52c773ff35aa180b2eb62b07f20bf84ad3fce8ae4a8295307dc07ef791`），只有合同 1363 一条记录。其他模块用例的测试事务回滚；PostgreSQL sequence 可能因测试而递增，不涉及固定主数据。

## 4. 执行与恢复记录

- 运行模块升级与 `--test-enable --test-tags /wd_contract` 时，先停止目标 Odoo 服务，升级/测试完成后恢复同一服务；未重建容器或修改 Compose 配置。
- 最终回归命令及测试明细见独立 ATR v1.0；最终结果为 65 项通过、0 failed、0 errors。
- Odoo Shell 并发核验独立使用两个 ORM cursor 和独立事务，目标数据库在脚本中断言为 `odoo18ce_contract`。最终批次 53/54 同指纹，成功 1 条、重复拒绝 1 条。
- 服务最终 `Up`，`http://127.0.0.1:8070/web/login` 返回 HTTP 303。
- 首轮升级遇到 Odoo PO 模块注释格式错误，修复并以 `msgfmt --check` 和模块升级复核。初版导入用例遇到原生 Many2one 子字段限制，按原生字段映射现有记录后通过。全过程问题与重试均记录于 ATR。
- 未执行完整浏览器 HVR；未运行或实施 CC-08。

## 5. 权限、数据边界及遗留事项

- 批次源文件在 `ir.attachment.check("read")` 的 Odoo 核心关联记录权限路径实测：发起人和公司合同管理员通过，另一负责人拒绝；关联合同仍独立执行合同 Record Rules。
- 本次未做浏览器 `/web/content` 下载端到端 HVR；此项随最终业务流程在 CC-09 完成。
- 当前镜像不是独立纯 CE 验证环境；模块清洁安装/升级和核心回归需在隔离 CE 环境于 CC-09 留证。
- 未使用五份真实合同样本进行历史台账导入；仅使用测试合成 CSV 行。
- CC-09 仍需完成普通合同负责人真实 AI 操作、Hosted CI 运行开关与恢复、日志安全/访问范围审查、真实后台 Cron，以及独立 CE 验证。

## 6. 状态

**CC-07 PASS，用户已正式关闭。CC-08 v0.1 Draft 已起草待评审；不启动 CC-08 实施，不执行完整 HVR。**

---

文档结束 — CC-07 IHR v1.0
