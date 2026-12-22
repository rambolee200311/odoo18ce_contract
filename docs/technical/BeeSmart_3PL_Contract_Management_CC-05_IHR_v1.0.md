# BeeSmart 3PL Contract Management — CC-05 实施记录（IHR）v1.0

- **状态：** PASS，CC-05 已正式关闭
- **日期：** 2026-12-22（Asia/Shanghai）
- **工作包：** CC-05 预警及人工履约风险管理 v1.0
- **测试库：** `odoo18ce_contract`
- **相关 ATR：** [CC-05 ATR v1.0](BeeSmart_3PL_Contract_Management_CC-05_ATR_v1.0.md)

## 1. 实施结果

新增且仅新增两个持久业务模型：`wd.contract.warning` 与 `wd.contract.risk`。版本更新至 `wd_contract` 18.0.5.0.0。warning 将业务事项与提醒里程碑分离，每个事项复用单一 warning 和单一未完成 Activity；合同不续约通知截止日独立于系统预警提前期。risk 仅供业务人员人工登记、评估和维护；责任人必须已具备合同读取权，指定责任人不增加访问或写权限。合同日期变化、续约确认、负责人转移、终止、作废、归档及恢复的预警保留/转交规则已实现；上述生命周期变化不自动关闭风险。

预警调度使用 Odoo 原生 `ir.cron`、`mail.activity` 和内部通知路径，不引入通知模型、规则引擎、审批流程或 AI 风险功能。预警 Cron 绑定现有最小权限服务身份并保持停用；真实后台调度在 CC-09 验收。

## 2. 实际变更

- 模型及联动：`wd_contract/models/contract_warning.py`、`contract_risk.py`，并扩展 `contract.py`、`contract_lifecycle.py`、`contract_share.py`。
- 注册及安全：`models/__init__.py`、`hooks.py`、`security/contract_rules.xml`、`security/ir.model.access.csv`。
- 界面及调度数据：`views/contract_warning_views.xml`、`contract_risk_views.xml`、`contract_menus.xml`、`contract_views.xml`、`data/contract_warning_data.xml`。
- 自动化测试：`tests/__init__.py`、`tests/test_contract_warning_risk.py`、`tests/test_contract_security.py`；并发集成检查 `tests/concurrent_contract_warning_check.py`。
- 服务端边界：`models/contract.py` 对仅递增生命周期锁版本的内部写入跳过不相关的档案完整性复查；其余档案写入约束保持不变。
- 应用图标：`static/description/icon.png`；顶级菜单在 `views/contract_menus.xml` 明确引用 `web_icon`，已通过 Odoo UI 检查。
- 多语言与模块版本：`i18n/zh_CN.po`、`i18n/nl_NL.po`、`__manifest__.py`（18.0.5.0.0）。
- 基线文档：CC-05 v1.0 工作包和 TDD v1.4；本 IHR/ATR。
- 项目记忆：更新 `AGENTS.md` 中的基线版本、CC-05 状态和报告链接。

未修改第三方依赖源码、Compose/Docker 配置、共享数据库配置或固定测试主数据；未新增额外领域模型。

## 3. 环境操作及时间线

1. 在一次性授权范围内停止常驻 Odoo 服务，以避免与 one-shot 升级/测试进程同时操作同一目标库；使用项目级 Compose override 对 `odoo18ce_contract` 升级模块并运行全量自动化测试。
2. 初次全量运行有 1 fail、1 error：Cron 仅递增生命周期锁时触发对合同负责人的无关重验；权限测试把固定 `base.user_admin`（其实际具有合同业务组）误当成纯技术管理员。修复锁专用跳过路径并将测试改为事务内纯 system-group 用户夹具；未修改任何固定用户权限，也未减少权限校验。
3. 最终验收结果：完整 `/wd_contract` 套件 48 项通过、0 失败、0 错误；其中 12 项 CC-05 专项测试，36 项 CC-01 至 CC-04 回归。
4. 额外接收人用例沿用既有证据；新增漏跑补算、投递失败重试测试，并以两条独立 Odoo ORM 游标并发运行 warning Cron 进行去重组件检查。并发冲突由 `odoo.service.model.retrying` 收敛，两路调用均完成。
5. 通过 Odoo Shell ORM 只读核验并 rollback：`wd_contract` 已安装且版本 18.0.5.0.0；预警 Cron 使用服务用户 ID 191 且 `active=False`；该服务用户公司范围为 `[5, 6, 7]`，未扩大服务账号权限。
6. 并发检查创建专用业务测试合同 ID 819 和临时负责人；检查结束后通过 ORM 归档合同、停用临时负责人，保留唯一 warning ID 289 为 `cancelled` / `contract_archived`。全记录域现有合同共 4 条（原有归档合同 ID 197、222、384 以及该专用并发合同），warning 共 1 条（上述已取消历史），risk 为 0。没有删除业务记录或修改固定测试主数据。
7. 已恢复常驻 Odoo 服务；Compose 显示 `bee-smart-ipcc03-l2-odoo-1` 为 Up，`127.0.0.1:8070` 映射正常。图标已由浏览器确认。

测试服务当前 `max_cron_threads=0`，且预警 Cron 明确停用；因此本次未触发真实后台任务或投递实际提醒。未修改该运行配置。

## 4. 自动化与静态验证

- 完整 `/wd_contract` 套件：48 项通过，0 fail、0 error；覆盖 CC-01 至 CC-04 回归和 12 项 CC-05 专项用例。
- 并发 Odoo Shell ORM 检查：两个独立 worker 并行执行预警 Cron；最终一条事项、一条待办。一次预期可重试的 PostgreSQL serialization conflict 被 Odoo ORM 重试处理。
- Python 编译、16 个 XML 文件解析、简体中文/荷兰语 PO 检查及 `git diff --check` 均通过。
- 新增 warning/risk 代码和测试未使用 `env.cr.execute()`、psql 或 psycopg2；目标库数据核验只使用 ORM。
- 最终验收期间的 ONLYOFFICE 附件回调不可写错误是 CC-04 负向回归断言，按预期发生；整套测试通过。
- 迭代期间的失败及修复记录详见 ATR，不存在未解决测试失败。

## 5. 遗留与评审结论

- CC-09 真实 Cron 调度及提醒投递：尚未执行，按计划保留。
- 最终集成阶段浏览器端到端验证：尚未执行，按计划保留。
- 本次共享 Odoo 开发镜像不提供独立 CE 运行证据；不改变既有 CE 限制。
- 无其他 CC-05 阻断项。

**CC-05 实施与自动化验收结论：PASS，已正式关闭。CC-06：READY。** 真实后台调度和最终浏览器业务验收仍留在 CC-09。
