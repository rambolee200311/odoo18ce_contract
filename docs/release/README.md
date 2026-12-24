# BeeSmart 3PL 合同管理第一期交付文档

本目录保存 `wd_contract` 第一期正式交付文件。版本对应 Odoo 18 模块 `18.0.7.0.12`；CC-00 至 CC-09 技术验收 PASS/CLOSED，业务用户 UAT 由业务用户独立执行。

## 正式交付

1. [第一期正式发布报告 v1.0](BeeSmart_3PL_Contract_Management_Phase1_Release_Report_v1.0.md) — 交付范围、实施/验收结果、限制、UAT 环境与版本信息。
2. [部署指南 v1.0](BeeSmart_3PL_Contract_Management_Deployment_Guide_v1.0.md) — Odoo 18 CE 依赖、安装/升级、备份回滚、配置和运维检查。
3. [中文用户手册 v1.0](BeeSmart_3PL_Contract_Management_User_Manual_v1.0.md) — 按合同业务流程编写，含最终 HVR 浏览器截图。
4. [合同导入模板 v1.0](BeeSmart_Contract_Import_Template_v1.0.xlsx) — Contracts 空白导入页及合成示例、字段定义和引用数据规则。
5. [中文历史合同导入指南 v1.0](BeeSmart_Contract_Import_Guide_v1.0.md) — 原生 Import 预检、正式导入、失败行重试、重复防护及登记流程。

## 发布基线

- [SRS v1.7](../design/BeeSmart_3PL_Contract_Management_SRS_v1.7.md)
- [Business Decisions v1.7](../design/BeeSmart_3PL_Contract_Management_Business_Decisions_v1.7.md)
- [TDD v1.9](../technical/BeeSmart_3PL_Contract_Management_TDD_v1.9.md)
- 源码模块版本：`wd_contract` 18.0.7.0.12
- 最终技术验收代码：Git commit `0db0320`
- Release snapshot：`wd_contract-18.0.7.0.12` 指向 commit `d311e64`，其模块代码与验收源码一致
- 本轮仅修改交付文档；不移动 Release tag 或改变模块版本
- 本次只补充交付文档及导入模板；不改变代码发布版本或移动代码 Release Tag。

## 验收证据与用户验收

- [CC-09 ATR v1.1](../technical/BeeSmart_3PL_Contract_Management_CC-09_ATR_v1.1.md)
- [CC-09 IHR v1.1](../technical/BeeSmart_3PL_Contract_Management_CC-09_IHR_v1.1.md)
- [CC-09 HVR Report v1.1](../technical/BeeSmart_3PL_Contract_Management_CC-09_HVR_Report_v1.1.md)
- [独立 Odoo 18 CE 验证 v1.1](../technical/BeeSmart_3PL_Contract_Management_CC-09_CE_Validation_v1.1.md)
- [业务用户 UAT 指南 v1.2](../technical/BeeSmart_3PL_Contract_Management_CC-09_UAT_Guide_v1.2.md)
- CC-00 至 CC-08 工作包、ATR/IHR 及所有真实 HVR 截图、模拟样本和导入文件继续保存在 `docs/technical/`，不因技术结项或发布文档整理而清理。

技术验收通过不代表业务 UAT 已通过。用户 UAT 结果应由业务用户本人记录，任何后续修复按实际缺陷管理。
