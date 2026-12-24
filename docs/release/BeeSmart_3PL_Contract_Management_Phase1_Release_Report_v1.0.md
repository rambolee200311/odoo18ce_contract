# BeeSmart 3PL 合同管理第一期正式发布报告 v1.0

| 项目 | 内容 |
|---|---|
| 发布状态 | **技术交付完成；业务用户 UAT 待独立执行** |
| 产品发布 | Phase 1 Release 1.0 |
| Odoo 模块 | `wd_contract` 18.0.7.0.12 |
| Odoo 版本 | Odoo 18 Community Edition 兼容；独立 CE 清洁安装及升级验证通过 |
| 最终源码 | Git `main`，commit `0db0320` |
| 发布 Tag | `wd_contract-18.0.7.0.12`，指向 release snapshot commit `d311e64`；模块代码与验收源码 `0db0320` 一致。本次补充为 Tag 之后的文档更新，不移动 Tag。 |
| 正式基线 | [SRS v1.7](../design/BeeSmart_3PL_Contract_Management_SRS_v1.7.md)、[Business Decisions v1.7](../design/BeeSmart_3PL_Contract_Management_Business_Decisions_v1.7.md)、[TDD v1.9](../technical/BeeSmart_3PL_Contract_Management_TDD_v1.9.md) |
| 交付文档入口 | [第一期交付索引](README.md) |

## 1. 发布结论

第一期 CC-00 至 CC-09 的开发者技术验收全部完成，状态为 `PASS / CLOSED`。最终源码在本地开发库、独立 HVR 环境和独立 Odoo 18 CE 环境各完成 79 项 `/wd_contract` 回归测试，均为 0 failed、0 error；十份合同 HVR、真实后台 Cron、权限、附件与导入场景通过。详细证据见 [CC-09 ATR v1.1](../technical/BeeSmart_3PL_Contract_Management_CC-09_ATR_v1.1.md)、[IHR v1.1](../technical/BeeSmart_3PL_Contract_Management_CC-09_IHR_v1.1.md)、[HVR Report v1.1](../technical/BeeSmart_3PL_Contract_Management_CC-09_HVR_Report_v1.1.md) 和 [CE 验证 v1.1](../technical/BeeSmart_3PL_Contract_Management_CC-09_CE_Validation_v1.1.md)。

业务用户 UAT 尚未开始，不由本报告代签。十份 HVR 合同、附件、续约、预警、风险、归档及导入历史保留在独立 UAT 环境中，供业务用户继续体验。用户反馈后按实际缺陷或经业务确认的规则变更处理。

## 2. 第一期范围与交付功能

本期交付范围以 SRS v1.7、Business Decisions v1.7 和 TDD v1.9 为准。

- **合同档案：** 全局唯一合同编号、公司/对方/负责人、EUR 默认并支持多币种、草稿与正式登记约束、归档和恢复、历史记录与审计。
- **人员职责与访问：** 单一合同负责人承担业务写入、续约确认及终止操作；合同 Form 可维护额外预警接收人；风险责任人由各合同风险记录中的主/额外责任人汇总，负责人作为默认风险责任人。合同相关人是两类职责人员的去重并集。添加预警接收人或风险记录责任人会自动同步公司范围内合同及附件的只读授权；独立共享不受影响；相关人不能因此编辑合同、确认续约、终止或修改风险。
- **三个独立状态：** 签署、有效、履约状态分别维护；到期、终止、作废语义独立。系统按已核实的主终止日自动到期；未确认续约候选不阻止到期，候选保留；确认候选不自动恢复有效，授权用户须另行操作。
- **期限与续约：** 原始期限、当前周期、可编辑续约候选、负责人确认、补充协议期限变更及历史追溯。合同约定的不续约通知截止日与系统预警提前期分别管理。
- **预警与履约风险：** 默认提前 30 个日历日，可按分类或合同覆盖；内部事项通知、截止日、逾期、幂等、补算与处理记录。履约风险仅由业务人员登记、评估、跟踪和关闭；到期、终止、作废或归档不会自动关闭风险。
- **合同附件：** 使用 `wd.contract.document` 和 Odoo 附件，支持分类、上传/下载、版本历史、签署原件只读及权限隔离。合同主页按现有 Document Type 直接分组显示非空分类；统一窗口支持多文件上传并默认 Other。卡片复用 Odoo 原生附件组件和 OnlyOffice Widget。授权负责人/管理员可从卡片菜单更改普通文件分类，变更留在 Chatter，不重传、不改文件、不新增版本；相关人只读。
- **AI 辅助提取：** 复用现有 BeeSmart Agent、Provider 与 Business Skill。系统展示当前值和候选值；用户可修改、补充、选择覆盖并确认后才写入。AI 内容仅供辅助阅读与填写，不是法律解释或业务决策依据。本期不设专项准确率门槛。
- **历史导入：** 复用 Odoo 原生 `base_import` 预览和映射，以批次留存文件与行结果；修复失败行后在原批次重试，成功行不重复创建，未知币种不套用 EUR。
- **固定九卡片工作台：** 模块默认首页，卡片计数与列表共用查询口径，支持公司/分类/负责人/日期筛选、近期事项、列表跳转和筛选恢复。无个性化布局。
- **国际化：** 英文为基准语言，模块提供简体中文 `zh_CN` 和荷兰语 `nl_NL` 翻译。

## 3. 实施与验收结果

| 验收项 | 结果 | 证据 |
|---|---|---|
| CC-00 至 CC-09 | 技术验收全部 PASS / CLOSED | 各 CC 工作包、ATR/IHR；汇总见 CC-09 ATR/IHR |
| 自动化回归 | 本地、HVR、独立 CE 各 79 项；0 failed / 0 error | [ATR v1.1](../technical/BeeSmart_3PL_Contract_Management_CC-09_ATR_v1.1.md) |
| 十份合同 HVR | 10/10 PASS，含真实/模拟合同及 Excel 导入；不确定事实保留待核实 | [HVR Report v1.1](../technical/BeeSmart_3PL_Contract_Management_CC-09_HVR_Report_v1.1.md) 与 [截图/样本证据](../technical/evidence/cc09/) |
| 生命周期与 Cron | 自动到期、续约候选、人工恢复、通知期限分离、预警闭环和真实非超级用户 Cron 通过 | CC-09 HVR / ATR |
| 权限 | 管理员、负责人、共享只读、同公司未授权、跨公司未授权及撤权路径通过 | CC-09 HVR / CE |
| 附件界面 | 分组、多文件上传、改分类、Chatter 留痕、签署原件保护、OnlyOffice Widget 及下载通过 | CC-09 HVR；[附件主页截图](../technical/evidence/cc09/HVR09_Owner_Full_Sample_20261224.png) |
| OnlyOffice 预览 | CC-04 已有预览验收证据；CC-09 按范围只检查 Widget/下载，不重验远程预览 | CC-04 ATR/IHR 与 CC-09 报告 |
| Odoo 18 CE | 独立 CE 清洁安装、模块升级、79 项回归及普通用户/无权限用户浏览器 smoke 通过 | [CE 验证 v1.1](../technical/BeeSmart_3PL_Contract_Management_CC-09_CE_Validation_v1.1.md) |
| AI | 复用 CC-06 真实 Provider/Hosted CI/用户确认/审计证据；CC-09 无额外 Provider 调用 | CC-06 ATR/IHR v1.1、CC-09 ATR |
| 导入交付模板 | 发布模块字段对应 24/24；Odoo 原生 XLSX 解析及 dry-run 无错误，事务回滚且没有持久化新合同/批次 | [导入指南 §10](BeeSmart_Contract_Import_Guide_v1.0.md#10-发布版本模板验证记录) |

最终验证代码在 `0db0320`。最终 HVR 数据库：`odoo18ce_cc09_hvr_20261223`；独立 CE 验证库：`odoo18ce_cc09_ce_20261223`。HVR 库是本次业务 UAT 样本库，CE 库仅用于干净安装及兼容性 smoke，不含十份 UAT 样本。

### UAT 访问入口

UAT 样本库位于 SSH 主机 `3.79.7.8` 上的隔离 Odoo 18 EE 服务，监听远端 loopback 端口 `18069`。在已配置 SSH 访问权限的电脑上建立本地转发：

```sh
ssh -N -L 18069:127.0.0.1:18069 ubuntu@3.79.7.8
```

保持该命令运行后，用浏览器访问：

```text
http://127.0.0.1:18069/web/login?db=odoo18ce_cc09_hvr_20261223
```

UAT 用户名、登录凭据及账号分配由环境管理员经受控渠道提供；本仓库和发布文档不保存密码、私钥、Provider/API/JWT 密钥。用户完成 UAT 后应在 UAT 指南中填写自己的结论。环境管理员应保持该环境与生产隔离，保留现有测试历史及附件。

十份 HVR 样本和对应记录：

| HVR | 合同 | 数据库记录 ID | 合同编号 |
|---|---|---:|---|
| 01 | 卓阳 / ZOE ESS | 315 | `CT20261200320` |
| 02 | 厦门建发 | 323 | `CT20261200328` |
| 03 | DUNEXT | 321 | `CT20261200326` |
| 04 | 肆海八荒 | 322 | `CT20261200327` |
| 05 | 晨阳 / Sunrise Nutrition | 324 | `CT20261200329` |
| 06 | TEST 运输外包 | 317 | `CT20261200322` |
| 07 | TEST 仓库租赁 | 318 | `CT20261200323` |
| 08 | TEST 设备采购 | 319 | `CT20261200324` |
| 09 | TEST 仓储责任保险 | 353 | `CT20261200361` |
| 10 | TEST 保密协议 | 342 | `CT20261200349` |

## 4. 已知限制与注意事项

- UAT 尚未执行，发布结论是技术交付完成，不是业务签署或法律认可。
- 个别真实合同日期或条款依据不完整，系统将其保留为空或待核实；业务用户须以合同原文核定。
- 第一阶段不包含完整审批、电子签署、应收应付、付款执行、工作台个性化、Dashboard Builder、AI 法律判断或准确率承诺。
- 第一阶段不包含合同模板库、Word 在线编辑/保存回调、Agent 模板套用、合同自动生成；列为第二期候选范围。
- CC-09 未在远程 UAT 环境验证 OnlyOffice 实际 PDF 预览；仅验证插件 Widget 图标和下载入口。CC-04 原有预览验收仍保留。
- Provider 成本本次没有可靠价格版本，不能据此报告准确费用；实际 AI 使用须按组织的 Provider 配额和费用策略管理。
- 本期面向 Odoo 18 CE 的独立安装/升级验证通过；部署时仍需提供 manifest 声明的 `onlyoffice_odoo` 插件源码并满足其自身要求。

### 源码核对发现的人员维护范围差异

本次交付文档复核了人员字段与授权实现。预警接收人可直接在合同 Form 维护；风险责任人不是独立的合同级可编辑字段，而是从合同下各条风险的主责任人和额外责任人计算汇总。新增有效且获准访问该公司的风险责任人会经受控共享方法取得该合同及附件只读权，不获得合同写权限或风险写权限。风险处于 Resolved/Closed 后不可普通编辑；如果某人只因该历史风险记录而保留相关人读取关系，当前合同主页没有单独的关系移除入口，读取权会继续保留。

这属于已交付界面的关系维护粒度与“合同相关人移除后自动撤权”概括原则之间的实现边界。本文仅如实记录源码行为，不修改已确认业务规则或代码；如业务用户期望直接在合同级增加/移除风险责任人，或要求关闭风险后撤销其关系读取权，应在 UAT 中明确操作规则后作为实际缺陷或业务规则变更处理。

另，CC-06 有真实 Provider、候选审核与确认写入的 ATR/IHR 证据，但仓库未保留 AI 审核表单的真实浏览器截图。本次不调用 Provider、不重做 HVR；用户手册会以文字说明此截图证据缺口，不拿 AI History 页面冒充审核页。

### 导入模板交付

新增 [合同导入模板 v1.0](BeeSmart_Contract_Import_Template_v1.0.xlsx) 与[中文导入指南 v1.0](BeeSmart_Contract_Import_Guide_v1.0.md)。模板按最终 `wd.contract` 字段和原生 Import 匹配规则制作，示例均为合成数据。使用 Odoo 18.0.7.0.12 隔离测试库对 24 列执行原生 XLSX 映射及 dry-run，24/24 字段匹配、无导入错误；验证事务已回滚，未持久化合同或批次。这是模板兼容性预检，不等同重新执行完整浏览器 HVR。

## 5. 第二期预留与后续治理

保留的第二期候选：合同模板及版本、Word 在线编辑和回调、Agent 模板套用与合同文件生成。它们不属于本次交付，也未因此取消。Dashboard Builder 是独立项目。用户 UAT 发现的问题按缺陷单或经确认的需求变更进入后续安排，不自动扩大第一期范围。

## 6. 发布文件

- [合同导入模板 v1.0](BeeSmart_Contract_Import_Template_v1.0.xlsx)
- [中文合同导入指南 v1.0](BeeSmart_Contract_Import_Guide_v1.0.md)
- [部署指南 v1.0](BeeSmart_3PL_Contract_Management_Deployment_Guide_v1.0.md)
- [中文用户手册 v1.0](BeeSmart_3PL_Contract_Management_User_Manual_v1.0.md)
- [交付索引](README.md)
- [业务用户 UAT 指南 v1.2](../technical/BeeSmart_3PL_Contract_Management_CC-09_UAT_Guide_v1.2.md)
