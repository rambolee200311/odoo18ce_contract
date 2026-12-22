# CC-02 v1.0 自动化测试报告（ATR）

## 1. 结论

**PASS — 用户已批准并正式关闭 CC-02。** 冻结工作包的自动化及组件级验收通过，CC-01 回归通过。未实施 CC-03，也未进行计划留至 CC-09 的浏览器 HVR/UAT。

## 2. 测试环境

| 项目 | 实际值 |
|---|---|
| 目标数据库 | `odoo18ce_contract` |
| Odoo | `18.0+e-20250619`（EE 开发镜像） |
| 模块 | `wd_contract`，升级后 `18.0.2.0.0`，状态 `installed` |
| Compose 项目/服务 | `bee-smart-ipcc03-l2` / `odoo` |
| 宿主端口 | `127.0.0.1:8070` |
| 测试数据 | Odoo `TransactionCase` 事务内创建；固定测试主数据只读复用 |

运行环境含 EE 组件，但 `wd_contract` 仅声明 `base`、`mail`、`web` 三个 Odoo 核心依赖。真实 CE runtime 安装/升级仍留作 CC-09 门禁。

## 3. 实际命令与执行历史

先停止常驻 Odoo，避免同库并行访问：

```sh
WD_CONTRACT_REPO_ROOT=/Users/lijianqiang/Documents/odoo18ce_contract \
docker compose -f compose.yaml \
  -f /Users/lijianqiang/Documents/odoo18ce_contract/compose.ipcc03-l2.override.yaml stop odoo
```

最终通过的升级及全模块测试命令：

```sh
WD_CONTRACT_REPO_ROOT=/Users/lijianqiang/Documents/odoo18ce_contract \
docker compose -f compose.yaml \
  -f /Users/lijianqiang/Documents/odoo18ce_contract/compose.ipcc03-l2.override.yaml \
  run --rm --no-deps odoo \
  -d odoo18ce_contract -u wd_contract \
  --test-enable --test-tags /wd_contract --stop-after-init \
  --http-port=8092 --limit-time-real=1800 --log-level=test
```

实际最终输出：

```text
wd_contract: 18 tests 0.89s 2969 queries
0 failed, 0 error(s) of 16 tests when loading database 'odoo18ce_contract'
```

Odoo 同时报告 `16 post-tests`。报告照录两个原生统计口径；最终进程退出码为 `0`。

复测历史（每次均针对同一目标库并使用 Odoo 模块测试框架）：

| 轮次 | 结果 | 发现及处理 |
|---|---|---|
| 1 | 18 tests；1 failure、1 error | 发现 mail.activity 转交回调访问权顺序问题，以及 Odoo 原生归档删除活动；调整转交顺序并检查 Odoo 核心 mixin。 |
| 2 | 18 tests；1 failure、0 errors | 定位 `mail.activity.mixin.write(active=False)` 会删除活动；对合同归档改用仍受 ACL/Record Rules 保护的 ORM 写入路径，避免删除待办。 |
| 3 | 18 tests；1 failure、0 errors | 新字段翻译未按字段元数据引用加载；补齐 PO 字段/视图引用并检查语言断言。 |
| 4 | 18 tests；0 failures、0 errors | 该轮通过；之后为明确验证 Chatter 操作者和时间增加审计断言。 |
| 5 | 18 tests；0 failures、2 errors | 测试用户读取 `mail.message.tracking_value_ids` 被 Odoo 字段级权限拒绝；测试改用 TransactionCase 已授权的超级用户环境只读审计字段，不扩展产品权限。 |
| 6 | 18 tests；2 failures、0 errors | 发现单靠 `tracking=True` 未产生可稳定断言的 tracking_value；改为在登记操作中显式发布带作者/时间的 Chatter 事件。 |
| 7 | 18 tests；0 failures、0 errors | 显式 Chatter 作者/时间审计事件及 i18n 断言通过；之后增加七项必填逐项 helper 输入断言。 |
| 8（最终） | 18 tests；0 failures、0 errors | 七项逐项缺失候选、CC-02 与 CC-01 全套回归及审计/i18n 断言通过。 |

以上失败均在事务测试中发现并修复；未删测试、未放宽约束、未修改测试主数据或依赖源码。

## 4. 覆盖范围及实测结果

新增 5 项 CC-02 自动化用例，与 CC-01 已关闭的测试合并运行：

| 验收项 | 实测覆盖 | 结果 |
|---|---|---|
| 七项登记校验 | 七个字段逐个传入缺失候选做服务端校验；不完整草稿实际登记被拒、状态不变且无活动残留；补齐后成功且重复调用不重复建活动 | PASS |
| 登记后持续必填 | 普通 ORM/RPC 尝试清空名称、分类、对方名称、币种、签署状态均被校验拒绝；公司/负责人普通写被保护；伪造登记状态被拒绝；非必填概要仍可编辑 | PASS |
| 档案补充活动 | 多个日期和附件缺项汇总为一条负责人待办；修改日期后沿用同一活动 ID 并更新缺失摘要；填写“不适用”反馈完成后 Chatter 留存说明 | PASS |
| 负责人转移 | 非目标公司用户被拒；有效同公司负责人接收同一活动 ID；活动改派、负责人变更写入历史；旧负责人只凭旧归属不再可见；未生成 share 记录 | PASS |
| 标准归档/恢复 | Owner 通过原生 `action_archive`/`action_unarchive` 操作；无权 Reader 的恢复被 ACL 拒绝；`active` 外的登记状态、三种业务状态、共享、Chatter 及待办 ID 均保持 | PASS |
| CC-01 编号/配置回归 | 原有编号唯一性、跨月、EUR、分类默认 30 天、预置配置及 `noupdate`、状态维度、权限组并集/全局公司规则、受控共享测试均包含在同一模块套件 | PASS |
| 英中荷实际字段翻译 | Odoo `fields_get(lang=zh_CN/nl_NL)` 断言覆盖新增日期、续约、结算条款、原编号及负责人向导字段 | PASS |

测试期间 Odoo 日志中的预期 ACL/Record Rule 拒绝信息属于负向安全用例；最终失败数和错误数均为 0。

七项校验 helper 对每个字段分别用缺失值输入验证。公司、负责人、币种和签署状态受 CC-01/数据库必需字段约束及创建默认值保护，无法用正常 ORM 创建已持久但缺少这些值的草稿；实际登记失败场景覆盖可缺省的档案字段。

## 5. 静态检查与国际化

以下命令均实际通过：

```sh
python3 -m compileall -q wd_contract
msgfmt --check --statistics -o /dev/null wd_contract/i18n/zh_CN.po
msgfmt --check --statistics -o /dev/null wd_contract/i18n/nl_NL.po
git diff --check
```

结果：XML 通过 Python `ElementTree` 解析；两份 PO 各含 148 个有效译文且无重复 `msgid`；`msgfmt --check` 均通过。

## 6. ORM 数据边界复核

通过 Odoo Shell、目标库显式指定、仅使用 Odoo ORM 只读查询并回滚事务，结果如下：

| 检查项 | 结果 |
|---|---:|
| 模块状态/版本 | `installed` / `18.0.2.0.0` |
| 持久合同数（含归档） | 0 |
| 持久共享记录数 | 0 |
| 测试临时用户数（`wd_contract_%`） | 0 |
| 预置合同分类数 | 7 |
| 预置合同状态数 | 13 |
| Owner Transfer Wizard | `transient=True` |
| 已确认公司 ID 5/6/7 | 保持为 BeeSmart Logistics B.V.、World Depot B.V.、泛鼎中泰（天津）供应链有限公司 |

没有直接 SQL、`psql`、`psycopg2` 或 `env.cr.execute()`。模块升级变更仅限本 CC 授权的模块元数据/模型/视图/i18n；自动测试事务没有留下合同、共享或用户记录，固定主数据和权限未改。

## 7. 限制及未覆盖项

- 使用 EE 开发镜像运行，不能作为真实 Odoo CE runtime 证据；CE 安装/升级与核心回归安排在 CC-09。
- 本 CC 按计划不执行完整浏览器 HVR/UAT；最终端到端 UI 验收安排在 CC-09。
- 本 CC 不测试生命周期状态转换、续约候选和自动到期；属于 CC-03。

8070 服务已恢复；经宿主机授权 HTTP 探测 `http://127.0.0.1:8070/web/login` 返回 `303`，跳转多数据库选择页。

## 8. CC-03 就绪结论

**CC-03 READY（工作包 v0.1 Draft 已提交评审）。** CC-02 必需依赖与回归通过，模块继续安装于目标数据库。用户已正式关闭 CC-02；本结论不表示 CC-03 已获实施授权或已实施。
