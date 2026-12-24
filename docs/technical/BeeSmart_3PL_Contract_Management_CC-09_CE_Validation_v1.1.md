# CC-09 独立 Odoo 18 CE 验证 v1.1

| 项目 | 结果 |
|---|---|
| 状态 | **PASS** |
| 最终提交 | Git `main` `0db0320` |
| 目标库 | `odoo18ce_cc09_ce_20261223`（隔离验证库） |
| 平台 | Community `18.0`，Python `3.11.18`；无 `web_enterprise` |
| 模块 | `wd_contract` 18.0.7.0.12 |
| 上一 CE 记录 | [CE Validation v1.0](BeeSmart_3PL_Contract_Management_CC-09_CE_Validation_v1.0.md) |

## 1. 安装、升级与回归

独立 CE 数据库由 clean install 初始化，之后按 Git `main` 发布版本升级到 `0db0320`。模块升级和全量 `/wd_contract` 测试结果为 **79 post-tests，0 failed，0 error**；日志位于 `/home/ubuntu/cc09/logs/cc09-ce-0db0320-final-test.log`。`web_enterprise` 未加入 CE addons path，也未安装。验证期间未访问 PostgreSQL 或迁移本地数据库 ID。

## 2. 最新普通用户真实浏览器 smoke

- 隔离 CE 临时合同负责人登录，通过合同模块打开 Contract Workbench，再进入合同列表及合同表单；合同 Form、人员关系、公司范围、三维状态、EUR 与附件区域正常加载。
- 同库普通无合同业务组用户登录后直接请求该合同链接，浏览器显示 Odoo `Access Error`，合同内容不可见。
- 截图：[负责人合同表单](evidence/cc09/CE_Owner_Contract_Form_0db0320_20261224.png)、[无权限用户访问拒绝](evidence/cc09/CE_NoAccess_Contract_Denied_0db0320_20261224.png)。

## 3. 结论

独立 Odoo 18 CE 清洁安装/升级、最新代码模块回归和普通用户/无权限用户浏览器 smoke 均通过。此 CE 门禁为 **PASS**，并作为 CC-09 技术验收证据；不代替远程 HVR、真实 Cron 或业务用户 UAT。
