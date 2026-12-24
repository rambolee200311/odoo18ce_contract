# CC-09 实施记录（IHR）v1.0

| 项目 | 内容 |
|---|---|
| CC | CC-09 最终集成及 HVR/UAT |
| 状态 | `IN PROGRESS`：远程 EE HVR 部分完成；独立 Odoo 18 CE 安装、升级及71项回归通过，浏览器 smoke 待完成 |
| 工作包 | [CC-09 v1.0](BeeSmart_3PL_Contract_Management_CC-09_v1.0.md) |
| ATR | [CC-09 ATR v1.0](BeeSmart_3PL_Contract_Management_CC-09_ATR_v1.0.md) |
| 本地目标库 | `odoo18ce_contract` |
| 远程目标 | SSH `ubuntu@3.79.7.8`；隔离数据库 `odoo18ce_cc09_hvr_20261223` |
| 代码版本 | EE HVR 当前为 `1a62ca7`（上一 HVR 版本 `a38f265`）；独立 CE 使用 Git `main` commit `f2c2cbb` |

## 1. 实施过程

### 1.1 CC-09 v1.0 冻结

- 按用户评审通过的修改冻结工作包 v1.0，并更新实施计划 v1.7：远程 CE 清洁安装/基础兼容性在 HVR 前；本地历史数据在原库归档；远程新库按固定主数据基线初始化且不迁移本地 ID；十份合同覆盖六类 AI Skill；技术 CC 关闭与业务 UAT 分离；HVR 数据保留供业务用户 UAT。
- 未增加 CC、持久业务模型或第一期范围；未实施 Dashboard Builder/第二期功能。

### 1.2 远程 SSH 尝试

- 先用 `ssh -G -o BatchMode=yes -o ConnectTimeout=8 3.79.7.8` 只读解析 SSH 配置：目标用户 `lijianqiang`、主机 `3.79.7.8`、端口22。仅发现常规 identity file 路径，无密钥内容被读取或输出。
- 只读系统核验命令执行失败，原始返回：`lijianqiang@3.79.7.8: Permission denied (publickey).`
- `ssh-add -l` 返回：`Error connecting to agent: Operation not permitted`。未打印或复制私钥；未尝试猜测其他用户账号。
- 未建立远程 shell；未读取、修改、停止或重启远程服务；未部署代码、创建数据库、安装模块或初始化数据。

上述记录为最初接入失败的历史经过。用户随后配置 SSH agent 并确认账号 `ubuntu`，已恢复连接。通过只读进程检查确认隔离 Odoo 进程 PID 588082、Python 3.11、Odoo 入口 `/www/wwwroot/odoo18ce/odoo/odoo-bin`；运行代码目录为 `/home/ubuntu/cc09/releases/a38f265`，HTTP 端口 18069。本轮未读取或输出任何私钥、口令或 Provider 密钥。

### 1.2.0 独立 CE 门禁判定

- 通过目标库 Odoo Shell ORM 读取 `ir.module.module`：`odoo.release.version=18.0+e`，`web_enterprise` 状态为 `installed`。因此当前隔离 HVR 实例是 Odoo 18 Enterprise，不得作为独立 Odoo 18 CE 安装/升级证据。已在该隔离实例完成的浏览器 HVR 作为业务流程/集成证据保留，不冒称 CE HVR。
- 后续需在经核验的干净 Odoo 18 CE 数据库/运行上下文完成安装、升级及核心回归；保留当前 `odoo18ce_cc09_hvr_20261223` 和其 HVR 业务历史供既定测试/UAT 使用，不卸载 Enterprise 模块、不删除/重建当前库。

### 1.2.1 远程 Odoo Shell 及模块路径核验

- 目标数据库先由配置/现有隔离部署信息确认为 `odoo18ce_cc09_hvr_20261223`。首次 Odoo Shell 调用缺少运行实例的自定义 Addons Path，能读 `ir.cron`，但合同模型未加载而返回 `KeyError: 'wd.contract'`；事务未写入。随后从活动 Odoo 进程的安全启动参数读取实际 addons path，以完全一致的 path 重跑 Odoo Shell，ORM 成功访问合同、预警、风险及 Cron 模型。
- 全程只使用 `odoo-bin shell` 和 Odoo ORM；没有使用 SQL、psql、直接连接或 `env.cr.execute()`。只读 Shell 调用均在最后执行 `env.cr.rollback()`。

### 1.2.2 生命周期与风险补充 HVR

- 使用内置浏览器以普通合同负责人账号创建并正式登记测试合同 ID 320。该记录一开始标为 `HVR-04 — TEST Early Termination Scenario`，为避免与计划真实样本 HVR-04「肆海八荒」编号混淆，随后通过 UI 改名为 `CC09-TEST-TERM — Simulated Early Termination`；其合同编号为 CT20261200325。合同字段明确标识仅为模拟测试，没有真实签章、法律事件或外部通信。
- 通过 UI 的生命周期操作分别把签署状态置为 Signed、有效状态置为 Valid、履约状态保留 Not Started，再通过“Record Early Termination”填写 2026-12-23 日期和 `TEST ONLY` 原因。UI 的历史/chatter 显示状态变更及提前终止事件。随后通过普通 UI 手工登记高等级风险 ID 32，目标日 2026-12-22，由当前测试合同负责人负责。
- UI 返回工作台：Performance Risks 卡为1，点击卡片进入的列表为1条 CT20261200325；近期事项显示同一合同 Performance Risk，Overdue · 1 day。九卡片为：全部6、有效2、临近到期1、已到期0、待签署1、已作废1、待续约确认0、逾期事项0、履约风险1。卡片可重叠，逾期人工风险不被计入普通 warning 逾期卡。截图保存于 `docs/technical/evidence/cc09/hvr-dashboard-current-20261223.png` 与 `hvr-performance-risk-list-20261223.png`。
- 只读 ORM 确认合同 320 的三个状态为 Signed / Terminated / Not Started，实际终止日 2026-12-23。系统到期 warning ID 215 为 `cancelled`；独立人工风险 ID 32 仍为 `pending/open/overdue`。归档补充事项仍为待处理；本轮未上传假造的签署附件。

### 1.2.3 真实后台 Cron 及 warning 幂等

- 只读 ORM 核实真实运行的 Cron ID 19 `Contracts: Mark verified expired agreements`、ID 20 `Contracts: Process internal warning items` 均 `active=True`，周期 1 分钟；二者均由 `ir.cron.user_id` ID 6 `wd_contract_lifecycle_service` 执行。该账号不是超级用户、是内部用户，允许公司 ID 2/3/4，并具有 `Technical / Contract Lifecycle Service`、Internal User 及多公司等组。测试合同所属公司 ID 3 在该范围内。
- 两次独立只读快照中 `lastcall` 从 2026-12-23 06:34:07 UTC 先更新到 06:35:07、再更新到 06:38:07；`nextcall` 连续推进。浏览器端 HVR-07 先前也观察到实际自动到期及系统 chatter；这不是 Shell 直接调用，也未使用 `method_direct_trigger()`。
- Cron 运行及随后 ORM 核验确认 HVR-06 合同317只有 warning210一条、Activity436一条，提前提醒时间为2026-12-23 04:02:22 UTC；renewal 318 新周期只有warning214/Activity441各一条。补充终止合同320的warning215取消，独立人工风险32仍为pending/overdue。当前 ORM overdue 筛选数为 pending warnings 0、open risks 1。目标 Cron 最近快照 `lastcall=2026-12-23 07:08:11 UTC`、`nextcall=07:09:04 UTC`，身份仍为服务用户6（非超级用户，公司[2,3,4]）。
- ORM 只读追溯 HVR-07 自动到期 chatter：mail.message ID1374，作者用户7 `Contract Lifecycle Service`，创建用户6 `wd_contract_lifecycle_service`；正文记录已确认主终止日期2026-12-18。候选ID36在2026-12-23 04:26:28 UTC确认后仍保持Expired，至04:27:21 UTC由负责人另行动作恢复Valid；合同不续约通知截止2026-09-19、原到期日2026-12-18、预警提前期30天分别留存。对应 UI 截图 `hvr07-warning-items-20261223.png` 与 `hvr07-renewal-history-20261223.png`。未观察到超级用户作为业务事件作者。

### 1.2.4 独立 Odoo 18 CE 安装、升级及回归

- 为满足 CE 独立验证，保留 EE HVR 实例及数据库原样，另使用服务器现有 Community 源码 `/www/wwwroot/odoo18ce/odoo/odoo-bin` 和 Python `3.11.18` 建立 CE 验证库 `odoo18ce_cc09_ce_20261223`。该库与 HVR 库分离，不迁移本地历史数据库记录 ID。
- CE Addons Path 仅包含 Community core/addons、隔离项目路径 `/home/ubuntu/cc09/ce-addons`；项目路径现指向已推送的 Git main commit `f2c2cbb`。ORM Shell 返回 `odoo.release.version=18.0`，`wd_contract` 和现有 `onlyoffice_odoo` 为 installed，三个核心合同模型加载。`web_enterprise` 不在该 CE Addons Path 中，也未安装。
- 新 CE 数据库按固定测试主数据业务键通过 ORM 初始化；未修改固定基线字段，未复用本地记录 ID，也未导入10份 HVR 合同。
- 首次 CE suite 加载暴露现有 ONLYOFFICE addon 声明的 Python 依赖 `pyjwt` 在 Community venv 缺失；仅在隔离 CE venv 安装与同机现有集成 venv 一致的 `PyJWT 2.15.1`。没有改动 Odoo 源码、EE venv 或其它运行环境。
- 独立 CE 全量命令在 `-u wd_contract --test-enable --test-tags /wd_contract --stop-after-init --workers=0 --max-cron-threads=0` 下完成：71 post-tests，0 failed，0 error，日志 `/tmp/cc09-ce-test6.log`。期间没有真实触发 CE Cron。
- 为消除负向 OnlyOffice 回调单测对外部 JWT secret 的耦合，本地隔离 fixture 提供本测试专属 secret 并 patch 同一校验端。该测试修改提交并推送为 `f2c2cbb`；本地 Docker 和独立 CE 各 71 项均通过。没有修改第三方插件源码或生产密钥。
- CE 普通用户浏览器 smoke、最终提交时重跑回归及 CE 环境专项 HVR 尚未完成，故 CE 证据为部分通过而非最终关闭。

### 1.2.5 真实调度隔离、重复执行及外发队列检查

- 在 `odoo18ce_cc09_hvr_20261223` 中 ORM 检查到原有17条 active Cron。正式观察下一调度周期前，通过 Odoo Shell ORM 记录并暂时停用15条非本功能 Cron，只保留合同到期Cron19和预警Cron20 active；没有修改 Docker、服务器配置或其他数据库。
- ORM 计数确认 mail.mail 的 `outgoing=0`、`exception=0`；sms.sms 的 `outgoing=0`、`error=0`；snailmail.letter 的待发送记录为0。只读检查未读取邮件正文或联系方式；整个 CC-09 没有发送外部邮件/短信/信件。
- 两条目标 Cron 每分钟真实调度。临时隔离后，`lastcall` 从07:29:14 UTC推进到07:30:14 UTC，`nextcall` 推进到07:31:04。ORM 再核对 warning210（合同317）与warning214（合同318）各只有一条记录及一条负责人 Activity；warning215（终止合同320）仍为cancelled、无Activity。`pending overdue warning=0`、`open overdue risk=1`。
- 随后按原 snapshot 将 ID `[1,2,3,4,5,7,8,9,10,11,12,13,14,15,16]` 的 active 状态全部恢复为True。最终 active Cron 数恢复17，Cron19/20保持active。服务器现有 Odoo/Agent 其它任务和外部实例未被修改。

### 1.2.6 HVR-03 DUNEXT 日期、通知及逾期处理闭环

- 普通合同负责人通过内置浏览器创建并登记合同321（CT20261200326，BeeSmart Logistics B.V.，EUR）。合同原始起止日和主结束日为2025-10-28至2026-10-27，续约方式为自动延长一年；续约通知条款记录为“任一方提前60天通知”，合同约定通知截止日为2026-08-28。系统预警提前期另设30天，两个时间概念独立保存。
- 合同三维业务状态分别显示 `Unsigned / Needs Verification / Not Started`；签署日期、生效日期留空。负责人从普通 UI 发起续约候选生成，创建候选ID37：源周期结束日2026-10-27，候选开始/结束日2026-10-28/2027-10-27；候选状态为`candidate`，`source_start_date=False`。候选确认未执行，合同主结束日仍为2026-10-27、三个状态未变化。系统同时创建候选确认warning217，期限为2026-12-30。来源 PDF 第16页第6条支撑期限、自动延长及60天通知信息。第1页日期栏仅见不完整日期`2026/9`，第17页第11条写明`2026-09-04`，晚于条款所载合同起始日；负责人通过普通 UI 修正摘要及内部备注，明确签署/生效信息需业务核实。没有将原文差异描述为已确认法律冲突。
- 真实预警 Cron 为到期已过的 warning216（`Contractual Non-Renewal Notice Deadline`，handling deadline 2026-08-28）写入截止提醒时间，浏览器显示本地时间2026-12-23 15:37:15。负责人9随后在真实 UI 填写 Handling Result=`Action Taken` 和测试备注，并将该事项标记 Handled。界面记录处理时间15:41:24；只读 ORM 确认模型状态`done`、`is_overdue=False`、处理人9、UTC处理时间2026-12-23 07:41:24、pending overdue warning计数0、该 warning 未完成 Activity 数0。
- 工作台真实 UI 在处理前 Overdue Items 卡为1，处理后为0；第九张履约风险卡仍为1，Recent Items 仍显示合同320的逾期人工风险，说明 warning 的办结不关闭人工风险。无邮件、短信或纸件发送。
- 生成候选37后，真实 UI 工作台的 `Renewal Confirmation Due` 卡显示1；点击卡片进入的 List View 只含合同321一条，点击返回后仍显示卡片1。Recent Items 同时显示合同321的续约候选提醒（2026-12-30，距离7日）和合同320的逾期履约风险。截图：[续约卡列表](evidence/cc09/hvr03-renewal-card-list-20261223.jpg)、[续约待办工作台](evidence/cc09/hvr03-workbench-renewal-due-20261223.jpg)。
- 生成候选后真实 warning Cron 写入 `initial candidate reminder sent at=2026-12-23 15:52:17`（本地 UI 时间）。UI 可见唯一一条待办 Activity；后续再次真实调度并刷新列表，HVR-03 待处理 warning 仍为1，ORM 核对 warning217关联 Activity447仅1条、全库 pending warning总数仍为3。Cron19/20真实 `lastcall` 更新为2026-12-23 07:57:18 UTC，均由服务用户6执行。截图：[候选提醒详情](evidence/cc09/hvr03-renewal-warning-20261223.jpg)、[重复调度后warning列表](evidence/cc09/hvr03-warning-list-after-cron-20261223.jpg)。
- 原 PDF 通过普通合同表单 chatter 上传，形成 `ir.attachment` ID1045。只读 ORM 确认该附件尚未对应 `wd.contract.document` 记录（合同321正式文件记录数0）；自动创建的档案补充活动仍待处理。因此本样本仅通过 chatter 附件验证来源文件上传，CC-04 正式文件模型、版本及附件独立权限仍属未完成验收。
- 证据截图：[`hvr03-warning-handled-detail-20261223.png`](evidence/cc09/hvr03-warning-handled-detail-20261223.png) 展示warning截止日、截止提醒时间和处理详情；[`hvr03-workbench-warning-closed-20261223.png`](evidence/cc09/hvr03-workbench-warning-closed-20261223.png) 展示预警卡归零且近期事项保留逾期履约风险。
- 候选页和续约历史由浏览器真实操作后截图，页面显示 Candidate 状态、候选期间2026-10-28至2027-10-27及尚未按下的 Confirm Renewal 按钮；[续约历史截图](evidence/cc09/hvr03-renewal-candidate-20261223.jpg)。工作台候选卡计数和单记录列表、待办 warning 及真实重复调度后仍只有一条 warning/Activity 也已截图。ORM 只读快照与页面一致。候选确认留给业务人员，不代表真实自动续约，也未改变合同当前周期。
- 为保持操作审计，较早的内部备注版本仍保留在 chatter 历史，包含“暂不计算候选”的临时测试备注；当前内部备注已修正为“候选可生成但未确认，等业务核实”，renewal37与warning217均保持待处理，合同周期/状态未改。

### 1.2.7 HVR-04 真实合同来源副本、独立状态及终止

- 以 `odoo18ce_cc09_hvr_20261223` 为目标数据库、先确认合同记录由普通负责人从 UI 建立。测试合同322（CT20261200327，`HVR-04 — FOREVER INTERNATIONAL Logistics Agreement (test copy)`）仅为真实来源文件的测试副本。PDF 第16页记载自动续约一年及提前60天通知；UI 测试记录明确真实业务事件未核实，后续状态变更均以 `TEST ONLY` 场景执行。
- 普通负责人通过 UI 分别记录 Signed、Valid、Needs Verification 三个独立状态，再以“Record Early Termination”记录日期2026-12-23及 `TEST ONLY` 原因。页面、chatter 与只读 ORM 显示 `Signed / Terminated / Needs Verification`；实际终止日与主合同结束日分开保留。历史模型 `wd.contract.change` ID38 的类型为 termination、事件日2026-12-23，原因留存。
- 终止动作将 warning218（约定不续约通知截止日2027-10-02）及warning219（期限到期日2027-12-01）标记为 `cancelled`，二者均记录系统取消原因 `contract_terminated`，没有待办 Activity。工作台九卡片刷新后为 All 8、Valid 2、Expiring Soon 1、Expired 0、Pending Signature 2、Voided 1、Renewal Confirmation Due 1、Overdue Items 0、Performance Risks 1。点击 Voided 卡只见合同324，不含终止合同322；Expired 卡为空；全部合同列表包含合同322一次，三状态列显示 Signed / Terminated / Needs Verification。截图：[终止状态](evidence/cc09/hvr04-lifecycle-status-redacted-20261223.png)、[工作台](evidence/cc09/hvr04-workbench-post-termination-redacted-20261223.png)、[作废卡列表](evidence/cc09/hvr04-voided-card-list-20261223.png)、[全部合同列表](evidence/cc09/hvr04-all-contract-list-redacted-20261223.png)、[终止审计](evidence/cc09/hvr04-termination-audit-redacted-20261223.png)。
- 普通用户从合同文件档案 UI 新建 `Signed Original` 文件，文件记录ID61、版本1、附件ID1046。附件元数据为 PDF、1,772,080 bytes，ORM 只读取名称、大小和 SHA1。摘要值 `5966c353aebc038262aef4d9a81e2efce8381750` 与测试样本源文件本地摘要一致；未读取或导出附件 payload。随后通过原件 UI 的“Add New Version”创建独立的 TEST ONLY 修订文件记录ID62，类型 Amendment、版本2、上一版本为61。原件界面版本历史显示该子版本；只读 ORM 确认原件字段仍为 `signed_original/version 1`，新附件为 `public=False`、PDF、1,772 bytes。实际 UI 使用新记录流程，没有执行原件原位改写；原件文件字段的写入拒绝仍由自动化测试覆盖。附件内容没有再读出。版本链截图：[Signed Original 与 Amendment（敏感标识已遮挡）](evidence/cc09/hvr04-signed-original-version-chain-redacted-20261223.png)。
- HVR-04 曾在早期表单点击“Preview PDF”并观察到 `Download failed`。2026-12-24 用户将 CC-09 OnlyOffice 验收改为合同主页附件卡片显示现有插件图标及下载入口；不验证实际预览，不改 Nginx、域名、ngrok、Document Server 或 JWT。该历史失败保留为环境观察，不再是本 CC 阻断项；CC-04 已通过的预览证据继续有效。
- 本次没有调用真实 Provider；本次只完成既有普通负责人 AI 候选确认/持久化证据的范围，其他 Skill 不增加轮次或准确性评价。

### 1.2.8 HVR-06 合成合同补充协议、期限变化及提醒重算

- 普通负责人用 lifecycle UI wizard 在合成合同317（CT20261200322，HVR-06）记录 supplement 事件39，日期2026-12-23，说明明确标识为 `TEST ONLY`，用于模拟将当前期限由2027-01-07改至2027-04-30；之后通过普通合同表单编辑 Main End Date 并保存。原始期限2027-01-07未变，当前主结束日为2027-04-30；签署/有效/履约状态仍为 `Signed / Valid / In Progress`。不代表真实补充协议。
- 日期变更后 UI 的 Warning Items 显示原到期warning210仍在历史中且 `Cancelled`，新期限warning220为 `Pending`、截止2027-04-30。只读 Odoo Shell ORM 确认warning210因 `source_changed` 取消，保留已发送提前提醒时间2026-12-23 04:02:22 UTC，待办 Activity 已结束；warning220使用新的 `expiry:2027-04-30` 来源键、提前期30天、无已发送里程碑且仅有一个负责人 Activity。ORM 另从 `mail.tracking.value` 读取到合同负责人9在2026-12-23 08:22:05 UTC将 `main_end_date` 从2027-01-07改为2027-04-30的原值/新值追踪；原始结束日未变化。
- 真实 warning Cron 于2026-12-23 08:23:22 UTC（服务器时间）在改期后运行，ORM 随后只读确认warning220仍为唯一 Pending 到期事项/Activity；因2027-04-30尚未进入30天提醒窗口，没有过早推送。mail outgoing/exception与sms outgoing/error均为0。工作台刷新后显示 Expiring Soon=0；点击该卡片的 List View 为空，All Contracts=8；近期事项仍分别显示合同320逾期履约风险和合同321待确认续约事项。截图：[补充协议向导](evidence/cc09/hvr06-supplement-wizard-20261223.png)、[补充协议历史](evidence/cc09/hvr06-supplement-change-history-20261223.png)、[重算后的提醒](evidence/cc09/hvr06-warning-period-recalculated-full-20261223.png)、[到期卡空列表](evidence/cc09/hvr06-after-period-change-expiring-list-empty-20261223.png)、[刷新工作台](evidence/cc09/hvr-workbench-after-period-change-20261223.png)。

### 1.2.9 合同附件分类菜单可见性修正

- 用户报告卡片右侧看不到 `⋮`。内置浏览器检查发现旧模板把菜单注入 `onlyoffice_odoo` 的覆盖层。修正模板 XPath，使其排除 `Open in ONLYOFFICE` aside，只匹配 Odoo 原生下载 aside；并为下载与操作菜单保留并排空间。
- 修复提交 `1a62ca7` 已推送 GitHub `main`，部署至 `/home/ubuntu/cc09/releases/1a62ca7`，只更新隔离 HVR 实例的 `wd_contract`。Odoo 进程 PID 625477，仅服务 `odoo18ce_cc09_hvr_20261223` / port 18069。HTTP smoke 返回 200。未改 Odoo 配置、网络配置、其它实例或测试数据库目标。
- 模块升级后通过 `--no-http` 运行 `TestContractDocument`：9 tests，0 failed，0 error。日志 `/home/ubuntu/cc09/logs/cc09-document-visibility-test-1a62ca7.log`。重载普通负责人账号页面后，四类文件和图标/下载操作均显示；签署原件不提供 `⋮`，Amendment、Notice、Other 普通文件在下载图标右侧显示可见的 `⋮`。
- 普通负责人通过内置浏览器打开 Amendment 卡片的 `⋮`，菜单出现 `Change Document Type`。同一 HVR-02 之前已完成两文件一次上传、分类移动、自动重新分组、下载和 Chatter 审计。本轮只查看菜单，不再写入分类。
- 截图：[卡片上的可见三点菜单](evidence/cc09/CC09_HVR_Contract_Document_Actions_Visible.jpg)；[已打开的 Change Document Type 菜单](evidence/cc09/CC09_HVR_Contract_Document_Change_Type_Menu.jpg)。OnlyOffice 仅核对图标，不打开实际预览。
- 通过 Browser Plugin 的只读 DOM 检查确认普通下载 aside 实际宽72px、overflow可见，OnlyOffice aside 独立保持50px；页面脚本未用于交互或写入。

### 1.3 本地 Docker 8070 与数据库状态

- 按 `odoo-docker-dev` Skill 和 Docker Odoo Development Guide 核验：Docker context `desktop-linux`，Docker Desktop `running`；Compose Odoo 服务 `bee-smart-ipcc03-l2-odoo-1` 在 `127.0.0.1:8070` 运行。
- 已显式指定 `odoo18ce_contract`，通过 `odoo-bin shell` ORM 只读核验历史测试夹具。未用 SQL/psql/直接连接；读操作结束后 `env.cr.rollback()`。
- 归档前发现本次列入处理的活动合成合同仅为：937、1197、1198、1307、1363。197、222、384、819 均已归档，保持原样。

### 1.4 原库合同 UI 归档与统计隔离

- 使用 Codex 内置浏览器登录本地 8070 的现有 Administrator 会话，切换当前公司上下文至 BeeSmart Logistics B.V.；进入合同 List View，确认 5 条活动夹具后按“全选记录 → 操作 → 归档 → 确认”执行标准可恢复归档。
- 归档对象：合同 ID 937（CC-06 Provider 夹具）、1197、1198、1307、1363（CC-07 并发导入草稿）。未删除合同、附件、用户、批次或审计；未更改固定主数据。
- 归档后 Odoo Shell ORM 只读确认上述五条记录 `active=False`，`registration_state`、合同编号及批次关联保持；合同 `write_date` 更新为归档操作时间。
- ORM 只读确认文件 21/143、AI Run 38/39/46（46 仍为 confirmed）、warning 289（cancelled）及导入批次 25/26/27/28/43/44/53/54 均仍存在。原所有权、状态、关联和批次行历史未通过删除/清空改变。
- 再次经 UI 打开合同工作台，在 BeeSmart Logistics B.V. 上下文观察到九张卡片均为0，近期事项0；截图为 `docs/technical/evidence/cc09/local-workbench-archived.jpg`。

## 2. 数据影响与边界

- 仅在本地 `odoo18ce_contract` 通过正常 UI 归档上述五条用户明确指定的合成历史合同。
- 仅通过 Odoo Shell ORM 读取本地历史文档、AI Run、预警、导入批次和合同归档状态；无其他 ORM 写入。
- 本地固定测试主数据未改变；CC-07 批次及行审计保留。
- 本次附件菜单修复中，EE HVR 仅按已授权范围升级项目模块 `wd_contract` 并重启隔离的18069进程；未改 Odoo/网络配置或其他实例。独立 CE 验证库则按 CC-09 范围安装/升级了 `wd_contract`、补齐隔离 CE venv 的既有插件依赖，并通过 ORM 初始化固定主数据基线；未修改固定基线内容。
- 10 个计划 HVR 样本尚未全部完成；合同负责人主页上的原生附件卡片、OnlyOffice 图标、下载和分类菜单已用真实浏览器验证。关联只读用户的浏览器附件权限、其他 AI Skill 最低限度可用性、CE 普通用户 smoke、Hosted CI、日志安全和真实业务用户 UAT 仍待执行。实际远程 PDF 预览按用户决定延期且不阻断 CC-09；不调整网络配置。

## 3. 当前遗留与状态

**CC-09 = `IN PROGRESS`（尚未关闭）**。远程部分真实 HVR 和独立 CE 安装/升级/71项回归已完成；十个样本、CE 普通用户浏览器 smoke、OnlyOffice/附件权限/日志安全等验收仍未完成。必须继续按冻结 CC-09 交付 ATR、IHR、HVR、CE 验证与 UAT 材料；任何必需项 `BLOCKED` 或 `INCOMPLETE` 时不得标记 PASS。真实业务用户 UAT 仍由业务用户执行和签署。

### 2026-12-24 合同主页附件界面整改

已依据用户截图核对 ONLYOFFICE 插件源码：`onlyoffice_odoo` 扩展 Odoo `mail.AttachmentList`，为支持格式显示插件图标按钮；Odoo 原生卡片提供下载入口。合同主页按分类显示卡片，支持上传、改分类、下载及档案维护列表。2026-12-24 已部署 `1a62ca7` 并用普通负责人内置浏览器核验四分类卡片、图标/下载/可见 `⋮` 和 `Change Document Type` 菜单；截图见上文。签署原件不提供分类菜单。只核对 OnlyOffice 图标，不打开实际预览或改网络配置。关联只读用户的浏览器权限用例仍未完成；附件权限自动化证据保留，因此该子项部分完成、整体 CC-09 仍 `IN PROGRESS`。CC-04 既有 PDF 预览证据保留。
