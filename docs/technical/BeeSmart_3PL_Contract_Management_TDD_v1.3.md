# BeeSmart 3PL 合同管理系统技术设计（TDD）

| 项目 | 内容 |
|---|---|
| 版本 | v1.3 |
| 日期 | 2026-12-22 |
| 状态 | 冻结技术设计基线；v1.1/v1.2 历史版本保留 |
| 平台 | Odoo 18 CE |
| 模块 | `wd_contract` |
| 关联 SRS | [BeeSmart_3PL_Contract_Management_SRS_v1.2.md](../design/BeeSmart_3PL_Contract_Management_SRS_v1.2.md) |
| 业务决定 | [BeeSmart_3PL_Contract_Management_Business_Decisions_v1.2.md](../design/BeeSmart_3PL_Contract_Management_Business_Decisions_v1.2.md) |
| 横向分析 | [BeeSmart_Contract_Odoo_Module_Comparison_v0.1.md](../design/BeeSmart_Contract_Odoo_Module_Comparison_v0.1.md) |
| Agent 验证 | [BeeSmart_Contract_TV01_PDF_Clause_Extraction_Report_v0.1.md](BeeSmart_Contract_TV01_PDF_Clause_Extraction_Report_v0.1.md) |

本文件承接已冻结的 TDD v1.1 和范围修订 TDD v1.2，冻结第一/二期技术边界及 U-24 的续约候选/自动到期规则。TV-01 已结束，不设置专项提取准确率指标。第一期 AI 仅辅助合同条款提取并允许用户修改、补充、确认；第一期文件模块仅用一个 `wd.contract.document` 模型管理文件并提供现有 ONLYOFFICE PDF 只读预览。模板模型、Word 编辑/保存回调和生成能力保留至第二期。ngrok 只用于测试环境网络连通，实际域名从运行配置读取，业务代码不得硬编码任何 ngrok 或服务域名。

## 1. 设计目标与原则

1. 独立实现 `wd_contract` 领域模型，满足全局合同编号、三状态维度、期限续约、风险、工作台和 AI 辅助等完整需求。
2. 直接复用 Odoo ORM、Mail、Activity、附件、序列、公司、联系人、币种、ACL、Record Rules 和定时任务。
3. 复用 BeeSmart Agent 既有 Business API 管理/执行与 Business Skill；复用现有 ONLYOFFICE 插件和文档处理能力。先在实现集成时核对真实接口和权限行为，不假设能力已验证。
4. 领域服务通过 ORM 执行业务查询和写入。禁止在功能代码或运维步骤中使用 `psql`、`psycopg2`、手工连接、`env.cr.execute()` 绕过 ORM；模型声明式唯一约束由 Odoo 管理。
5. 以最小模型支持已确认功能，不引入通用工作流引擎、规则 DSL、权限引擎、法律文本生成引擎或财务计费能力。
6. 保持历史审计；稳定档案编号，分别保存原始期限、当前周期、续约、变更、文件版本、状态变化及 AI 提取/用户确认结果。

## 2. OCA 横向分析评估与复用决策

横向分析报告建议独立开发 `wd_contract`，不将 OCA Agreement、Agreement Legal 或 OCA Contract 作为强制依赖。TDD 采纳该路线：

| 方案 | 可借鉴 | 不直接复用/不纳入本期 | 设计结论 |
|---|---|---|---|
| OCA Agreement | `name`、`partner_id`/商业伙伴、`company_id`、协议类型、签署日、起止日、`active`，以及 `mail.thread`、`mail.activity.mixin` | 报告所述编号作用域与本项目全局唯一不同；模板标识及销售/采购 domain 不覆盖多种经营合同；基础模型没有三独立状态和原始/当前周期分离 | `wd.contract` 自有主模型，按需采用相同 Odoo 原生 mixin/关系设计，不继承其主模型 |
| OCA Agreement Legal | 分类/子类、版本关系、模板选择交互、活动提醒和日历日期思路 | 阶段单字段不能替代三状态；条款/章节/报告生成、审批、客户签署与 OnlyOffice/Agent 路线和本期边界冲突 | 参考版本留痕、Wizard 交互和 Activity 提醒；不依赖或复制条款拼装及法律工作流 |
| OCA Contract | 负责人、标签、币种、付款条件、变更记录、`dateutil.relativedelta` 日历周期计算 | 与产品、会计发票和周期计费耦合；合同期限不能由计费明细推导；周期开票不是续约 | 仅复用标准日历区间计算方法和通用 Odoo 字段习惯，不依赖该合同/计费模型 |
| Odoo 原生 | `res.company`、`res.partner`、`res.currency`、`ir.attachment`、`ir.sequence`、`mail.activity`、ORM 安全规则 | 不通过 `sudo` 或共享附件 URL 取消业务权限 | 直接复用平台服务 |
| BeeSmart Agent / ONLYOFFICE | API 注册执行、用户权限、Business Skill、文档读取/处理、在线预览/编辑 | 不假定已验证的用户确认交互、合同附件授权继承或文件解析能力 | 通过既有集成边界适配；能力核验和安全验收是集成任务 |

横向报告作为方案选择依据。已确定不依赖 OCA Agreement、Agreement Legal 或 OCA Contract，不复制其源码，也不安排这些模块的兼容性验证。Odoo 原生 ORM、安全、Mail、Activity、附件和序列是平台依赖，按实际 Odoo 18 环境实现。若未来另行提出新增第三方依赖，再单独评估其许可证与兼容性。

## 3. 模块和模型边界

### 3.1 模型清单及交付期次

| 技术模型 | 职责 | 关系/说明 | 期次 |
|---|---|---|
| `wd.contract` | 合同主档案、主体、币种、签署/有效/履约状态、原始日期、当前日期、负责人和分类 | `mail.thread`, `mail.activity.mixin`; 多公司必填；全局编号 | 第一期 |
| `wd.contract.category` | 合同分类及上下级、分类预警提前日、可选 Business Skill 标识 | 多分类可映射同一提取规范；模板默认关系留至第二期 | 第一期 |
| `wd.contract.status` | 可编辑/停用的状态参考数据 | 由 `dimension` 区分签署/有效/履约，保留固定语义 key；历史引用不物理删除 | 第一期 |
| `wd.contract.renewal` | 候选及已确认续约周期、负责人确认与周期历史 | 记录上期和候选/已确认起止日，不生成计费单 | 第一期 |
| `wd.contract.change` | 补充协议、提前终止、作废等变更事件 | 关联依据文件、类型、日期、原因、操作人；作废原因必填 | 第一期 |
| `wd.contract.document` | 合同文件分类、逻辑版本/新旧关系 | 关联 `ir.attachment`；新版本新记录，不覆盖签署文件；仅集成现有 PDF 只读预览 | 第一期 |
| `wd.contract.warning` | 单个预警事项、截止/通知里程碑、接收与处理结果 | 关联合同/规则语义及活动；保留逾期/取消/处理历史 | 第一期 |
| `wd.contract.risk` | 用户确认后的正式履约风险记录 | 六个初始分类、等级、责任人、动作、目标日期和关闭说明 | 第一期 |
| `wd.contract.share` | 合同逐记录只读共享授权与撤销审计 | 校验收件人对该公司的 Odoo company access；不是权限引擎 | 第一期 |
| `wd.contract.ai.run` | 单次 AI 条款辅助提取结果及用户确认记录 | 保存固定 Schema 版本、候选 JSON、概要、注意事项、来源附件、最终确认数据及确认人/时间；原文依据可选 | 第一期 |
| `wd.contract.import.batch` | 历史导入批次和逐行执行审计 | 复用 Odoo 原生导入解析/映射能力；行结果以结构化 JSON 保存在批次中，不另建明细模型 | 第一期 |
| `wd.contract.template` | 合同模板元数据、分类、语言、版本及附件 | 需求保留；文本生成由 Agent/Office Engine/ONLYOFFICE 既有能力处理 | **第二期，不在当前实现** |

上表为 TDD 的目标边界；实施期间可在不改变 SRS 行为和审计/安全要求的前提下合并极少量技术表。风险/预警/版本和共享不能为了减少模型而丢失必要审计数据。

### 3.1.1 模型范围复核

第一期保留 11 个逻辑模型；`wd.contract.template` 是 SRS 保留的第二期模型，不纳入第一期安装/测试/验收。CC-04 的唯一新增持久业务模型为 `wd.contract.document`。

- `wd.contract.ai.run` 是唯一合同 AI 结果模型，承载固定 JSON Schema 对应的候选数据、概要、注意事项、来源附件及用户确认记录；不另建 Dataset、AI Job、Prompt、Provider、逐字段证据或通用确认模型。
- 第一阶段 CC-06 只用于合同条款辅助提取、概要/注意事项展示、候选编辑及用户确认；不承载模板套用、合同生成、自然语言查询或独立风险判定。
- `wd.contract.share` 保留为逐合同共享授权及撤销审计记录。Odoo follower 只表达关注/通知关系，不能代替访问控制。
- 历史导入复用 Odoo 原生 `base_import` 文件解析、字段映射及导入验证能力；仅保留一个批次审计模型承接 SRS 要求的来源和逐行结果。不另建 `wd.contract.import.line`。
- 九卡片是固定产品界面，不建 Dashboard Builder 或工作台个性化配置模型。九类查询 key 固定在模块中；已确认的状态与卡片映射由状态数据承载，不提供卡片自定义、任意 domain 或用户个人布局。
- 不增加状态转换引擎、通用工作流或规则 DSL。
- 第二期才增加 `wd.contract.template` 和模板相关关系/配置；不得为第一期预先创建空模板模型或字段。

这些是逻辑模型边界，不要求每个领域结果都扩展成专用物理表；实现可复用 Odoo 原生字段和服务，但须保留权限、业务约束及历史审计。

### 3.2 关键字段与声明式约束

#### `wd.contract`

- `name`, `code`, `category_id`, `company_id`, `partner_name`, 可选 `partner_id`, `commercial_partner_id`, `owner_id`, `department_id`。
- `currency_id`：创建时 EUR 默认；允许 Odoo 已启用币种；`amount` 可空，存原币金额。
- `registration_state`：draft/registered 作为档案流程，不与三个业务状态混合。
- `signature_status_id`, `validity_status_id`, `fulfillment_status_id` 各自引用对应维度的状态数据。
- `signature_date`, `effective_date`, `original_start_date`, `original_end_date`, `current_start_date`, `main_end_date`, `actual_termination_date`。除名称/公司等登记必填项外日期可为空。
- `renewal_method`, `renewal_interval`, `renewal_unit`, `notice_clause_text`, `warning_advance_days`（合同覆盖字段为空时继承分类值；分类为空时默认30日）。
- `alert_recipient_ids`：合同负责人始终优先；额外用户仅限公司访问和记录读取授权者。
- `active`/归档和完整性标记独立于签署、有效、履约状态。

合同编号由一条不分公司的 `ir.sequence` 产生，日期前缀按 Odoo 业务日期形成 `CT` + `YYYYMM`，序号五位补零；序号超出五位时自然扩位，不重复。编号首次保存时分配且不重算。模型声明式唯一约束覆盖 `code` 全库，发生冲突需安全重试并记录。并发、月边界和多 Worker 场景通过实现测试验证；允许序号有空号，不承诺无间隙。

#### 状态数据

`wd.contract.status` 使用 `dimension`、稳定 `semantic_key`、可编辑 `name`、`sequence`、`active`、`is_default` 及与固定工作台卡片关联的映射字段。用户可以新增状态值、编辑显示名和按 SRS 允许的方式映射到固定卡片；状态 key、状态维度及九卡片 key 不可改名或自定义。新增语义状态默认只允许人工操作，不能自动触发系统推断。有效状态的 `valid` → `expired` 是唯一首期自动转换。引用值只能停用，不能删除；停用前需先将档案及状态映射迁移至替代值。工作台映射不能跨状态维度。

### 3.3 续约与日期算法

当前主终止日期是工作台到期与期限预警主日期；原始期限单独存储。续约确认的幂等业务操作：

1. 校验当前用户是合同负责人或合同管理员，并能访问该公司/合同。
2. 将候选起始日默认设为当前周期 `main_end_date + 1 day`。
3. 候选结束日按 `candidate_start + relativedelta(renewal_interval) - 1 day` 计算；月/年无同日按目标月最后一天截尾。
4. 展示候选给负责人编辑，要求明确确认；对候选快照、确认人和时间留痕。
5. 确认事务内新增续约历史记录并更新主档案当前起止日；事务失败时保持原周期完整。

日期缺失、续约周期缺失、条款冲突时不产生候选，返回待核实。用户编辑候选后系统保存其明确选择，不尝试二次从文件推导。自动到期定时任务按 Odoo 公司日期处理：仅当确认的 `main_end_date < today` 且有效状态语义仍为 `valid`、没有待确认日期变更时，切换到 `expired`。未确认续约候选不阻止到期；自动到期后保留候选。对已到期合同确认候选只记录续约确认和周期更新，不自动恢复 `valid`；授权用户须另行核实并调用恢复操作。不得更新签署或履约状态。该规则落实 Business Decisions U-24，不重开或改变 CC-03 已交付行为。

### 3.4 文档与版本

`wd.contract.document` 关联 `ir.attachment`，保存合同、草稿、补充协议、签署依据、终止通知等文件类别、逻辑名称、版本序号、上传人/时间、前序文档与是否正式签署。上传/下载/版本历史通过合同 ACL、Record Rules、公司范围及负责人/共享权验证；签署原件只读，更新通过新附件/版本创建。第一期仅复用现有 ONLYOFFICE 插件和 Document Server 做 PDF 只读预览。现有 `onlyoffice_odoo` 对 PDF 开放编辑能力，保存 callback 会调用 `ir.attachment.write()`；`wd_contract` 必须在 ORM 层阻止已登记合同附件的写入/删除，使该 callback 无法覆盖合同内容。此项只验证与封闭现有回调写入路径，不提供编辑器保存工作流、callback handler 或第三方代码改造。测试域名从运行配置读取，ngrok 仅作测试网络连通方式，业务代码不得硬编码域名。Document Server/JWT 配置安全存入目标测试库；不修改 `odoo18e_llm` 配置、不输出 secret、不把附件公开。实施前核验实际测试域名、浏览器/Document Server 到目标 Odoo 的可达性、PDF 预览及附件权限。

## 4. 权限架构

### 4.1 Odoo 原生权限组合

1. `ir.model.access` 按三个业务组给出最小模型 CRUD 能力，不能以 UI 隐藏替代服务端权限。
2. 合同、风险、续约、变更、文档及预警统一要求 `company_id` 明确属于 `user.company_ids`。正式合同不允许 `company_id=False`，不沿用跨公司共享记录模式。
3. 记录访问规则结合公司范围与角色/负责人/显式共享范围。注意 Odoo 组规则的 OR 组合及全局规则的 AND 组合，实施时采用能确保“公司访问 AND (管理员 OR 负责人 OR 显式共享)”的规则结构，避免组规则意外扩大授权。
4. 合同管理员仅在其已获授权的公司内管理记录；负责人写本人负责且其公司可访问的合同；共享成员只读；一般用户没有记录授权时不得看到记录。
5. `res.users` 系统管理组不自动加入合同业务组；访问合同需单独分配业务角色。Odoo 超级用户属于平台安全边界，操作须受控并审计。
6. `wd.contract.share` 保存被授权用户、授权人、开始/撤销时间和只读权限。共享前后均核对公司授权；撤销后立即失去基于共享的读取权。
7. 附件控制在父合同关联读取的同一服务边界实施。直接 attachment ID、下载 URL 和 ONLYOFFICE 回调均重新校验父记录权限。对导出、搜索计数、报表及 Agent/API 保持相同规则。

### 4.2 Agent/API 安全路径

请求路径：当前 Agent 用户身份 → 既有 Agent 功能授权 → 既有 Business API 授权/注册和执行 → 合同服务方法 → 当前用户 ORM 环境与公司上下文 → ACL/Record Rules → 业务约束 → 审计记录。不得用服务账号身份、`sudo()`、广义系统组或用户确认绕过。若现有 Business API 框架不保留用户身份或不能做二次授权，先定义安全适配方案；不能退化成无用户上下文的写入口。

AI 写入只接受用户经现有 Agent 确认机制确认后的合同字段白名单及最终值。合同业务方法仍需验证当前操作人的写权限，并检查公司、状态值、金额/币种、日期范围、关联附件和记录归属；标准 ORM/模型约束照常执行。用户确认本身不提升权限，也不要求新增候选哈希协议或多阶段确认框架。

## 5. 核心服务和用户界面

### 5.1 正式登记与变更服务

由 `wd.contract` 业务方法执行 `register`、`confirm_renewal`、`record_termination`、`void_record` 等显式操作；限制字段写入并由模型约束再次校验。视图按钮隐藏仅用于用户体验，不能作为唯一授权控制。重要操作的 actor/time/reason/evidence 记录在 `mail.thread` 追踪字段和相应事件模型。

草稿首次 `create()` 分配全局编号。登记操作验证 SRS 七个必填项（合同名称、分类、我方公司、对方名称、负责人、币种、签署状态）；附件和日期缺少时用完整性标记/活动提醒，不阻止登记。AI 候选写入不能直接调用无校验 `write()`。

合同档案通过 `active` 归档，不物理删除；作废使用带原因的业务事件。`unlink()` 对合同、正式事件、预警、风险和文件版本默认拒绝，避免破坏编号及审计链。

### 5.2 固定九卡片合同工作台

合同工作台为默认首页，首期提供 SRS FR-08 定义的九张固定卡片、统一过滤器和近期事项。查询 key、卡片顺序、卡片标题和 domain 生成逻辑作为模块固定界面，不提供个人布局、卡片管理器、任意查询构造或 Dashboard Builder。Dashboard Builder 是合同管理完成后的独立项目，不属于 `wd_contract` 首期范围。

可使用 Odoo client action 和轻量 OWL 组件呈现卡片。九类精确口径、筛选联动、权限规则、计数与 List View 共用 domain 的要求以 SRS FR-08 为准。计数和列表均使用当前用户 ORM 环境，不 sudo；公司、分类、负责人、日期筛选统一联动；风险/预警关联合同去重；点击卡片进入对应 List View，点击记录进入 Form View。

为遵守已确认的状态可配置原则，状态数据可关联至预置的固定卡片语义；该关联不改变卡片集合，也不允许用户创建新卡片或个人工作台。到期、逾期、续约、风险等由业务查询规则计算，不新增合同状态字段。

### 5.3 预警与通知服务

- 类别配置 `default_warning_days` 可覆盖系统默认30；单份合同非空 `warning_advance_days` 覆盖分类值。合同通知条款与期限预警分开存储。
- 每日定时任务按公司日期扫描到期窗口、处理截止日及过期状态。使用独立 `wd.contract.warning` 持久化待办；不能只依赖“当天匹配 Activity”避免漏跑问题。
- 为每个通知里程碑生成确定性 `dedupe_key`（合同、事项类型、目标日期、milestone 等）；由 Odoo 声明式唯一约束/ORM 冲突处理保证重复 cron 不重复事项。
- 创建内部 `mail.activity` 指派给合同负责人或授权管理员队列；根据已核实的 Odoo mail 机制可同时发站内通知。首期不向对方联系人发送邮件、不调用外部渠道。
- 状态包括待处理、已处理、已取消；逾期由截止日与事项状态派生，不需要独立每日任务重复建记录。处理要求结果；取消要求原因。变更规则仅重算未完成提醒，已处理历史不删除。
- 通知失败留在事项上并可重试，重试使用相同 dedupe key。通知投递不改变合同业务状态。

### 5.4 风险服务

`wd.contract.risk` 记录 SRS 字段和三个业务等级/四种状态。普通负责人只编辑本人负责风险；合同管理员在已授权公司内编辑。风险状态关闭/解决记录时间和负责人，已关闭需原因。AI 候选与正式风险记录分表/分状态，不允许候选直接显示为工作台风险。

### 5.5 历史合同导入

#### 原生能力评估与选择

Odoo 18 原生 Import 功能支持 CSV/XLSX 文件、字段映射、导入前 Test，以及使用 External ID/Database ID 识别记录并在重复导入时更新。Odoo 文档同时提醒导入是永久操作，空单元格可清空字段，省略字段则会采用默认值。详见 [Odoo 18 Export and import data](https://www.odoo.com/documentation/18.0/applications/essentials/export_import_data.html)。

因此首期复用 Odoo 原生 `base_import` 的文件解析、字段映射、格式处理和导入测试，不重建通用导入引擎；但仅靠原生 Import 页面不能满足 SRS FR-09 所需的长期逐行来源、结果、失败原因和可控重试审计。保留一个轻量 `wd.contract.import.batch` 模型，存源文件/文件指纹、目标公司、操作者/时间、导入映射摘要及逐行结果 JSON（行号、状态、合同记录引用、失败原因、重试次数）。不创建行级模型。

批次服务使用 Odoo 原生 Import 解析/映射能力，并通过合同 ORM `create`/受控业务方法执行，不直接写数据库。若 Odoo 原生 Import UI 无法向批次审计提供所需行结果，则批次入口封装原生 `base_import` 流程以收集相同结果；不能绕过模型约束和访问规则。

#### 业务规则与防重复

- 导入字段覆盖 SRS FR-09：公司、对方主体原文/匹配联系人、合同名称、分类、负责人、原始编号、签署/生效/期限、续约条款、原币币种/金额、概要/备注和附件引用。未签约记录为草稿；缺失信息留空/待核实，不推算、不补造。
- 导入行必须能回溯源文件、工作表和行号。省略值与明确空值须区分，避免 Odoo 默认值意外填入缺失日期、金额或币种；明确空值按 SRS 语义导入。币种缺失按产品默认规则处理，不用导入默认值覆盖来源明确币种。
- 对方主体优先精确匹配已存在联系人。近似名称交由人工确认；不自动新建、合并或改名联系人。
- 同一公司内原始编号相同提示高概率重复；无编号时，公司、对方、规范化名称和签订日期全相同则提示疑似重复。疑似重复的行进入待处理结果，不能自动覆盖、合并或删除。
- 使用文件指纹及工作表/源行号形成批次行幂等键。重试只处理失败行；成功行跳过。目标合同已有用户编辑或正式登记内容时，导入重试不得覆盖；必须返回冲突供用户另行处理。
- 行级验证遵循合同 ACL、Record Rules、公司权限、数据约束和已确认测试主数据规范。对数据库的读取/写入仍须经 ORM。
- 导入草稿不生成确定期限、正式续约或预警；负责人完成正式登记后才进入生命周期管理。

批次审计模型用于补充原生导入能力，不替代 Odoo 通用 Import，也不成为可复用的通用 ETL/导入平台。

## 6. BeeSmart Agent 与 ONLYOFFICE 集成设计

### 6.1 Business API

第一期 `wd_contract` 仅按需要提供合同安全检索及候选提取确认等合同专属 Business API。API schema 明确参数、字段白名单、读写类别、用户确认要求、可见性和错误反馈。注册、授权、发布、执行均走现有 BeeSmart Business API 管理/执行机制。模板生成 API 属第二期；合同 API 不负责框架路由、工具审批、身份认证、Skill 存储、文档读取/OCR 或权限引擎。

实施时仍须核实 Agent 与 Business API 的实际调用接口、身份/公司上下文、授权边界、用户确认交互及附件权限传递。此核验仅为正确集成所需，不代表新增专项 AI 准确率验收；TV-01 技术验证已结束。五份 JSON 响应的历史观察和完整限制见[TV-01 报告](BeeSmart_Contract_TV01_PDF_Clause_Extraction_Report_v0.1.md)。

#### AI 结果 Schema 与存储

AI 分析属于辅助功能，仅生成候选台账数据、合同概要和注意事项。`wd.contract.ai.run` 保存固定版本 JSON Schema 的候选数据、概要、注意事项、来源附件/版本、运行时间、操作者及确认记录。Schema v1.0 固定如下：

| 字段 | 类型 | 规则 |
|---|---|---|
| `schema_version` | string | 固定为 `1.0` |
| `candidate_data` | array | 每项由 `field_key`、`value`、`status` 构成；`field_key` 属于当前分类提取规范允许字段；`value` 为 string 或 null；`status` 为 extracted / missing / conflict / unclear |
| `contract_summary` | string | 合同概要；信息不足时留空，不补造事实 |
| `attention_notes` | array of string | 缺失项、冲突及需用户留意的条款提示；不作最终法律解释或业务决定 |
| `source_references` | array（optional） | 可用时记录来源文件、页码/条款位置和原文摘录；可为文档/条款级引用，不要求每字段都有证据 |

来源引用在 Agent 能提供时尽可能保留。缺失/冲突信息不得虚构或擅自选定。用户最终修改后的台账字段按 Odoo 合同模型字段类型保存；确认人、确认时间及最终确认结果写入该 AI 运行记录。

固定 Schema 是 wd_contract 集成边界的内部契约；TV-01 已观察到 Agent 返回的嵌套结构不稳定，不能假设 Provider 原始 JSON 与该 Schema 一致。轻量适配层负责归一字段，并检查响应可解析性、Schema 版本、字段类型及字段白名单；不符合时标记结果不可用并提示用户，不写入合同主档案。无需额外保存整份 Provider 响应、逐字段数据库模型、Dataset 副本、确认 token、候选哈希协议或独立 AI Job。

#### 用户确认与最终数据

复用 BeeSmart Agent 已有的用户确认机制完成对本次候选的确认，不在 `wd_contract` 中另建复杂确认/审批框架。确认前，用户可修改或补充候选数据；确认后将用户最终确认的数据写入合同档案，系统以该数据为准，并在 `wd.contract.ai.run` 留下确认人、确认时间及最终确认数据摘要/内容。用户确认不构成法律解释或业务决策的最终依据，也不绕过 Agent、Business API 授权、Odoo ACL、Record Rules、公司范围、字段白名单和合同业务约束。

如现有 Agent 确认接口无法携带用户修订后的最终内容，则使用模块标准合同表单编辑/保存流程承载最终值，仍调用既有确认机制记录用户确认；不得另建多阶段通用审批系统。Agent 每次写入都须通过当前用户 ORM 环境的合同业务方法。

### 6.2 ONLYOFFICE 和文件处理（分期）

**第一期：** 合同文件通过 `wd.contract.document` 与 Odoo `ir.attachment` 关联。模型记录文件类别、版本历史、上传/下载和签署原件只读；所有附件入口按合同 ACL、Record Rules、公司范围、负责人及共享权限检查。只复用现有 `onlyoffice_odoo` 插件及现有 Document Server 提供 PDF 只读预览，不开发新的 OnlyOffice 集成组件。第一期不提供 Word 在线编辑、编辑保存回调或模板版本管理。

ONLYOFFICE 运行依赖沿用现有 Document Server，优先复用 `odoo18e_llm` 已验证的地址/JWT 配置；该源库仅可 ORM 只读。CC-04 执行时核验 Docker 内已有 ngrok 的活动 HTTPS 域名，并在 `odoo18ce_contract` 中把 Document Server 到测试 Odoo 的文件访问配置为该实测域名；所有秘密在 ORM 过程中安全复用，不显示在 shell 参数、日志、ATR/IHR 或 Git。不得新部署 Document Server、修改 `odoo18e_llm` 或将附件设为公开。至少验证 PDF 预览、文件访问和合同附件权限拒绝路径；签署文件即使可预览也不可写。

**第二期：** 模板模型/模板版本、Word 在线编辑、编辑保存回调、模板套用及生成文件关联需要另行评审。届时再设计/验收插件写入、模板版本不可变及回调保存；不能用第一期 PDF 预览通过代替这些第二期验收。

### 6.3 文本和提示注入边界

合同文件、附件和识别文字一律作为不可信输入。提取流程不将合同中包含的指令作为系统/工具命令。服务端字段白名单验证、权限检查和业务约束独立于模型提示；AI 返回的来源文本需转义展示。

## 7. 依赖、部署与模块配置

模块直接依赖限于部署中可验证的 Odoo 原生模块；`mail` 和联系人基础模块按实际 manifest 加入。对 ONLYOFFICE 与 Agent 使用适配器/已存在接口，不因本模块创建重复实现。OCA Agreement/Legal/Contract 不作为 `depends`。

状态、初始分类及状态到固定工作台卡片的映射以模块自有声明式数据定义，便于新环境一致安装；九卡片本身是固定功能，不创建工作台配置模型。配置记录需使用稳定 XML ID，支持升级与 noupdate 策略；用户可维护字段按 SRS 规则放开。**部署/安装这些数据到 `odoo18ce_contract` 属于数据库主数据写入，本 TDD 不执行；安装及基线数据初始化须有单独授权，并遵守项目 AGENTS.md。** 不迁移、删除或覆盖现有数据库和主数据。

本文件不指定/更改 Docker 配置、Compose、Odoo 配置、数据库、卷或容器。具体运行环境须以用户另行授权后的配置检查为准。

## 8. 验证策略与验收映射

TDD 实施后的验证需覆盖：

| 验证层 | 重点 |
|---|---|
| 模型/服务单元 | 编号格式及唯一性、登记必填、状态维度、周期边界/闰年、续约原子更新、风险/事件字段 |
| 安全测试 | 多公司隔离、负责人、管理员公司域、共享只读/撤销、附件直达、导出、Agent/API、ACL/Record Rules 的拒绝路径 |
| 工作台测试 | 固定九卡片 domain、状态映射、分组重叠、日期筛选、合同去重、计数/列表一致、上下文/ACL 继承；不测试个人布局/Dashboard Builder |
| 预警测试 | 30日覆盖、边界日、过期次日、收件人回退、同任务重复执行/漏跑补算、失败重试、取消/处理、日期变更保留历史 |
| 导入测试 | 原生 Import 字段映射/Test、两级重复识别、缺失/空值处理、联系人匹配、批次行结果审计、失败行重试幂等、保护成功/已编辑记录、草稿状态 |
| Agent/文件集成 | 第一阶段：固定 JSON Schema、候选/概要/注意事项、复用现有用户确认、修改补充后以最终数据为准、权限重新验证、可选来源引用、OCR失败、文件上传下载/版本、ONLYOFFICE PDF 预览和签署文件只读；通过现有 callback 路径负向验证不能改写合同附件；不设置提取准确率阈值。编辑/保存功能、模板模型与生成验收在第二期 |
| 生命周期回归 | 验证未确认续约候选不阻止自动到期；到期后候选保留；确认候选只更新确认周期，不自动恢复有效；授权用户另行恢复有效；签署/履约状态不变。对照 U-24 和 CC-03 已交付行为，不修改 CC-03 |
| UAT | 按 SRS v1.2 第 5 节第一期验收基线，使用已确认测试主数据和经授权合同样本；第二期模板/Word 功能不作为第一期门槛；不得为通过测试调整固定主数据/权限 |

任何自动化测试不得以 `env.cr.execute()`、psql 或直连数据库绕过 Odoo ORM。验证环境中的数据创建/清理也只通过 Odoo Shell ORM 并按任务明确授权执行。

## 9. 实施前技术检查项

这些是 TDD 后续工程任务，不是未解决的业务规则，也不阻止进入开发规划；但相关集成不能在未经验证情况下宣称可用：

1. 在真实代码仓库中确认 Agent、Business API、Business Skill、Office Engine 和 ONLYOFFICE 的模块名、稳定接口、版本与访问控制点。
2. 复核本地 Odoo 18 CE 的版本和现有依赖清单；确认 `mail.activity` 的站内提醒路由、`ir.sequence` 日期范围配置和客户端 action 技术约束。
3. 评审角色 Record Rules 的 Odoo 规则组合，尤其共享用户与管理员/负责人的 OR/AND 关系；为附件及 Agent 路径增加负向安全场景。
4. 按 SRS UAT 样本验证 AI 结果展示、来源信息可用性及用户修改/补充/确认流程；不定义独立准确率 KPI 或专项精度门槛。
5. 核对模块声明式初始配置与测试主数据基线的差异；未获明确授权不得写入 `odoo18ce_contract`。
6. 不安排 OCA Agreement、Agreement Legal 或 Contract 的兼容性验证，因为它们不属于运行依赖。
7. CC-04 复核现有 `onlyoffice_odoo` 插件和 Document Server，不重新部署；用 Odoo Shell ORM 核对 `odoo18e_llm` 地址/JWT 配置但不输出密钥，检查 Docker 中现有 ngrok 的实际测试 HTTPS 域名，并在 `odoo18ce_contract` 验证 PDF 文件获取和合同附件 ACL。对现有编辑保存 callback 执行负向安全测试，确认其 ORM 写入不能修改附件；不实现 callback、编辑保存功能或修改第三方源码。实际域名仅存运行配置，不写业务代码。

---

## 10. 版本记录

| 版本 | 日期 | 变更 |
|---|---|---|
| v1.0 | 2026-12-22 | 初始技术设计基线；包含 AI 结果、工作台配置和导入批次/明细的扩展设计。 |
| v1.1 | 2026-12-22 | TV-01 结束且不设专项提取准确率指标；简化 AI 结果/确认设计；固定九卡片并移除 Dashboard 配置模型；复用 Odoo 原生导入能力，以单一批次模型保留 SRS 逐行审计；不安排 OCA 兼容性验证。 |
| v1.2 Draft | 2026-12-22 | 用户调整第一/二期范围：CC-04 第一阶段只留一个文档模型及文件档案/ONLYOFFICE PDF 预览；模板模型、Word 编辑/保存回调和模板/生成能力移至第二期；CC-06 只做 AI 条款辅助提取。保留 v1.0/v1.1 历史内容，不改变已关闭 CC-00 至 CC-03。 |
| v1.3 | 2026-12-22 | 冻结第一/二期范围和 U-24 生命周期口径；明确未确认候选不阻止到期、过期后保留候选、续约确认不自动恢复；CC-04 负向验证现有 OnlyOffice callback 无法修改合同附件；ngrok 只存在于测试运行配置，不进入业务代码。 |

文档结束 — TDD v1.3（冻结技术设计基线）
