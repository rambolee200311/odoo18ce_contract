# BeeSmart 3PL 合同管理 — CC-09 自动化测试报告（ATR）v1.1

| 项目 | 结果 |
|---|---|
| 状态 | **技术验收 PASS；CC-09 技术交付关闭** |
| 日期 | 2026-12-24 |
| 代码 | Git `main`，commit `0db0320` |
| 模块 | `wd_contract` 18.0.7.0.12 |
| 本地回归 | Docker 8070 / `odoo18ce_contract` |
| 隔离 HVR | Odoo 18 EE / `odoo18ce_cc09_hvr_20261223` / HTTP 18069 |
| 独立 CE | Odoo 18 CE / `odoo18ce_cc09_ce_20261223` / HTTP 18070 |
| 详细 HVR | [HVR Report v1.1](BeeSmart_3PL_Contract_Management_CC-09_HVR_Report_v1.1.md) |
| 实施记录 | [IHR v1.1](BeeSmart_3PL_Contract_Management_CC-09_IHR_v1.1.md) |

## 1. 自动化与组件回归

三个环境均在同一提交 `0db0320` 上运行 `/wd_contract` 全量测试；包括 CC-01 至 CC-08 回归及 CC-09 新增用例。

| 环境 | 结果 | 日志/执行证据 |
|---|---|---|
| 本地 Docker `odoo18ce_contract` | **79 post-tests；0 failed；0 error** | `/tmp/cc09-local-final-0db0320.log` |
| 隔离 HVR `odoo18ce_cc09_hvr_20261223` | **79 post-tests；0 failed；0 error** | `/home/ubuntu/cc09/logs/cc09-hvr-0db0320-final-test.log` |
| 独立 Odoo 18 CE `odoo18ce_cc09_ce_20261223` | **79 post-tests；0 failed；0 error** | `/home/ubuntu/cc09/logs/cc09-ce-0db0320-final-test.log` |

CE 运行版、截图与安装证据另见 [CC-09 CE Validation v1.1](BeeSmart_3PL_Contract_Management_CC-09_CE_Validation_v1.1.md)。

命令均对目标库显式执行 `-u wd_contract --test-enable --test-tags=/wd_contract --stop-after-init --workers=0 --max-cron-threads=0`。本地运行前依项目 Odoo Docker Skill 暂停共享 8070 实例，完成后恢复；最终 Compose 状态为 `Up`，绑定 `127.0.0.1:8070`。HVR/CE 运行版本保持隔离，不操作数据库引擎或使用 SQL。

关键自动化覆盖：`test_warning_cron_catches_up_after_missed_due_day_without_duplicate_delivery` 验证漏跑补算及重跑幂等；`test_failed_inbox_delivery_rolls_back_milestone_and_can_retry` 验证内部通知失败回滚里程碑、重试后成功；并发预警去重、ACL/Record Rules、状态/续约、归档、合同档案完整性及 OnlyOffice 负向回调测试均包含在同一套件。

## 2. CC-09 专项结果

| 验收域 | 结果 | 实际证据 |
|---|---|---|
| 十份 HVR 样本 | **PASS** | 10 份样本均有实际合同流程、截图与 ORM 持久化复核；逐份结果见 HVR Report v1.1。无法从原文确定的日期/条款保持待核实，不以猜测填值。 |
| 合同生命周期、续约、终止、作废 | **PASS** | 三维状态独立；真实 Cron 自动到期；U-24 下候选不阻止到期、确认续约仍保持 Expired、授权用户随后单独恢复 Valid；终止与作废独立，历史保留。 |
| 预警与风险 | **PASS** | 真实后台调度、通知截止日与预警提前期分离、候选提醒幂等、期限变更重算、处理闭环；风险人工登记/解决/逾期独立于合同状态和 warning。自动化另覆盖漏跑补算与通知失败重试。 |
| 九卡片工作台 | **PASS** | 卡片与列表使用相同查询口径；公司筛选、返回保留筛选、清除筛选、合同去重、近期事项和权限边界已由真实浏览器验证。 |
| 多角色与公司权限 | **PASS** | 合同管理员、负责人、显式共享只读、同公司无权、跨公司无权及共享撤销后重新请求均由真实浏览器验证；相关人只读并集与共享撤销审计保持。 |
| 合同附件、版本和 OnlyOffice Widget | **PASS（本次范围）** | 合同主页可上传并按类型分组；附件卡片显示原生类型、文件名、OnlyOffice Widget 和下载入口；分类变更、自动重分组、签署原件保护、版本链及附件读取权限已验证。实际在线预览按本次确认的口径不验、不调整网络配置；CC-04 预览证据继续有效。 |
| HVR-05 大文件下载 | **PASS（服务端响应）** | 普通负责人真实点击合同主页 Download；附件元数据为 13,979,379 bytes；隔离 Odoo access log 对 `/web/content/1169` 记录 GET `200`（历史两次请求均为200）。服务日志将流式响应长度记为 `-`，Browser 插件没有提供保存事件/字节回调；该限制在报告中保留，不把它误写为逐字节客户端校验。 |
| 原生历史 Excel 导入 | **PASS** | Odoo `base_import` 首轮失败行在原批次修正重试成功；已成功行去重跳过，未知币种留空并保留原值/复核说明；归档恢复不删除历史。 |
| AI / Hosted CI | **PASS（复用既有证据）** | 复用 [CC-06 ATR v1.1](BeeSmart_3PL_Contract_Management_CC-06_ATR_v1.1.md) 的真实 Provider、Hosted Code Interpreter、工具限制、用户确认及 Usage Ledger 证据；本轮 Provider 调用 0 次，不做准确率优化。六类已发布 Skill 的分类映射及可用状态以 Odoo ORM 核验。Hosted CI 恢复关闭、Local Data Workspace 保持关闭。 |
| 日志安全 | **PASS** | HVR 日志目录权限 `0700`、43个 `.log` 文件均 `0600`；凭证签名扫描命中0。历史短期 OnlyOffice callback token 已脱敏；当前服务使用 `werkzeug:WARNING`，不记 URL query token。 |
| 独立 CE | **PASS** | Odoo `18.0` Community、无 `web_enterprise`、干净数据库安装/升级及79项全量测试；最新 owner 浏览器打开合同表单成功，无合同业务组用户访问相同合同得到 Odoo Access Error。见 [CE screenshots](evidence/cc09/CE_Owner_Contract_Form_0db0320_20261224.png) 与 [拒绝访问](evidence/cc09/CE_NoAccess_Contract_Denied_0db0320_20261224.png)。 |

## 3. 缺陷修复与复测

- `becb87a` 修复档案完整性检查遗漏正式 `wd.contract.document` 的缺陷，并加入回归测试；模块升级至 `18.0.7.0.12`。
- `0db0320` 修正测试夹具不应要求禁用正式生命周期 Cron 的断言；实际 HVR 环境维持目标 Cron 启用。
- 合同负责人上传附件失败的复核结论是浏览器 Odoo 会话已过期（Session expired），不是 ACL/Record Rule 或上传接口权限缺陷。重新登录后以负责人身份通过 UI 上传成功，正式附件记录持久化；没有 `sudo`、放宽 ACL 或改 Record Rule。
- 缺失/占位的隔离 HVR filestore 文件以同库 ORM 附件元数据校验尺寸与 SHA1 后补齐运行 filestore；36/36 项匹配。未修改数据库记录，不访问 PostgreSQL。

## 4. 结论与业务 UAT

CC-09 技术验收的必需项目均有通过证据，正式状态为 **PASS / CLOSED**。OnlyOffice 在线预览不属于本轮门禁；HVR 样本中保留的未确认源日期/续约事实应由业务人员在 UAT 判断，系统没有替业务方编造结论。

真实业务用户 UAT **PENDING**，不由 Codex 代签。10份合同及其历史保留，业务用户指南见 [UAT Guide v1.1](BeeSmart_3PL_Contract_Management_CC-09_UAT_Guide_v1.1.md)。

---

文档结束 — CC-09 ATR v1.1（技术 PASS）
