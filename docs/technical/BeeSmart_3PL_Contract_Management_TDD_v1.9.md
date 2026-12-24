# BeeSmart 3PL 合同管理系统技术设计（TDD）

| 项目 | 内容 |
|---|---|
| 版本 | v1.9 |
| 日期 | 2026-12-24 |
| 状态 | 正式技术设计基线；v1.1–v1.8 历史版本保留 |
| 平台 | Odoo 18 CE |
| 模块 | `wd_contract` |
| 关联 SRS | [BeeSmart_3PL_Contract_Management_SRS_v1.7.md](../design/BeeSmart_3PL_Contract_Management_SRS_v1.7.md) |
| 业务决定 | [BeeSmart_3PL_Contract_Management_Business_Decisions_v1.7.md](../design/BeeSmart_3PL_Contract_Management_Business_Decisions_v1.7.md) |
| 横向分析 | [BeeSmart_Contract_Odoo_Module_Comparison_v0.1.md](../design/BeeSmart_Contract_Odoo_Module_Comparison_v0.1.md) |
| Agent 验证 | [BeeSmart_Contract_TV01_PDF_Clause_Extraction_Report_v0.1.md](BeeSmart_Contract_TV01_PDF_Clause_Extraction_Report_v0.1.md) |

本文件完整承接冻结的 TDD v1.8；维持第一/二期范围、U-24 续约候选/自动到期规则及 CC-01 至 CC-09 的既有实现边界。v1.9 将 U-27 最终合同附件主页界面和操作权限落实到现有文档模型、Odoo 原生附件卡片及 OnlyOffice 扩展；不新增业务模型，不重建附件管理器或预览组件。已验收实现与业务决策保持一致。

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
| `wd.contract.warning` | 单个预警业务事项、其多个通知里程碑、接收与处理结果 | 一项业务事项唯一一条记录；里程碑/重试状态内聚在该行，并复用一条指派给主要处理人的活动；额外接收人只收内部提醒 | 第一期 |
| `wd.contract.risk` | 业务人员手工登记的正式履约风险 | 六类风险、一名主责任人及可选多人责任人、措施和处理历史；人员关系只提供合同/附件读取权 | 第一期 |
| `wd.contract.share` | 独立只读共享及职责关系只读授权的统一审计 | 来源标记区分独立授权与自动职责授权；公司范围强制；不是权限引擎 | 第一期 |
| `wd.contract.ai.run` | 单次 AI 条款辅助提取结果及用户确认记录 | 保存固定 Schema 版本、候选 JSON、概要、注意事项、来源附件、最终确认数据及确认人/时间；原文依据可选 | 第一期 |
| `wd.contract.import.batch` | 历史导入批次、源文件及逐行执行审计 | 复用 Odoo 原生导入 UI/解析映射/Test；稳定行 ID、访问控制及行结果 JSON 存在批次，不另建明细模型 | 第一期 |
| `wd.contract.template` | 合同模板元数据、分类、语言、版本及附件 | 需求保留；文本生成由 Agent/Office Engine/ONLYOFFICE 既有能力处理 | **第二期，不在当前实现** |

上表为 TDD 的目标边界；实施期间可在不改变 SRS 行为和审计/安全要求的前提下合并极少量技术表。风险/预警/版本和共享不能为了减少模型而丢失必要审计数据。当前第一期计划仅在 CC-04 新增一个 `wd.contract.document`，在 CC-05 新增 `wd.contract.warning` 与 `wd.contract.risk` 两个持久业务模型。

### 3.1.1 模型范围复核

第一期保留 11 个逻辑模型；`wd.contract.template` 是 SRS 保留的第二期模型，不纳入第一期安装/测试/验收。CC-04 的唯一新增持久业务模型为 `wd.contract.document`。

- `wd.contract.ai.run` 是唯一合同 AI 结果模型，承载固定 JSON Schema 对应的候选数据、概要、注意事项、来源附件及用户确认记录；不另建 Dataset、AI Job、Prompt、Provider、逐字段证据或通用确认模型。
- 第一阶段 CC-06 只用于合同条款辅助提取、概要/注意事项展示、候选编辑及用户确认；不承载模板套用、合同生成、自然语言查询或独立风险判定。
- `wd.contract.share` 保留为逐合同共享授权及撤销审计记录；同一模型记录独立显式授权及由合同人员职责产生的只读授权。Odoo follower 只表达关注/通知关系，不能代替访问控制。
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
- `renewal_method`, `renewal_interval`, `renewal_unit`, `notice_clause_text`, `renewal_notice_deadline`（仅保存负责人核实的合同约定不续约通知截止日期），`warning_advance_days`（仅正数作为系统主终止日期预警的合同覆盖值；Odoo Integer 空值/0 沿用分类值，分类空值再用系统30日）。合同通知截止日不得用系统预警提前天数反推。
- `alert_recipient_ids`：只保存负责人以外的额外预警接收人；用户须有效、具有合同业务角色并可访问合同所属公司。读取权限由受控关系授权同步提供。
- `warning_recipient_ids`、`risk_responsible_ids`、`related_person_ids`：非存储计算字段；预警接收人与风险责任人均默认包含合同负责人，风险责任人再并入该合同风险记录中的其他责任人，相关人是二者去重并集。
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
3. 记录访问规则结合公司范围与角色/负责人/显式共享/人员关系只读范围。注意 Odoo 组规则的 OR 组合及全局规则的 AND 组合，实施时采用能确保“公司访问 AND (管理员 OR 负责人 OR 独立共享 OR 人员关系共享)”的规则结构，避免组规则意外扩大授权。
4. 合同管理员仅在其已获授权的公司内管理记录；负责人可写本人负责且公司范围有效的合同；显式共享与人员关系共享仅只读；一般用户没有记录授权时不得看到记录。
5. `res.users` 系统管理组不自动加入合同业务组；访问合同需单独分配业务角色。Odoo 超级用户属于平台安全边界，操作须受控并审计。
6. `wd.contract.share` 保存被授权用户、授权人、开始/撤销时间、只读权限及 `relationship_managed` 来源标记。独立人工授权 `relationship_managed=False`；自动职责授权为 `True`。人员关系同步只能撤销自动授权，不能撤销独立授权；手工授权遇到已有的自动关系授权时将其提升为独立授权。两条路径均核对公司范围。
7. 附件控制在父合同关联读取的同一服务边界实施。直接 attachment ID、下载 URL 和 ONLYOFFICE 回调均重新校验父记录权限。对导出、搜索计数、报表及 Agent/API 保持相同规则。

### 4.2 人员职责与共享授权同步

- `wd.contract.owner_id` 是唯一具有合同编辑、续约确认和终止业务权限的负责人字段；其权限由现有负责人角色与公司记录规则实现。
- `alert_recipient_ids` 保存可配置的额外预警接收人；有效预警接收人由 `owner_id ∪ alert_recipient_ids` 计算。风险模型保留既有 `responsible_user_id` 主责任字段，并增加 `additional_responsible_user_ids` 多选字段，避免重命名或迁移既有主责任记录。新风险默认主责任人为合同负责人。
- `warning_recipient_ids`、`risk_responsible_ids` 和 `related_person_ids` 均为非存储、只读计算字段；前两者都默认包含合同负责人，风险责任人再并入该合同风险记录中的其他责任人；合同相关人为两者的去重并集。不得新增人员关系持久模型或允许用户单独编辑 related people。
- 新增/移除接收人或风险责任人后，合同服务在同一 ORM 事务中按合同及公司校验、计算职责并集并同步共享审计行。符合条件者只取得读取合同及附件的权限；既有业务组写权限不因人员关系改变。
- 同一用户同时属于预警接收人与风险责任人时只维护一条有效关系授权。移除一个职责但另一个仍在时保留授权；两类关系均不存在时，只撤销 `relationship_managed=True` 的有效授权。独立显式共享不受影响。
- 用户须为有效内部业务用户，属于合同公司的 `company_ids` 并具有合同管理员、合同负责人或授权查阅角色。共享来源不能扩大公司访问范围。关系产生的权限不可由普通 CRUD/RPC 直接构造、改写或伪造。
- 手工撤销共享时，如果用户仍在预警或风险职责集合中则拒绝；须先移除对应职责，由关系同步器按集合结果撤销。负责人转移前按目标负责人重算职责集合；仍承担其他职责的原负责人保留关系只读访问，新负责人通过 owner 角色拥有写权限。
- 合同附件仍依据 `wd.contract` 当前用户 Record Rules/ACL 授权；关系只读授权自动覆盖合同及附件。风险人员指派不赋予风险写权，风险变更仍要求现有合同负责人或公司管理员写权限。

### 4.3 Agent/API 安全路径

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

- `default_warning_days` 可覆盖系统主终止日期预警默认30日；合同非空 `warning_advance_days` 再覆盖分类值。该提前期只用于系统期限预警，不是合同条款中的不续约通知期或通知截止日。
- 一条业务事项（合同期限周期、已确认的不续约通知截止事项、已知合同日期事项、某一续约候选）只对应一条 `wd.contract.warning`。以合同和稳定来源 key 对业务事项做唯一约束；通知里程碑 (`advance`、`due`、`renewal_initial`、`renewal_followup`) 是该记录上的多个时间戳/结果字段，不进入业务事项唯一键，也不创建 milestone warning 行。
- 一项期限事项的 `due_date` 是确认的主终止日期。提前提醒使用适用提前天数计算；截止日提醒在主终止日期当天发送。错过的提前节点不在到期日重复补发；过期后只保留持续可见的待办，不每日推送。续约候选生成时一次提醒，候选仍未确认满7个日历日时在同一事项上再提醒一次。
- 合同约定的不续约通知截止日期必须由负责人核实并明确录入；它直接作为单独事项的 `due_date`。系统不得从续约条款文本推断，也不得从该日期减去系统的30日/分类预警提前日。已知终止日期及其他合同日期事项也以经核实的明确日期作为事项截止日。
- 使用事项行内里程碑戳和固定来源 key 做幂等；续约候选 key 仅含候选记录 ID，刷新候选时更新同一 warning。每个 warning 仅有一条未完成原生 `mail.activity`，指派给合同负责人或授权管理员队列的主要处理人；额外接收人不另建 Activity，只收到 Odoo 内部 Inbox 通知。实现核验 Odoo 18 Mail 源码后复用其原生 Inbox 投递路径，通知不走邮件或 Web Push 分支。后续里程碑复用同一 Activity；每次投递前重新检查所有接收人的合同读取权限，被撤销访问者不再接收后续内容。
- 负责人是首要接收人，额外接收人沿用 `alert_recipient_ids` 且必须当前可读该合同；无负责人时投递到同公司已授权合同管理员队列。不存在有效收件人时 warning 保留并可重试，不扩权、不丢弃。
- Warning 状态为待处理/已处理/已取消；逾期由 `due_date < company_today` 且状态仍待处理派生。处理结果必填，用户取消原因必填。仅重算未完成事项；已处理/用户取消历史保留。通知失败时不提前标记里程碑成功，重试仍复用同一业务记录/Activity。
- 合同主终止日期修改或续约确认使旧周期提醒失效时，取消旧周期未完成 warning（记录原因），并按新已确认周期重算；已到期但未单独恢复有效的续约合同不生成新有效期限事项。负责人转移时保留 warning 行，重新验证接收人并将未完成 Activity 转给新负责人，不自动共享给旧负责人。
- 提前终止和作废使未完成的期限/续约提醒失去业务意义时，将 warning 标为系统取消并保留原因/历史；归档同样取消未完成事项，恢复归档时仅重启仍有效的系统取消事项并复用其 warning 行/来源 key，保留已发送的里程碑戳与既有取消审计，避免重复推送。用户已取消/已处理事项不得被自动重新打开。
- Warning 服务不执行合同状态变更。合同到期沿用 CC-03 Cron；终止/作废/归档后的未完成提醒清理只作用于预警及关联 Activity，不删除或自动关闭 `wd.contract.risk`。

### 5.4 风险服务

`wd.contract.risk` 严格作为人工履约风险台账。由有权合同负责人/公司合同管理员根据已核实事实创建、评估、更新措施并直接解决/关闭；不设 AI 识别、自动定级、审批或升级流程。类别固定为 SRS 六类，等级低/中/高仅代表内部优先级；状态为待处理、处理中、已解决、已关闭，已关闭须填写原因。

责任人字段校验其为有效的本公司合同业务用户；通过同一 `wd.contract.share` 服务模型自动授予来源可识别的只读权限。合同读者不会因成为风险责任人而获得合同编辑或风险写权限。风险维护仍要求原有合同负责人或公司管理员写权限。移除一项风险责任后，只在其也不再是预警接收人且没有独立共享时撤销关系授权；历史独立授权不被自动撤销。负责人转移时保留原风险记录责任字段；若原负责人仍承担风险或预警职责，关系授权同步器使其保有只读，负责人身份本身不再提供写权。

履约风险处理逾期是风险状态为待处理/处理中、有责任人手工填写的 `target_date < company_today`；无目标日期不算逾期。已解决/已关闭不属于未解决风险。合同到期、终止、作废及归档均不得改变风险状态、责任人、等级、措施或关闭记录。风险台账保留历史，模型禁止物理删除。

### 5.5 历史合同导入

#### 原生能力评估与选择

Odoo 18 原生 Import 功能支持 CSV/XLSX 文件、字段映射、导入前 Test，以及使用 External ID/Database ID 识别记录并在重复导入时更新。Odoo 文档同时提醒导入是永久操作，空单元格可清空字段，省略字段则会采用默认值。详见 [Odoo 18 Export and import data](https://www.odoo.com/documentation/18.0/applications/essentials/export_import_data.html)。

本环境已读取 Odoo 18 CE 核心源码并核实 `base_import.import` 的 `parse_preview()`、`_read_file()`、`_convert_import_data()`、`_parse_import_data()`、`_handle_multi_mapping()` 和 `execute_import()` 接口。原生客户端 action `tag="import"` 使用 `BaseImportModel`；Native UI 提供文件上传、列映射、格式选项、预览、Test 和执行进度。最大限度沿用该 UI/解析器：仅为原生导入组件加一个小型 JS patch，将 action context 中批次 ID 传入原生 transient wizard 创建；在 server side 扩展 `base_import.import` 以将 wizard 绑定到已授权批次、复用原生 Test/解析与映射，并将实际提交路由到逐行审计服务。不得复制 CSV/XLSX 解析器、字段树/映射建议 UI 或通用导入前端。

只新增 `wd.contract.import.batch` 一个持久业务模型。批次保存源文件（作为受保护 `ir.attachment`）、最新文件 SHA-256 指纹、指纹变更历史、目标公司、不可改发起人、选定工作表/导入选项/字段映射及行结果 JSON；不新增逐行模型。每行稳定 ID 由批次内所选工作表及 Odoo 原生解析器规范化后的数据行序号形成，明确不包含文件指纹。行结果保存稳定 ID、来源行序号、状态、关联合同、失败原因、尝试次数和该行首次/最近源指纹。Native `skip`/`limit` 分段导入要将 offset 还原至整张选定工作表的数据行序号，确保批间 key 不变。修正源文件后新 SHA-256 追加到批次指纹历史；稳定行 ID 匹配的失败行可再次运行，已成功行只跳过且不可更新。若源文件调整导致旧失败行 ID 不再出现，旧行保留失败/待处理结果并提示人工核对。

同内容源附件由不同批次首次并发写入时，复用 Odoo filestore 与 `ir.attachment` 机制；只对核心明确报告的 filestore 内容碰撞，在 ORM savepoint 回滚后进行最多三次短间隔重试，其他附件存储错误原样失败。此适配只处理附件哈希竞争，不构建通用重试/存储框架。

文件和批次的全局公司 Record Rule 与发起人/公司合同管理员组规则组合：发起人只读写本人创建、本人可访问公司的批次；授权公司合同管理员可读写其允许公司内全部批次。批次操作仍重新执行当前用户 `wd.contract` create ACL/Record Rules；批次管理员/发起人身份不产生关联合同读取/写入授权。批次附件的读取通过 Odoo 附件访问规则重新验证其 `res_model/res_id` 父批次权限；导出、列表和直接 `/web/content` 路径同样覆盖。

#### 业务规则与防重复

- 导入字段覆盖 SRS FR-09：公司、对方主体原文/匹配联系人、合同名称、分类、负责人、原始编号、签署/生效/期限、续约条款、原币币种/金额、概要/备注和附件引用。所有导入记录强制 `registration_state=draft`；签署状态仅接受已映射来源事实，不得由日期、文件名或其他状态推断。来源未提供签署状态或值为空时，该行失败待人工补充，不能使用新档案默认值“未签署”。有效和履约状态维持模型初始待核实/未开始值，不允许导入触发生命周期操作。草稿未正式登记前不计算续约候选和到期/预警事项；缺失信息不推算、不补造。
- 导入行必须能回溯源文件、工作表、稳定批次行标识及来源行序号。省略值与明确空值须区分，避免默认值意外填入缺失事实。普通新建仍以 EUR 为默认币种；导入源币种缺失或不匹配启用币种时，显式写入空币种并在行审计保存原始未知代码及待核实提示，不自动套用 EUR。正式登记仍通过现有必填字段规则阻止币种为空。
- 对方主体优先精确匹配已存在联系人。近似名称交由人工确认；不自动新建、合并或改名联系人。
- 同一公司内原始编号相同提示高概率重复；无编号时，公司、对方、规范化名称和签订日期全相同则提示疑似重复。疑似重复的行进入待处理结果，不能自动覆盖、合并或删除。
- 区分源文件 SHA-256 和批次稳定行 ID；文件指纹只表明本次上传版本，不作为行主键。仅当前同批次失败行可修正后重试；已成功行无论内容变化都不重复创建或覆盖。新合同保存不可改的 `import_batch_id`、`import_row_key` 和用于疑似重复并发保护的 `import_identity_key`；Odoo 声明式唯一约束分别保证批次行唯一和同公司导入身份唯一。并发请求以 ORM 更新同一批次行作为事务串行点，刷新缓存后重新检查行状态；唯一约束作为跨批次最后防线。
- 行级验证遵循合同 ACL、Record Rules、公司权限、数据约束和已确认测试主数据规范。对数据库的读取/写入仍须经 ORM。
- 导入草稿不生成确定期限、正式续约或预警；负责人完成正式登记后才进入生命周期管理。

原生 `execute_import(dryrun=True)` 继续作为导入前 Test；真正执行重用 `base_import.import` 的文件数据转换、日期/金额解析、多字段合并及 import load (`ir.model.load`)。自有服务只负责行幂等/授权/重复检测、source metadata 及逐行结果，不实现解析器和映射 UI。行级执行以 ORM `load`/`create` 为唯一写入路径；单行保存点隔离数据错误，批次请求事务保证成功合同和对应审计原子提交。公司/对方/名称/日期疑似重复在写入前提示并暂停该行；`import_identity_key` 唯一约束在多请求并发下阻止重复创建，不自动覆盖/合并。模糊匹配主体禁止 `name_create`。

批次审计模型补充原生导入，不替代 Odoo Import，也不成为可复用的通用 ETL/导入平台。

#### 持久字段、权限和状态安全

`wd.contract.import.batch` 仅用于持久化批次和行 JSON。导入合同在既有 `wd.contract` 上增加只读来源字段 `import_batch_id`、`import_row_key`、`import_identity_key`；声明式唯一约束保证 `(import_batch_id, import_row_key)` 与 `(company_id, import_identity_key)` 唯一。用户不能通过普通合同 `create/write/RPC` 赋值或改变这些来源字段；仅模块进程内 capability 可在导入时写入。`import_identity_key` 由原合同编号规范化值计算；编号缺失时使用公司、对方、规范化名称和签订日组成的已确认疑似重复身份。重复检查无法在提交前判定/并发竞争时，唯一约束使行安全失败，绝不覆盖既有合同。

`wd.contract` 创建校验只在受控导入 capability 下允许保留来源签署状态（含已签署）；导入始终强制草稿登记状态，有效及履约状态保持初始待核实/未开始值。Capability 不能由 context 字符串或普通 RPC 伪造。正常用户建档仍默认 EUR；导入分支如币种空缺/未知则显式写入 `False`，批次 JSON 保留原始币种码/核验提示，并将合同 currency 字段保持为空。正式登记继续由七项必填规则阻止币种缺失。导入不调用 register、生命周期操作、续约生成或预警创建。

读写 Record Rule 的角色域在全局 allowed-company 域上取并集：批次 initiator 仅可访问本人创建的批次；公司合同管理员可访问本公司所有批次。删除 ACL 关闭；审计批次永久保留。批次读写权限不传播至 `wd.contract`，导入行只有在当前发起人同时具备该公司合同 create 权限时才可执行。`source_file` 使用 attachment 存储，`ir.attachment` 内容访问按父批次记录重新检查 ACL/Record Rules；普通表单、原生导入器、导出和内容 URL 都不能越权读取。

#### 事务与幂等执行

一次原生 Import execute 请求由 Odoo 标准事务提交。操作开始通过 ORM 更新批次操作时间取得行锁，随后 invalidate 并重新读取 JSON，确保并发重试读取最新行状态。每个源行在 ORM savepoint 中执行，成功、跳过、重复疑似或失败状态与导入合同结果在同一事务最终提交；请求级异常则整体回滚。并发请求同批次/同稳定行时，批次串行和 SQL 声明式唯一约束共同确保成功行只创建一次。用户可在原批次上传修正版；其指纹历史追加更新，稳定行 ID 保持不变，仅失败行再次处理。成功行即便修正版数据变化仍保持原关联及内容，不进行覆盖。

## 6. BeeSmart Agent 与 ONLYOFFICE 集成设计

### 6.1 BeeSmart Agent 与合同 AI

#### 实际执行入口及选择

CC-00 已核验 BeeSmart Agent `wd_agent` v`18.0.1.0.62` 源码：登录用户经 `wd_agent/controllers/main.py` 的 `/wd_agent/send`（`auth="user"`、CSRF）提交会话消息/附件；Controller 检查 Thread 写权限和公司范围，在 SSE 请求流中调用 `wd.agent.runtime.run_turn(thread, message)`。`run_turn` 在当前用户 Environment 中检查 `agent.use` 与公司预算，读取现有 Provider 配置，经 Agent 的文件上传、Knowledge/Skill 解析、Responses 请求、Usage Ledger 和现有工具执行流程后，以事件流返回结果。该入口是请求内同步执行，没有已核实的持久后台队列、回调恢复或脱离用户请求的轮询任务。

CC-06 沿用同一 Agent Thread/Message 与 `run_turn` 请求/响应执行路径，在当前用户上下文中运行；不新建 Provider 调用层、Business API 包装层或任务队列。合同模块在执行前自行完成与 Controller 同等的 Thread、公司、合同、文档和附件权限检查；`run_turn` 再执行 Agent 自身能力与预算检查。处理 PDF 时，现有 Provider-hosted Code Interpreter 仅接收本次 Run 上传的附件，用于在 Provider 侧读取文件；目标库只在单次请求期间启用该开关，Local Data Workspace 保持关闭。该解释器没有 Odoo ORM/Business API 入口；任何 Odoo Function（包括 Business API）仍在 Odoo `_execute_tool` 前由合同适配器中止，禁止其读取或写入业务记录。用户可在处理请求期间等待当前表单响应；Odoo/Provider 超时或请求中断不会承诺后台恢复，界面提示用户重新发起一次新的运行，旧失败记录保留。

现有 Agent 会把当前用户消息附件上传给 Provider；PDF Run 会提供现有 Hosted Code Interpreter（需要目标库系统管理员临时开启该运行能力）。合同模块只把已授权 CC-04 附件关联到本次 Agent Message，不复制业务附件、不生成公开 URL。Agent 侧仍按当前用户调用 `ir.attachment.check_access('read')`，并负责其现有上传/运行/清理流程；Runtime 的代码解释器容器仅挂载当前 Run 上传的文件 ID。Odoo 工具/Business API 继续由当前用户安全上下文定义，任何函数调用在 `_execute_tool` 前被阻断。来源文档及版本在 AI Run 创建和确认前重新校验。

Agent Runtime 会为普通对话提供通用数据工具和当前启用的 Business API；附件 Run 也可能提供 Provider-hosted Code Interpreter。合同提取 Prompt 允许该解释器只读取本次附件，禁止调用 Odoo Function/Business API 或其他 Odoo 记录。适配器允许 `code_interpreter` 文件处理事件继续；其 Provider 侧 `in_progress` 事件表示文件处理已经开始，不能声称在工具启动前拦截。其他 Odoo Function/Business API 在 Runtime 首个函数 `tool/running` 事件处即关闭生成器；Agent 源码中该事件早于 Odoo `_execute_tool`，因此函数不会执行。Local Data Workspace 保持关闭，不提供当前运行以外的本地数据集。合同模块不注册合同写入 Business API，不把确认令牌或候选值交给 Agent。若 Runtime 不能按事件名称区分上述路径，或文件工具需要访问当前附件之外的数据，则拒绝集成、保持失败，不尝试绕过权限。

#### Business API 与六类 Skill

提取仅需要合同模块以当前用户权限读取一个指定的 `wd.contract.document` 附件，并将文件/提示作为 Agent 输入。Agent 不需要查询或写入 Odoo 合同业务数据，因此 CC-06 不新增合同专属 Business API，也不包装 `_dispatch_function`；这避免一层无业务需要的 API 调用。现有 Agent 的通用 Business API 注册/权限机制仍不修改。为读取 PDF 可复用 Provider-hosted Code Interpreter 处理当前 Run 附件；任何 Odoo Function/Business API 调用仍在 Odoo 分发前被阻断，不向 Agent 暴露合同写入接口。

分类沿用现有 `wd.contract.category.business_skill_code`；管理员在 BeeSmart Agent Business Skill 目录为六类合同配置并发布六种提取 Skill，分类可复用相同 Skill code。执行时按当前合同分类查找唯一、已发布、当前用户可读取的 Skill，通过 `wd.agent.message.knowledge_mode='manual'` 和 `knowledge_selection_ids` 交给 Agent。配置不存在、重复、未发布或用户不可读时，运行失败并给出可修复提示，不硬编码分类 Prompt，不为绕过权限而以超级用户读取 Skill。六类范围及映射沿用 SRS FR-05：客户物流服务、供应商服务、租赁、采购、保险、保密及其他；其他合同分类须显式映射，不匹配时不套用物流规则。

#### 持久结果与 Schema

唯一新增持久业务模型为 `wd.contract.ai.run`，一行代表一次 Agent 请求及其最终候选审核/确认。失败重试创建新运行，旧运行和确认快照保留；不增加 attempt/job、提示词、证据行、数据集副本或确认模型。Agent 自有 Thread/Message/Usage Ledger 继续由其原机制管理，不在合同模块复制。

运行模型至少保存合同、CC-04 来源文档与版本/附件校验值、公司、发起人/时间、所用 Skill code、Agent Thread/Message 引用、Schema 版本、规范化候选、概要、注意事项、可用来源引用、状态、失败原因，以及用户确认快照（写入前值、最终写入值、确认人/时间）。不保存 API Key、整份 Provider 原始响应或合同全文。候选字段名称和值依固定 JSON Schema v1.0（与 SRS FR-05 一致）：`schema_version`、`candidate_data[field_key,value,status]`、`contract_summary`、`attention_notes`、可选 `source_references`。状态仅 `extracted`、`missing`、`conflict`、`unclear`。

归一器忽略未知顶层属性和不属于本合同档案白名单的条目；不因一个候选值格式错误而丢弃其余有效字段。候选缺值标为 `missing`；单项值类型不正确、状态缺失/无效或含糊时设为 `unclear`、不供默认写入，并向 `attention_notes` 加入待核实提示。未知 Schema 主版本、整个响应不是可解析对象或 Agent 没有给出候选对象时，本次失败而不保存可审核结果。字符串等边界采用字段类型上限；来源引用只接受该次来源文档上下文内的页码/条款/摘录，丢弃模型提供的伪造文档 ID。

#### 用户审核与单次确认

合同模块是唯一审核/确认入口。AI Run 审核表单并列显示来源候选与合同当前档案值；最终审核值通过有标签的普通 Odoo 表单字段编辑，字段 inverse 将用户输入合并回唯一的 `review_values` JSON。用户可修改候选、补充其他白名单字段或清空不需写入的字段。清空表示本次不写入该字段，不会清空已有合同事实。Odoo 原生 `jsonb` 控件仅供 JSON 查看，因此不用于编辑界面。存在非空当前值且用户拟写入不同值时，显示并要求勾选“明确覆盖现有值”的单一确认开关。用户点击一次合同模块确认操作后，服务端在同一 ORM 事务中验证所有写入并保存；不再要求 Agent 的第二次确认。

确认服务再次校验当前用户对 AI Run、合同和源附件的读/写权限，公司范围、Skill/来源归属、附件 checksum、当前档案值是否仍等于审核时快照，以及 `review_values` 键白名单和值类型。表单使用带标签的文本/日期/周期/币种输入项；日期按 ISO 字符串输入，金额和周期在最终确认时严格解析。支持字段限于合同档案事实字段；禁止 AI/审核写入编号、公司、负责人、分类、三类业务状态、注册状态、共享、续约历史、实际终止日及内部生命周期字段。整数/金额须严格解析且有限，币种须匹配一个现行有效币种，文本须为字符串；最终仍通过现有合同 ORM `write()`、必填约束、公司约束和预警联动。任意字段校验失败、现值并发变化、权限撤销或业务约束不通过时整笔事务回滚，不发生部分写入。

成功时将不可覆盖的确认快照写入同一 AI Run，包含本次写入字段的 before/after、确认用户、时间和源版本。已确认运行不得再次确认或普通修改；后续分析必须新建运行，旧确认快照不可被新结果覆盖。未纳入最终 `review_values` 的既有字段保持原状。确认结果仅代表用户选定档案事实，不是法律解释或业务决策结论。

#### 权限、错误和测试边界

AI Run 全局公司 Record Rule 约束所有角色；管理员在有权公司内按父合同权限读取，负责人/授权只读人按现有合同规则继承读权限；只有实际有合同写权者可以创建、修改审核值和确认。创建、运行、浏览、重新发起和确认都按当前用户重检合同及文档/附件权限；不使用 `sudo()` 执行业务读写。AI Run 不可物理删除。普通 RPC 只能更新未确认运行的审核 JSON，不能伪造状态、原候选、源记录、发起人或确认快照。

Provider/Agent 不可用、能力不足、预算限制、超时、SSE/Runtime 失败、拒绝工具请求、非法 JSON、字段局部错误、附件权限撤销、附件版本/checksum 不符、字段白名单/类型失败及并发覆盖等均给出可理解提示。失败运行保留脱敏原因；用户重试产生新的 `ai.run` 记录。合同确认在同一 ORM 事务失败时，不留已确认状态。

自动化和组件验收验证：当前用户权限贯穿 Agent 调用及确认；分类选择正确的已发布 Skill；附件不复制且访问权重新校验；Runtime 工具事件在执行前被中止；JSON 无关字段忽略、局部无效字段待核实、全局非法响应失败；档案当前值/候选并列；已存在值仅在明确覆盖后修改；ORM 类型/业务约束拒绝非法数据且不部分提交；确认历史快照不可修改/删除；重复确认拒绝；失败重试保留历史；Agent 缺失/Provider 缺失不影响基础合同档案。不设置提取准确率指标、不做第二期模板或专门 TV；五份真实样本的用户端到端审核安排在 CC-09。

**CC-06 实测与后续边界**：真实 Provider/附件/Skill/Runtime/用户确认在 `odoo18ce_contract` 已由 UID 2 验证；该用户同时具备 System Administration 组，因此不能代替普通负责人权限证据。用户已确认 CC-06 ATR/IHR v1.1 并关闭 CC-06；CC-09 必须再由无 System Administration 组的普通合同负责人执行真实 AI 操作，并核验 Hosted CI 开关策略、日志内容/访问控制及纯 CE 环境独立安装运行。目标库 Hosted CI 与 Local Data Workspace 当前关闭，真实测试不得留下持续启用的工具权限。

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
| 安全测试 | 多公司隔离、负责人全业务权限与相关人员只读边界、负责人/预警/风险多角色并集、关系自动授予/撤销、最后职责移除、独立共享保留、附件直达、导出、Agent/API、ACL/Record Rules 拒绝路径 |
| 工作台测试 | 固定九卡片 domain、状态映射、分组重叠、日期筛选、合同去重、计数/列表一致、上下文/ACL 继承；不测试个人布局/Dashboard Builder |
| 预警测试 | 默认/分类/合同提前日覆盖、合同通知截止日独立、单业务事项唯一 warning、多里程碑单 Activity、边界日/补算/失败重试/并发幂等、日期修改/续约/负责人转移/终止/作废/归档/恢复后的预警处理和历史保留 |
| 风险测试 | 人工登记/维护/解决/关闭、六类与三级等级、默认负责人和多人风险责任人、关系只读权限同步、责任指派不授予合同/风险写权、风险逾期派生、生命周期操作/归档不关闭风险 |
| 导入测试 | 原生 Import UI 与实际解析/映射/Test 接口、同批次并发提交只创建一次、修正版指纹变更但失败行稳定 ID 不变、成功行跳过且不覆盖、发起人/公司管理员批次与附件隔离、关联合同独立 ACL、批次保存未知币种原值且合同币种为空、全历史记录 draft 而签署状态按事实保留、失败原因/行号审计 |
| Agent/文件集成 | 第一阶段：固定 JSON Schema、候选/概要/注意事项、复用现有用户确认、修改补充后以最终数据为准、权限重新验证、可选来源引用、现有 Provider-hosted Code Interpreter 读取本次附件、所有 Odoo Function/Business API 在执行前拒绝、ONLYOFFICE PDF 预览和签署文件只读；不设置提取准确率阈值。编辑/保存功能、模板模型与生成验收在第二期 |
| 生命周期回归 | 验证未确认续约候选不阻止自动到期；到期后候选保留；确认候选只更新确认周期，不自动恢复有效；授权用户另行恢复有效；签署/履约状态不变。对照 U-24 和 CC-03 已交付行为，不修改 CC-03 |
| UAT | 按 SRS v1.7 第一阶段验收基线，使用已确认测试主数据和经授权合同样本；第二期模板/Word 功能不作为第一期门槛；不得为通过测试调整固定主数据/权限 |

### CC-09 AI、运行安全及 Odoo CE 独立验证

最终集成阶段另须使用普通合同负责人（无 System Administration 组）完成真实附件读取、Skill 载入、Agent Provider 调用、候选修改及 ORM 确认；分别核对 Hosted CI 必须显式启用才能处理当前上传文件、Local Data Workspace 与其他工具副作用保持禁用、请求完成后恢复原运行配置；审查 Agent/Odoo 日志是否泄露密钥或不必要合同正文，并核验日志访问范围。当前开发容器不作为 CE 兼容性唯一证据：在隔离的纯 Odoo 18 CE 环境检查清洁安装、升级及模块自动化核心测试、manifest 依赖和 UI/导入路径；不安装 EE/OCA 扩展作为隐藏前置。以上为 CC-09 交付验收项，不阻断 CC-06 关闭或本次 CC-07。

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

## 10. CC-08 工作台实现补充

- 固定九卡片由原生 OWL Client Action 呈现；不增加工作台配置模型、Dataset、Dashboard Builder 或通用查询服务。
- 后端通过 `wd.contract` 的单一筛选解析及 `_workbench_domains(filters)` 构造九组原生 ORM Domain。卡片计数使用各 Domain `search_count()`；点击卡片返回同一 Domain 的标准 List View action，保证计数与列表共用解析结果。合同去重依靠 warning/risk/renewal/change 关联 ID 转合同 ID 集合。所有查询沿用当前用户环境、ACL、Record Rules 与允许公司范围，不 sudo。
- 第八卡片只基于 CC-05 `wd.contract.warning.is_overdue` 搜索待处理逾期 warning。逾期风险仅在近期事项表按风险模型的既有 `is_overdue` 与公司业务日展示；不进入第八卡片。
- 临近到期复用 CC-05 公司日期和适用提前天数方法，不复制日期计算规则。近期事项只列当前用户可读且可处理的 warning/risk。
- 公司、分类、负责人、主终止日期范围统一用于卡片和近期事项对应合同集合。当前浏览会话的筛选通过浏览器 session storage 保留；返回 action 时重取计数及近期事项；清除操作清空筛选及会话状态。服务端不持久化筛选，不提供个人布局或卡片配置。
- 客户端采用 Odoo 18 原生 client action 注册、ORM/action 服务；视图响应式，不更改业务模型和状态集合。

## 11. 版本记录

| 版本 | 日期 | 变更 |
|---|---|---|
| v1.0 | 2026-12-22 | 初始技术设计基线；包含 AI 结果、工作台配置和导入批次/明细的扩展设计。 |
| v1.1 | 2026-12-22 | TV-01 结束且不设专项提取准确率指标；简化 AI 结果/确认设计；固定九卡片并移除 Dashboard 配置模型；复用 Odoo 原生导入能力，以单一批次模型保留 SRS 逐行审计；不安排 OCA 兼容性验证。 |
| v1.2 Draft | 2026-12-22 | 用户调整第一/二期范围：CC-04 第一阶段只留一个文档模型及文件档案/ONLYOFFICE PDF 预览；模板模型、Word 编辑/保存回调和模板/生成能力移至第二期；CC-06 只做 AI 条款辅助提取。保留 v1.0/v1.1 历史内容，不改变已关闭 CC-00 至 CC-03。 |
| v1.3 | 2026-12-22 | 冻结第一/二期范围和 U-24 生命周期口径；明确未确认候选不阻止到期、过期后保留候选、续约确认不自动恢复；CC-04 负向验证现有 OnlyOffice callback 无法修改合同附件；ngrok 只存在于测试运行配置，不进入业务代码。 |
| v1.4 | 2026-12-22 | 按 CC-05 评审明确 warning 以业务事项唯一、一事项多通知里程碑且复用一条指派给主要处理人的 Activity；分离系统提前期与合同不续约截止日期；细化负责人/日期/生命周期变化时未完成提醒保留规则；明确风险全程人工维护、责任人无隐式权限、合同生命周期状态与归档不自动关闭风险。保留仅两个 CC-05 持久业务模型。 |

| v1.5 | 2026-12-22 | 按 CC-06 实际源码核验收敛 Agent 请求/响应接口；采用请求内同步运行，不依赖持久队列；Agent 只返回候选，合同模块统一审核和一次确认；忽略无关 JSON、局部错误待核实、写入严格校验；支持显式覆盖并保留不可变确认快照；最终审核值使用带标签的可编辑表单字段，合并到单一 JSON 存储；复用 Provider-hosted Code Interpreter 读取本次附件，所有 Odoo Function/Business API 在 Odoo 执行前拒绝。 |
| v1.6 | 2026-12-23 | 冻结 CC-07 导入状态、源指纹/稳定行标识、原生 base_import UI/API 复用、批次/附件权限、未知币种和并发幂等；记录 CC-06 已关闭以及 CC-09 普通 owner AI、Hosted CI、日志安全和独立 CE 验证要求。 |
| v1.7 | 2026-12-23 | 冻结 CC-08 工作台实现：固定九卡片、warning-only 逾期卡片、共用 ORM Domain、复用 CC-05 日期服务、会话筛选恢复/刷新/清除和原生 OWL client action；无新增业务模型。 |
| v1.8 | 2026-12-24 | 按用户确认 U-26 明确负责人、预警接收人、风险责任人和相关人的权限矩阵；在既有 `wd.contract.share` 中标记关系来源，关系集合增删时受控同步只读授权，独立授权不受影响；风险保留既有主责任字段并增加其他责任人多选；无新人员关系模型。增加自动授权、并集、撤销、负责人转移及权限边界测试和 CC-09 HVR 验收。 |
| v1.9 | 2026-12-24 | 按 U-27 对齐最终合同附件主页实现：复用 `document_type`，按非空分类直接分组；统一多文件上传并默认 Other；原生 `mail.AttachmentList` 卡片复用 OnlyOffice Widget 与下载入口；普通文件通过卡片菜单调用受控分类变更方法并在 Chatter 审计；共享相关人只读，签署原件不可变；不增加模型或预览组件。 |

## 12. U-27 合同附件主页技术实现与权限

### 12.1 页面与数据组织

- 合同 Form 的 `document_ids` 使用现有 `wd_contract_documents` 字段组件；前端读取现有 `wd.contract.document` 档案，并按 Selection 字段 `document_type` 分组。分类是文档元数据，不是真实文件夹；不增加标签或持久文件夹/展示配置模型。没有附件的分类不渲染。
- Upload 由一个对话框接收 Document Type 和多个浏览器文件。分类初始值为 `other`（Other）；每个选中文件按既有档案模型和二进制附件保存，上传成功后重新读取分组。上传入口仅对当前用户可写合同显示。
- 每个分组使用 Odoo 原生 `mail.AttachmentList` / `AttachmentList` 卡片，保留 OnlyOffice 插件对附件卡片的扩展，并展示原生下载入口。合同表单不自建 PDF 预览按钮或下载器。卡片菜单仅对满足受控写权限的普通档案显示 Change Document Type。

### 12.2 分类修改及档案保护

- 客户端通过 ORM 调用 `wd.contract.document.action_change_document_type()`。服务端重新检查附件记录和父合同写权限、当前合同负责人或合同管理员身份、公司记录权限及允许分类；不能仅信任 UI 按钮或 RPC 参数。
- `write()` 对普通调用禁止直接改 `document_type`；受控方法以内部能力标识执行单字段分类写入。签署原件和 `signed_original` 目标分类均拒绝。文件字节、文件名、合同归属和版本链使用不可变字段保护。
- 成功变更后在合同 Chatter 记录操作者可见的分类变更说明，并重新载入附件分组；仅改变分类，不更改附件内容、不重传、不创建版本。历史版本档案和其文件均不允许物理删除。
- U-26 关系授权产生的合同相关人遵循只读权限：可读取合同和其附件并使用已授权的预览/下载，不得创建附件档案、上传文件、调用分类修改或编辑合同。公司范围与 ACL/Record Rules 始终约束关系授权。

### 12.3 源码与验收映射

实现位于 `wd_contract/models/contract_document.py`、`wd_contract/static/src/js/contract_documents.js`、`wd_contract/static/src/xml/contract_documents.xml` 及 `wd_contract/views/contract_views.xml`。合同主页多分类/多附件、上传与重分组、分类变更审计、签署原件保护及共享只读权限的真实浏览器证据见 [CC-09 HVR Report v1.1](BeeSmart_3PL_Contract_Management_CC-09_HVR_Report_v1.1.md) 与 [证据目录](evidence/cc09/)。HVR 只验 OnlyOffice Widget 图标及下载入口；远程 OnlyOffice 预览以 CC-04 已通过证据为准，不调整网络配置。

文档结束 — TDD v1.9（承接 TDD v1.8；U-27 附件主页实现）
