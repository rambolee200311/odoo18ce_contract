# 项目协作说明

## 项目状态

- 当前基线为 SRS v1.5、Business Decisions v1.5、TDD v1.7、Implementation Plan v1.6、CC-04 v1.0、CC-05 v1.0、CC-06 v1.0 及 CC-07 v1.0。CC-00 至 CC-06 均已正式关闭且 PASS；CC-07 ATR/IHR v1.0 已由用户评审通过并正式关闭，状态 PASS。CC-09 测试准备须保留并发导入批次审计，按计划归档合成并发导入草稿合同并确认不污染工作台统计。CC-06 ATR/IHR v1.1 记录真实 Provider、附件、Skill、Runtime、归一、用户确认写入及 Usage Ledger 验证；Provider 成本因目标库无价格版本而未能核算。CC-04 独立 ATR/IHR v1.0 记录 ONLYOFFICE PDF 浏览器证据；CC-05 ATR/IHR v1.0 记录预警/风险验收和 CC-01 至 CC-04 回归。
- CC-08 v0.1 Draft 历史稿保留于 `docs/technical/BeeSmart_3PL_Contract_Management_CC-08_v0.1.md`；用户已批准并冻结 CC-08 v1.0，用户已批准 CC-08 ATR/IHR v1.0，CC-08 正式关闭并标记 PASS；完整 HVR 留待 CC-09。CC-08 ATR/IHR 见 `docs/technical/BeeSmart_3PL_Contract_Management_CC-08_ATR_v1.0.md` 与 `docs/technical/BeeSmart_3PL_Contract_Management_CC-08_IHR_v1.0.md`。CC-09 v0.1 Draft 见 `docs/technical/BeeSmart_3PL_Contract_Management_CC-09_v0.1.md`，优先以 SSH `3.79.7.8` 作为隔离的最终集成/HVR/UAT 环境，本地 Docker 8070 继续用于开发和自动回归；当前未连接、未部署。CC-09 测试准备阶段需归档合成测试合同 937、1197、1198、1307、1363 并核验工作台统计隔离；不得删除 CC-07 批次 25、26、27、28、43、44、53、54 及行级审计。本 CC 不执行归档。
- CC-01 冻结工作包及执行记录见 `docs/technical/BeeSmart_3PL_Contract_Management_CC-01_v1.0.md`、`docs/technical/BeeSmart_3PL_Contract_Management_CC-01_IHR_v1.0.md` 和 `docs/technical/BeeSmart_3PL_Contract_Management_CC-01_ATR_v1.0.md`。
- CC-02 冻结工作包、ATR 和 IHR 分别见 `docs/technical/BeeSmart_3PL_Contract_Management_CC-02_v1.0.md`、`docs/technical/BeeSmart_3PL_Contract_Management_CC-02_ATR_v1.0.md` 和 `docs/technical/BeeSmart_3PL_Contract_Management_CC-02_IHR_v1.0.md`；CC-02 已正式关闭并 PASS。
- CC-03 生命周期、续约及变更管理工作包为 `docs/technical/BeeSmart_3PL_Contract_Management_CC-03_v1.0.md`；U-24 确认未确认续约候选不阻止自动到期、候选保留，确认候选不自动恢复有效状态。CC-03 已正式关闭并 PASS；独立 ATR/IHR v1.1 保留验收证据。CC-04 v1.0 已正式关闭并 PASS，范围限于文件档案、文件权限和现有 ONLYOFFICE PDF 只读预览；模板/Word 编辑/合同生成移至第二期。真实后台 Cron 调度列为 CC-09 必需验收项。CC-04 当前报告见 `docs/technical/BeeSmart_3PL_Contract_Management_CC-04_ATR_v1.0.md` 与 `docs/technical/BeeSmart_3PL_Contract_Management_CC-04_IHR_v1.0.md`。CC-05 工作包、执行报告见 `docs/technical/BeeSmart_3PL_Contract_Management_CC-05_v1.0.md`、`docs/technical/BeeSmart_3PL_Contract_Management_CC-05_ATR_v1.0.md` 和 `docs/technical/BeeSmart_3PL_Contract_Management_CC-05_IHR_v1.0.md`。CC-05 已正式关闭并 PASS；真实后台 Cron 调度仍待 CC-09 验收，当前测试环境中的预警 Cron 保持停用。CC-06 工作包、ATR/IHR 见 `docs/technical/BeeSmart_3PL_Contract_Management_CC-06_v1.0.md`、`docs/technical/BeeSmart_3PL_Contract_Management_CC-06_ATR_v1.1.md` 和 `docs/technical/BeeSmart_3PL_Contract_Management_CC-06_IHR_v1.1.md`；CC-06 已由用户正式关闭并 PASS，CC-09 增加普通合同负责人真实 AI 操作、Hosted CI 运行配置、日志安全和独立 CE 验证。目标库 Hosted CI 开关保持关闭。CC-07 v1.0 工作包、ATR/IHR 见 `docs/technical/BeeSmart_3PL_Contract_Management_CC-07_v1.0.md`、`docs/technical/BeeSmart_3PL_Contract_Management_CC-07_ATR_v1.0.md` 和 `docs/technical/BeeSmart_3PL_Contract_Management_CC-07_IHR_v1.0.md`；CC-01 至 CC-07 的 65 项全量自动化/组件测试通过，Odoo Shell 同字节并发去重通过，CC-07 已正式关闭 PASS。CC-08 v0.1 Draft 为历史评审稿；v1.0 已冻结，自动化/组件验收已完成，ATR/IHR 提交评审，完整 HVR 留待 CC-09。CC-08 ATR/IHR 见 `docs/technical/BeeSmart_3PL_Contract_Management_CC-08_ATR_v1.0.md` 与 `docs/technical/BeeSmart_3PL_Contract_Management_CC-08_IHR_v1.0.md`。
- Odoo 模块技术名称为 `wd_contract`；作者公司为 `beesmart group`；作者为 `lijianqiang`。
- 当前需求、决策、技术设计及实施计划分别见 `docs/design/BeeSmart_3PL_Contract_Management_SRS_v1.5.md`、`docs/design/BeeSmart_3PL_Contract_Management_Business_Decisions_v1.5.md`、`docs/technical/BeeSmart_3PL_Contract_Management_TDD_v1.7.md` 和 `docs/technical/BeeSmart_3PL_Contract_Management_Implementation_Plan_v1.6.md`；旧版本留作历史记录。
- 第一/二期范围冻结摘要见 `docs/technical/BeeSmart_3PL_Contract_Management_Phase1_Scope_Change_Summary_v0.2.md`。一次性实施授权在指定开发测试环境及既定数据边界内继续有效。ngrok 不得在业务代码中硬编码；创建新的公网隧道前须单独确认外部暴露边界。

## GitHub 仓库配置

- 仓库：`https://github.com/rambolee200311/odoo18ce_contract`
- Git remote 名称：`origin`
- `origin` 推送/拉取地址：`git@github.com:rambolee200311/odoo18ce_contract.git`（当前本机 Git 将 HTTPS 地址重写为 SSH）。
- 默认分支：`main`；本地 `main` 跟踪 `origin/main`。
- 克隆地址使用 HTTPS：`https://github.com/rambolee200311/odoo18ce_contract.git`。
- 不在仓库文件中保存 GitHub Token、密码或 SSH 私钥；本地环境文件和密钥由 `.gitignore` 排除。

## 本地 Odoo 测试环境

- Docker Odoo 地址：`http://127.0.0.1:8070`
- Compose 项目目录：`/Users/lijianqiang/Documents/odoo18e_llm/BeeSmart Agent/dev-env/ipcc03-l2`
- Compose 文件：`/Users/lijianqiang/Documents/odoo18e_llm/BeeSmart Agent/dev-env/ipcc03-l2/compose.yaml`
- Compose 服务：`odoo`
- 容器名：`bee-smart-ipcc03-l2-odoo-1`
- 端口映射：宿主 `127.0.0.1:8070` → 容器 `8069`
- 本项目测试数据库：`odoo18ce_contract`。用户于 2026-12-22 通过 Odoo 数据库管理页创建；多数据库选择页和管理页均确认该库可见。
- 用户于 2026-12-22 明确授权后，已将来源数据库 `odoo18e_llm` 的现有 Provider API Key 与 Model 参数通过 Odoo Shell ORM 复用到 `odoo18ce_contract`，供 CC-06 真实 Provider 验证使用。目标库 `wd_agent.hosted_ci_runtime_enabled` 当前为关闭，Local Data Workspace 也关闭。密钥不得读取输出、写入文档或提交到 Git；不得修改来源库配置。
- 首次创建曾因 `/var/lib/odoo/filestore/odoo18ce_contract` 无写权限而失败，后续 `ir_model` 错误是初始化中断的结果。用户报告删除了那次失败留下的数据库，再次创建成功。
- Compose 已把宿主 Filestore 根挂载到容器 `/var/lib/odoo/filestore`。首次创建成功时临时写在容器层的合同库 Filestore（20 个文件，63,962 字节）已迁移到宿主 `.../filestore/odoo18ce_contract`；原 `odoo18e_llm` Filestore 保持不变。

### 数据库访问规范（Mandatory）

- 8070 Docker 测试服务现已启用多数据库选择：不固定 `db_name`，不设置 `ODOO_DB_NAME`，并启用 `list_db`。共享 PostgreSQL 中的既有库和本项目测试库是不同数据库。
- 永远禁止直接操作 PostgreSQL 数据库。
- 所有数据库查询、数据检查、数据准备、数据修改及测试数据清理，必须通过 `odoo-bin shell` 使用 Odoo ORM 完成。
- 禁止使用 `psql`、`psycopg2`、直接数据库连接或 `env.cr.execute()` 等方式绕过 ORM，包括只读 SQL 查询。
- 执行前必须确认目标数据库名称；本项目测试库为 `odoo18ce_contract`，运行 Odoo Shell 时显式指定目标库，不依赖登录页上次选择的数据库。
- 数据写入必须遵守任务授权范围及 Odoo 业务约束；只读检查不得提交事务。
- 不得因调试、测试、性能分析或故障排查而擅自绕过本规则。
- 数据库级管理动作（例如新建、删除、备份或恢复数据库）只能通过用户明确授权的 Odoo 数据库管理 UI 或 Odoo 官方管理流程执行，不得使用 SQL 或数据库命令行工具绕过 Odoo。
- 本规范适用于 Codex 后续所有开发、测试、验证及故障排查任务。
- Compose 将宿主 Filestore 根目录挂载到容器 `/var/lib/odoo/filestore`，各数据库子目录均使用持久化宿主路径；现有 `odoo18e_llm` Filestore 路径保持不变。
- 当前 Odoo 未设置 `dbfilter`，数据库选择/管理页会列出共享 PostgreSQL 上的数据库；服务仅绑定 `127.0.0.1:8070`，不要将此本地开发数据库管理界面暴露到外部网络。
- 未经用户明确授权，不修改现有 Compose/Docker 配置，不重建或替换容器。

### 测试主数据基线（Mandatory）

- 已确认的正式基线见 `docs/design/BeeSmart_Contract_Test_Master_Data_Baseline_v0.1.md`；该文档记录数据库、模型、记录 ID、名称、关键字段、完成状态和待初始化项目。
- `res.company` ID 1「My Company」保留，但不得作为合同业务测试主体。
- 后续开发、自动化测试、集成测试及模拟人工验证必须复用已确认的测试主数据基线。
- 未经用户针对具体数据明确授权，不得新增、删除或修改测试数据库中的主数据；本规则也适用于文档所列的待初始化项目。
- 不得为了使测试通过而调整主数据、用户权限或基础配置。
- 测试过程中允许按任务授权创建合同等业务测试记录，但不得影响主数据基线。
- 如测试确实需要补充或调整主数据，必须先提交需求及原因，等待用户批准后再操作。
- 只有对应业务模块安装且用户另行授权后，才可初始化待建的合同分类、权限角色、预警规则、AI 提取规范及合同模板；不得因这些项目尚未建立而擅自安装模块。

## 执行与验证

- 涉及 Docker 环境时，先阅读对应的通用 `odoo-docker-dev` Skill 和上述 Compose 项目的 `Docker-Odoo-Development-Guide.md`，以实际配置为准。
- 需要真实浏览器交互或页面验收时，使用通用 `codex-browser` Skill 和 Codex 内置浏览器；确认页面状态后再操作，操作后重新读取页面验证结果。
- 如需用户手工完成页面步骤（例如创建数据库），打开目标页面后移交控制并等待用户，不代替用户提交。
- 报告中区分已执行并验证、仅检查配置，以及尚未完成的步骤；不要把环境启动或后端检查描述成完整 UI 验收。

## 代码与国际化规范（Mandatory）

- 所有自研 Python、JavaScript、XML 代码及测试代码应包含必要且有意义的中文注释，说明业务规则、设计意图及关键约束。
- 用户界面以英文为基础语言，通过 Odoo i18n 实现简体中文及荷兰语翻译。
- 不硬编码多语言界面文字；不修改第三方源码以满足注释要求。

## 用户体验设计原则（Mandatory）

- 从业务用户的实际操作流程出发设计界面，不将数据库字段直接堆放到页面上。
- 优先使用 Odoo 原生交互机制，减少不必要的配置、操作步骤和重复确认。
- 合同工作台作为合同管理模块的默认首页。
- 必须遵守已确认的核心业务原则；初始业务规则允许根据集成验证及 UAT 结果调整，并记录变更。

## 开发与验收规范（Mandatory）

- 按 SRS、TDD、Implementation Plan 和 CC 开展开发。
- 中间 CC 以自动化测试及组件集成测试为验收标准；完整业务功能的模拟人工验证安排在最终集成阶段。
- 完整业务功能交付用户前，Codex 必须通过 Codex 内置浏览器完成真实端到端操作验证。
- 开发者验证不能由用户验收替代。
- 未完成验证的功能必须明确标记 `INCOMPLETE` 或 `BLOCKED`，不得宣称验收通过。
- 不得通过降低权限要求、修改主数据、删除测试或放宽业务约束使测试通过。

## CC 实施记录规范（Mandatory）

- 每个 CC 实施必须形成独立的自动化测试报告（ATR）和实施记录（IHR），作为该 CC 关闭及状态评审的必备交付物。
- ATR 记录目标环境/数据库、被测模块版本、确切命令、测试范围、实际用例数与结果、静态/组件检查、失败及重跑历史、未覆盖项和结论。若无自动测试或测试被阻断，须明确记录原因、影响和状态，不得留空或以计划代替结果。
- IHR 记录实施时间线、实际修改文件/配置、执行命令及数据库目标、服务停止/恢复结果、ORM 数据影响与边界复核、偏差/异常处理、遗留事项和 CC READY/BLOCKED/PASS/INCOMPLETE 结论，并链接对应 ATR。
- 文件命名使用 `BeeSmart_3PL_Contract_Management_CC-NN_ATR_vX.Y.md` 与 `BeeSmart_3PL_Contract_Management_CC-NN_IHR_vX.Y.md`；不得将实施计划或预期结果写成已执行证据。

## AI 与第三方组件复用原则（Mandatory）

- 复用现有 BeeSmart Agent、Business API、Business Skill、Office Engine 和 ONLYOFFICE 能力，不重复建设通用框架。
- 实现前核验真实接口、权限边界及现有能力。
- AI 不得突破 Agent 权限；正式业务数据写入必须获得用户明确确认，并通过现有权限及业务约束校验。
- 复用第三方开源模块前，评估许可证、维护成本及其与实际业务的匹配程度。
