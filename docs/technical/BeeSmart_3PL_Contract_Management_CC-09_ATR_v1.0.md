# CC-09 自动化测试报告（ATR）v1.0

| 项目 | 内容 |
|---|---|
| CC | CC-09 最终集成及 HVR/UAT |
| 状态 | `IN PROGRESS`：独立 CE 门禁已 PASS（`a505a76`、78项回归及普通用户浏览器 smoke）；完整 HVR 与专项验收待完成 |
| 工作包 | [CC-09 v1.0](BeeSmart_3PL_Contract_Management_CC-09_v1.0.md) |
| 目标远程环境 | SSH `ubuntu@3.79.7.8`；隔离测试库 `odoo18ce_cc09_hvr_20261223`，当前代码版本 `a505a76` |
| 本地开发/回归环境 | Docker Odoo 8070，数据库 `odoo18ce_contract` |
| 当前 Git main | `a505a76`（原生导入错误行响应修复；已推送并部署至隔离 EE HVR 18069。独立 CE 当前验证版本仍为 `f2c2cbb`） |

## 1. 验收摘要

CC-09 尚未通过技术验收。远程 HVR 实例为 Odoo `18.0+e`，且 `web_enterprise` 已安装；该实例只作为业务流程/集成证据，不充当 CE 证据。独立 Odoo CE `18.0` 环境已在 `a505a76` 上完成升级和78项自动化回归（0 failed、0 error），最新版本普通负责人工作台→列表→合同表单及无权用户拒绝访问的浏览器 smoke 也已通过，CE 门禁为 PASS。2026-12-24，`1a62ca7` 的合同档案回归9项通过，后续 `a505a76` 的本地 Docker `odoo18ce_contract` 回归78项通过并已部署至隔离 EE HVR。负责人浏览器看到 OnlyOffice 图标、下载、可见分类 `⋮` 及 `Change Document Type`；HVR-05 另完成公司管理员可读、共享读者授权/撤销、同公司及跨公司无权用户拒绝访问的浏览器/ORM矩阵。完整10例、HVR-05实际附件下载、日志安全及 Hosted CI 仍未完成。本轮按用户指示不增加 Provider 调用轮次，不评估 AI 准确率。

## 2. 当前环境门禁证据

| 检查项 | 状态 | 实际证据 |
|---|---|---|
| 本地 Docker Desktop/context | PASS | `desktop-linux`；Docker Desktop `running` |
| 本地 Odoo 服务 | PASS | Compose 服务 `bee-smart-ipcc03-l2-odoo-1` 在 `127.0.0.1:8070` 运行 |
| SSH 与隔离部署 | PASS（基础连通） | `ubuntu@3.79.7.8`；当前隔离运行 PID 630769；本项目 release `a505a76`、HTTP 18069。最初公钥错误已由用户配置 SSH agent 和确认账号后解决 |
| 远程 Odoo 版本/Python/edition | PASS（判定 EE） | 只读 ORM：Odoo `18.0+e`、Python `3.11.18`、`web_enterprise=installed`。这明确阻断其作为独立 CE 证据 |
| 隔离业务 HVR 实例/数据库 | PASS（业务测试用途） | `odoo18ce_cc09_hvr_20261223`、HTTP 18069、当前 release `a505a76`；现有 HVR 记录保留。独立 filestore 边界仍需专项审查 |
| 独立 Odoo 18 CE / clean install / upgrade | PASS | 独立库 `odoo18ce_cc09_ce_20261223`，Community `18.0`、Python 3.11.18；初始清洁安装后升级至 `a505a76`；78 项测试全通过。最新版本普通负责人和无权用户浏览器 smoke 均通过，详见 CE Validation |
| 本地历史夹具归档与持久化 | PASS | 5 条合同经真实 Odoo List View 批量归档；指定文档、AI Run、warning、批次仍存在，见 IHR |
| 本地归档统计隔离 | PASS | 合同工作台在 BeeSmart Logistics 公司上下文显示九卡片计数均为0、近期事项0；截图已存入 `evidence/cc09/local-workbench-archived.jpg` |
| CC-01–CC-08 自动回归 | PARTIAL PASS | 独立 CE 上合同模块 suite 71 项通过；不含历史组件测试记录。各 CC 原独立 ATR 继续作为各自证据 |
| 10份合同 HVR | PARTIAL | HVR-01 普通负责人候选确认持久化；HVR-02 原件/模拟修订版本链、分类卡片及 TEST ONLY 货权/操作授权风险闭环；HVR-03 状态、续约候选及通知截止处理；HVR-04 真实来源测试副本的三维状态、模拟终止、原件/修订版本链及终止预警取消；HVR-05 公司管理员/共享读者/同公司未授权/跨公司未授权访问矩阵；HVR-06 真实 Cron、风险处理及期限变更重算；HVR-07 到期/续约确认/独立恢复；HVR-08 作废；HVR-09 合成保险合同注册、角色授权/撤销、附件读取和读者下载；HVR-10 原生导入失败行修正重试、未知币种及归档恢复。HVR-02、05、09、10 仍有各自未完场景；HVR-03 正式 `wd.contract.document` 记录尚缺，日期事实留待业务核实 |
| AI 基本可用性 | PASS / 本轮不重复调用 | 普通负责人候选确认及持久化在前一轮已核验；本轮 Provider 调用 0 次，未评准确率或调 Prompt |
| 真实 Cron / warning 幂等 | PARTIAL PASS | Cron19/20真实 scheduler 推进；曾将15条无关Cron暂时停用仅保留目标任务，之后按快照全部恢复。warning210/214各有1个负责人Activity；HVR-03 warning216 截止提醒由负责人在 UI 办结；候选 warning217 重跑后仍为单条 warning/Activity447；HVR-04 终止 warning218/219取消但风险规则独立；HVR-06 期限改至2027-04-30后warning210以 `source_changed` 取消，warning220保持一条待办/Activity，真实Cron重跑未重复生成或提前投递。外发邮件/SMS/snailmail队列为0。其它漏跑补算和失败重试场景仍待补充 |
| 工作台核心联动 | PARTIAL PASS | 九卡片与对应列表一致；风险卡列表1条、Overdue Items为0但近期事项显示逾期风险。HVR-03 候选生成后 Renewal Confirmation Due=1、点击列表仅合同321一条，近期事项显示7天候选提醒和逾期风险。BeeSmart公司筛选后总合同/有效/临近到期均为1，点击临近到期列出合同317，返回保留筛选，Clear Filters恢复全部6条 |
| OnlyOffice 附件卡片 / 附件权限 / 日志安全 / Hosted CI | PARTIAL / INCOMPLETE | HVR-02 四分类卡片、OnlyOffice/下载、可见分类菜单和签署原件无卡片编辑菜单已由负责人浏览器核验；已存在独立 Amendment 版本，原件保留。HVR-09 注册后合同负责人/管理员可读写；临时共享读者可读两份附件并触发一次真实浏览器下载事件，且没有 Upload；撤销后浏览器 Access Error、ORM 合同/档案 `AccessError`，共享审计保留。HVR-05 同公司/跨公司无权账号在浏览器和 ORM 均被拒绝；三个零字节占位文件没有下载内容，其 13.9MB PDF 下载事件在30秒及再次70秒等待后仍未确认。OnlyOffice 实际预览按用户决定延期且不阻断。日志安全及 Hosted CI 仍待验收 |
| 独立 Odoo 18 CE 验证 | PASS | 独立 CE 清洁安装、升级至 `a505a76`、78项回归、最新版本负责人及无权用户浏览器 smoke 均通过 |

## 3. 自动化/组件测试记录

本报告版本记录当前 CC-09 实际执行：

- 本轮新增业务自动化测试：**0 项**。修复了一个 ONLYOFFICE 负向回调测试 fixture 对真实 JWT secret 的不必要依赖，并在本地及独立 CE 重跑既有 71 项 suite，均为 0 failed、0 error。主要 HVR 精力仍用于真实浏览器生命周期与真实 Cron 观察；Shell 仅用 ORM 核验持久记录。
- CC-01–CC-08 历史回归证据按各 CC ATR 引用，不重复执行，也不将历史回归表示为本次 CC-09 回归。
- 既有 CC-08 ATR 记录本地 Odoo 环境 69 项 Python 回归及 1 项 HOOT 通过；测试只作为历史开发证据，不能替代本轮独立 CE 测试。
- 首次远程只读 Shell 缺少部署实际使用的 Addons Path，读取 `ir.cron` 后访问 `wd.contract` 返回 `KeyError`；确认实际 path 后重跑成功。无数据库写入。
- 独立 CE 首次测试因 ONLYOFFICE 插件已声明的 `pyjwt` 依赖未安装而未能加载 registry；仅在隔离 CE 虚拟环境补装 PyJWT 2.15.1 后，基于 main `f2c2cbb` 的71项回归通过。修复详情及日志路径见 CE Validation。

## 4. 退出结论

CC-09 当前为 `IN PROGRESS`，不得标记 `PASS` 或关闭。独立 CE 门禁已 PASS；仍需完成10个计划 HVR 样本、真实 Cron 闭环专项、附件下载余项、日志安全/Hosted CI、缺陷回归和 UAT 材料。OnlyOffice 实际预览按用户明确决定延期，不作为本次关闭门禁。AI 仅进行最低限度可用性与权限检查，不追加 Provider 次数、不设置提取准确率指标。业务用户 UAT 仍由业务用户独立执行并签署。

### 2026-12-24 增量验收证据

- `a505a76` 的本地 Odoo 18 Docker `odoo18ce_contract` 回归结果：78 post-tests，0 failed，0 error；远程隔离 HVR 服务已从该版本运行。测试日志：`/tmp/cc09_native_import_test.log`。
- HVR-05：普通负责人通过 UI 移除临时读者的额外预警接收关系并保存。ORM 只读核对其不再是警报接收人/合同相关人，所有关系管理共享历史均已撤销；读者以重置后的临时密码成功登录，原合同链接拒绝读取，合同文档 `file_data` 读取亦因 AccessError 拒绝。实际浏览器下载仍未验证。
- HVR-05 角色矩阵：公司管理员170通过浏览器读取合同并看到上传入口；读者171撤权后、同公司无权用户172及跨公司无权用户173通过浏览器访问 HVR-05 均被 Odoo 拒绝。ORM `check_access('read')` 对负责人9和管理员170在 `wd.contract`/`wd.contract.document` 为 ALLOW；对171/172/173均为 `AccessError`。对应截图已保存在 `evidence/cc09/`。
- HVR-10：原生 `base_import` 批次首轮失败1行、成功2行；修正同一批源文件后，失败行在同批次 attempts=2 后成功，既有成功合同未重复创建。最终批次 done、成功3、失败0、跳过2。未知 `ZZZ` 币种保留复核记录且目标币种为空。测试合同经标准归档后恢复，历史记录保留。
- 本增量证据不代表全部 HVR、日志安全、Hosted CI 或 CC-09 关闭；独立 CE 最终回归随后在本报告末尾补齐，CC-09 仍为 `IN PROGRESS`。

### 2026-12-24 界面验收口径补充

用户以提供的 Chatter 附件截图作为 OnlyOffice 组件界面基准，并要求合同主页按分类文件夹/附件卡片呈现。复用 Odoo `mail.AttachmentList` 及现有插件扩展，合同主页直接上传、浏览、打开档案列表；文件 Form 用于分类/版本/档案维护。卡片应显示原生文件类型、名称、OnlyOffice 图标和下载入口。当前实现已在 HVR 部署并由负责人真实浏览器验收；实际预览、Nginx/域名/ngrok/Document Server 配置均不在 CC-09 验收范围，CC-04 已通过的预览证据保留。只读角色读权限撤销已完成，下载功能行为仍未取得确认事件，因此附件子项为 `PARTIAL`。

业务用户 UAT 尚未开始；技术验收与 UAT 签署保持独立。

### 2026-12-24 分类操作菜单可见性修正

| 用例 | 实际执行 | 结果 | 证据 |
|---|---|---|---|
| HVR-02 合同附件操作入口 | 普通负责人打开合同 CT20261200328，查看 Signed Original、Amendment、Notice、Other 4组。`⋮` 位于普通附件卡片 Download 图标旁；签署原件无分类菜单。点击 Amendment 的三点菜单。 | 浏览器显示 `Change Document Type`，不再被 OnlyOffice 图标覆盖层遮住。OnlyOffice Widget 和下载按钮仍同时显示。此前完成的分类移动/Chatter审计不重复写入。 | [卡片菜单位置](evidence/cc09/CC09_HVR_Contract_Document_Actions_Visible.jpg)、[菜单项](evidence/cc09/CC09_HVR_Contract_Document_Change_Type_Menu.jpg) |
| 模块升级和回归 | commit `1a62ca7`，隔离数据库 `odoo18ce_cc09_hvr_20261223`，`TestContractDocument`。 | 9 tests，0 failed，0 error。独立CE 尚未部署本修复，沿用既有71项回归版本 `f2c2cbb`，不把它表述为本提交的CE验收。 | `/home/ubuntu/cc09/logs/cc09-document-visibility-test-1a62ca7.log` |

CC-09 仍为 `IN PROGRESS`；附件入口、HVR-09共享只读和撤权后拒绝访问已有真实浏览器证据。HVR-05大文件下载事件仍待确认；日志安全、Hosted CI和其他HVR门禁仍未完成。独立 CE 最终版本回归已在后续补充通过。

### 2026-12-24 HVR-02 / HVR-09 权限、档案和风险增量证据

- **HVR-02风险闭环：** 在合同323（CT20261200328）测试副本中，由负责人通过普通界面新增 `TEST ONLY — cargo ownership/operational-authority control simulation`，类别 `Goods, Inventory or Operational Authority`、内部等级 High、负责人9、目标日2026-12-31。说明明确这是合成流程夹具，不宣称真实合同或货物发生事故。通过 UI 依次 Start Handling、Mark Resolved；ORM确认风险34最终 `resolved`，责任人9、处理时间及 TEST ONLY resolution note 均留存。合同仍为 Draft；真实日期和条款未补造。
- **HVR-02签署原件：** 合同 Form 直显 Signed Original、Amendment、Notice、Other 四类。签署原件卡片没有 `Document actions` 菜单；原件档案63的 `Add New Version` 只开启新档案表单，负责人未提交该空白草稿并执行 Discard。ORM复核原件63仍是 `signed_original/version 1`，既有模拟 amendment 64仍是独立 `amendment/version 2`，previous link 指向63。
- **HVR-09模拟保险样本：** 根据 CC-09 测试用例限定值建立已登记测试合同353/CT20261200361：World Depot B.V.，对方 `TEST — Insurance Provider`，Insurance分类，2026-11-24至2027-11-24，EUR 18,000，责任限额 EUR 2,000,000；通过 UI 状态操作记录 `Signed / Valid / In Progress`。未添加用例外条款或真实签署。两份Supporting Document PDF由主页 Upload 上传，展示OnlyOffice Widget和下载入口。
- **HVR-09角色矩阵：** owner9及公司管理员170 ORM读写可用；同公司无权限172、跨公司无权限173对合同/档案为 `AccessError`。负责人通过 `Additional Warning Recipients` 暂时授权共享只读171；读者在内置浏览器打开合同，只看到附件与下载控件，无 Upload，下载模拟 Schedule PDF触发浏览器 download event；读者 ORM对合同/档案读可用、写入为 `AccessError`。负责人移除关系后共享记录43/44保留且均有撤销时间；读者重开原合同 URL得到 Access Error，ORM合同/档案读均为 `AccessError`。未改权限组或公司范围。
- **HVR-09预警时间边界：** ORM确认合同353只产生expiry warning221，Pending，due 2027-11-24，advance_days=30；initial/advance/due/follow-up通知时间全为空，当前期限尚远，未提前创建投递。未通过Shell触发Cron，也未将该记录当作到期提醒已发送。
- **HVR-05下载结果：** 真实合同卡片共5份附件，其中三个测试占位档案经 ORM核对 `file_data` 为0字节；对其点击下载没有浏览器下载事件。唯一有内容档案为13,979,379字节；负责人点击其 Download 后，内置浏览器先后等待30秒和70秒，均未捕获完成事件；第二次后页面仍停留合同 Form，下载入口可见。此项仍 `INCOMPLETE`，没有继续重复点击；HVR-09小型模拟 PDF 的下载事件成功，不能替代HVR-05实际文件下载证据。
- **HVR-05日期、人工风险和工作台：** ORM确认签署日2024-10-30来自原文；effective/start/end/renewal-notice均空白，warning_count=0。负责人新增待核实SLA流程 `TEST ONLY` 风险，另有既存人员权限测试风险；描述明确不声称发生实际服务事故。工作台 Performance Risks 卡为2个不同合同，点击后 HVR-05只出现一行；Overdue Items仍为0，12/31/2026的测试风险项列于近期事项。截图：[风险项](evidence/cc09/HVR05_SLA_Risk_Pending_UI_20261224.png)、[风险卡](evidence/cc09/HVR05_Workbench_Risk_Card_20261224.png)、[去重列表](evidence/cc09/HVR05_Workbench_Performance_Risk_List_20261224.png)。
- **AI约束：** 本增量未调用 Provider；HVR-09 AI05 和 HVR-02 AI01其余技能检查待按本轮限制做最低限度可用性验证，不评准确率、不优化Prompt、不重复发起真实调用。

截图证据：[HVR-02合同及风险](evidence/cc09/HVR02_Owner_Documents_and_Risk_20261224.png)、[HVR-02风险处理](evidence/cc09/HVR02_Test_Risk_Resolved_UI_20261224.png)、[HVR-02签署原件详情](evidence/cc09/HVR02_Signed_Original_ReadOnly_Detail_20261224.png)、[HVR-09负责人页面](evidence/cc09/HVR09_Owner_Full_Sample_20261224.png)、[HVR-09共享只读页面](evidence/cc09/HVR09_Shared_ReadOnly_Registered_20261224.png)、[HVR-09撤权后拒绝](evidence/cc09/HVR09_Shared_Reader_Revoked_Browser_Denial_20261224.png)。
