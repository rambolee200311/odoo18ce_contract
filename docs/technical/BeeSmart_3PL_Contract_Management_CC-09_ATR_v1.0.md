# CC-09 自动化测试报告（ATR）v1.0

| 项目 | 内容 |
|---|---|
| CC | CC-09 最终集成及 HVR/UAT |
| 状态 | `IN PROGRESS`：独立 CE 安装、升级及71项回归通过；完整 HVR、CE 浏览器 smoke 与专项验收待完成 |
| 工作包 | [CC-09 v1.0](BeeSmart_3PL_Contract_Management_CC-09_v1.0.md) |
| 目标远程环境 | SSH `ubuntu@3.79.7.8`；隔离测试库 `odoo18ce_cc09_hvr_20261223`，代码版本 `a38f265` |
| 本地开发/回归环境 | Docker Odoo 8070，数据库 `odoo18ce_contract` |
| 当前 Git main | `1a62ca7`（合同附件操作菜单可见性修复；已推送并部署至隔离 EE HVR 18069。独立 CE 当前验证版本仍为 `f2c2cbb`） |

## 1. 验收摘要

CC-09 尚未通过技术验收。远程 HVR 实例为 Odoo `18.0+e`，且 `web_enterprise` 已安装；该实例只作为业务流程/集成证据，不充当 CE 证据。独立 Odoo CE `18.0` 环境在 `f2c2cbb` 上完成 `wd_contract` 安装、升级及71项自动化回归（0 failed、0 error）；CE 普通用户浏览器 smoke 与结束前最终回归仍待完成。2026-12-24，提交 `1a62ca7` 已升级隔离 EE HVR 18069，合同档案回归9 tests、0 failed、0 error。普通合同负责人浏览器实际看到 OnlyOffice 图标、下载和下载旁可见的分类 `⋮`；展开菜单出现 `Change Document Type`。完整10例、只读角色浏览器权限、日志安全及 Hosted CI 仍未完成。本轮按用户指示不增加 Provider 调用轮次，不评估 AI 准确率。

## 2. 当前环境门禁证据

| 检查项 | 状态 | 实际证据 |
|---|---|---|
| 本地 Docker Desktop/context | PASS | `desktop-linux`；Docker Desktop `running` |
| 本地 Odoo 服务 | PASS | Compose 服务 `bee-smart-ipcc03-l2-odoo-1` 在 `127.0.0.1:8070` 运行 |
| SSH 与隔离部署 | PASS（基础连通） | `ubuntu@3.79.7.8`；隔离运行 PID 588082；本项目 release `a38f265`、HTTP 18069。最初公钥错误已由用户配置 SSH agent 和确认账号后解决 |
| 远程 Odoo 版本/Python/edition | PASS（判定 EE） | 只读 ORM：Odoo `18.0+e`、Python `3.11.18`、`web_enterprise=installed`。这明确阻断其作为独立 CE 证据 |
| 隔离业务 HVR 实例/数据库 | PASS（业务测试用途） | `odoo18ce_cc09_hvr_20261223`、HTTP 18069、release `a38f265`；现有 HVR 记录保留。独立 filestore 边界仍需专项审查 |
| 独立 Odoo 18 CE / clean install / upgrade | PARTIAL PASS | 独立库 `odoo18ce_cc09_ce_20261223`，Community `18.0`、Python 3.11.18；Git main `f2c2cbb` 安装并升级；71 项测试全通过。CE 普通用户浏览器 smoke 待完成，详见 CE Validation |
| 本地历史夹具归档与持久化 | PASS | 5 条合同经真实 Odoo List View 批量归档；指定文档、AI Run、warning、批次仍存在，见 IHR |
| 本地归档统计隔离 | PASS | 合同工作台在 BeeSmart Logistics 公司上下文显示九卡片计数均为0、近期事项0；截图已存入 `evidence/cc09/local-workbench-archived.jpg` |
| CC-01–CC-08 自动回归 | PARTIAL PASS | 独立 CE 上合同模块 suite 71 项通过；不含历史组件测试记录。各 CC 原独立 ATR 继续作为各自证据 |
| 10份合同 HVR | PARTIAL | HVR-01 普通负责人候选确认持久化；HVR-03 状态、续约候选及通知截止处理；HVR-04 真实来源测试副本的三维状态、模拟终止、原件/修订版本链及终止预警取消；HVR-06 真实 Cron、风险处理、TEST ONLY 补充协议/周期变更、旧提醒保留取消及新提醒单条重算；HVR-07 到期/续约确认/独立恢复；HVR-08 作废；另有风险逾期与工作台筛选跳转证据。HVR-02、HVR-05、HVR-09、HVR-10 尚未执行完整场景。HVR-03 正式 `wd.contract.document` 记录尚缺，日期事实留待业务核实 |
| AI 基本可用性 | PASS / 本轮不重复调用 | 普通负责人候选确认及持久化在前一轮已核验；本轮 Provider 调用 0 次，未评准确率或调 Prompt |
| 真实 Cron / warning 幂等 | PARTIAL PASS | Cron19/20真实 scheduler 推进；曾将15条无关Cron暂时停用仅保留目标任务，之后按快照全部恢复。warning210/214各有1个负责人Activity；HVR-03 warning216 截止提醒由负责人在 UI 办结；候选 warning217 重跑后仍为单条 warning/Activity447；HVR-04 终止 warning218/219取消但风险规则独立；HVR-06 期限改至2027-04-30后warning210以 `source_changed` 取消，warning220保持一条待办/Activity，真实Cron重跑未重复生成或提前投递。外发邮件/SMS/snailmail队列为0。其它漏跑补算和失败重试场景仍待补充 |
| 工作台核心联动 | PARTIAL PASS | 九卡片与对应列表一致；风险卡列表1条、Overdue Items为0但近期事项显示逾期风险。HVR-03 候选生成后 Renewal Confirmation Due=1、点击列表仅合同321一条，近期事项显示7天候选提醒和逾期风险。BeeSmart公司筛选后总合同/有效/临近到期均为1，点击临近到期列出合同317，返回保留筛选，Clear Filters恢复全部6条 |
| OnlyOffice 附件卡片 / 附件权限 / 日志安全 / Hosted CI | PARTIAL / INCOMPLETE | HVR-02 普通负责人主页已真实展示4分类及附件卡片、OnlyOffice图标、下载、可见 `⋮` 和 `Change Document Type` 菜单；此前已有上传、分类变更、重分组、下载及ORM持久化证据。OnlyOffice实际预览延期且不阻断。只读相关人浏览器角色场景、日志安全及Hosted CI仍待验收 |
| 独立 Odoo 18 CE 验证 | PARTIAL PASS | 独立 CE 安装、升级及71项回归通过；CE 浏览器 smoke 尚未执行 |

## 3. 自动化/组件测试记录

本报告版本记录当前 CC-09 实际执行：

- 本轮新增业务自动化测试：**0 项**。修复了一个 ONLYOFFICE 负向回调测试 fixture 对真实 JWT secret 的不必要依赖，并在本地及独立 CE 重跑既有 71 项 suite，均为 0 failed、0 error。主要 HVR 精力仍用于真实浏览器生命周期与真实 Cron 观察；Shell 仅用 ORM 核验持久记录。
- CC-01–CC-08 历史回归证据按各 CC ATR 引用，不重复执行，也不将历史回归表示为本次 CC-09 回归。
- 既有 CC-08 ATR 记录本地 Odoo 环境 69 项 Python 回归及 1 项 HOOT 通过；测试只作为历史开发证据，不能替代本轮独立 CE 测试。
- 首次远程只读 Shell 缺少部署实际使用的 Addons Path，读取 `ir.cron` 后访问 `wd.contract` 返回 `KeyError`；确认实际 path 后重跑成功。无数据库写入。
- 独立 CE 首次测试因 ONLYOFFICE 插件已声明的 `pyjwt` 依赖未安装而未能加载 registry；仅在隔离 CE 虚拟环境补装 PyJWT 2.15.1 后，基于 main `f2c2cbb` 的71项回归通过。修复详情及日志路径见 CE Validation。

## 4. 退出结论

CC-09 当前为 `IN PROGRESS`，不得标记 `PASS` 或关闭。仍需完成10个计划 HVR 样本及测试数据准备、CE 普通用户浏览器 smoke/结束前回归、真实 Cron 闭环专项、OnlyOffice/附件权限/日志安全/Hosted CI、缺陷回归和 UAT 材料。AI 仅进行最低限度可用性与权限检查，不追加 Provider 次数、不设置提取准确率指标。业务用户 UAT 仍由业务用户独立执行并签署。

### 2026-12-24 界面验收口径补充

用户以提供的 Chatter 附件截图作为 OnlyOffice 组件界面基准，并要求合同主页按分类文件夹/附件卡片呈现。复用 Odoo `mail.AttachmentList` 及现有插件扩展，合同主页直接上传、浏览、打开档案列表；文件 Form 用于分类/版本/档案维护。卡片应显示原生文件类型、名称、OnlyOffice 图标和下载入口。实际预览、Nginx/域名/ngrok/Document Server 配置均不在 CC-09 验收范围，CC-04 已通过的预览证据保留。当前实现/远程浏览器验收尚待部署并完成，故本子项为 `INCOMPLETE`，不再因预览网络失败标记 `BLOCKED`。

业务用户 UAT 尚未开始；技术验收与 UAT 签署保持独立。

### 2026-12-24 分类操作菜单可见性修正

| 用例 | 实际执行 | 结果 | 证据 |
|---|---|---|---|
| HVR-02 合同附件操作入口 | 普通负责人打开合同 CT20261200328，查看 Signed Original、Amendment、Notice、Other 4组。`⋮` 位于普通附件卡片 Download 图标旁；签署原件无分类菜单。点击 Amendment 的三点菜单。 | 浏览器显示 `Change Document Type`，不再被 OnlyOffice 图标覆盖层遮住。OnlyOffice Widget 和下载按钮仍同时显示。此前完成的分类移动/Chatter审计不重复写入。 | [卡片菜单位置](evidence/cc09/CC09_HVR_Contract_Document_Actions_Visible.jpg)、[菜单项](evidence/cc09/CC09_HVR_Contract_Document_Change_Type_Menu.jpg) |
| 模块升级和回归 | commit `1a62ca7`，隔离数据库 `odoo18ce_cc09_hvr_20261223`，`TestContractDocument`。 | 9 tests，0 failed，0 error。独立CE 尚未部署本修复，沿用既有71项回归版本 `f2c2cbb`，不把它表述为本提交的CE验收。 | `/home/ubuntu/cc09/logs/cc09-document-visibility-test-1a62ca7.log` |

CC-09 仍为 `IN PROGRESS`；本附件入口子项完成负责人角色浏览器可见性验收。关联只读用户浏览器验证与其他 CC-09 门禁仍待完成。
