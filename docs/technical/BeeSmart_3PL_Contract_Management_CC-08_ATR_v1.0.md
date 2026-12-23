# BeeSmart 3PL Contract Management — CC-08 自动化测试报告（ATR）v1.0

| 项目 | 记录 |
|---|---|
| 工作包 | CC-08 固定九卡片合同工作台 |
| 日期 | 2026-12-23 |
| 状态 | 用户已批准，CC-08 正式关闭，状态 PASS |
| 需求基线 | [SRS v1.5](../design/BeeSmart_3PL_Contract_Management_SRS_v1.5.md) |
| 业务决策 | [Business Decisions v1.5](../design/BeeSmart_3PL_Contract_Management_Business_Decisions_v1.5.md) |
| 技术设计 | [TDD v1.7](BeeSmart_3PL_Contract_Management_TDD_v1.7.md) |
| 工作包 | [CC-08 v1.0](BeeSmart_3PL_Contract_Management_CC-08_v1.0.md) |
| 环境 | Docker Odoo 8070，数据库 `odoo18ce_contract` |

## 1. 验收结论

CC-08 必需的后端自动化、CC-01 至 CC-07 全量模块回归和 OWL 组件测试全部通过。固定九卡片、共同筛选、业务日期复用、warning 与 risk 逾期区分、卡片计数/列表共用 Domain、会话筛选恢复/刷新/清除均有自动化或组件级证据。未新增持久业务模型，未执行 CC-09 归档准备或完整浏览器 HVR。

**CC-08：CLOSED / PASS。用户已批准本 ATR/IHR v1.0 并正式关闭。CC-09：READY。**

## 2. 执行结果

| 验收范围 | 结果 | 证据 |
|---|---:|---|
| CC-01 至 CC-07 自动化全量回归 | PASS，69/69 | Odoo Test Runner：`0 failed, 0 error(s) of 69 tests`。本次执行包含原有 CC-01 至 CC-07 回归及新增 4 个 CC-08 Python 测试。 |
| CC-08 OWL 组件测试 | PASS，1/1 | 使用内置浏览器打开 Odoo HOOT 测试页并真实运行单条工作台组件测试；浏览器显示 `1 passed tests`。 |
| SCSS 编译 | PASS | 在现有 Odoo Docker 容器内使用其 Python Sass 编译器编译 `contract_workbench.scss`，输出 6,817 字节 CSS。 |
| 模块加载/升级 | PASS | 对目标库升级 `wd_contract` 并重建前端资源；Odoo 8070 重启后仍可访问，浏览器不再显示样式编译错误提示。 |
| 持久业务模型 | PASS | 无新增持久模型；工作台扩展现有 `wd.contract`。 |
| 主数据及归档隔离 | PASS | 未新增、删除或修改固定测试主数据；未归档合同 937、1197、1198、1307、1363；未修改 CC-07 导入批次。 |
| 完整浏览器 HVR / UAT | 未执行（按工作包安排） | 留待 CC-09；本次浏览器范围仅为单条 HOOT 组件测试及服务样式状态检查。 |

自动化命令使用项目级 Compose override、目标数据库和 Odoo 测试运行器：

```text
WD_CONTRACT_REPO_ROOT=/Users/lijianqiang/Documents/odoo18ce_contract docker compose \
  --project-directory "/Users/lijianqiang/Documents/odoo18e_llm/BeeSmart Agent/dev-env/ipcc03-l2" \
  -f "/Users/lijianqiang/Documents/odoo18e_llm/BeeSmart Agent/dev-env/ipcc03-l2/compose.yaml" \
  -f "/Users/lijianqiang/Documents/odoo18ce_contract/compose.ipcc03-l2.override.yaml" \
  run --rm --no-deps odoo -d odoo18ce_contract -u wd_contract \
  --i18n-overwrite --test-enable --test-tags /wd_contract \
  --log-handler=odoo.tests.result:INFO --stop-after-init --http-port=8092
```

## 3. 场景覆盖矩阵

| 场景 | 自动化证据 |
|---|---|
| 固定九张卡片及计数 | OWL 组件断言 9 个卡片；Python 测试断言服务返回九个卡片及对应数量。 |
| 第八卡片只计逾期 warning | 专项 Python 场景创建逾期 warning 合同和仅逾期风险合同；第八卡片只计 warning 合同，风险只出现在近期事项中。 |
| warning/risk/续约/作废关联合同去重及跳转 Domain | Python 测试对卡片计数 Domain 与 List View action 的同一后端解析结果进行核对；逾期多条 warning 不重复计合同。 |
| 主终止日期及提前日边界 | 临近到期测试复用 CC-05 `_company_today`、`_effective_advance_days`，验证第 7 日纳入、第 8 日不纳入。 |
| 公司、分类、负责人及日期筛选 | Python 测试核对筛选进入每一 Domain，覆盖日期上下界和非法未授权公司拒绝。 |
| 多公司及记录访问范围 | 选择公司必须属于 `env.companies`；合同查询沿用当前 ORM 用户和记录规则。 |
| 归档排除 | 自动化确认归档合同不会进入工作台任一卡片。 |
| 会话筛选保存及返回刷新 | HOOT 组件测试变更公司筛选、确认 `sessionStorage` 会话值，模拟 action `onClose` 后重新取数并保留筛选。 |
| 清除筛选 | HOOT 点击“Clear Filters”，验证筛选值清空且浏览器会话键删除。 |
| 原生卡片跳转 | HOOT 点击第八卡片，验证 ORM 请求发送固定 key 和当前筛选，再通过 Action 服务打开列表。 |
| 响应式样式依赖 | Odoo 容器 Sass 编译通过；Odoo 8070 重新加载资源后首页不再显示 CSS 编译错误。完整视口/业务流程 HVR 留在 CC-09。 |
| 简体中文、荷兰语 i18n | 更新两种 PO 文件；Odoo 模块升级以 `--i18n-overwrite` 载入，前端英文为基础语言。翻译质量的业务用户评审留在 CC-09。 |

## 4. 修复记录

首次浏览器组件运行发现测试夹具未提供 Client Action 必需的 `action` prop，并暴露默认测试环境的非必要服务/翻译上下文依赖；已改用隔离的 ORM/Action 服务、Odoo `patchTranslations()` 和标准 `action` prop。第一次 SCSS 编译检查发现容器 Sass 不接受现代空格式 `rgb()` 语法；改用兼容的 `rgba()` 后再次编译通过。修复后的最终证据为 69/69 Python 自动化通过及 1/1 HOOT 组件测试通过，Odoo 首页已无样式编译错误提示。

## 5. 环境与数据安全

- 测试目标始终为 `odoo18ce_contract`，仅通过 Docker Compose 中已验证的项目级 override 挂载源码。
- 所有业务测试数据通过 Odoo 自动化测试 ORM 建立在测试事务中；没有执行 PostgreSQL 直连、SQL 或 `env.cr.execute()`。
- 沿用既有确认主数据；测试新增的临时合同、warning、risk 和用户由测试事务回滚，不改变固定测试主数据基线。
- 8070 服务在模块升级后重启并保持运行；Compose/Odoo 配置、数据库卷及 PostgreSQL 数据未修改。
- CC-09 归档隔离合同 ID 937、1197、1198、1307、1363，以及导入批次和行级审计，本次全部保留原状。

## 6. CC-09 READY/BLOCKED

**READY。** CC-08 的自动化和组件验收均通过，未发现阻止最终集成的工作台缺陷。CC-09 仍需按计划完成 10 份合同 HVR、归档隔离准备与统计核对、真实 Cron 调度、普通合同负责人真实 AI 操作、Hosted CI/日志安全、独立 CE 运行验证和用户 UAT。以上均未在本 CC 提前执行。

---

报告结束 — CC-08 ATR v1.0
