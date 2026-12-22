# BeeSmart 3PL Contract Management — 第一期范围修订摘要 v0.1

**状态：** 评审稿
**日期：** 2026-12-22
**适用版本：** SRS v1.1 Draft、Business Decisions v1.1 Draft、TDD v1.2 Draft、Implementation Plan v1.2 Draft、CC-04 v0.2 Draft

## 1. 本次确认的期次边界

### 第一期

- 沿用原 CC-00 至 CC-09，不新增 CC、不重开已关闭 CC-00 至 CC-03。
- CC-04 仅覆盖合同文件档案、文件类别、上传/下载、版本历史、签署原件只读、附件访问控制及现有 ONLYOFFICE PDF 只读预览；持久模型仅 `wd.contract.document`。
- CC-04 复用现有 ONLYOFFICE 插件、Document Server 和 Docker 已安装的 ngrok HTTPS 域名；不部署新 Document Server、不开发集成组件。附件权限、域名文件访问及隧道安全仍为必需验收项。
- CC-06 仅实施 AI 合同条款辅助提取、候选结果审核/确认和权限约束下的台账辅助写入；不实施模板功能。

### 第二期保留需求

SRS 中原有需求不删除，但移出第一期及其 CC-09 验收：

- `wd.contract.template` 和模板档案/模板版本管理；
- Word 在线编辑与编辑保存回调；
- Agent 模板套用、合同草稿/合同生成与生成结果归档。

CC-06 以外的自然语言合同查询、独立 AI 风险识别/创建等能力也不因本次被纳入第一期。后续期次须单独排期/形成工作包；本摘要不擅自把它们全部指定到同一个第二期交付。

## 2. 基线变更

| 文件 | 新版 | 核心调整 |
|---|---|---|
| [SRS v1.1 Draft](../design/BeeSmart_3PL_Contract_Management_SRS_v1.1.md) | v1.1 Draft | 保留原 FR-05/FR-06 需求，标明 AI 提取属于第一期；模板、Word 编辑/回调、生成等属于第二期；UAT 只验第一期。 |
| [Business Decisions v1.1 Draft](../design/BeeSmart_3PL_Contract_Management_Business_Decisions_v1.1.md) | v1.1 Draft | 增加用户确认的 U-23 分期决定，不修改 Q-01 至 Q-09 或 U-01 至 U-22。 |
| [TDD v1.2 Draft](BeeSmart_3PL_Contract_Management_TDD_v1.2.md) | v1.2 Draft | 第一阶段模型清单 11 个；`wd.contract.document` 在 CC-04 新增；`wd.contract.template` 延期；OnlyOffice 第一阶段仅 PDF 只读。 |
| [Implementation Plan v1.2 Draft](BeeSmart_3PL_Contract_Management_Implementation_Plan_v1.2.md) | v1.2 Draft | CC 数量及一次性授权不变；收缩 CC-04、CC-06、CC-09 范围，保留真实 Cron 验收要求。 |
| [CC-04 v0.2 Draft](BeeSmart_3PL_Contract_Management_CC-04_v0.2.md) | v0.2 Draft | 一个文档模型、PDF 预览、现有 ngrok/Document Server 和安全验收；无模板/Word 编辑/保存回调。 |

上述版本均为评审稿，旧版 v1.0/v1.1 及 CC-04 v0.1 保留为历史文件，不覆盖或删除。

## 3. 不变项

- Q-01 至 Q-09、核心业务原则、权限/公司隔离、审计、数据完整性和 AI 用户确认要求不变。
- 现有 Document Server 地址/JWT 配置仅安全复用；`odoo18e_llm` 参数保持只读。测试 Odoo 的文件访问经实测有效的 ngrok HTTPS 域名，不暴露 secret。
- 固定九卡片、真实 Cron CC-09 验收、五份授权合同样本、英/简中/荷兰语 i18n、Docker/数据库保护规则继续有效。
- 不修改 CC-00 至 CC-03 已关闭状态，不开展任何代码、模块安装、OnlyOffice 配置或数据库操作。

---

**摘要结束 — 等待需求/设计评审**
