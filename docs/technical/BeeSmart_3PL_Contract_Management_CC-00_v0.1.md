# CC-00 — 环境、接口与安全边界就绪

| 项目 | 内容 |
|---|---|
| 版本 | v0.1 Draft |
| 状态 | 工作包草案；尚未执行 |
| 所属计划 | [Implementation Plan v1.0](BeeSmart_3PL_Contract_Management_Implementation_Plan_v1.0.md)（已冻结） |
| 需求基线 | [SRS v1.0](../design/BeeSmart_3PL_Contract_Management_SRS_v1.0.md) |
| 技术设计 | [TDD v1.1](BeeSmart_3PL_Contract_Management_TDD_v1.1.md) |
| 数据基线 | [Test Master Data Baseline v0.1](../design/BeeSmart_Contract_Test_Master_Data_Baseline_v0.1.md) |
| 模块 | `wd_contract` |
| 目标环境 | Docker Odoo 8070 / `odoo18ce_contract` |

本工作包定义 CC-00 的执行步骤和退出条件。**本次仅起草 CC-00 文档，没有启动实施计划或执行环境检查。**

## 1. 目标

在任何合同模块源码实施和数据库安装之前，核实指定测试环境、项目源码对 Odoo 的可见性，以及 BeeSmart Agent、Business API、Business Skill、Office Engine 和 ONLYOFFICE 的实际接口与权限边界。明确后续 CC 可安全复用的调用点和受限能力，为 CC-01 提供可执行、可审计的就绪结论。

CC-00 是环境与接口核验，不实现合同功能；不安装/升级模块、不初始化数据库、不创建用户/角色/业务数据、不调用 Provider、不执行浏览器 UI 验收。

## 2. 启动与授权边界

冻结 Implementation Plan v1.0 表示批准了计划基线，不等于正式开始实施。用户另行正式启动该计划后，计划中的一次性授权才生效；启动后，CC-00 所需的本地 Docker 状态检查、指定测试库只读 ORM 检查、限本模块的源码挂载准备及目标 Odoo 服务重启包含在该授权中，不逐项请求批准。

授权仅限 `/Users/lijianqiang/Documents/odoo18ce_contract`、指定 Docker 8070 Odoo 开发/测试服务和数据库 `odoo18ce_contract`。生产环境、其他数据库、其他项目代码/配置/数据、固定测试主数据及未授权真实业务数据继续受保护。五份合同只按冻结计划中的授权用途读取和测试。不得输出密钥或配置文件敏感值。

**本次撰写不是上述“正式启动实施计划”的指令。** CC-00 当前状态保持 `NOT STARTED`；没有执行步骤可以标记为已通过。

## 3. 目标环境核验清单

CC-00 开始执行后，以实际文件和运行状态复核以下值，不把文档中的预期值直接当成当前运行证据：

| 检查项 | 预期位置/值 | 核验方式 | 结果记录 |
|---|---|---|---|
| Compose 目录/文件 | `/Users/lijianqiang/Documents/odoo18e_llm/BeeSmart Agent/dev-env/ipcc03-l2/compose.yaml` | 只读查看文件；确认 Compose 项目目录 | 实际文件、检查时间 |
| 服务与端口 | 服务 `odoo`；`127.0.0.1:8070` → 容器 `8069` | Compose config/ps、Docker 状态与日志；不展示环境变量值 | 服务容器状态、绑定地址 |
| Odoo/运行时 | `/workspace/odoo-bin`；Python 3.11 | 容器内版本/help 查询 | 版本与命令选项 |
| 配置与 addons path | entrypoint 生成的 `/tmp/odoo-ipcc03-l2.conf`；确认含 `/workspace/addons` | 读取安全字段/启动参数，不打印 DB 密码、Provider key | addons path 与脱敏后的配置来源 |
| 数据库 | `odoo18ce_contract` | 使用显式 `-d odoo18ce_contract` 的 Odoo Shell ORM 只读检查 | 可连接与否、已安装模块名称 |
| 数据库/Filestore 共享关系 | 宿主 PostgreSQL 和 Filestore 根挂载 | 只读 Compose/指南检查；不改数据库或卷 | 同一服务是否共享资源、操作风险 |
| 测试主数据 | 冻结基线 CO01–CO03、BP01–BP09 等 | 需要核对时仅通过 Odoo Shell ORM；事务回滚 | 与基线差异；不更新任何记录 |

只读数据库操作遵守 AGENTS.md：只用 Odoo Shell ORM，不使用 `psql`、`psycopg2`、直接数据库连接、SQL 或 `env.cr.execute()`。必要时使用 Odoo Shell 事务回滚；不提交只读检查事务。

## 4. 项目源码挂载方案核验

Docker 开发指南与当前 Compose 文件记录：宿主 `/Users/lijianqiang/Documents/odoo18e_llm/addons` 挂载到容器 `/workspace/addons`，但本项目仓库 `/Users/lijianqiang/Documents/odoo18ce_contract` 不在当前卷清单中。CC-00 必须以当前 Compose 和运行配置再次确认这一事实。

优先评估项目范围的只读 bind mount：

```text
宿主：/Users/lijianqiang/Documents/odoo18ce_contract/wd_contract
容器：/workspace/addons/wd_contract
访问：容器只读；源码只在宿主项目仓库编辑
```

只有当 `addons_path` 包含 `/workspace/addons` 且该挂载不会遮蔽/改变其他项目路径时，才采用该方案。由于 Compose 的父挂载与 Odoo 服务可能被其他数据库/项目共用，执行时使用仅作用于 `odoo` 服务的项目挂载配置；如需重建容器以应用挂载，只重建该 Odoo 服务，不重建镜像、不停止或删除 PostgreSQL/Filestore 卷、不改变其他服务。挂载无法隔离或会影响其他项目时，CC-00 应标记 `BLOCKED` 并报告原因，不擅自改为共享目录拷贝或修改其他项目配置。

## 5. 既有集成接口核验

只读检查实际源码、Manifest、访问控制、使用方和调用链。记录文件路径、模型/方法/服务入口、参数/返回值、当前用户上下文、公司边界、附件权限、错误处理及测试覆盖；未在源码或运行证据中确认的项目标为 `UNKNOWN`，不推测能力，不修改依赖源码或配置。

| 组件 | 核验问题 | 预期输出 |
|---|---|---|
| BeeSmart Agent | 任务提交/后台执行/状态查询/结果读取的真实入口；如何传递当前用户、公司、附件和 Skill；现有用户确认交互 | 模型、方法/接口、状态流、调用者权限、是否能承载用户修订后的候选值 |
| Business API | 注册、授权、发布与执行入口；当前用户及授权范围如何流入业务方法；异常如何返回 | 真实模型/服务、读写约束、能力缺口；`wd_contract` 所需合同专属 API 最小范围 |
| Business Skill | Skill 存储/版本/分类选择机制；Agent 任务如何加载并读取 Skill | 可复用记录/接口和权限边界；是否能按合同类别选择既有技能 |
| Office Engine | 现有文件读取、模板套用、草稿生成、附件输出能力及异步调用方式 | 可复用方法/服务，支持格式与状态反馈；缺口标注 |
| ONLYOFFICE | 文档预览/编辑、用户授权、文件版本、下载与回调验证 | 实际入口、令牌/URL 生命周期、父合同权限校验和只读机制 |
| Provider 路径 | 已配置 Provider 与模型的调用如何由 Agent 选用；是否可能泄漏凭证 | 仅记录 Provider 标识/模型选择逻辑，不记录密钥；本 CC 不调用 Provider |

能力状态采用 `CONFIRMED`、`PARTIAL`、`NOT AVAILABLE`、`UNKNOWN`。TV-01 报告作为历史证据，不替代对现有源码接口、Dataset、任务机制、确认流程和附件权限的核验。

## 6. 本 CC 执行步骤

1. 确认用户已正式启动冻结的 Implementation Plan v1.0；确认本地工作区、Compose 目录和目标库名称。未启动时停止在文档准备状态。
2. 检查 Docker Desktop/context、Compose 服务、端口、Odoo 日志和目标 HTTP 健康状态；不读取/显示密钥，不进行页面业务操作。
3. 只读检查 Compose、Dockerfile、entrypoint、Odoo 配置来源和 addons path；比较项目仓库路径与容器挂载。按第 4 节核实限模块源码挂载可行性，必要时应用一次性授权范围内的隔离挂载并重启目标服务。
4. 通过显式目标库的 Odoo Shell ORM 检查 `odoo18ce_contract` 可连接性、Odoo 版本/模块状态及冻结基线。任何写入/安装/用户配置都不属于 CC-00。
5. 读取 Agent/API/Skill/Office Engine/ONLYOFFICE 相关源码及 ACL/Record Rules；按第 5 节填写接口与能力表。必要时检查项目中的实际测试和调用方，不触发 Provider。
6. 在容器内核对 Odoo 命令选项、目标 addons path 和测试运行方式；只核实命令，不安装/升级模块、不执行模块测试。
7. 整理发现、风险、确切实现方案和 `CC-01 READY/BLOCKED` 建议；未解决的真实能力缺口列入限制，不自行扩建通用框架。

上述步骤仅在正式启动实施计划后执行；当前没有执行证据。

## 7. 交付物

- CC-00 环境核验表：Compose 服务、端口、容器/镜像、Python/Odoo 版本、配置来源、addons path、数据库/Filestore 共享关系。禁止包含密码、Provider key 或其他凭证。
- 模块源码可见性结论：挂载配置、目标路径、对共享服务影响、需重启/重建的范围；如果受阻，提供原始错误和 `BLOCKED` 原因。
- 集成接口矩阵：Agent、Business API、Business Skill、Office Engine、ONLYOFFICE 的源码证据及 `CONFIRMED/PARTIAL/NOT AVAILABLE/UNKNOWN` 状态。
- 目标 DB 只读核验记录：数据库名称、连接/已安装模块状态、基线保护声明。检查不写记录、不清理数据。
- 可复用测试命令说明：模块安装/升级/测试的参考命令、核实过的 CLI 选项、停止常驻服务并恢复服务的安全流程。标记“已验证命令”或“参考命令”，不混淆。
- CC-01 接口/依赖准备结论和遗留问题清单。

## 8. 验收与退出门槛

CC-00 只有在以下项目全部满足时才标记 `PASS` 并允许进入 CC-01：

1. 目标环境和目标数据库被实际核实，且后续命令显式指定 `odoo18ce_contract`。
2. `wd_contract` 源码进入 Odoo addons path 的方式已验证，限于本模块且不改变其他项目源码、数据库或持久卷。
3. Agent/API/Skill/Office Engine/ONLYOFFICE 的真实调用接口和安全边界已记录；未证实的能力明确标为 `PARTIAL`、`NOT AVAILABLE` 或 `UNKNOWN`，CC-01 可继续且不会依赖未知接口。
4. Odoo 安装/升级/测试命令、容器服务恢复步骤和数据库 ORM 访问规范已核实；没有进行模块安装、业务写入或 Provider 调用。
5. 交付记录不含秘密或不必要业务信息，链接有效，所有命令的执行状态如实标记。

源码不能安全挂载、目标数据库不明/不可访问、对共享服务/其他项目造成不可隔离影响，或必要权限边界无法确认时，CC-00 必须标记 `BLOCKED`。证据不完整但不阻止 CC-01 安全开发时，标记 `INCOMPLETE` 并列出具体限制；不得将其表述为已通过。

## 9. 当前状态

| 项目 | 状态 |
|---|---|
| CC-00 文档草拟 | 完成 |
| 用户正式启动 Implementation Plan | 尚未发出启动指令 |
| Docker/8070 运行核验 | 未执行 |
| 数据库 ORM 检查 | 未执行 |
| 源码/API 接口实际核验 | 未执行 |
| 模块安装/升级、业务数据写入、Provider 调用、浏览器验证 | 未执行 |

---

文档结束 — CC-00 v0.1 Draft
