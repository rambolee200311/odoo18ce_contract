# BeeSmart 3PL Contract Management — CC-01 工作包 v1.0

- **状态：** v1.0 已冻结并正式关闭；执行结果 `PASS`（见[ATR](BeeSmart_3PL_Contract_Management_CC-01_ATR_v1.0.md)与[IHR](BeeSmart_3PL_Contract_Management_CC-01_IHR_v1.0.md)）
- **对应实施计划：** BeeSmart 3PL Contract Management Implementation Plan v1.0（已冻结）
- **前置工作包：** CC-00 v1.0（执行 PASS，现已正式关闭；CC-01 READY）
- **目标环境：** 项目级 Compose override、Odoo 8070、`odoo18ce_contract`
- **本文件用途：** 锁定 CC-01 实施范围、技术边界和可验证退出条件；工作包已冻结并按授权执行。

## 1. 目标

建立可在 Odoo 18 Community Edition 中安装、升级和测试的 `wd_contract` 基础模块，交付合同档案的领域骨架、固定初始配置及基础访问控制。CC-01 的结果必须为后续 CC 提供稳定模型和安全边界，但不提前实现后续工作包的合同生命周期、预警、文档、AI 或集成功能。

CC-00 已验证源码目录通过项目级 Compose override 以只读方式挂载到 `/workspace/bee_addons/wd_contract`，容器可读取且该目录位于 addons path 中。模块尚未建立，故实际模块发现、安装及升级在 CC-01 中验证。

## 2. 依据及约束

- 以冻结的 SRS v1.0、Business Decisions v1.0、TDD v1.1 和 Implementation Plan v1.0 为准；本工作包不重新裁定已确认需求。
- 保持 Odoo 18 CE 兼容。manifest 仅依赖 CC-01 实际使用的 Odoo 核心模块；不依赖 Enterprise 模块、Enterprise 专属模型或视图。
- 合同业务记录通过 Odoo ORM 管理；遵循项目 `AGENTS.md` 的数据库访问规范，禁止直接连接 PostgreSQL 或执行 SQL 绕过 ORM。
- 使用 `odoo18ce_contract` 作为唯一目标测试数据库。操作前显式核对目标库名；不得触碰其他数据库。
- 复用冻结测试主数据。不得新增、删除或修改已确认的测试主数据；公司及联系人仅可用于只读参照。测试用户/角色按一次性授权创建，优先采用可回滚的隔离测试数据。
- 沿用 CC-00 验证的项目级 Compose override 及源码挂载。不得重建容器、删除数据库/卷、改动共用 Docker 配置，除非冻结计划已明确授权且该操作确为必要；CC-01 预计不需要上述操作。
- Agent、Business API、Business Skill、Office Engine、ONLYOFFICE、真实 Provider、合同模板和 PDF 处理均为后续 CC 范围，不构成 CC-01 阻断项，也不得在本 CC 中修改其源码或配置。
- Python/XML/测试代码使用英文为基础界面语言，加入必要且有意义的中文注释；提供简体中文及荷兰语翻译目录/基础术语。不得硬编码多语言界面文字。

## 3. 实施范围

### 3.1 模块结构与 Odoo CE 安装

- 建立标准 Odoo addon `wd_contract`：manifest、模型、数据、访问控制、视图、菜单、静态测试所需目录和 `i18n/zh_CN.po`、`i18n/nl_NL.po`。
- 仅声明必要 CE 核心依赖。预期依赖为 `base`、`mail`、`web`；实施时按实际使用复核，并移除未使用依赖。
- 提供可重复安装/升级的 XML 数据。初始类别/状态使用稳定 XML ID 与 `noupdate="1"`，避免升级覆盖用户编辑。
- 建立最小合同列表/表单及配置入口，使模型和权限可由 Odoo UI/自动化验证；合同工作台完整交互和默认首页在后续计划 CC 完成。

### 3.2 本 CC 涉及的 TDD 逻辑模型

仅创建下列四个 TDD 已定义模型，不新增第五个领域模型或通用框架。其余八个 TDD 模型由后续 CC 按计划引入。

| 模型 | CC-01 交付字段/职责 | 本 CC 明确不实现 |
|---|---|---|
| `wd.contract` | 可空合同名称 `name`；首次保存由全局序列生成且唯一的 `code`；必填 `company_id`；`owner_id` 默认当前用户；可选 `category_id`、`partner_name`、`partner_id`、由联系人派生的 `commercial_partner_id`；EUR 默认 `currency_id`，`amount` 可空且保存原币金额；默认 `registration_state=draft`；签署、有效、履约三个独立状态引用；`active`；复用 `mail.thread`、`mail.activity.mixin` | 正式登记校验和状态流转服务、完整合同日期/金额业务、合同创建向导、续约、工作台统计、附件版本与业务流程；`department_id` 如需 `hr.department` 依赖应在引入前按 TDD 复核，不拉入无用依赖 |
| `wd.contract.category` | 可翻译名称、父分类、排序、启用状态；初始七类预置值；可选提醒提前天数及 Skill 标识占位字段 | 运行 Agent/Skill；预警计算；模板默认值关系（待 CC-04 的模板模型建立后扩展）及文件生成 |
| `wd.contract.status` | `dimension`、稳定且服务端生成的 `semantic_key`、可翻译显示名、排序、启用、每维默认值标记、固定工作台语义映射 | 通用转换引擎、自定义工作台/卡片、状态自动化（除后续规定的到期转换） |
| `wd.contract.share` | 合同、被授权用户、公司、授权/撤销人及时间；公开 `grant_read()` / `revoke_read()` 服务方法授予/撤销只读共享并保留审计信息 | 分享链接、外部用户、写权限授权、跨公司绕过、通知功能 |

状态首批值必须遵照 Business Decisions v1.0：

| 维度 | 初始语义 key 与显示名 | 默认值 | 本 CC 状态 |
|---|---|---|---|
| 签署 | `unsigned` 未签署；`signed` 已签署 | `unsigned` | 预置 |
| 有效 | `verification` 待核实；`pending_effective` 待生效；`valid` 有效；`expired` 已到期；`terminated` 已终止；`voided` 已作废 | `verification` | 预置 |
| 履约 | `not_started` 未开始；`in_progress` 履行中；`completed` 已完成；`suspended` 已暂停；`verification` 待核实 | `not_started` | 预置 |

三维状态必须是三个不同字段，各自限定可引用的维度；不得用一个 Selection 字段混合。状态显示名可翻译/按授权维护，状态 key、维度及含义不得通过重命名或交叉映射改变。有效状态 `valid`、`expired`、`voided` 映射到对应固定工作台组；签署 `unsigned` 映射到 `pending_signature`。其余五个卡片是后续基于业务条件的派生查询，不在 CC-01 中伪装成状态值。

固定语义 key：`all_contracts`、`valid_contracts`、`expiring_contracts`、`expired_contracts`、`pending_signature`、`voided_contracts`、`renewal_pending`、`overdue_items`、`open_risk`。只有 TDD 规定由状态映射驱动的固定分组可作为映射值；不创建工作台配置模型。

全局合同编号采用原生 `ir.sequence`：`CT` + `YYYYMM` + 五位流水号，不按公司分段，允许因事务回滚/并发产生号段空缺。记录首次创建时分配编号；草稿允许合同名称、分类、对方主体等未补全。禁止在 `create()` 或 onchange 中模拟正式登记。

### 3.3 基础配置

- 预置七个合同分类：客户物流服务、供应商服务、租赁、采购、保险、保密协议、其他。采用稳定 XML ID、可翻译显示名及排序；不创建用户分类以外的复杂分类流程。
- `default_warning_days` 保留可空的分类字段；无分类/合同覆盖值时默认 30 天由后续预警实现解释。本 CC 不发送/生成预警。
- `business_skill_code` 仅作未来分类到 Business Skill 的配置接口占位，不注册、不调用、不校验外部 Agent 服务。
- EUR 为新建档案默认币种。引用 Odoo 已有 `res.currency` EUR 记录；不创建或修改货币、汇率、公司或语言主数据，不把默认值强加到历史导入值。
- 每个状态维度恰好一个默认状态。预置 XML 数据须幂等；模块升级不得覆盖管理员后续编辑的显示名、排序、启用状态或允许修改的固定映射字段。
- 管理菜单只展示给合同管理员角色；普通合同用户可读到业务记录所需的分类/状态名称，不可编辑基础配置。

### 3.4 组、ACL 与规则矩阵

建立三个独立业务角色，不将其自动赋予 `base.group_system`，也不假定系统管理员天然拥有合同业务权限。ACL 采用最小权限，Record Rule 负责公司范围与记录范围，两者必须同时验证。

| 角色 | 合同档案 | 分类/状态配置 | 共享记录 | 公司范围 |
|---|---|---|---|---|
| 合同管理员 `group_contract_admin` | 允许读/建/改；禁止物理删除 | 允许读/建/改；已引用状态不得删除，分类仅未使用时可删除或停用 | 获准公司内可调用授权/撤销服务并读取；直接 ORM create/write 被模型保护拒绝 | 当前用户获准的 `company_ids`；管理员角色不突破公司可访问范围 |
| 合同负责人 `group_contract_owner` | 可建档；可读取/修改本人负责且处于获准公司的合同。被显式共享给本人的合同只读，不因 Owner 组身份获得写权限 | 只读 | 本人负责合同可调用授权/撤销服务；直接 CRUD 被模型保护拒绝 | 同上；负责人身份不能扩大公司范围 |
| 授权阅读者 `group_contract_reader` | 只读明确共享给本人且公司仍获准的记录 | 只读 | 仅可读取与本人相关的共享，不可调用授权/撤销服务 | 共享必须与合同公司一致且在接收者可访问公司内 |
| 无业务角色 | 无合同/共享访问 | 无配置访问 | 无访问 | 不因 Odoo 系统管理员或内部用户身份隐式获得业务 ACL |

实现注意：

- `company_id` 是合同必填字段；全局规则限制在用户当前允许的 `company_ids` 内。角色组规则在同模型上按 Odoo 语义组合，必须证明公司全局限制仍与 owner/shared 条件相交，不得让组规则 OR 扩大公司访问。
- 管理员规则允许其获准公司内全部合同；负责人读取规则可覆盖本人负责或有效共享的合同，但负责人写规则必须仅覆盖 `owner_id = user.id` 的合同，共享给 Owner 的记录仍只读。阅读者规则只包含有效、未撤销且指向当前用户的共享。按 Odoo Record Rule 的操作权限分别声明 read/write 域，不能让 shared read 域扩大 write 范围；不得仅以 `user_id` 域检查共享而漏掉撤销、公司和记录一致性。
- `wd.contract.share` 的 ORM ACL 对管理员/负责人开放必要的 read/create/write 权限、对阅读者只开放 read，所有组均禁止 unlink。由于 Odoo 在调用模型方法前先检查 ACL，管理员/负责人组虽有 create/write ACL，模型仍必须在 `create()` / `write()` 中默认拒绝直接调用；只有受控服务方法可以继续到 `super()`。
- `grant_read(contract_id, user_id)` 与 `revoke_read(share_id)` 是唯一公开写入入口。方法从 `self.env.user` 识别操作者，不接受客户端提供的授权人、公司、授权级别或审计时间；校验操作者有合同读取权及管理员/负责人相应授权、目标合同仍在操作者公司范围内、接收人有该公司 Odoo 访问权且有可读取合同的业务角色。服务端固定授权级别为只读，并从合同派生公司、写入授权/撤销人和时间。
- 服务方法经校验后使用模块私有的进程内 capability sentinel 调用 `with_context(...).create()` / `.write()`；模型重载只在 `context` 中对象身份与该 sentinel 相同时允许 `super()`，普通布尔/字符串上下文不能冒充。该对象不经 RPC 序列化暴露。实现不使用 `sudo()`，不削弱 ACL、Record Rules 或公司规则；撤销采用保留记录的审计写入，不能 unlink。
- 测试必须分别证明：授权服务可在当前 ORM ACL 下成功写入；直接 ORM/RPC 风格 `create`、修改授权字段的 `write` 和 `unlink` 均拒绝；伪造同名上下文不能通过；无权用户不能调用服务改变授权；授权和撤销审计值由服务端生成。
- `wd.contract` 的 `code`、`company_id`、`owner_id` 是访问边界字段。`code` 仅由 `create()` 内的序列产生，拒绝/忽略客户端提供的非空编号，并在 `write()` 中拒绝变更。创建时校验 `company_id` 属于当前用户 `company_ids`；负责人默认当前用户，Owner 不能在创建时指派其他人，Admin 仅可指派仍有该公司访问权的业务用户。记录创建后，所有角色的普通 `write()` / RPC 均不得改变 `company_id` 或 `owner_id`；本 CC 不提供负责人转移服务，后续如需转移必须由对应 CC 设计有审计的受控操作。视图 readonly 仅作 UX，不替代模型端校验。
- Admin/Owner 的访问都受公司范围限制；当前用户无明确合同角色时拒绝访问。后续 AI、附件、模板等组件须继承相同可见性边界。
- 不为测试便利修改固定主数据用户的群组/公司。使用专用测试账号或事务内测试用户覆盖角色组合。

## 4. 不在 CC-01 范围

- 正式档案登记向导、必填项校验及数据完整性提醒（CC-02）。
- 日期/生命周期转换、续约候选、人工确认及自动到期任务（CC-03）。
- 预警、活动、风险台账、合同工作台九卡片的完整查询/计数和默认首页（按冻结计划后续 CC）。
- 文件版本、合同模板、Office Engine、ONLYOFFICE；Agent 会话、Business API/Skill、AI 提取/确认、真实 Provider 调用。
- 历史导入界面、批次/行模型及正式导入流程（后续导入 CC）；不得在本 CC 引入 TDD 删除/未采用的导入明细模型。
- Dashboard Builder、审批、电子签署、付款/会计集成、外部通知、Enterprise/OCA 兼容层。
- 浏览器端完整业务 E2E/UAT。按冻结计划，此类模拟人工验收集中在最终集成 CC；CC-01 采用自动化及组件集成验收。

上述后续功能不构成 CC-01 阻断；不得为了预留它们而新增 TDD 未定义的模型、通用异步引擎、配置框架或对依赖模块的改动。

## 5. 自动化与组件集成验收

以下验收均在 `odoo18ce_contract` 上执行，所有业务数据库读写必须通过 Odoo Shell ORM 或 Odoo 测试框架。测试采用隔离 fixtures/事务回滚，固定测试主数据只读。

### 5.1 模块与 CE 兼容性

1. `wd_contract` 出现在容器实际 addons path，能够被 Odoo 发现；安装及重复升级成功，日志无 Python/XML/安全规则错误。
2. Manifest 中无 Enterprise/OCA/Agent/Office/OnlyOffice 依赖；代码无 Enterprise 专属模型、视图标签、字段或服务导入。
3. 通过静态依赖与模块测试验证 CE 兼容。CC-00 观察到的运行实例为 Odoo Enterprise build；CC-01 可以继续使用该 EE 开发环境，但仅在 EE 运行时成功不能单独证明 CE 兼容。CC-01 记录依赖/源码审查证据及“尚未真实 CE 运行”的限制；最终 CC-09 必须安排在真实 Odoo 18 CE runtime 执行安装、升级及核心回归验证，完成前最终交付不得声称 CE 实测通过。

### 5.2 模型、预置及约束

1. 四个模型与字段按本工作包/TDD 创建，不存在额外领域模型；其余 TDD 模型留待后续 CC。
2. 并发/重复创建不能产生重复合同编号；编号格式、月份段和流水宽度正确，允许 gap。
3. 合同必须有公司；负责人默认当前用户；公司、分类、对方主体字段的多公司引用符合公司一致性约束；EUR 默认且已有货币值不被修改。
4. 三状态字段不能互相引用错误维度；每维唯一默认值；固定 key 不可修改；缺少值/未知 key/跨维度映射有明确拒绝或验证反馈。
5. 预置七分类及状态首次安装完整、重复升级幂等；模拟用户编辑可编辑配置后，升级不覆盖；已引用状态不能删除。
6. 固定工作台映射只接受指定 key；非状态卡片不能通过新状态伪造为额外卡片。

### 5.3 权限与共享隔离

以至少两个测试公司 CO01/CO02 及专用用户覆盖矩阵，测试：

- 管理员、负责人、阅读者、无业务角色的读/建/改/删权限；验证管理员及负责人均无法物理删除档案。
- 两公司下用户的隔离；切换允许公司不意外扩大访问；无业务角色用户和仅系统管理员用户默认拒绝。
- 负责人只能访问本人负责记录及获授权共享记录；阅读者只能访问发给自己的有效共享；非接收人、撤销后接收人、无合同公司访问权的接收人均无法读取。
- 共享建立时校验合同公司、接收人公司、操作者授权；Owner 不能修改合同访问权/共享成写权限；直接 RPC/ORM CRUD 不得绕开受控分享方法。
- `wd.contract.share` 授权与撤销审计字段由服务端写入且行为不可被普通角色伪造/覆盖；撤销保留历史。
- 直接修改 `code`、`company_id`、`owner_id`（包括 Admin、RPC 风格 `write()` 和伪造上下文）被模型层拒绝；创建时的公司范围、负责人指派及服务端编号生成通过与拒绝用例均覆盖。
- 同一用户分别同时属于 Admin+Owner、Owner+Reader、Admin+Reader 及三个组全有的场景；ACL 能力按组授权并集计算，group Record Rules 按 Odoo 语义取并集，但每一种组合的实际可见/可写记录仍与用户 `company_ids` 全局规则相交。跨出公司范围的记录在组合组权限下仍不可见/不可写。
- ACL + global/group Record Rules 的组合经实际 `with_user()` 检查；不得仅凭规则文本审查。

### 5.4 界面、翻译及规范

- 合同 list/form 仅体现本工作包字段；基础配置菜单按管理员限制；UI 不显示尚未实现功能的可操作入口。
- 英文为源界面文字；`zh_CN`、`nl_NL` 有基础模型/菜单/角色翻译文件并可被 Odoo 加载。
- 自研 Python/XML/测试含有解释业务约束的必要中文注释；不修改第三方源码，不在界面硬编码多语言拼接文本。

## 6. 一次性实施授权与执行边界

本工作包沿用已批准的 Implementation Plan v1.0 一次性实施授权。CC-01 实际实施时无需为正常操作逐项申请授权，授权覆盖指定开发测试环境内源码开发、模块安装/升级、服务重启、必要的源码挂载、模块基础配置、测试用户/角色配置、经授权的业务测试记录操作及自动化测试。

执行时必须：

1. 先读取本仓库 `AGENTS.md` 与已冻结基线，确认 Compose override 路径和目标数据库为 `odoo18ce_contract`。
2. 所有数据库检查及变更只使用 Odoo Shell ORM/模块安装器/测试框架；禁止 psql、直接连接、`env.cr.execute()` 或其他 SQL 绕过。
3. 保留 PostgreSQL 数据库、持久化卷及其他项目数据；不重建容器，不修改基础测试主数据。
4. 仅操作项目级 Compose override 指定服务/源码目录。若挂载或 addons path 与 CC-00 结果不一致，先停止相关变更并记录为阻断，不自行切换到其他环境。
5. 本工作包已冻结并按一次性授权开始执行；代码不默认提交或推送，除非用户另行明确要求。

一次性授权不扩展到生产、其他项目数据库、固定测试主数据修改或已排除的依赖模块源码/配置修改。

## 7. 交付物

- 可安装的 `wd_contract` CE addon 基础骨架及清晰 manifest。
- 四个模型、基础序列、初始类别/状态数据、EUR 默认、最小 list/form/menu。
- 三个业务安全组及覆盖公司范围、角色范围、只读共享的 ACL/Record Rules/受控服务方法。
- 自动化测试和安装/升级/安全测试结果；测试数据与固定主数据边界说明。
- 修改文件清单、实际命令/数据库目标、验证证据、失败/限制清单及 CC-01 状态结论。
- 分别提供 ATR 与 IHR；缺少任一报告时，CC-01 交付记录不完整。

## 8. 退出条件与状态判定

### PASS

第 5 节所有 CC-01 必需测试通过；模块可在指定 Odoo 18 EE 开发实例安装/升级；模型、安全规则及预置数据满足 TDD 和本工作包；无未披露数据边界违规；交付物和证据完整。CC-01 可在 EE 环境通过，但必须明确记录 CE 未真实运行验证，并保留无 Enterprise 依赖/仅使用 CE API 的证据。真实 Odoo 18 CE 安装、升级及核心回归验证列为 CC-09 必需验收门槛。

### BLOCKED

目标库/容器身份无法确认；源码挂载/addons path 偏离 CC-00；模块依赖无法满足；基础 ACL/Record Rules 导致公司隔离或只读共享无法安全实现；发现必须改固定测试主数据/共用 Docker 配置/依赖模块才能继续；或本 CC 必需的 Odoo 18 API/兼容性静态审查无法完成。CC-01 未在 CE runtime 实测属于已记录限制，安排在 CC-09 验证，不单独阻断本 CC。记录具体错误、影响和可选解除路径，不越界修复。

### INCOMPLETE

已开始实施，但任一必需模型、安全约束、预置数据、安装升级或自动化验收尚未完成/通过；不得因后续 CC 尚未实现而将其误记为 CC-01 缺陷，也不得将本 CC 标记 PASS。

退出时必须报告：实际执行数据库、源码挂载和 Odoo 版本；CE 兼容性证据级别；模型/配置/权限矩阵实测结果；自动化测试用例及结果；阻断/未完成项；是否满足进入 CC-02 的依赖条件。任何必需能力为 `BLOCKED` 或 `INCOMPLETE` 时，CC-01 不得判定 PASS。

## 9. v1.0 冻结说明

用户评审通过并授权冻结的补充决定：

1. 分享模型的直接 CRUD 经 ORM ACL + 模型重载拒绝，公开 `grant_read()` / `revoke_read()` 通过服务端校验及进程内 capability sentinel 执行最小写入，不使用 `sudo()`。
2. 合同编号、公司及负责人字段由服务端约束；编号由序列生成；公司和负责人创建后不允许普通 `write()` / RPC 改变。
3. 覆盖同一用户拥有多个业务组的 ACL/Record Rules 并集测试，同时确认全局公司规则始终约束最终权限。
4. 继续在现有 EE 开发实例执行；真实 CE runtime 验证明确安排于 CC-09，完成前不得宣称 CE 实测通过。

除以上安全实现细化和证据安排外，保留四个模型、CC-01 原实施范围及自动化/组件集成验收策略。

### 执行记录补充

按后续明确的项目记录规范，本 CC 以独立 [ATR](BeeSmart_3PL_Contract_Management_CC-01_ATR_v1.0.md) 记录自动化测试结果，以独立 [IHR](BeeSmart_3PL_Contract_Management_CC-01_IHR_v1.0.md) 记录实施过程和环境/数据边界复核。该补充只明确交付记录形式，不改变模型范围、测试门槛或实施授权。

### 关闭前补充核验（2026-12-22）

按用户要求完成并记录：全局合同编号四游标并发唯一、跨月日期前缀正确、用户编辑的分类名称/排序/预警值在真实模块升级后保留、分类 Integer 空值回退系统默认30天。自动化测试统计13 tests、0失败、0错误；配置验证值已通过 ORM 恢复。详见最新 [ATR](BeeSmart_3PL_Contract_Management_CC-01_ATR_v1.0.md) 与 [IHR](BeeSmart_3PL_Contract_Management_CC-01_IHR_v1.0.md)。以上通过后，CC-01 正式关闭。

---

**文档结束 — CC-01 v1.0（已冻结并正式关闭；执行结果 PASS）**
