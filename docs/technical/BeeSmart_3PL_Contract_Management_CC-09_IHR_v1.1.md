# BeeSmart 3PL 合同管理 — CC-09 实施记录（IHR）v1.1

| 项目 | 结果 |
|---|---|
| 状态 | **技术实施完成；CC-09 PASS / CLOSED** |
| 日期 | 2026-12-24 |
| Git `main` | `0db0320` |
| `wd_contract` | `18.0.7.0.12` |
| 目标 | 本地 Docker `odoo18ce_contract`；隔离 HVR `odoo18ce_cc09_hvr_20261223`；隔离 CE `odoo18ce_cc09_ce_20261223` |
| ATR | [CC-09 ATR v1.1](BeeSmart_3PL_Contract_Management_CC-09_ATR_v1.1.md) |
| HVR | [CC-09 HVR Report v1.1](BeeSmart_3PL_Contract_Management_CC-09_HVR_Report_v1.1.md) |

## 1. 实施摘要

CC-09 在冻结的第一期范围内完成最终集成、十个 HVR 样本、缺陷修复、三环境回归及 UAT 交付准备。没有新增持久业务模型，没有实施 Dashboard Builder、第二期模板/Word 编辑/合同生成，也没有修改 Agent 或 OnlyOffice 第三方源码。

源码修改只在本地项目工作树完成，并推送到 Git `main`：

| Commit | 修改 | 验证 |
|---|---|---|
| `becb87a` | 正式登记完整性检查纳入普通用户可读的 `wd.contract.document` 档案记录；补充回归测试；模块版本升至 `18.0.7.0.12` | 本地、HVR、CE 全量测试均包含新回归 |
| `0db0320` | 测试夹具允许 HVR 必须启用的真实生命周期 Cron，不再把环境 Cron 关闭当作前置条件 | 三环境均79项全通过 |

现有合同负责人附件上传异常定位为 Odoo session 已过期。浏览器原请求返回 Session expired；负责人重新登录后，使用正常合同主页 Upload UI 创建正式附件记录成功。未通过 `sudo`、修改用户组、ACL、Record Rules、附件 public 属性或上传接口来绕过权限。之后另修复的是活动/归档档案完整性提醒漏检正式文档记录的独立缺陷。

## 2. 环境与部署

- 本地 Docker 8070 使用已验证的项目 Compose override。全量测试期间先停止共享 Odoo 服务，测试进程结束后恢复；最终容器 `bee-smart-ipcc03-l2-odoo-1` 为 Up，端口映射 `127.0.0.1:8070 -> 8069`。未清理任何现存 orphan 容器或 volume。
- 远程隔离 HVR EE 与独立 CE 均部署 `main` commit `0db0320`；不在服务器上编辑源码。HVR HTTP 18069，CE HTTP 18070；数据库与 filestore 分离，未迁移本地记录 ID。
- CE 以 Odoo Community `18.0`、Python `3.11.18` 运行，独立 addon path 未包含 `web_enterprise`。固定主数据在隔离 CE 通过 ORM 按业务键初始化；本地测试库固定主数据未改。
- 运行模块安装/升级与数据库检查遵守 `AGENTS.md`：数据访问只用 `odoo-bin shell` 和 Odoo ORM。没有使用 psql、psycopg2、直接数据库连接或 `env.cr.execute()`；普通业务路径未用 `sudo`。
- 远程测试环境缺失的36个 filestore 文件，依同库 ORM 的附件大小/SHA1 与可用授权样本核对后复制到该隔离运行实例 filestore；36/36 与数据库附件元数据匹配。无数据库记录更新；不影响其他数据库/实例。

## 3. 测试数据与账号

- 本地 CC 组件历史合同按标准 Odoo UI 归档，保留合同、文档、AI Run、批次和审计。固定测试主数据没有新增、删除或修改。
- 远程测试以既有十个样本为中心。模拟合同及流程均标注 TEST ONLY；未把真实合同不明的期限、KPI、风险事实补造为业务事实。测试记录、文件、版本、生命周期/预警/风险历史保留供用户 UAT。
- 隔离 HVR 中新增的临时角色账号仅用最小合同组与公司范围；CE smoke 仅使用隔离 CE 临时负责人/无权限用户。临时密码由执行者管理，未写入报告、日志或 Git。
- 用户此前授权对隔离目标普通测试账号执行密码重置；没有触碰生产账号、来源数据库用户或其他项目账号。

## 4. 缺陷与专项复测

### 4.1 附件上传及档案完整性

负责人上传失败是登录 session 过期。刷新会话后负责人通过浏览器从合同主页上传，后端创建合同档案；不需权限变更。后续回归定位到 `_get_archive_completeness_missing()` 只检查 chatter/自关联附件，没有检查正式 `wd.contract.document`。`becb87a` 增加当前用户可读的正式档案记录检查，不读取附件二进制、不用超级用户；用例验证无档案时提示缺项，有档案时不误报。HVR-03/05 负责人上传及复读、CE/EE/local suite 均通过。

### 4.2 生命周期、Cron、预警与风险

- HVR 真实后台 Cron 使用配置的 `Contract Lifecycle Service` 非超级用户及公司范围；调度器推进 lastcall，业务消息作者/审计身份一致。到期更改、候选留存、续约确认和独立恢复均由普通 UI 触发并保留历史。
- 真实 Scheduler 观察覆盖到期、到期通知、候选提醒、日期变更后的预警重算、内部 Activity 幂等以及无外部邮件/SMS 投递。相关合同自动提醒和候选处理在之前已 PASS 场景未重复执行。
- 自动化明确覆盖 missed due-day catch-up/re-run 幂等，以及 inbox delivery 失败事务回滚后重试成功。并发重复调用、责任人交接、处理/终止/作废和人工风险不自动关闭等规则在全量 suite 中回归。
- Cron 测试使用隔离 scheduler 参数；目标 HVR 真实服务仍保持正式 Cron active。此前为了隔离真实运行，临时停用的无关 Cron 已按原始状态全部恢复。没有修改现有 Docker/Compose 配置。

### 4.3 文件卡片、下载及权限

- 合同主页附件文件按现有 Document Type 直接分组；空分类不显示；统一 Upload 可批量上传并选择分类；普通附件卡片含文件名/类型、ONLYOFFICE Widget、下载入口和 `⋮` 分类操作。签署原件没有分类菜单，已有 amendment 建立独立版本链。角色/附件权限遵守合同 ACL 与公司规则。
- HVR-05 大文件正式附件元数据为13,979,379字节。普通负责人通过真实合同主页触发 Download；Odoo 运行日志记录 `/web/content/1169` GET HTTP200。Odoo access log 对流式响应长度写 `-`，浏览器接口没有提供本地保存事件与字节完成回调。此处证明实际下载请求到达且文件服务返回成功，不声称获得浏览器保存目录的独立字节校验。HVR-09 合成附件另有真实 browser download event 的通过记录。
- 只验证已安装 OnlyOffice `mail.AttachmentList` 扩展显示 Widget；按用户最新决定不打开预览、不配置/改动 Nginx、域名、ngrok 或 Document Server。CC-04 预览通过证据保留。

### 4.4 日志与 Hosted CI

- 远程隔离 `/home/ubuntu/cc09/logs` 权限为 `0700`，43个日志文件均 `0600`。扫描已脱敏历史日志与最新运行日志，Bearer、API key 形态和 JWT 签名模式命中0；以前遗留的短期 OnlyOffice callback query token 已从报告用日志记录脱敏。
- HVR/CE Odoo 服务使用 `werkzeug:WARNING`，不再记录带 query 的附件/ONLYOFFICE 请求 URL。没有将 Provider Secret 或合同正文写入本报告。
- 真实 Provider 与 Hosted Code Interpreter 运行/工具拦截、Usage Ledger、用户确认和费用未知状态复用已关闭的 [CC-06 ATR/IHR v1.1](BeeSmart_3PL_Contract_Management_CC-06_ATR_v1.1.md)；本轮 Provider 调用0次。目标 HVR `hosted_ci_runtime_enabled` 已恢复关闭，Local Data Workspace 关闭，来源 `odoo18e_llm` 未修改。

## 5. 最终测试、遗留与恢复状态

- Local、HVR EE、独立 CE 各79 tests，均0 failed / 0 error；详见 ATR。独立 CE 使用相同最终提交，普通负责人能读合同表单，无合同业务组用户被 Odoo Access Error 拒绝。
- HVR-01 至 HVR-10 逐项结果和截图列于 HVR Report。来源日期/条款无法确定的字段仍留空/待核实，不阻止功能验收，也不由 Codex代业务用户裁定。
- 本地 Docker Odoo 保持 Up；两个远程隔离 Odoo 服务保持运行以保留 UAT 数据。运行日志安全权限已核对。临时 SSH 转发由 Codex任务结束时关闭；UAT 通过用户受控 SSH 隧道访问隔离服务。
- 技术 CC-09 关闭状态与业务用户 UAT 记录分离。业务用户 UAT 为 `PENDING`，业务签署留空。

---

文档结束 — CC-09 IHR v1.1（技术 PASS）
