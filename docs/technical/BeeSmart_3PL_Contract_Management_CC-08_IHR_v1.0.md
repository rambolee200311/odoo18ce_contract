# BeeSmart 3PL Contract Management — CC-08 实施记录（IHR）v1.0

| 项目 | 记录 |
|---|---|
| 工作包 | CC-08 固定九卡片合同工作台 |
| 日期 | 2026-12-23 |
| 状态 | 用户已批准，CC-08 正式关闭，状态 PASS |
| 基线 | SRS v1.5、Business Decisions v1.5、TDD v1.7、Implementation Plan v1.6 |
| 环境 | Docker Odoo 8070，数据库 `odoo18ce_contract` |
| 持久业务模型 | 无新增 |

## 1. 实施摘要

在现有 `wd.contract` 模型与模块菜单中交付固定九卡片合同工作台。界面通过 Odoo 原生 OWL Client Action 与 ORM/Action 服务实现；卡片数量、筛选和近期事项经现有 ACL、Record Rules、当前公司上下文及 ORM Domain 检索。工作台不建立数据副本、用户布局、卡片配置或查询服务模型。

## 2. 交付文件

| 文件 | 变更 |
|---|---|
| `wd_contract/models/contract_workbench.py` | 在 `wd.contract` 上扩展工作台筛选解析、九组共用 Domain、计数、卡片 action 和近期 warning/risk 查询。第八卡片只查 CC-05 `is_overdue` warning；临近到期和风险逾期复用 CC-05 公司日期/提前期逻辑。 |
| `wd_contract/static/src/js/contract_workbench.js` | 注册原生 OWL Client Action；载入统计、处理筛选、打开卡片列表/合同 Form、返回时刷新、保留及清除浏览器会话筛选。 |
| `wd_contract/static/src/xml/contract_workbench.xml` | 提供英文基础语言的标题、筛选、卡片、近期事项、加载/空态与错误态。 |
| `wd_contract/static/src/scss/contract_workbench.scss` | 实现桌面三列、中屏两列、窄屏单列布局、卡片视觉层次及焦点样式；使用 Odoo 容器兼容的 Sass 语法。 |
| `wd_contract/views/contract_workbench_views.xml` | 定义工作台 `ir.actions.client`。 |
| `wd_contract/views/contract_menus.xml` | 将模块根菜单设为工作台默认入口，并保留合同 List View 菜单。 |
| `wd_contract/i18n/zh_CN.po`、`wd_contract/i18n/nl_NL.po` | 增加简体中文、荷兰语工作台界面翻译。 |
| `wd_contract/static/src/tests/contract_workbench.test.js` | 新增 HOOT 组件测试，覆盖九卡片、筛选会话保存、列表跳转参数、返回刷新及清除。 |
| `wd_contract/tests/test_contract_workbench.py` | 新增四项 Python 测试，覆盖分组/Domain、warning 与 risk 逾期区分、日期/公司筛选、越权公司拒绝和归档排除。 |
| `wd_contract/__manifest__.py`、`wd_contract/models/__init__.py`、`wd_contract/tests/__init__.py` | 加入模型导入、资产、HOOT 资源和测试导入。 |

## 3. 核心实现决策

1. 固定卡片 key 与顺序：全部合同、有效合同、临近到期、已到期、待签署、已作废、待确认续约、逾期未处理、存在履约风险。
2. `_workbench_domains(filters)` 是计数和跳转列表共用的后端 Domain 来源；卡片使用 `search_count(domain)`，点击后以相同 domain 返回标准 `ir.actions.act_window`。未增加查询服务模型。
3. 所有统计显式包含未归档合同；业务关联查询使用当前用户环境。先以 ORM 查询 warning/risk/renewal/change 关联合同 ID，再对 `wd.contract` Domain 统计和跳转，按合同 ID 去重；无 sudo。
4. 第八卡片只统计仍待处理且已逾期的 warning 合同；risk 逾期不计入该卡片，可在近期事项表显示。warning 与 risk 均调用 CC-05 公司业务日期语义。
5. 临近到期调用 CC-05 `_company_today(contract)` 和 `_effective_advance_days(contract)`，不另行实现日期边界或预警默认值。
6. 公司筛选只能选当前 `env.companies`；分类、负责人、主终止日期范围同时约束九卡片和近期事项对应的合同集合。未授权公司筛选被服务端拒绝。
7. 前端用 `sessionStorage` 保存本次浏览会话筛选，不写入用户或合同模型。筛选变化立即刷新数据，Action `onClose` 返回时保留筛选并重新取数，提供清除筛选操作。
8. 根菜单进入工作台；原合同 List View 仍有独立菜单入口。整个工作台不增加状态字段、模型、Dashboard Builder、Dataset、通用卡片配置或异步引擎。

## 4. 数据库、模块与服务操作

- 目标库：`odoo18ce_contract`。通过现有项目级 Compose override 升级 `wd_contract`，用 Odoo 测试运行器执行 `/wd_contract` 全套测试。
- 本次模块升级重建视图、静态资源和 PO 翻译；没有增加持久业务模型或更改确认主数据。
- Odoo 自动化测试的临时测试用户、合同、warning、risk 仅存在于自动化测试事务中并按测试框架回滚。
- 曾将工作台 SCSS 的现代 `rgb()` 空格语法改为与 Odoo 容器 Sass 兼容的 `rgba()`；最终容器 Sass 独立编译成功。
- 模块升级完成后按既有 Docker Compose 配置重启 Odoo 8070 并确认服务可访问。未修改 Compose、Odoo 配置、Docker 镜像、持久卷、数据库服务器或其他数据库。

## 5. 数据与权限边界

- 未访问或修改固定测试主数据的字段；测试只复用 CO01 公司 ID 5、EUR、既有分类及状态配置。
- 没有持久化新增、删除或归档合同业务记录；自动化测试事务中的临时记录均回滚。没有归档合同 937、1197、1198、1307、1363。
- 没有修改 CC-07 导入批次 25、26、27、28、43、44、53、54 或其行审计。
- 没有使用 SQL、psql、psycopg2 或直接数据库连接。数据库操作限 Odoo 模块升级与 ORM 自动化测试。
- 真实 Provider、OnlyOffice、附件编辑和外部通知不在本 CC 中使用或改变。

## 6. 验收状态与后续

完整回归结果为 69/69 Python 自动化测试通过；内置浏览器 HOOT 工作台组件测试 1/1 通过。CC-08 的实现与自动化/组件验收完成，用户已批准本 ATR/IHR v1.0，CC-08 正式关闭并标记 PASS。

**CC-09：READY。** 按计划开展独立最终集成，包括准备/归档测试样本、工作台全流程浏览器 HVR、真实 Cron、普通负责人 AI 操作、Hosted CI/日志安全、CE 独立验证及 UAT。CC-08 未执行这些后续任务。

---

报告结束 — CC-08 IHR v1.0
