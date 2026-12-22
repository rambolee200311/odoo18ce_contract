# BeeSmart 3PL Contract Management — CC-00

| 项目 | 内容 |
|---|---|
| 版本 | v1.0 |
| 状态 | 用户批准并正式关闭；执行结果 `PASS` |
| 执行日期 | 2026-12-22 |
| 所属计划 | [Implementation Plan v1.0](BeeSmart_3PL_Contract_Management_Implementation_Plan_v1.0.md) |
| 需求/设计基线 | SRS v1.0、Business Decisions v1.0、TDD v1.1 |
| 目标模块 | `wd_contract` |
| 目标环境/数据库 | Docker Odoo 8070 / `odoo18ce_contract` |
| 前序草案 | [CC-00 v0.1 Draft](BeeSmart_3PL_Contract_Management_CC-00_v0.1.md) |

本工作包经用户批准冻结，并按 Implementation Plan v1.0 的一次性授权完成。结果提交评审，供 CC-01 开始前查阅。

## 1. 执行范围与结果摘要

| 检查项 | 实际结果 | 状态 |
|---|---|---|
| Docker/8070 服务 | Docker Desktop `desktop-linux`；Odoo 容器运行，端口绑定 `127.0.0.1:8070`；登录入口最终 HTTP 200 | PASS |
| Odoo/运行时 | Odoo `18.0+e-20250619`；Python `3.11.18` | PASS |
| 项目源码挂载 | 只读挂载至 `/workspace/bee_addons/wd_contract`；容器可读；该路径包含在有效 `addons_path` 中 | PASS |
| 模块状态 | 尚无 `__manifest__.py`，没有创建模块代码；实际模块发现和安装按用户指示留给 CC-01 | DEFERRED TO CC-01 |
| 目标测试库 | 显式指定 `odoo18ce_contract`；通过 Odoo Shell ORM 只读检查模块及已确认主数据 | PASS；发现一项命名差异，见第 4 节 |
| 集成接口 | 已完成 Agent、Business API、Business Skill、Office Engine、ONLYOFFICE 源码边界核对；未调用 Provider | PASS WITH FOLLOW-UP ITEMS |
| CC-01 结论 | 没有阻止基础模块骨架与安全框架开发的事项 | **READY** |

遵循通用 Skill [`odoo-docker-dev`](</Users/lijianqiang/.codex/skills/odoo-docker-dev/SKILL.md>) 和当前项目的 [Docker Odoo Development Guide](</Users/lijianqiang/Documents/odoo18e_llm/BeeSmart Agent/dev-env/ipcc03-l2/Docker-Odoo-Development-Guide.md>) 核验环境。报告只记录本项目实际环境和结果，不复述通用 Docker 操作规程。

本 CC 未安装/升级模块、未创建用户或合同数据、未修改数据库/固定主数据、未调用真实 Provider、未操作浏览器；未修改 BeeSmart Agent、Office Engine 或 ONLYOFFICE 源码。

## 2. 环境执行记录

| 项目 | 实际核验结果 |
|---|---|
| Compose 文件/服务 | `/Users/lijianqiang/Documents/odoo18e_llm/BeeSmart Agent/dev-env/ipcc03-l2/compose.yaml`；服务 `odoo`。Compose 服务列表只有 `odoo`，没有 PostgreSQL 服务；Odoo 连接宿主 PostgreSQL。 |
| Docker | Context `desktop-linux`；Docker Engine `29.10.1`，Docker Desktop，`aarch64`。 |
| Odoo 容器/镜像 | `bee-smart-ipcc03-l2-odoo-1`；`local/beesmart-odoo:ubuntu24-python311-arm64`。 |
| 网络 | 宿主 `127.0.0.1:8070` → 容器 `8069`；重建后 `GET /web/login` 跟随数据库选择器重定向，最终 HTTP 200。 |
| Odoo 运行时 | Odoo `18.0+e-20250619`；CPython `3.11.18`；启动脚本 `/workspace/odoo-bin`。 |
| 有效 addons path | `/workspace/odoo/addons,/workspace/addons,/workspace/queue,/workspace/odoo-llm,/workspace/office_engine,/workspace/bee_addons`。配置只输出该非敏感字段。 |
| 数据持久化 | PostgreSQL 不由此 Compose 管理；Filestore 根挂载仍指向现有宿主路径；Podman named volume 仍挂载。没有删除、清理或重建这些存储。 |
| Odoo CLI | 在容器内 `odoo-bin --help` 确认 `-d/--database`、`-i/--init`、`-u/--update`、`--addons-path`、`--stop-after-init`、`--test-enable`、`--test-tags` 可用。只核对参数，没有运行安装、升级或测试命令。 |

Docker 访问首次因沙箱 Docker socket 权限被拒绝；在用户已授权的本地测试范围内提升权限后，状态读取通过。服务在开始时已运行；为应用项目源码挂载只重建了 Odoo 服务容器，没有重建镜像或触碰其他服务。

### 挂载验证与处理

项目开始时不存在 `wd_contract/` 目录。第一次把源码目录挂到 `/workspace/addons/wd_contract` 失败，Docker 返回：

```text
failed to create mountpoint ... /workspace/addons/wd_contract ...
mkdirat ... /workspace/addons/wd_contract: read-only file system
```

原因是 `/workspace/addons` 本身是只读 bind mount，容器无法在其下创建新挂载点。该次启动失败后，立即使用原 Compose 恢复了 Odoo 服务。没有改动共享 addons 目录。

随后确认 `/workspace/bee_addons` 是独立目录、已在 addons path 中，且其现有 `wd_agent` 子目录由单独只读挂载提供。将新项目目录挂到兄弟路径 `/workspace/bee_addons/wd_contract` 后，临时探针文件在容器内可读，Docker mount metadata 显示 `rw=false`。临时探针随后删除。

为保证后续 Odoo 服务重启或重建后挂载仍存在，新增项目级 [Compose override](../../compose.ipcc03-l2.override.yaml)；主项目 Compose 未修改。`wd_contract/.gitkeep` 仅用于保留空源码目录，容器中已确认可读；该目录没有 `__manifest__.py`。本 CC 没有运行模块扫描/发现命令，也没有安装模块，模块发现明确留给 CC-01。

持久 override 重新创建 Odoo 容器后，首次紧接启动的 HTTP 探测得到连接重置（`HTTP 000`）；查看服务状态并重试后，Odoo 正常响应，最终 HTTP 200。当前 Odoo 服务保持运行。Compose 曾提示同项目下有既有停止状态的 orphan one-shot/探针容器；没有使用 `--remove-orphans`，这些容器未被处理。

使用 override 时从项目仓库目录设置 `WD_CONTRACT_REPO_ROOT`。例如：

```sh
WD_CONTRACT_REPO_ROOT="$PWD" docker compose \
  -f "/Users/lijianqiang/Documents/odoo18e_llm/BeeSmart Agent/dev-env/ipcc03-l2/compose.yaml" \
  -f compose.ipcc03-l2.override.yaml ps odoo
```

该文件只给 `odoo` 服务增加本项目模块目录只读挂载，不覆盖或替换现有卷配置。后续开发应按 Skill 和项目指南使用此 override，避免用基础 Compose 意外重建容器并丢失项目挂载。

## 3. 目标数据库及主数据只读核验

通过 `docker compose exec` 调用 `/workspace/odoo-bin shell`，显式使用 `-d odoo18ce_contract`，查询均通过 Odoo ORM `search`/`browse().exists().read()` 完成，结尾调用 `env.cr.rollback()`。未使用 SQL、psql、psycopg2 或直接数据库连接，未执行 ORM 写入。

已确认：

- CO01–CO03 的 `res.company` ID 5、6、7 均存在、启用，国家和 EUR 本位币与基线一致；ID 1「My Company」仍存在且未作为合同主体。
- BP01–BP09 的 `res.partner` ID 13–21 及公司联系人 ID 10–12 均存在、名称和公司类型与基线一致。
- `res.users` ID 1 非活动、可用公司仍为 ID 1、5、6、7；Administrator ID 2 活动且公司范围仍只有 ID 1。
- `en_US`、`zh_CN`、`nl_NL` 均启用；EUR 和 USD 启用，CNY 停用。
- 候选模块状态中，`wd_agent`、`onlyoffice_odoo`、`office_engine_odoo`、`office_engine_m2`、`llm_thread`、`llm_assistant`、`llm_tool`、`llm_openai` 和 `documents` 均为未安装。未检查真实 Provider 配置值。

**基线记录差异：** `res.users(1)` 当前 ORM `name` 字段为 `OdooBot`，而基线文档称作“System”；该用户的非活动状态和公司范围符合基线。未更改数据库或基线文档。此显示名差异不影响 CC-01，后续若需使用该用户应继续以记录 ID、权限和实际用途为准。

## 4. 集成接口核验矩阵

状态表示源码审查情况，不表示本 CC 已在目标数据库实际安装或运行集成模块。外部依赖源码仅作只读检查。

| 组件 | 实际源码接口/安全机制 | 状态与适用阶段 |
|---|---|---|
| BeeSmart Agent | `wd_agent` v`18.0.1.0.62`，模型 `wd.agent.thread`、`wd.agent.message`、`wd.agent.runtime`。登录用户通过 `/wd_agent/send`（`auth="user"`、CSRF）提交消息/附件；Controller 检查 Thread 写权限和公司范围，创建非公开附件，并在 SSE 请求流中调用 `run_turn`。`run_turn` 校验当前用户 `agent.use` 能力并记录运行用量。Manifest 依赖 `onlyoffice_odoo`，Python 外部依赖为 `openai`、`jsonschema`。源码：[main.py:161](</Users/lijianqiang/Documents/odoo18e_llm/BeeSmart Agent/wd_agent/controllers/main.py:161>)、[agent_runtime.py:298](</Users/lijianqiang/Documents/odoo18e_llm/BeeSmart Agent/wd_agent/models/agent_runtime.py:298>)、[wd_agent Manifest](</Users/lijianqiang/Documents/odoo18e_llm/BeeSmart Agent/wd_agent/__manifest__.py>)。 | `PARTIAL`：源代码已核验，目标库未安装。Agent 当前是 HTTP 请求内同步运行并 SSE 流式返回；没有发现可供合同模块直接提交、脱离请求后台运行并轮询/恢复的通用队列接口。因此不能据此认定 CC-06 的“后台不阻塞”已满足。该项是 CC-06 后续设计/验证事项，不阻断 CC-01。 |
| Business API | Business API 是 `wd_agent` 内能力，不是单独框架模块。模型 `wd.agent.api.registry` 管理 API code、模型/方法绑定、入参/返回 Schema、启用状态和结果交付方式；仅允许受信 `_agent_api_...` 方法绑定。`_dispatch_function` 重新核验 Agent capability、API 启用及 schema 后，在当前 Odoo Environment 中执行处理器；Dataset 模式另要求服务端授权范围回调。源码：[business_api_registry_model.py:891](</Users/lijianqiang/Documents/odoo18e_llm/BeeSmart Agent/wd_agent/models/business_api_registry_model.py:891>)。 | `CONFIRMED (源码)` / 目标库未安装 `wd_agent`。可由 `wd_contract` 提供合同专属已注册方法；处理器仍须执行本模型 ACL、Record Rules、公司范围及业务约束。没有通用“用户确认后才调用任意写 API”的框架门禁，不能把 LLM 工具调用本身视作用户批准。 |
| Business Skill | `wd.agent.knowledge.document` / `wd.agent.knowledge.version` 保存 Business Mapping 和 Skill；支持 public/private、私人所有者/共享、发布版本以及管理员发布操作。源码：[knowledge_catalog.py:43](</Users/lijianqiang/Documents/odoo18e_llm/BeeSmart Agent/wd_agent/models/knowledge_catalog.py:43>)、[knowledge_catalog.py:611](</Users/lijianqiang/Documents/odoo18e_llm/BeeSmart Agent/wd_agent/models/knowledge_catalog.py:611>)。 | `PARTIAL`：通用目录及版本能力已核实，目标库未安装；按合同分类选择 Skill 的映射和合同专属内容需在 CC-06 配置/验证。 |
| Office Engine | `office_engine_odoo` v`18.0.1.4.2` 提供 `office.document.request`，记录 owner、来源附件、输出附件、状态和摘要；`_render_request_sync` 校验输入权限/格式并将生成文件保存为私有附件。当前请求方法同步处理，只开放已验证的 `.docx`/`.xlsx` 结构，不处理 PDF。源码：[office_document_request.py:192](</Users/lijianqiang/Documents/odoo18e_llm/office_engine/office_engine_odoo/models/office_document_request.py:192>)、[office_document_request.py:445](</Users/lijianqiang/Documents/odoo18e_llm/office_engine/office_engine_odoo/models/office_document_request.py:445>)。M2 的显式最终生成确认绑定到特定 Thread、会话修订和预览（[finalize_confirmation.py:55](</Users/lijianqiang/Documents/odoo18e_llm/office_engine/office_engine_m2/services/finalize_confirmation.py:55>)），不等同于合同档案写入确认。 | `PARTIAL`：复用请求/附件/格式校验需到后续 CC 验证。未证实它可直接完成合同 Word 模板填充，也没有证实其请求执行为后台异步。目标库未安装 `office_engine_odoo` / `office_engine_m2`。非 CC-01 依赖。 |
| ONLYOFFICE | 模块 v`5.3.0`。配置入口要求已登录用户；读取/编辑权限由 `ir.attachment` access、文件类型及 Documents 分享规则共同决定。历史 Documents 附件被强制只读；回调检查附件写权限，配置启用 JWT 时校验 token。源码：[controllers.py:94](</Users/lijianqiang/Documents/odoo18e_llm/addons/onlyoffice_odoo/controllers/controllers.py:94>)、[controllers.py:201](</Users/lijianqiang/Documents/odoo18e_llm/addons/onlyoffice_odoo/controllers/controllers.py:201>)、[controllers.py:353](</Users/lijianqiang/Documents/odoo18e_llm/addons/onlyoffice_odoo/controllers/controllers.py:353>)。 | `PARTIAL`：源码权限路径已核验，目标库模块未安装；没有测试当前 Document Server 连通性。未来合同权限必须在附件及编辑入口持续执行，不能假定合同 record rule 会被 ONLYOFFICE 自动继承。供 CC-04/CC-09 验证，不阻断 CC-01。 |
| Provider 路径 | Agent 源码从系统参数读取 Provider API key、model ID 与可选 base URL；本 CC 没有读取参数值、显示凭证或发起 Provider 调用。 | `PARTIAL`：源码路径明确；目标库没有已安装 Agent，实际 Provider 配置/调用仍属于后续 CC-06/CC-09。 |

**用户确认结论：** Agent 具备 Thread/消息、访问权限、已启用 Business API、Schema 校验和专项 Office 最终文件确认等机制；源码中没有通用的合同业务数据写入确认门禁。CC-06 必须以合同候选数据和 `wd_contract` 用户确认动作建立清晰边界，并由当前用户 ORM 权限及业务约束执行写入。Office M2 的文件生成 proof 不能替代合同档案确认。

## 5. 遗留事项与阶段归属

| 遗留事项 | 归属 | 是否阻断 CC-01 |
|---|---|---|
| `wd_contract` 模块发现、manifest 依赖和官方安装/升级 | CC-01：目录已在 addons path，但本 CC 按指示没有触发模块发现；CC-01 建立模块后验证 | 否；这是 CC-01 的主要验证任务 |
| 建立固定状态、权限、安全规则和模块基础配置 | CC-01 | 否；按 CC-01 实施范围推进 |
| Agent 请求内 SSE 是否满足合同分析期间的 UI 操作性；是否已有可复用的后台运行路径 | CC-06：阅读前端交互及可用任务能力后确定最小方案，不建设通用任务引擎 | 否 |
| Agent/Business API 没有通用合同写入确认门禁 | CC-06：合同候选数据审核/确认动作和服务端校验 | 否 |
| Office Engine 的 DOCX 合同模板套用、生成、附件归档实际适配 | CC-06：确认 Office API 的输入输出限制，并以真实流程验证 | 否 |
| ONLYOFFICE 与合同附件的访问规则、Document Server 和版本行为 | CC-04/CC-09：模块安装后做组件及浏览器验证 | 否 |
| 测试主数据文档把 `res.users(1)` 称为“System”，当前 `name` 为 OdooBot | 文档核对；保持记录不变，不作开发前提 | 否 |
| 真实 Provider 配置值/可调用性 | CC-06/CC-09：仅使用已配置 Provider，按计划授权范围执行 | 否 |

## 6. CC-01 准备结论

### **CC-01：READY**

理由：指定测试库可通过 Odoo Shell ORM 只读访问，基线核心公司、联系人、语言、币种和公司范围均符合已确认数据；Odoo 18 服务正常；项目源码目录已以只读方式出现在有效 addons path 中；一次性授权覆盖后续开发和目标测试库常规模块安装/升级。CC-01 不依赖 Agent、Office Engine 或 ONLYOFFICE 的运行态能力。尚未完成的集成能力已归入后续 CC，不作为基础模块开发门禁。

CC-01 必须建立真实模块文件后再执行模块发现、安装/升级和测试；在该验证之前，不宣称 `wd_contract` 已被 Odoo 识别或可安装。后续 Odoo 服务操作应同时使用项目级 [Compose override](../../compose.ipcc03-l2.override.yaml)，并显式指定目标数据库 `odoo18ce_contract`。

## 7. 本 CC 执行状态

| 操作 | 结果 |
|---|---|
| 读取 `AGENTS.md`、通用 Skill、项目 Docker 指南、Compose/Dockerfile/entrypoint | 完成，只读 |
| 核验 Docker context、服务、端口、日志、运行时与 HTTP | 完成；服务运行、HTTP 200 |
| 创建项目源目录占位并配置限于 `odoo` 的只读挂载 | 完成；持久 override 生效，主 Compose 未修改 |
| 目标数据库固定主数据/候选模块状态 | 完成；Odoo ORM 只读并回滚事务 |
| BeeSmart Agent/API/Skill、Office Engine、ONLYOFFICE 源码接口及权限核对 | 完成；没有执行依赖模块代码 |
| Odoo `-i/-u`/测试命令参数核对 | 完成；仅 `--help` 检查 |
| 数据库写入、模块安装/升级、Provider 调用、浏览器操作、业务代码开发 | 未执行，符合 CC-00 边界 |
| 服务最终状态 | Odoo 8070 保持运行；数据库和持久卷保留 |

---

文档结束 — CC-00 v1.0（已冻结并正式关闭，执行结果 PASS；CC-01 READY）
