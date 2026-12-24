# CC-09 浏览器 HVR 报告 v1.0

| 项目 | 内容 |
|---|---|
| 状态 | `IN PROGRESS`：远程隔离 Odoo 18 Enterprise 测试库已执行部分 HVR；独立 CE 安装/升级/71项自动回归通过，普通用户浏览器 smoke 待完成；10个计划样本尚未完成 |
| 目标 | SSH `ubuntu@3.79.7.8`，测试库 `odoo18ce_cc09_hvr_20261223`，部署版本 `a38f265`，运行版 `18.0+e` |
| 报告依据 | [CC-09 v1.0 工作包](BeeSmart_3PL_Contract_Management_CC-09_v1.0.md) |
| 截图 | 工作台、HVR-07 warning/renewal 及风险卡列表截图已保存于 `docs/technical/evidence/cc09/` |

## 1. HVR 结果

HVR 已开始。所有下述 UI 操作均通过 Codex 内置浏览器完成，Shell 仅用于只读 ORM 持久化核验。当前重点按用户最新指示放在生命周期、预警/风险和工作台联动；不追加 AI Provider 调用，不评估提取准确率。

| 用例 | 合同/Skill | UI HVR | 持久化 ORM 核验 | 截图 | 状态 |
|---|---|---|---|---|---|
| HVR-01 卓阳 | 真实 PDF / AI01 客户物流 | 已完成基础 AI 候选确认与写入核验；完整档案流程待补 | 已完成候选/确认持久化核验 | 截图待归档 | PARTIAL |
| HVR-02 厦门建发 | 真实 PDF / AI01 客户物流 | 普通负责人打开合同323，验证 Signed Original / Amendment / Notice / Other 四类附件直显、OnlyOffice图标、下载和菜单可见；点普通附件`⋮`后出现`Change Document Type`。此前已完成两文件上传、分类移动、自动重分组及下载；HVR-02全套业务流程仍未完成 | ORM既有核验：档案77/78、附件1129/1130均为私有、版本1；分类更新后附件ID与版本不变，Chatter记录 Other → Notice。本次浏览器核验没有修改分类 | [卡片操作点](evidence/cc09/CC09_HVR_Contract_Document_Actions_Visible.jpg)、[Change Document Type菜单](evidence/cc09/CC09_HVR_Contract_Document_Change_Type_Menu.jpg) | PARTIAL |
| HVR-03 DUNEXT | 真实 PDF / AI01 客户物流 | 普通合同负责人经浏览器建档并登记；保留三维状态独立；真实 UI 生成但不确认续约候选；验证约定通知截止日、系统预警、真实 Cron 提醒与事项处理闭环 | 合同321、候选37、warning216/217、三维状态及周期均经只读 ORM 核验；候选未改主周期；工作台候选卡1与列表1条匹配；重复调度后warning217和唯一Activity447仍各一条；附件仍仅为 chatter 附件，尚无 `wd.contract.document` 记录 | [续约候选/历史](evidence/cc09/hvr03-renewal-candidate-20261223.jpg)、[候选卡列表](evidence/cc09/hvr03-renewal-card-list-20261223.jpg)、[工作台候选卡](evidence/cc09/hvr03-workbench-renewal-due-20261223.jpg)、[候选提醒详情](evidence/cc09/hvr03-renewal-warning-20261223.jpg)、[调度后预警列表](evidence/cc09/hvr03-warning-list-after-cron-20261223.jpg)、[截止预警处理](evidence/cc09/hvr03-warning-handled-detail-20261223.png)、[工作台处理后](evidence/cc09/hvr03-workbench-warning-closed-20261223.png) | PARTIAL |
| HVR-04 肆海八荒 | 真实 PDF / AI01 客户物流 | 使用真实来源 PDF 建立独立测试副本；普通负责人在真实 UI 完成三维状态维护、模拟提前终止、核对 warning 取消及工作台卡片跳转。合同仅为 TEST ONLY 测试场景，不代表真实法律事件 | 合同322、变更事件38、warning218/219、档案61原件及 TEST ONLY 修订版本62经只读 ORM 核验；原件指纹保持一致、附件均为私有。此前观察到预览 Download failed；用户随后明确实际预览延期且不阻断，不改网络配置 | [终止后状态](evidence/cc09/hvr04-lifecycle-status-redacted-20261223.png)、[工作台](evidence/cc09/hvr04-workbench-post-termination-redacted-20261223.png)、[已作废卡列表](evidence/cc09/hvr04-voided-card-list-20261223.png)、[全部合同列表](evidence/cc09/hvr04-all-contract-list-20261223.png)、[终止审计](evidence/cc09/hvr04-termination-audit-redacted-20261223.png)、[原件与修订版本链](evidence/cc09/hvr04-signed-original-version-chain-redacted-20261223.png) | PARTIAL |
| HVR-05 晨阳（Sunrise） | 真实 PDF / AI01 客户物流 | 未执行 | 未执行 | 待采集 | NOT RUN |
| HVR-06 TEST 运输外包 | 模拟 PDF / AI02 供应商服务 | 期限预警、负责人风险处理、真实 Cron 后的补充协议日期变更及工作台刷新均经 UI 验证；本轮不调用 Provider | 变更事件39；原期限 warning210 保留并因来源变化取消；新期限 warning220 待处理且只有一条 Activity；真实 Cron 后未重复生成提醒或外发通知 | [补充协议历史](evidence/cc09/hvr06-supplement-change-history-20261223.png)、[重算后的预警](evidence/cc09/hvr06-warning-period-recalculated-full-20261223.png)、[工作台刷新](evidence/cc09/hvr-workbench-after-period-change-20261223.png)、[临近到期列表](evidence/cc09/hvr06-after-period-change-expiring-list-empty-20261223.png) | PARTIAL |
| HVR-07 TEST 仓库租赁 | 模拟 PDF / AI03 租赁 | 真实 Cron 自动到期、续约候选确认及单独恢复有效已完成；合同通知期限、系统期限提醒和续约候选分别留档 | warning 211–214、候选36、三维状态、原始/当前期限及自动到期审计已核验 | [续约历史](evidence/cc09/hvr07-renewal-history-20261223.png)、[预警事项](evidence/cc09/hvr07-warning-items-20261223.png) | PARTIAL |
| HVR-08 TEST 设备采购 | 模拟 PDF / AI04 采购 | 登记、未签署及作废操作已完成 | ORM 为 `unsigned / voided / not_started`；待签署与作废工作台分组可重叠 | [工作台截图](evidence/cc09/hvr-dashboard-current-20261223.png) | PARTIAL |
| HVR-09 TEST 仓储责任保险 | 模拟 PDF / AI05 保险 | 未执行 | 未执行 | 待采集 | NOT RUN |
| HVR-10 TEST 保密协议 | 模拟 PDF + 历史 Excel / AI06 保密及其他 | 未执行 | 未执行 | 待采集 | NOT RUN |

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
- **OnlyOffice 与附件卡片菜单可见性：** 早期合同文件表单点击 Preview PDF 后，Document Server 返回 `Error: Download failed.`，错误截图留档。用户于2026-12-24 明确本次以合同主页附件卡片显示 OnlyOffice 图标和原生下载入口为验收，实际预览延期且不阻断；不配置或改动 Nginx、域名、ngrok、Odoo URL、Document Server 或 JWT。CC-04 已通过的预览证据继续有效。负责人反馈初版看不到`⋮`，已在`1a62ca7`将菜单移至原生下载入口旁；重载页面后普通附件上可见三点、菜单项为`Change Document Type`，Signed Original没有分类操作菜单。截图见下方。关联只读用户的浏览器权限验收仍未完成。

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

当前远程隔离 HVR 实例运行版为 `18.0+e`，且目标库中 `web_enterprise` 已安装，因此它不能充当独立 Odoo 18 CE 验收环境。独立 Community `18.0` 验证库在`f2c2cbb`上清洁安装、升级并完成71项回归；CE普通用户浏览器smoke尚待完成。附件菜单修正`1a62ca7`目前只部署至EE HVR，尚未在CE验证。EE HVR只计作业务流程/集成证据；保留HVR库和记录，不卸载Enterprise、不删除或重建数据库。继续完成计划样本，UI操作以内置浏览器执行，ORM只读核验。

AI 为辅助功能：普通合同负责人的候选确认及持久化核验已完成；其他 Skill 只做必要可用性验证，不重复调用 Provider、不评价提取准确率、不优化 Prompt。优先补齐生命周期、真实 Cron、内部通知/逾期处理闭环、手工风险及九卡片联动。HVR 完成后保留十份合同和业务历史供业务用户 UAT。

## 3. 业务用户 UAT 状态

`PENDING`。Codex 未替业务用户签署验收；待技术验收通过并交付 UAT 包后，由业务用户独立执行与签署。
