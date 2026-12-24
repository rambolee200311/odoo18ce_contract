# BeeSmart 3PL 合同管理 — CC-09 HVR 报告 v1.1

| 项目 | 内容 |
|---|---|
| 技术结论 | **PASS；CC-09 技术交付关闭** |
| 执行日期 | 2026-12-23 至 2026-12-24（Asia/Shanghai） |
| 最终代码 | Git `main` `0db0320`；`wd_contract` 18.0.7.0.12 |
| HVR 环境 | 隔离 Odoo 18 EE；`odoo18ce_cc09_hvr_20261223`；HTTP 18069 |
| CE 证据 | 独立 Odoo 18 CE：`odoo18ce_cc09_ce_20261223`；HTTP 18070 |
| 相关 ATR/IHR | [ATR v1.1](BeeSmart_3PL_Contract_Management_CC-09_ATR_v1.1.md) · [IHR v1.1](BeeSmart_3PL_Contract_Management_CC-09_IHR_v1.1.md) |
| 截图 | [`evidence/cc09`](evidence/cc09/) |

## 1. 执行边界

HVR 由 Codex 内置浏览器以真实角色执行，Odoo Shell 仅使用 ORM 准备/核对持久化数据。没有直接 SQL、psql、`env.cr.execute()` 或普通业务 `sudo`。固定测试主数据没有变更；历史测试记录经标准操作保留。所有 TEST-only 事件均标记为模拟数据，没有真实签名或外部通知。

本轮未调用 Provider。真实 Provider、Hosted Code Interpreter、Skill 加载、JSON 归一、候选人工修改/确认、工具执行限制及 Usage Ledger 复用已通过并正式关闭的 CC-06 ATR/IHR v1.1。此轮只对六类已发布 Skill 的登记/发布状态及分类映射作 ORM 只读核对，不评价准确率或调 Prompt。OnlyOffice 只验证原生附件 Widget；按最新用户决定不打开在线预览、不改网络配置。真实业务用户 UAT 单独由业务用户执行，本报告不代签。

## 2. 十份 HVR 样本结果

| 编号 / 合同 | ID / 编号 | 操作与持久化结果 | 结论与截图 |
|---|---|---|---|
| HVR-01 卓阳 / ZOE ESS | 315 / CT20261200320 | 真实原件登记为合同档案；签署、有效、履约三个状态维度独立。原文日期不完整/互相待核实项保留为空或待核实，未凭 AI 或推断填充。本轮不重复调用 Provider；AI候选确认能力引用既有 CC-06 与负责人验收证据。 | **PASS**（冲突保持待核实）；[档案/日期截图](evidence/cc09/HVR01_Registered_UnresolvedDates_20261224.png) |
| HVR-02 厦门建发 | 323 / CT20261200328 | Signed Original、Amendment、Notice、Other 分组；测试修订件是独立版本，原件保持只读；合同负责人从主页上传/更改分类；登记 `TEST ONLY` 货权/操作授权风险并完成 Start Handling/Resolved，风险历史留存。 | **PASS**；[合同/附件/风险](evidence/cc09/HVR02_Owner_Documents_and_Risk_20261224.png)、[风险解决](evidence/cc09/HVR02_Test_Risk_Resolved_UI_20261224.png)、[原件只读](evidence/cc09/HVR02_Signed_Original_ReadOnly_Detail_20261224.png) |
| HVR-03 DUNEXT | 321 / CT20261200326 | 核对来源条款、合同约定不续约通知日与30天系统预警分开；生成续约候选且未确认时不改周期；负责人从 UI 处理通知期限提醒，真实 Cron 创建内部事项，完成后状态/审计留存。来源日期存在待核实信息，候选保持待确认；不作法律解释。 | **PASS**（候选按业务事实待负责人核实）；[续约候选](evidence/cc09/hvr03-renewal-candidate-20261223.jpg)、[候选工作台卡](evidence/cc09/hvr03-workbench-renewal-due-20261223.jpg)、[已处理通知事项](evidence/cc09/hvr03-warning-handled-detail-20261223.png) |
| HVR-04 肆海八荒 | 322 / CT20261200327 | 以原合同 PDF 创建测试副本，UI 记录 `TEST ONLY` 补充期限变更及提前终止；Signed、Terminated、Needs Verification 独立；旧预警依终止事实取消；原始结束日、终止日、事件历史和原件/修订链保留，Terminated 未误入 Voided/Expired。 | **PASS**；[状态/期限](evidence/cc09/hvr04-lifecycle-status-redacted-20261223.png)、[终止历史](evidence/cc09/hvr04-termination-audit-redacted-20261223.png)、[原件/修订链](evidence/cc09/hvr04-signed-original-version-chain-redacted-20261223.png) |
| HVR-05 晨阳 / Sunrise | 324 / CT20261200329 | 登记状态 Registered；5份附件按类别显示；原文签署日保留，未知生效/开始/结束日留空，不产生期限 warning；负责人维护 `TEST ONLY` SLA风险；工作台按合同去重；管理员/共享只读/同公司无权/跨公司无权及撤销后访问均验证。负责人真实点击13.9MB附件下载，Odoo access log记录附件 GET 200。 | **PASS**（源日期仍待业务核实）；[合同附件及下载入口](evidence/cc09/HVR05_Large_Attachment_Owner_Download_Clicked_20261224.png)、[权限矩阵](evidence/cc09/HVR05_SameCompany_NoAccess_20261224.png)、[工作台风险去重](evidence/cc09/HVR05_Workbench_Performance_Risk_List_20261224.png) |
| HVR-06 TEST 运输外包 | 317 / CT20261200322 | 供应商类别、附件、期限及内部预警可用；通过 `TEST ONLY` 期限补充/修改后旧 warning 取消并按新期限重新计算，单个事项仍只有一条 warning/activity；人工风险处理与期限状态分离。 | **PASS**；[期限变更后工作台](evidence/cc09/hvr-workbench-after-period-change-20261223.png)、[预警重算](evidence/cc09/hvr06-warning-period-recalculated-full-20261223.png) |
| HVR-07 TEST 仓库租赁 | 318 / CT20261200323 | 真实后台 Cron 将过期合同从 Valid 转为 Expired；未确认候选留存；负责人确认续约后合同仍是 Expired；之后授权用户单独恢复 Valid。续约历史、确认人、周期和状态追踪留存。 | **PASS**（U-24）；[续约历史](evidence/cc09/hvr07-renewal-history-20261223.png)、[预警事项](evidence/cc09/hvr07-warning-items-20261223.png)、[合同附件卡片](evidence/cc09/HVR07_Owner_Upload_Widget_20261224.png) |
| HVR-08 TEST 设备采购 | 319 / CT20261200324 | 采购合同可登记；签署状态与有效状态独立；未签署记录经负责人 UI 作废并留存原因。Voided 与 Expired/Terminated 查询互不混淆。附件和历史保留。 | **PASS**；[作废合同页](evidence/cc09/HVR08_Owner_Upload_Widget_20261224.png) |
| HVR-09 TEST 仓储责任保险 | 353 / CT20261200361 | World Depot 保险合同 Signed/Valid/In Progress；两份 TEST PDF；负责人、公司管理员、显式共享只读、同公司和跨公司无权角色都实测。共享读者可读/下载但不能写；关系撤销后浏览器与 ORM 访问拒绝；合同相关人不获业务写权。 | **PASS**；[负责人附件](evidence/cc09/HVR09_Owner_Full_Sample_20261224.png)、[共享读者下载](evidence/cc09/HVR09_Shared_ReadOnly_Registered_20261224.png)、[撤权拒绝](evidence/cc09/HVR09_Shared_Reader_Revoked_Browser_Denial_20261224.png) |
| HVR-10 TEST NDA | 342 / CT20261200349 | Odoo 原生导入首轮保留错误行；修复后在原批次重试，失败行成功、已成功行去重跳过；未知币种不映射到 EUR，历史字段/异常说明留存。按固定历史导入规则为草稿；归档/恢复不删除业务历史。 | **PASS**；[导入批次结果](evidence/cc09/HVR10_Native_Import_Batch_Completed_20261224.png)、[归档](evidence/cc09/HVR10_Contract_Archived_20261224.png)、[恢复](evidence/cc09/HVR10_Contract_Restored_20261224.png) |

十份样本对应表中的合同记录均为独立 ID；真实合同日期/条款未核实的仍留待 UAT。HVR03 未确认候选是保护业务规则和事实完整性的正确结果，不是由系统自动改写周期。

## 3. 核心端到端验收

### 3.1 生命周期、预警、风险及 Cron

- 真实 `ir.cron` 调度器执行合同到期及 warning 任务，lastcall 前进；执行用户为配置的非超级用户 `Contract Lifecycle Service`，公司范围与审计身份正确。到期历史通过系统消息留存。
- 实测到期、未确认候选到期保留、续约确认不恢复、独立恢复、提前终止、作废、补充期限变更和 warning 重算；期限改变时旧事项以 `source_changed` 取消，新事项仅保留一条。
- 实测约定通知期限和系统预警提前期彼此独立；警告处理截止日、内部收件人与处理说明留存；无外发邮件/SMS。
- 人工风险单独登记、评估、处理、解决或逾期；合同到期、终止、作废、归档及 warning 关闭均不自动关闭风险。工作台 Overdue Items 与 Performance Risks 卡片按各自规则统计并去重。
- 自动化额外验证 Cron 漏跑后的补算与重复调度幂等，以及内部通知失败事务回滚后重试成功。关联测试名和三环境结果见 ATR。

### 3.2 工作台和权限

固定九卡片是合同模块默认首页。真实浏览器检查公司过滤、清除、返回保留筛选、卡片跳转列表、数量与列表一致、同合同多风险去重、近期事项及权限过滤。跨公司、同公司未授权、共享只读和撤权后访问边界均用真实临时测试账号检查，ORM 复核只读权限结果；没有临时提升用户组来获得访问。

### 3.3 附件、版本与 OnlyOffice

合同主页按 Document Type 展示已有附件；空分类不显示。统一 Upload 支持合同负责人上传，附件卡片显示文件类型、文件名、格式、OnlyOffice Widget 和原生下载入口；普通附件有 `⋮ → Change Document Type`，签署原件无该操作。分类移动后自动重新分组，Chatter 记录变更；共享只读角色仅可查看/下载。签署原件通过另建 Amendment 版本保留原始附件及版本链。

HVR-05 13,979,379-byte 附件由负责人从真实 UI 点击 Download，隔离服务日志有 HTTP 200；response size 因文件流日志格式显示为 `-`，IAB 工具没有独立本地保存事件回调。证据证明授权下载请求由 Odoo 成功服务；不声称有客户端逐字节校验。HVR-09 小型合成 PDF 的浏览器下载事件也成功。远程 OnlyOffice 预览不在 CC-09 门禁内，CC-04 已有预览通过证据。

## 4. 测试数据、AI、日志及 CE

- **AI：** 本轮 Provider 调用 0 次。复用 CC-06 的一次真实 Runtime/Hosted CI 运行、候选编辑和用户确认；失败历史与 Usage Ledger 均保留。HVR 仅复核 Skill 可用状态/类别映射，不评估准确率、不反复调用。
- **日志：** `/home/ubuntu/cc09/logs` 为 `0700`，全部43个 Odoo `.log` 文件为 `0600`；常见 Bearer/API key/JWT 模式命中0；旧 callback query token 已脱敏。当前 Odoo access logging 使用 `werkzeug:WARNING`，URL query 不落入常规日志。
- **CE：** 清洁的独立 Odoo Community `18.0` 环境使用 Git main `0db0320` 升级，`web_enterprise` 不存在。79项回归全部通过。普通负责人165经浏览器打开合同表单；无合同业务组的用户166访问相同合同得到明确 `Access Error`，不显示合同内容。截图：[CE owner](evidence/cc09/CE_Owner_Contract_Form_0db0320_20261224.png)、[CE no access](evidence/cc09/CE_NoAccess_Contract_Denied_0db0320_20261224.png)。
- **近期缺陷：** 档案完整性检查遗漏正式文档的问题由 `becb87a` 修复并回归；Cron 夹具与正式启用调度冲突由 `0db0320` 修复。附件上传问题确认由过期会话引起，重新认证后负责人 UI 上传成功，无权限绕过。

## 5. 最终结论

HVR 的业务流程、权限、持久化与自动化门禁通过。日期不确定项维持待业务核对；它们不会造成假日期、续约或风险记录。OnlyOffice 实际预览与真实业务用户 UAT不属于本报告的 Codex 技术验收结论。

**CC-09 技术交付：PASS / CLOSED。** 业务用户 UAT：**PENDING**，未由 Codex 代替业务用户签字。全部10份合同样本及业务历史保留用于后续 UAT。

---

文档结束 — CC-09 HVR Report v1.1
