# CC-09 浏览器 HVR 报告 v1.0

| 项目 | 内容 |
|---|---|
| 状态 | `IN PROGRESS`：远程隔离 Odoo 18 Enterprise 测试库已执行部分 HVR；独立 CE 门禁已 PASS（升级至 `a505a76`、78项回归及普通用户浏览器 smoke）；10个计划样本尚未完成 |
| 目标 | SSH `ubuntu@3.79.7.8`，测试库 `odoo18ce_cc09_hvr_20261223`，当前部署版本 `a505a76`，运行版 `18.0+e` |
| 报告依据 | [CC-09 v1.0 工作包](BeeSmart_3PL_Contract_Management_CC-09_v1.0.md) |
| 截图 | 工作台、HVR-07 warning/renewal 及风险卡列表截图已保存于 `docs/technical/evidence/cc09/` |

## 1. HVR 结果

HVR 已开始。所有下述 UI 操作均通过 Codex 内置浏览器完成，Shell 仅用于只读 ORM 持久化核验。当前重点按用户最新指示放在生命周期、预警/风险和工作台联动；不追加 AI Provider 调用，不评估提取准确率。

| 用例 | 合同/Skill | UI HVR | 持久化 ORM 核验 | 截图 | 状态 |
|---|---|---|---|---|---|
| HVR-01 卓阳 | 真实 PDF / AI01 客户物流 | 已完成基础 AI 候选确认与写入核验；完整档案流程待补 | 已完成候选/确认持久化核验 | 截图待归档 | PARTIAL |
| HVR-02 厦门建发 | 真实 PDF / AI01 客户物流 | 普通负责人打开测试副本323，验证四分类卡片、OnlyOffice图标、分类菜单和原件无卡片编辑菜单。此前完成多文件上传、分类移动/重分组。新增 TEST ONLY 货权/操作授权模拟风险，经 UI 从 Pending → In Progress → Resolved；风险说明明确不指称原合同存在真实事件。签署原件详情无编辑按钮；Add New Version 打开新记录草稿后取消，未覆盖原件 | ORM：档案63签署原件保留版本1；64为独立 Amendment 版本2且 previous_document_id=63；风险34由负责人9处理至 Resolved，处理说明及日期留存。测试副本保持 Draft，真实合同期限/条款未补造 | [四分类及风险](evidence/cc09/HVR02_Owner_Documents_and_Risk_20261224.png)、[原件详情](evidence/cc09/HVR02_Signed_Original_ReadOnly_Detail_20261224.png)、[风险处理结果](evidence/cc09/HVR02_Test_Risk_Resolved_UI_20261224.png) | PARTIAL |
| HVR-03 DUNEXT | 真实 PDF / AI01 客户物流 | 普通合同负责人经浏览器建档并登记；保留三维状态独立；真实 UI 生成但不确认续约候选；验证约定通知截止日、系统预警、真实 Cron 提醒与事项处理闭环 | 合同321、候选37、warning216/217、三维状态及周期均经只读 ORM 核验；候选未改主周期；工作台候选卡1与列表1条匹配；重复调度后warning217和唯一Activity447仍各一条；附件仍仅为 chatter 附件，尚无 `wd.contract.document` 记录 | [续约候选/历史](evidence/cc09/hvr03-renewal-candidate-20261223.jpg)、[候选卡列表](evidence/cc09/hvr03-renewal-card-list-20261223.jpg)、[工作台候选卡](evidence/cc09/hvr03-workbench-renewal-due-20261223.jpg)、[候选提醒详情](evidence/cc09/hvr03-renewal-warning-20261223.jpg)、[调度后预警列表](evidence/cc09/hvr03-warning-list-after-cron-20261223.jpg)、[截止预警处理](evidence/cc09/hvr03-warning-handled-detail-20261223.png)、[工作台处理后](evidence/cc09/hvr03-workbench-warning-closed-20261223.png) | PARTIAL |
| HVR-04 肆海八荒 | 真实 PDF / AI01 客户物流 | 使用真实来源 PDF 建立独立测试副本；普通负责人在真实 UI 完成三维状态维护、模拟提前终止、核对 warning 取消及工作台卡片跳转。合同仅为 TEST ONLY 测试场景，不代表真实法律事件 | 合同322、变更事件38、warning218/219、档案61原件及 TEST ONLY 修订版本62经只读 ORM 核验；原件指纹保持一致、附件均为私有。此前观察到预览 Download failed；用户随后明确实际预览延期且不阻断，不改网络配置 | [终止后状态](evidence/cc09/hvr04-lifecycle-status-redacted-20261223.png)、[工作台](evidence/cc09/hvr04-workbench-post-termination-redacted-20261223.png)、[已作废卡列表](evidence/cc09/hvr04-voided-card-list-20261223.png)、[全部合同列表](evidence/cc09/hvr04-all-contract-list-20261223.png)、[终止审计](evidence/cc09/hvr04-termination-audit-redacted-20261223.png)、[原件与修订版本链](evidence/cc09/hvr04-signed-original-version-chain-redacted-20261223.png) | PARTIAL |
| HVR-05 晨阳（Sunrise） | 真实 PDF / AI01 客户物流 | 合同负责人主页显示3个有附件分类、共5个卡片及 OnlyOffice/下载控件。共享只读、撤权、公司管理员、同公司及跨公司未授权浏览器验证通过。有效载荷 PDF 为13.98MB，负责人点下载后70秒未观察到浏览器下载完成事件。另保留两个明确标记TEST ONLY的风险事项，其中一条为待核实SLA流程模拟；签署日2024-10-30来自来源页，生效/起止日仍空白 | 撤权共享行保留且均有撤销时间；负责人/管理员可读；撤权读者及同/跨公司无权用户对合同/档案AccessError。无主合同截止日期，warning_count=0；两个风险同属一合同。Performance Risks卡按合同去重，点击后HVR-05只出现一次，Overdue Items为0，风险目标日列于Recent Items | [负责人保存撤权](evidence/cc09/HVR05_Relationship_Access_Revoked_UI_20261224.png)、[公司管理员读取](evidence/cc09/HVR05_Company_Admin_Contract_Read_20261224.png)、[SLA测试风险](evidence/cc09/HVR05_SLA_Risk_Pending_UI_20261224.png)、[风险卡片](evidence/cc09/HVR05_Workbench_Risk_Card_20261224.png)、[去重后的风险列表](evidence/cc09/HVR05_Workbench_Performance_Risk_List_20261224.png)、[读者撤权后拒绝](evidence/cc09/HVR05_Shared_Reader_Access_Denied_20261224.png)、[同公司无权拒绝](evidence/cc09/HVR05_SameCompany_NoAccess_20261224.png)、[跨公司无权拒绝](evidence/cc09/HVR05_CrossCompany_NoAccess_20261224.png) | PARTIAL |
| HVR-06 TEST 运输外包 | 模拟 PDF / AI02 供应商服务 | 期限预警、负责人风险处理、真实 Cron 后的补充协议日期变更及工作台刷新均经 UI 验证；本轮不调用 Provider | 变更事件39；原期限 warning210 保留并因来源变化取消；新期限 warning220 待处理且只有一条 Activity；真实 Cron 后未重复生成提醒或外发通知 | [补充协议历史](evidence/cc09/hvr06-supplement-change-history-20261223.png)、[重算后的预警](evidence/cc09/hvr06-warning-period-recalculated-full-20261223.png)、[工作台刷新](evidence/cc09/hvr-workbench-after-period-change-20261223.png)、[临近到期列表](evidence/cc09/hvr06-after-period-change-expiring-list-empty-20261223.png) | PARTIAL |
| HVR-07 TEST 仓库租赁 | 模拟 PDF / AI03 租赁 | 真实 Cron 自动到期、续约候选确认及单独恢复有效已完成；合同通知期限、系统期限提醒和续约候选分别留档 | warning 211–214、候选36、三维状态、原始/当前期限及自动到期审计已核验 | [续约历史](evidence/cc09/hvr07-renewal-history-20261223.png)、[预警事项](evidence/cc09/hvr07-warning-items-20261223.png) | PARTIAL |
| HVR-08 TEST 设备采购 | 模拟 PDF / AI04 采购 | 登记、未签署及作废操作已完成 | ORM 为 `unsigned / voided / not_started`；待签署与作废工作台分组可重叠 | [工作台截图](evidence/cc09/hvr-dashboard-current-20261223.png) | PARTIAL |
| HVR-09 TEST 仓储责任保险 | 模拟 PDF / AI05 保险 | 负责人用浏览器登记模拟保险合同，三维状态 Signed / Valid / In Progress；期间2026-11-24至2027-11-24，年保费 EUR 18,000，责任限额 EUR 2,000,000。主页显示两份 Supporting Document 测试 PDF 的 OnlyOffice/下载入口。临时共享读者浏览器可读并成功触发下载事件，无 Upload；撤权后原链接显示 Access Error。AI05 未调用 Provider，按用户要求不追加 AI 测试轮次 | ORM：合同353/CT20261200361已登记；档案88/89。warning221为 expiry、Pending，2027-11-24到期、提前期30天；初次/提前/截止/跟进通知时间均为空，未提前投递。共享历史43/44保留且撤销；撤销后合同/档案AccessError。负责人9及管理员170可读写；172/173读取被拒绝。未创建履约风险或 AI Run | [负责人完整样本](evidence/cc09/HVR09_Owner_Full_Sample_20261224.png)、[共享只读/下载](evidence/cc09/HVR09_Shared_ReadOnly_Registered_20261224.png)、[撤权后浏览器拒绝](evidence/cc09/HVR09_Shared_Reader_Revoked_Browser_Denial_20261224.png)、[撤权后的负责人页面](evidence/cc09/HVR09_Owner_After_Reader_Revocation_20261224.png) | PARTIAL |
| HVR-10 TEST 保密协议 | 模拟 PDF + 历史 Excel / AI06 保密及其他 | Odoo 原生导入成功处理历史台账；首轮1行因缺签署状态失败，其余2行成功；修正后在同批次重试成功。通过标准归档/恢复操作隔离并恢复合同 | 稳定行键 `HVR10_TEST:00000003` 同批次重试成功且 attempts=2；其余成功行未重复创建或覆盖。未知币种 `ZZZ` 未映射为伪币种，合同币种保持空。批次状态 done，success=3、failed=0、skipped=2；测试合同保持草稿登记。AI06 最低限度可用性检查尚未做 | [原生导入完成](evidence/cc09/HVR10_Native_Import_Batch_Completed_20261224.png)、[合同归档](evidence/cc09/HVR10_Contract_Archived_20261224.png)、[合同恢复](evidence/cc09/HVR10_Contract_Restored_20261224.png) | PARTIAL |

### 2026-12-24 HVR-02、HVR-05、HVR-09 增量实测

**HVR-02 — 文件与人工风险：** 负责人在测试副本 CT20261200328 中看到 Signed Original、Amendment、Notice、Other 四类及文件卡片。签署原件卡片无 `Document actions`；详情显示原件只读标记及已存在的独立 amendment 版本链。负责人打开 `Add New Version` 表单但未保存，使用 Discard 返回；原件仍为版本1、修订文件仍为版本2。负责人另从 `Performance Risks` 选 `Goods, Inventory or Operational Authority` 建立 `TEST ONLY` 模拟货权/操作授权风险，设责任人、等级和目标日，通过 Start Handling 与 Mark Resolved 完成闭环。所有描述明确不指称实际合同发生真实事件。证据：[合同卡片和风险列表](evidence/cc09/HVR02_Owner_Documents_and_Risk_20261224.png)、[风险完成状态](evidence/cc09/HVR02_Test_Risk_Resolved_UI_20261224.png)、[原件档案详情](evidence/cc09/HVR02_Signed_Original_ReadOnly_Detail_20261224.png)。

**HVR-05 — 附件下载边界：** 该合同显示3个非空附件分类及5张卡片。ORM 文件元数据显示其中3个CC09占位文件载荷为0字节；另一个有效测试 PDF 为13,979,379字节。负责人对有效 PDF点击Download后，分别等待30秒和70秒均未观察到浏览器下载完成事件；第二次超时后页面仍停留合同Form，下载按钮保持可见。没有再重复点击；因此HVR-05文件下载结论为 `INCOMPLETE`。此前HVR-05共享读/撤权、管理员、同公司无权、跨公司无权访问结果继续有效。

**HVR-05 — SLA人工风险及日期边界：** 普通负责人在 `Performance Risks` 以 `TEST ONLY` 建立待核实SLA流程事项；描述明确没有确认实际SLA条款或服务事故。合同只有签署日2024-10-30，effective/start/end/renewal notice期限均为空；ORM确认没有系统期限warning，未推断终止日。该合同另有一条先前的 `Personnel access validation (not a business risk)` 测试风险。工作台显示 `Performance Risks=2`（两份不同合同），点击后合同列表中HVR-05仅一行，证明同一合同多个risk按合同去重；`Overdue Items=0`，7日目标事项显示于Recent Items，不混入逾期预警。截图：[SLA测试风险](evidence/cc09/HVR05_SLA_Risk_Pending_UI_20261224.png)、[工作台风险卡](evidence/cc09/HVR05_Workbench_Risk_Card_20261224.png)、[风险列表去重](evidence/cc09/HVR05_Workbench_Performance_Risk_List_20261224.png)。

**HVR-09 — 保险样本及权限：** 负责人在内置浏览器登记合成合同 CT20261200361，模拟期间2026-11-24至2027-11-24，年保费EUR18,000、责任限额EUR2,000,000，状态 Signed / Valid / In Progress。样本字段均来自CC09测试用例，额外合同条款未补造。主页Supporting Document分组显示两份明确标注TEST的PDF、OnlyOffice Widget及下载入口。用户171被负责人暂时加入额外预警接收人后，通过浏览器读取合同和附件、无上传入口，下载合成Schedule PDF触发download event。撤销关系后共享审计行保留且标记撤销；读者重开原合同路径时浏览器显示Access Error。ORM再次核对：负责人9与公司管理员170合同及附件读写允许；共享读者171在关系有效期内读取允许且写入拒绝；同公司无权172、跨公司无权173拒绝读取。撤销后171合同和文档读取均 `AccessError`。warning221为 expiry、Pending，due 2027-11-24，advance 30天；四个通知时间戳均为空，因此没有提前提醒。未创建人工履约风险或 AI Run。AI05未调用Provider；本轮不检查准确率或prompt。

证据：[HVR-09合同负责人视图](evidence/cc09/HVR09_Owner_Full_Sample_20261224.png)、[共享读者视图/下载](evidence/cc09/HVR09_Shared_ReadOnly_Registered_20261224.png)、[撤权后访问拒绝](evidence/cc09/HVR09_Shared_Reader_Revoked_Browser_Denial_20261224.png)、[负责人撤权后页面](evidence/cc09/HVR09_Owner_After_Reader_Revocation_20261224.png)。模拟保单文件：[HVR09_Test_Insurance_Schedule.pdf](evidence/cc09/HVR09_Test_Insurance_Schedule.pdf)。

### 补充生命周期验收（不计入10个计划样本）

| 测试记录 | UI 实际操作 | ORM 持久化与业务结果 | 状态 |
|---|---|---|---|
| `CC09-TEST-TERM — Simulated Early Termination`，合同 ID 320 / CT20261200325，测试公司 World Depot B.V. | 普通合同负责人建立并登记测试合同；通过“Record Lifecycle Action”分别模拟 Signed、Valid，再录入实际终止日期和 `TEST ONLY` 原因执行提前终止；手工登记高等级测试风险 | 签署状态 `Signed`、有效状态 `Terminated`、履约状态 `Not Started`；实际终止日 2026-12-23。到期 warning 215 转为 `cancelled`。人工风险32仍为 `pending/open/overdue`，责任人为测试负责人，截止2026-12-22。Cron 未关闭风险。工作台 Performance Risks 卡1、点击后合同列表1；普通 Overdue Items 卡0，近期事项仍显示同一逾期风险 | 已执行；[风险卡列表截图](evidence/cc09/hvr-performance-risk-list-20261223.png) |
| HVR-04 来源合同测试副本，合同 ID 322 / CT20261200327 | 依据真实来源 PDF 创建独立测试副本。普通负责人从 UI 将签署状态设为 Signed、有效状态设为 Valid、履约状态设为 Needs Verification，再用“Record Early Termination”登记 2026-12-23 和明确的 `TEST ONLY` 原因 | UI 与只读 ORM 均显示 `Signed / Terminated / Needs Verification`，终止日期为2026-12-23；历史事件38为 termination。系统 warning218（约定不续约通知截止日 2027-10-02）和 warning219（合同期限 2027-12-01）均因终止变为 cancelled。合同在全部合同列表中出现一次；已作废卡仍只列合同324，已到期卡为0，证明终止不等于到期或作废。九卡片为 All 8、Valid 2、Expiring Soon 1、Expired 0、Pending Signature 2、Voided 1、Renewal Confirmation Due 1、Overdue Items 0、Performance Risks 1 | [终止后状态](evidence/cc09/hvr04-lifecycle-status-redacted-20261223.png)、[工作台](evidence/cc09/hvr04-workbench-post-termination-redacted-20261223.png)、[已作废卡列表](evidence/cc09/hvr04-voided-card-list-20261223.png)、[全部合同列表](evidence/cc09/hvr04-all-contract-list-redacted-20261223.png)、[终止审计](evidence/cc09/hvr04-termination-audit-redacted-20261223.png) |

### 关键生命周期、预警与工作台实际结果

- **HVR-07 / 续约周期：** 普通合同负责人通过记录生命周期操作模拟签署及有效；原始周期为 2025-12-18 至 2026-12-18。真实后台 Cron 于 2026-12-23 04:05:23 UTC 将 `Valid` 自动转为 `Expired`，`mail.message` ID 1374 的业务作者为 Contract Lifecycle Service。到期后负责人确认候选 ID 36，候选周期为 2026-12-19 至 2027-12-18；确认审计于 04:26:28 UTC 写入，确认人为 CC09 HVR Contract Owner。确认后合同仍保持 `Expired`；直到 04:27:21 UTC 负责人另行执行恢复，才成为 `Valid`。最终状态为 `signed / valid / in_progress`，原始期限不变，当前结束日为 2027-12-18。候选记录的 `source_start_date` 为空，因为该测试合同建立时未填写当前周期起始日；候选开始日仍按原期限次日计算，本记录不伪称有历史 source-start 值。
- **合同通知与系统预警分离：** HVR-07 的合同不续约通知截止日为 2026-09-19；系统预警提前期为30天，原合同结束日为2026-12-18。warning 211（约定通知截止日）、212（期限到期）、213（续约候选确认）各为独立事项且均已 Handled。确认续约后，新期限 warning 214（2027-12-18）保持 Pending，并由真实调度为负责人生成一条 Activity 441。
- **HVR-06 / 内部提醒与风险处理：** warning210 的办理截止日为2027-01-07、advance为30天；真实后台处理已写入 `advance_notified_at=2026-12-23 04:02:22 UTC`。同一业务事项只有一条 warning210 与一条 Activity436，均归属于合同负责人。人工风险31目标日为2026-12-21，由负责人处理为 Resolved，处理说明留存。当前普通 overdue-warning 查询数为0。
- **HVR-06 / 补充协议、周期修改与预警重算：** 普通合同负责人在生命周期向导记录 TEST ONLY 补充协议，说明模拟将期限从2027-01-07延长至2027-04-30；再从合同表单修改主结束日并保存。合同原始结束日仍为2027-01-07，当前主结束日为2027-04-30。只读 ORM 确认 supplement 历史事件39保留执行人及事件时间；Odoo `mail.tracking.value` 另有主结束日变更追踪，记录负责人9于2026-12-23 08:22:05 UTC 将值从2027-01-07改为2027-04-30。系统将已发送过提前提醒的旧期限 warning210 保留为 `cancelled/source_changed` 并撤销其待办；新期限生成 warning220，due date 2027-04-30，30天提前期，状态 Pending，关联唯一 Activity。真实 warning Cron 随后于2026-12-23 08:23:22 UTC运行，warning220仍为一条且尚未到提前提醒窗口；邮件、短信 outgoing/error均为0。工作台刷新后 All Contracts=8、Expiring Soon=0；点击临近到期卡得到空列表，近期事项保留 DUNEXT 候选及单独的逾期人工风险。该修改仅用于测试，不代表任何真实补充协议。
- **终止与风险分离：** 合同320 的到期 warning215 随终止事实变更被取消；人工风险32仍为 Pending 且 Overdue，Cron 未关闭它。ORM 快照为 `pending overdue warnings=0`、`open overdue risks=1`。工作台第八卡 Overdue Items=0，近期事项显示风险逾期1天；第九卡 Performance Risks=1，点击后真实列表仅含合同320一条，状态为 `Signed / Terminated / Not Started`。
- **作废与签署分离：** HVR-08 合同319为 `Unsigned / Voided / Not Started`；工作台 Pending Signature 和 Voided 两组各计1，可重叠。
- **工作台筛选与跳转：** 用内置浏览器将 Company 过滤为 BeeSmart Logistics B.V.，九卡片的 All Contracts/Valid/Expiring Soon 分别为1/1/1，其余为0，Recent Items为0。点击 Expiring Soon 后 List View 只有合同317（CT20261200322），其状态 `Signed / Valid / In Progress`。返回工作台保留公司筛选；Clear Filters 后恢复 All Contracts=6 及当前未筛选卡片数。截图为 [公司筛选到期列表](evidence/cc09/hvr-company-expiring-list-20261223.png) 和 [清除筛选后的工作台](evidence/cc09/hvr-workbench-filter-cleared-20261223.png)。
- **HVR-03 / 三维状态、续约候选与通知处理：** 普通合同负责人通过内置浏览器创建并登记合同321（CT20261200326，DUNEXT Netherlands），原始起止日和当前主结束日为2025-10-28至2026-10-27。来源 PDF 第16页第6条写明自动延长一年、任一方可提前60天通知终止；据此 UI 中约定通知截止日为2026-08-28。系统预警提前期独立设为30天。负责人从合同 UI 发起“Calculate Renewal Candidate”，创建候选37：前周期结束日2026-10-27，候选期2026-10-28至2027-10-27。候选保持 `candidate`，未确认；ORM 显示候选 `source_start_date=False`，候选创建未更新合同主结束日。合同签署日期和生效日期留空，状态仍为 `Unsigned / Needs Verification / Not Started`。候选提示事项warning217待办，截止2026-12-30。来源页1日期仅显示不完整的 `2026/9`，页17第11条载明 `2026-09-04`，该日期晚于条款所载合同起始日；现已通过 UI 修正摘要和内部备注，明确签署/生效待业务核实，不将其表述为原文直接冲突或既定法律结论。负责人确认候选前仍须业务核实。
- **HVR-03 / 真实 Cron、通知及逾期闭环：** 2026-12-23 真实 Cron 对已逾期的 warning216（`Contractual Non-Renewal Notice Deadline`，截止2026-08-28）生成截止提醒，页面显示 `Deadline Reminder Sent At=2026-12-23 15:37:15`（本地时间）；负责人9于15:41:24在 UI 填写 `Action Taken` 与 HVR 测试说明后标记 Handled。ORM 只读确认 warning216 为 `done`、handling outcome 为 `action_taken`、handled_by=9、handled_at=2026-12-23 07:41:24 UTC、is_overdue=False，待处理 warning 与该事项未完成的 Activity 均为0。无外部通知发送。工作台逾期事项卡在处理前为1、处理后为0；逾期人工风险仍在近期事项中显示，风险卡仍为1，未随预警处理而关闭。
- **HVR-03 / 附件边界：** 普通用户经 chatter 将原 PDF 上传为 `ir.attachment`（附件ID1045）；ORM 确认合同321的 `wd.contract.document` 记录数为0，合同自动创建的“Complete contract archive information”补充活动仍待处理。因此附件可供记录上下文查看，但 CC-04 文件档案模型、版本历史及附件专属权限验收尚未由该样本通过。
- **HVR-03 / 工作台候选联动：** 生成候选37后，真实浏览器工作台九卡中 `Renewal Confirmation Due=1`；点击卡片进入的合同 List View 为1条合同321（CT20261200326）。点击返回工作台后卡片仍为1，近期事项列出该候选事项（2026-12-30）及合同320逾期人工风险。详情及列表截图分别为[工作台候选卡](evidence/cc09/hvr03-workbench-renewal-due-20261223.jpg)和[候选卡列表](evidence/cc09/hvr03-renewal-card-list-20261223.jpg)。
- **HVR-03 / 候选提醒真实投递及幂等：** 预警详情显示首次候选提醒于2026-12-23 15:52:17（本地时间）发出，唯一 Activity447 指派给合同负责人9、截止2026-12-30。稍后真实 scheduler 再次运行，Pending warning List 仍显示 DUNEXT 候选事项一条；ORM 只读确认合同321 Pending warning=1、warning217关联 Activity=1、全库 Pending warning=3。Cron19/20仍active，执行用户均为内部服务用户6，最后调度快照 `lastcall=2026-12-23 07:57:18 UTC`。相关截图：[候选提醒](evidence/cc09/hvr03-renewal-warning-20261223.jpg)、[调度后预警列表](evidence/cc09/hvr03-warning-list-after-cron-20261223.jpg)。本轮未重新调用 Provider。
- **Cron 身份、隔离与真实调度：** ORM 初查到 HVR 库原有17条 active Cron。为观察合同任务单独周期，记录并暂时停用15条无关任务，只保留 `ir.cron` ID19（expired）及ID20（warning）；两条每分钟真实调度，`lastcall` 从07:29:14推进到07:30:14 UTC。随后将15条原 active 状态全部恢复，active 总数回到17，Cron19/20仍active。执行用户为内部非超级用户6 `Contract Lifecycle Service`，公司范围 `[2,3,4]`。ORM 核对 warning210/214各一条且各有一个负责人 Activity；合同320的warning215仍cancelled且没有Activity。邮件 outgoing/exception、短信 outgoing/error 及待发送信件队列计数均为0，没有外发通知。调度证据来自 Cron 时间推进、服务账号 chatter、warning 通知时间戳与负责人 Activity；没有通过 Shell 手动触发业务方法。
- **HVR-04 / 独立状态、终止与归档文件：** 来源 PDF 记载签署日期2025-12-02、原始期限至2026-12-01、自动续约一年及提前60天通知（第16页）；测试副本仅把原文和周期用于验证，用户界面明确将后续终止事件标记为 TEST ONLY。负责人完成状态操作后，终止事件使有效状态成为 Terminated，签署 Signed 和履约 Needs Verification 独立保留。warning218/219 均被系统取消，主合同结束日与实际终止日分别保留，终止未进入 Expired 或 Voided 卡片。合同322的正式档案文件61为 Signed Original，版本1，附件1046为 PDF，1,772,080 bytes；其 SHA1 `5966c353aebc038262aef4d9a81e2efce8381750` 与授权源文件本地计算值一致。未读取或导出附件二进制内容。截图：[状态及终止](evidence/cc09/hvr04-lifecycle-status-redacted-20261223.png)、[终止审计](evidence/cc09/hvr04-termination-audit-redacted-20261223.png)。
- **HVR-04 / 只读原件与文档版本链：** 原件61详情显示 Signed Original，签署原件标识只读；负责人经“Add New Version”新建并上传独立 TEST ONLY 修订文件62，类型 Amendment、版本2、previous_document_id=61，未覆盖旧记录。普通 UI 返回的原件详情版本历史列出版本2；Odoo Shell ORM 只读确认原件61仍为 `signed_original/version 1`，修订62为 `amendment/version 2`，两条附件均 `public=False`。原件附件大小与 SHA1保持1,772,080 bytes / `5966c353aebc038262aef4d9a81e2efce8381750`；未读取任何附件二进制内容。修订样本仅有 TEST ONLY 提示，无实际合同效力。截图：[原件与修订版本链](evidence/cc09/hvr04-signed-original-version-chain-redacted-20261223.png)。
- **OnlyOffice 与附件卡片菜单可见性：** 早期合同文件表单点击 Preview PDF 后，Document Server 返回 `Error: Download failed.`，错误截图留档。用户于2026-12-24 明确本次以合同主页附件卡片显示 OnlyOffice 图标和原生下载入口为验收，实际预览延期且不阻断；不配置或改动 Nginx、域名、ngrok、Odoo URL、Document Server 或 JWT。CC-04 已通过的预览证据继续有效。负责人反馈初版看不到`⋮`，已在`1a62ca7`将菜单移至原生下载入口旁；重载页面后普通附件上可见三点、菜单项为`Change Document Type`，Signed Original没有分类操作菜单。只读关联用户、同公司未授权用户和跨公司未授权用户的权限差异现已按表格记录；附件文件内容实际下载仍未确认。

关键图像证据：

![合同工作台当前九卡片及逾期风险](evidence/cc09/hvr-dashboard-current-20261223.png)

![HVR-03 续约候选尚未确认](evidence/cc09/hvr03-renewal-candidate-20261223.jpg)

![HVR-07 预警事项处理状态](evidence/cc09/hvr07-warning-items-20261223.png)

![HVR-07 续约历史记录](evidence/cc09/hvr07-renewal-history-20261223.png)

![履约风险卡的合同列表结果](evidence/cc09/hvr-performance-risk-list-20261223.png)

![HVR-06 补充协议变更历史](evidence/cc09/hvr06-supplement-change-history-20261223.png)

![HVR-06 修改期限后保留的旧提醒与新提醒](evidence/cc09/hvr06-warning-period-recalculated-full-20261223.png)

![HVR-06 期限变更后刷新工作台](evidence/cc09/hvr-workbench-after-period-change-20261223.png)

![合同附件卡片显示 OnlyOffice、下载和可见三点菜单](evidence/cc09/CC09_HVR_Contract_Document_Actions_Visible.jpg)

![三点菜单中的 Change Document Type](evidence/cc09/CC09_HVR_Contract_Document_Change_Type_Menu.jpg)

![HVR-04 签署原件与模拟修订版本链（敏感信息已遮挡）](evidence/cc09/hvr04-signed-original-version-chain-redacted-20261223.png)

![公司筛选后的临近到期合同列表](evidence/cc09/hvr-company-expiring-list-20261223.png)

![清除筛选后恢复的合同工作台](evidence/cc09/hvr-workbench-filter-cleared-20261223.png)

## 2. HVR 开始门禁

当前远程隔离 HVR 实例运行版为 `18.0+e`，且目标库中 `web_enterprise` 已安装，因此它不能充当独立 Odoo 18 CE 验收环境。独立 Community `18.0` 验证库在`f2c2cbb`上清洁安装，随后升级至`a505a76`并完成78项回归；最新版本普通负责人工作台→列表→表单 smoke 及无权用户拒绝访问 smoke 已通过，详见 CE Validation。EE HVR只计作业务流程/集成证据；保留HVR库和记录，不卸载Enterprise、不删除或重建数据库。继续完成计划样本，UI操作以内置浏览器执行，ORM只读核验。

AI 为辅助功能：普通合同负责人的候选确认及持久化核验已完成；其他 Skill 只做必要可用性验证，不重复调用 Provider、不评价提取准确率、不优化 Prompt。优先补齐生命周期、真实 Cron、内部通知/逾期处理闭环、手工风险及九卡片联动。HVR 完成后保留十份合同和业务历史供业务用户 UAT。

### 2026-12-24 HVR-05 权限及 HVR-10 原生导入追加证据

- HVR-05 临时共享只读账号 `CC09 HVR Temp Shared Reader`（用户ID171）在测试阶段由合同负责人加入合同324的额外预警接收人。浏览器显示合同及五张附件卡片、OnlyOffice 图标和下载入口；不显示 Upload、Edit 或 Change Document Type。只读账号从 UI 点击 Download 后未捕获到下载完成事件，因此仅证明控件可见且启用，不把文件下载判为通过。
- 合同负责人在合同 Form 移除临时接收人并保存。ORM 确认 `alert_recipient_ids` 与 `related_person_ids` 不再包含用户171，关系管理共享历史 ID42、41、36 均保留并有 `revoked_at`。读者重新登录后打开 HVR-05 原链接，Odoo 拒绝读取；ORM 下 `wd.contract` 记录访问与 `wd.contract.document.file_data` 读取均返回 AccessError。截图：[关系移除后负责人表单](evidence/cc09/HVR05_Relationship_Access_Revoked_UI_20261224.png)、[读者被拒绝访问](evidence/cc09/HVR05_Shared_Reader_Access_Denied_20261224.png)。读者同公司访问撤权项通过；文件下载项仍待确认。
- 临时公司管理员（用户170，World Depot）登录后可打开合同及附件档案，并看到合同主页 Upload 入口。临时同公司无权用户（用户172，World Depot）无合同业务组，直接打开 HVR-05 URL 得到 Access Error；临时跨公司无权用户（用户173，BeeSmart Logistics）直接打开同一 URL 同样得到 Access Error。浏览器截图分别见[公司管理员](evidence/cc09/HVR05_Company_Admin_Contract_Read_20261224.png)、[同公司未授权](evidence/cc09/HVR05_SameCompany_NoAccess_20261224.png)、[跨公司未授权](evidence/cc09/HVR05_CrossCompany_NoAccess_20261224.png)。ORM 矩阵确认负责人和公司管理员能读合同/档案；撤权读者、同公司无权用户及跨公司无权用户均被拒绝读取合同与 `wd.contract.document`。
- HVR-10 用 Odoo 原生 Import UI 对批次41进行首轮导入，空白签署状态的行失败、其他两行成功；修正历史 Excel 后在原批次重试。稳定行键保持不变，失败行第二次尝试成功，已成功行去重跳过。未知币种 `ZZZ` 保留复核说明且不创建币种，合同币种为空。最终批次 `done`，成功3、失败0、跳过2；成功合同均为 Draft。通过 Odoo List View 执行合同归档及恢复，未删除合同或批次记录。截图：[批次完成](evidence/cc09/HVR10_Native_Import_Batch_Completed_20261224.png)、[归档](evidence/cc09/HVR10_Contract_Archived_20261224.png)、[恢复](evidence/cc09/HVR10_Contract_Restored_20261224.png)。AI06 最低可用性验收待做。

## 3. 业务用户 UAT 状态

`PENDING`。Codex 未替业务用户签署验收；待技术验收通过并交付 UAT 包后，由业务用户独立执行与签署。
