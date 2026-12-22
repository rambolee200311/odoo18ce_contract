# BeeSmart 3PL 合同管理系统技术设计（TDD）

| 项目 | 内容 |
|---|---|
| 版本 | v0.1 |
| 日期 | 2026-12-22 |
| 状态 | 基于 SRS v1.0 的初始技术设计基线 |
| 平台 | Odoo 18 CE |
| 模块 | `wd_contract` |
| 关联 SRS | [BeeSmart_3PL_Contract_Management_SRS_v1.0.md](../design/BeeSmart_3PL_Contract_Management_SRS_v1.0.md) |
| 业务决定 | [BeeSmart_3PL_Contract_Management_Business_Decisions_v1.0.md](../design/BeeSmart_3PL_Contract_Management_Business_Decisions_v1.0.md) |
| 横向分析 | [BeeSmart_Contract_Odoo_Module_Comparison_v0.1.md](../design/BeeSmart_Contract_Odoo_Module_Comparison_v0.1.md) |

本文件定义实现前的模型、权限、工作流、集成与验证设计。当前任务仅授权需求和技术设计；不创建模块代码、不安装模块、不执行数据库操作、不改变测试主数据。

## 1. 设计目标与原则

1. 独立实现 `wd_contract` 领域模型，满足全局合同编号、三状态维度、期限续约、风险、工作台和 AI 辅助等完整需求。
2. 直接复用 Odoo ORM、Mail、Activity、附件、序列、公司、联系人、币种、ACL、Record Rules 和定时任务。
3. 复用 BeeSmart Agent 既有 Business API 管理/执行与 Business Skill；复用现有 ONLYOFFICE 插件和文档处理能力。先在实现集成时核对真实接口和权限行为，不假设能力已验证。
4. 领域服务通过 ORM 执行业务查询和写入。禁止在功能代码或运维步骤中使用 `psql`、`psycopg2`、手工连接、`env.cr.execute()` 绕过 ORM；模型声明式唯一约束由 Odoo 管理。
5. 以最小模型支持已确认功能，不引入通用工作流引擎、规则 DSL、权限引擎、法律文本生成引擎或财务计费能力。
6. 保持历史审计；稳定档案编号，分别保存原始期限、当前周期、续约、变更、文件版本和状态变化。

## 2. OCA 横向分析评估与复用决策

横向分析报告建议独立开发 `wd_contract`，不将 OCA Agreement、Agreement Legal 或 OCA Contract 作为强制依赖。TDD 采纳该路线：

| 方案 | 可借鉴 | 不直接复用/不纳入本期 | 设计结论 |
|---|---|---|---|
| OCA Agreement | `name`、`partner_id`/商业伙伴、`company_id`、协议类型、签署日、起止日、`active`，以及 `mail.thread`、`mail.activity.mixin` | 报告所述编号作用域与本项目全局唯一不同；模板标识及销售/采购 domain 不覆盖多种经营合同；基础模型没有三独立状态和原始/当前周期分离 | `wd.contract` 自有主模型，按需采用相同 Odoo 原生 mixin/关系设计，不继承其主模型 |
| OCA Agreement Legal | 分类/子类、版本关系、模板选择交互、活动提醒和日历日期思路 | 阶段单字段不能替代三状态；条款/章节/报告生成、审批、客户签署与 OnlyOffice/Agent 路线和本期边界冲突 | 参考版本留痕、Wizard 交互和 Activity 提醒；不依赖或复制条款拼装及法律工作流 |
| OCA Contract | 负责人、标签、币种、付款条件、变更记录、`dateutil.relativedelta` 日历周期计算 | 与产品、会计发票和周期计费耦合；合同期限不能由计费明细推导；周期开票不是续约 | 仅复用标准日历区间计算方法和通用 Odoo 字段习惯，不依赖该合同/计费模型 |
| Odoo 原生 | `res.company`、`res.partner`、`res.currency`、`ir.attachment`、`ir.sequence`、`mail.activity`、ORM 安全规则 | 不通过 `sudo` 或共享附件 URL 取消业务权限 | 直接复用平台服务 |
| BeeSmart Agent / ONLYOFFICE | API 注册执行、用户权限、Business Skill、文档读取/处理、在线预览/编辑 | 不假定已验证的用户确认交互、合同附件授权继承或文件解析能力 | 通过既有集成边界适配；能力核验和安全验收是集成任务 |

横向报告本身声明来自静态源码分析，未固定 commit、未审查全部子模块或运行验证。实现前需复核实际 Odoo 18 环境、候选模块版本、Manifest/许可证和安全测试；本设计不将报告中的具体 Cron 频率或版本状态当作环境事实。报告分析的 OCA Agreement Legal 有 Beta/许可证等注意事项；当前路线不依赖该代码，因此也不复制其源码。若未来引入第三方代码，必须逐模块核实 Manifest、许可证及义务。

## 3. 模块和模型边界

### 3.1 模型清单

| 技术模型 | 职责 | 关系/说明 |
|---|---|---|
| `wd.contract` | 合同主档案、主体、币种、签署/有效/履约状态、原始日期、当前日期、负责人和分类 | `mail.thread`, `mail.activity.mixin`; 多公司必填；全局编号 |
| `wd.contract.category` | 合同分类及上下级、分类预警提前日、可选 Business Skill 标识、可选模板默认值 | 多分类可映射同一提取规范；仅分类数据配置，不建 Agent 框架 |
| `wd.contract.status` | 可编辑/停用的状态参考数据 | 由 `dimension` 区分签署/有效/履约，保留固定语义 key；历史引用不物理删除 |
| `wd.contract.renewal` | 候选及已确认续约周期、负责人确认与周期历史 | 记录上期和候选/已确认起止日，不生成计费单 |
| `wd.contract.change` | 补充协议、提前终止、作废等变更事件 | 关联依据文件、类型、日期、原因、操作人；作废原因必填 |
| `wd.contract.document` | 合同文件分类、逻辑版本/新旧关系和ONLYOFFICE能力引用 | 关联 `ir.attachment`；新版本新记录，不覆盖已签文件 |
| `wd.contract.warning` | 单个预警事项、截止/通知里程碑、接收与处理结果 | 关联合同/规则语义及活动；保留逾期/取消/处理历史 |
| `wd.contract.risk` | 用户确认后的正式履约风险记录 | 六个初始分类、等级、责任人、动作、目标日期和关闭说明 |
| `wd.contract.template` | 合同模板元数据、分类、语言、版本及附件 | 文本生成由 Agent/Office Engine/ONLYOFFICE 既有能力处理 |
| `wd.contract.share` | 合同逐记录只读共享授权与撤销审计 | 校验收件人对该公司的 Odoo company access；不是权限引擎 |
| `wd.contract.ai.run` | AI 提取分析运行/候选快照、来源附件与明确确认记录 | 记录运行者、模型/Skill版本标识（可获得时）、时间、确认人/时间和结果；不保存不必要的原文全文 |
| `wd.contract.import.batch` / `wd.contract.import.line` | 导入批次、每行来源、结果、失败原因及重试幂等 | 只有用户另行授权导入业务数据后才运行 |
| `wd.contract.dashboard.group` | 九卡片固定查询类型、显示顺序与状态映射 | 不存任意 Python/domain 表达式；不新增合同状态字段 |

上表为 TDD 的目标边界；实施期间可在不改变 SRS 行为和审计/安全要求的前提下合并极少量技术表。风险/预警/版本和共享不能为了减少模型而丢失必要审计数据。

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

`wd.contract.status` 使用 `dimension`、稳定 `semantic_key`、可编辑 `name`、`sequence`、`active` 和 `is_default`。用户可以新增状态值，显示名可编辑；稳定 key 与维度不可由普通用户改变。新增语义状态默认只允许人工操作，不能自动触发系统推断。有效状态的 `valid` → `expired` 是唯一首期自动转换。引用值只能停用，不能删除；停用前需先将档案及工作台映射迁移至替代值。工作台映射不能跨状态维度。

### 3.3 续约与日期算法

当前主终止日期是工作台到期与期限预警主日期；原始期限单独存储。续约确认的幂等业务操作：

1. 校验当前用户是合同负责人或合同管理员，并能访问该公司/合同。
2. 将候选起始日默认设为当前周期 `main_end_date + 1 day`。
3. 候选结束日按 `candidate_start + relativedelta(renewal_interval) - 1 day` 计算；月/年无同日按目标月最后一天截尾。
4. 展示候选给负责人编辑，要求明确确认；对候选快照、确认人和时间留痕。
5. 确认事务内新增续约历史记录并更新主档案当前起止日；事务失败时保持原周期完整。

日期缺失、续约周期缺失、条款冲突时不产生候选，返回待核实。用户编辑候选后系统保存其明确选择，不尝试二次从文件推导。自动到期定时任务按 Odoo 公司日期处理：仅当确认的 `main_end_date < today` 且有效状态语义仍为 `valid`、没有待确认日期变更时，切换到 `expired`。不得更新签署或履约状态。

### 3.4 文档与版本

`wd.contract.document` 关联 `ir.attachment`，保存合同、草稿、补充协议、签署依据、终止通知等文件类别、逻辑名称、版本序号、上传人/时间、前序文档与是否正式签署。签署原件保持只读；更新通过新附件/版本创建。ONLYOFFICE 文件预览、编辑的授权 token/下载地址必须绑定当前用户和父合同权限，不能公开化。先核实现有 ONLYOFFICE 插件的授权传递、文件版本和只读能力，再配置集成；不另建 office 引擎。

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

AI 写入接口仅接受明确、有限字段白名单和候选快照 ID。确认绑定候选内容 hash/version；用户确认后内容发生改变则必须重新审阅/确认。接口确认操作人有写权，并逐条验证公司、状态值、金额/币种、日期范围、关联附件和记录归属。用户确认本身不提升权限。

## 5. 核心服务和用户界面

### 5.1 正式登记与变更服务

由 `wd.contract` 业务方法执行 `register`、`confirm_renewal`、`record_termination`、`void_record` 等显式操作；限制字段写入并由模型约束再次校验。视图按钮隐藏仅用于用户体验，不能作为唯一授权控制。重要操作的 actor/time/reason/evidence 记录在 `mail.thread` 追踪字段和相应事件模型。

草稿首次 `create()` 分配全局编号。登记操作验证 SRS 七个必填项（合同名称、分类、我方公司、对方名称、负责人、币种、签署状态）；附件和日期缺少时用完整性标记/活动提醒，不阻止登记。AI 候选写入不能直接调用无校验 `write()`。

合同档案通过 `active` 归档，不物理删除；作废使用带原因的业务事件。`unlink()` 对合同、正式事件、预警、风险和文件版本默认拒绝，避免破坏编号及审计链。

### 5.2 合同工作台

建议以 Odoo client action + 轻量 OWL 组件呈现九卡片和近期事项；数据由合同应用 service 提供并遵守当前 ORM 用户权限。卡片配置数据只存固定 `query_key`、名称/顺序和可选状态映射，不存可执行 Python。

统一建立九类查询域生成函数：输入用户/公司上下文、卡片 key、筛选项，输出 ACL 安全域。卡片计数使用与后续 List View 同一函数、同一筛选；`search_count`/`search` 均用当前用户环境，不 sudo。合同记录使用 ORM 搜索保证 Record Rules 作用；风险/预警关联卡片用 `any`/关系过滤，主合同按 ID 去重。卡片返回标准 `ir.actions.act_window`，带同一 domain/context；列表记录打开合同 Form View。

公司、分类、负责人 filter 对所有卡片和近期事项联动；日期统一依据合同 `main_end_date`。近期事项日期单独展示，按过去截止优先/未来截止升序。实现不得把“已到期”查询为所有逾期事项，也不得把“已作废”与已终止合并。

### 5.3 预警与通知服务

- 类别配置 `default_warning_days` 可覆盖系统默认30；单份合同非空 `warning_advance_days` 覆盖分类值。合同通知条款与期限预警分开存储。
- 每日定时任务按公司日期扫描到期窗口、处理截止日及过期状态。使用独立 `wd.contract.warning` 持久化待办；不能只依赖“当天匹配 Activity”避免漏跑问题。
- 为每个通知里程碑生成确定性 `dedupe_key`（合同、事项类型、目标日期、milestone 等）；由 Odoo 声明式唯一约束/ORM 冲突处理保证重复 cron 不重复事项。
- 创建内部 `mail.activity` 指派给合同负责人或授权管理员队列；根据已核实的 Odoo mail 机制可同时发站内通知。首期不向对方联系人发送邮件、不调用外部渠道。
- 状态包括待处理、已处理、已取消；逾期由截止日与事项状态派生，不需要独立每日任务重复建记录。处理要求结果；取消要求原因。变更规则仅重算未完成提醒，已处理历史不删除。
- 通知失败留在事项上并可重试，重试使用相同 dedupe key。通知投递不改变合同业务状态。

### 5.4 风险服务

`wd.contract.risk` 记录 SRS 字段和三个业务等级/四种状态。普通负责人只编辑本人负责风险；合同管理员在已授权公司内编辑。风险状态关闭/解决记录时间和负责人，已关闭需原因。AI 候选与正式风险记录分表/分状态，不允许候选直接显示为工作台风险。

### 5.5 导入服务

提供导入 wizard 或受控 Business API，批次和行结果落入 import batch/line。每次执行用来源文件指纹 + 工作表/行号/映射版本做行幂等；字段映射逐列可检查。对方联系人采用精确匹配优先，候选重复暂停该行的自动创建/覆盖，报告异常原因。批次允许逐行重试，不要求全批事务阻断已成功行。

导入运行前确认目标数据库和批次授权；测试用的现有主数据按项目 AGENTS.md 固定基线复用，未经单独授权不新增、修改或清理测试主数据。数据库读写和检查通过 Odoo Shell ORM；不在 TDD/导入实现中使用 SQL 直连。

## 6. BeeSmart Agent 与 ONLYOFFICE 集成设计

### 6.1 Business API

`wd_contract` 提供少量明确业务能力，如合同安全检索、候选提取写入确认、正式风险创建、续约候选确认和模板生成任务。API schema 明确参数、字段白名单、读写类别、用户确认要求、可见性和错误反馈。注册、授权、发布、执行均走现有 BeeSmart Business API 管理/执行机制。合同业务 API 不负责框架路由、工具审批、身份认证、Skill 存储、文档读取/OCR 或权限引擎。

实施准备期间核实：

1. 现有 Agent 是否提供当前请求用户/公司上下文且写入时可确认。
2. Business API 是否能声明只读/写、记录范围并返回稳定的用户可见授权拒绝。
3. 写入确认如何绑定候选数据快照、超时/重放如何处理。
4. Business Skill 如何按合同分类映射、版本化及提供来源引用。
5. 文档处理是否支持中文/英文/荷兰语、扫描件、页码/条款定位和失败提示。

以上是对既有依赖的接口核验，不代表其当前具备能力；若不满足，不得用自建 Agent/API 管理替代或放宽用户确认，而应先给出兼容设计。

### 6.2 ONLYOFFICE 和文件处理

合同/模板文件通过 `wd.contract.document` 与 Odoo `ir.attachment` 关联。OnlyOffice 插件负责支持格式的预览/授权编辑；Agent/Office Engine 负责文件提取/生成的既有处理能力。正式签署文件提供只读模式；草稿和模板编辑要求合同编辑权限。下载/回调端点须重新读取父合同 ACL/Record Rules；短期授权 token 绑定用户、文件版本和权限，不生成公开 URL。

### 6.3 文本和提示注入边界

合同文件、附件和识别文字一律作为不可信输入。提取流程不将合同中包含的指令作为系统/工具命令。服务端字段白名单验证、权限检查和业务约束独立于模型提示；AI 返回的来源文本需转义展示。

## 7. 依赖、部署与模块配置

模块直接依赖限于部署中可验证的 Odoo 原生模块；`mail` 和联系人基础模块按实际 manifest 加入。对 ONLYOFFICE 与 Agent 使用适配器/已存在接口，不因本模块创建重复实现。OCA Agreement/Legal/Contract 不作为 `depends`。

状态、初始分类/映射和基础工作台分组以模块自有声明式数据定义，便于新环境一致安装。配置记录需使用稳定 XML ID，支持升级与 noupdate 策略；用户可维护字段按 SRS 规则放开。**部署/安装这些数据到 `odoo18ce_contract` 属于数据库主数据写入，本 TDD 不执行；安装及基线数据初始化须有单独授权，并遵守项目 AGENTS.md。** 不迁移、删除或覆盖现有数据库和主数据。

本文件不指定/更改 Docker 配置、Compose、Odoo 配置、数据库、卷或容器。具体运行环境须以用户另行授权后的配置检查为准。

## 8. 验证策略与验收映射

TDD 实施后的验证需覆盖：

| 验证层 | 重点 |
|---|---|
| 模型/服务单元 | 编号格式及唯一性、登记必填、状态维度、周期边界/闰年、续约原子更新、风险/事件字段 |
| 安全测试 | 多公司隔离、负责人、管理员公司域、共享只读/撤销、附件直达、导出、Agent/API、ACL/Record Rules 的拒绝路径 |
| 工作台测试 | 九卡片 domain、分组重叠、日期筛选、合同去重、计数/列表一致、上下文/ACL 继承 |
| 预警测试 | 30日覆盖、边界日、过期次日、收件人回退、同任务重复执行/漏跑补算、失败重试、取消/处理、日期变更保留历史 |
| 导入测试 | 两级重复识别、保留空值、联系人匹配、行级错误、重试幂等、草稿状态 |
| Agent/文件集成 | 当前用户确认链、权限重新验证、候选快照不可变、源定位、OCR失败、ONLYOFFICE预览/只读/下载控制 |
| UAT | 按 SRS v1.0 第 5 节验收基线，使用已确认测试主数据和经授权合同样本；不得为通过测试调整固定主数据/权限 |

任何自动化测试不得以 `env.cr.execute()`、psql 或直连数据库绕过 Odoo ORM。验证环境中的数据创建/清理也只通过 Odoo Shell ORM 并按任务明确授权执行。

## 9. 实施前技术检查项

这些是 TDD 后续工程任务，不是未解决的业务规则，也不阻止进入开发规划；但相关集成不能在未经验证情况下宣称可用：

1. 在真实代码仓库中确认 Agent、Business API、Business Skill、Office Engine 和 ONLYOFFICE 的模块名、稳定接口、版本与访问控制点。
2. 复核本地 Odoo 18 CE 的版本和现有依赖清单；确认 `mail.activity` 的站内提醒路由、`ir.sequence` 日期范围配置和客户端 action 技术约束。
3. 评审角色 Record Rules 的 Odoo 规则组合，尤其共享用户与管理员/负责人的 OR/AND 关系；为附件及 Agent 路径增加负向安全场景。
4. 核实五份物流合同文件是否可用于授权验收及其准确来源；其他类别样本需另行取得授权或用明确合成样本。
5. 核对模块声明式初始配置与测试主数据基线的差异；未获明确授权不得写入 `odoo18ce_contract`。
6. 若未来选择引入 OCA 源码，逐模块审查 Odoo 18 分支、commit、依赖、许可证、功能边界及安全规则；本设计当前不依赖其代码。

---

文档结束 — TDD v0.1
