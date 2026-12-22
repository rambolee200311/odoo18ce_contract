# BeeSmart 3PL Contract Management — CC-05 自动化测试报告（ATR）v1.0

- **状态：** PASS（CC-05 已正式关闭）
- **日期：** 2026-12-22
- **范围：** 预警及人工履约风险管理，依据冻结 CC-05 v1.0 与 TDD v1.4
- **测试数据库：** `odoo18ce_contract`
- **被测模块：** `wd_contract` 18.0.5.0.0

## 1. 环境与测试命令

在项目级 Compose override 下使用 Odoo 18 Docker 开发实例和目标测试库运行。实际镜像为 `local/beesmart-odoo:ubuntu24-python311-arm64`。该共享开发镜像不构成 Odoo 18 CE 独立运行证据；保留既有 CE 兼容性限制。

完整验收命令：

```sh
WD_CONTRACT_REPO_ROOT=/Users/lijianqiang/Documents/odoo18ce_contract docker compose \
  -f '/Users/lijianqiang/Documents/odoo18e_llm/BeeSmart Agent/dev-env/ipcc03-l2/compose.yaml' \
  -f '/Users/lijianqiang/Documents/odoo18ce_contract/compose.ipcc03-l2.override.yaml' \
  run --rm --no-deps odoo -d odoo18ce_contract -u wd_contract --i18n-overwrite \
  --test-enable --test-tags /wd_contract --log-handler=odoo.tests.result:INFO \
  --stop-after-init --http-port=8092
```

最终完整日志位于本机 `/tmp/wd-contract-cc05-close-test2.log`。测试结果：**48 tests, 0 failed, 0 errors**。其中 CC-05 新增 12 项；其余 36 项覆盖 CC-01 至 CC-04 回归。另运行一项 Odoo Shell 独立事务并发验收，两个 Cron worker 均完成，结果为一条 warning、一条 Activity。

## 2. CC-05 验收覆盖

12 项新增自动化测试验证：

1. 单一业务事项复用一个 warning 和一条未完成 Activity，多通知里程碑不产生重复待办。
2. 不续约通知截止日独立于系统提前预警；手工事项不会被周期同步误删。
3. 合同日期变化保留旧 warning 历史并按新日期建立唯一事项。
4. 负责人转移复用并转交既有待办。
5. 按合同公司日期计算预警/风险逾期，截止日当天不算逾期。
6. 风险责任人必须已能读取合同；指定责任人不取得合同写入权或额外访问权。
7. 风险在合同终止、作废及归档期间保持人工维护状态，不被生命周期自动关闭。
8. 续约确认与候选 warning、有效状态规则兼容。
9. 风险标签翻译及服务用户无风险访问权限。
10. 预警 Cron 使用受限服务身份，显式核验服务用户及公司范围。
11. 漏跑截止日后由完整 Cron 扫描补算一次；重复扫描不重复发送、不重复建立 warning/Activity。
12. 模拟 Odoo Inbox 投递失败时事务回滚里程碑；同一 warning 保持可重试，恢复投递后只成功发送一次。

独立并发检查脚本 `wd_contract/tests/concurrent_contract_warning_check.py` 在 `odoo18ce_contract` 使用两条独立 Odoo ORM 游标同时运行 warning Cron。Odoo ORM 遇到一次 serialization conflict 后由 `retrying` 重试；两路 worker 均完成，最终同一合同来源事项只有一条 warning 和一条 Activity。专用合同被归档，单条取消态 warning 历史保留，不删除记录。

实际执行命令：

```sh
WD_CONTRACT_REPO_ROOT='/Users/lijianqiang/Documents/odoo18ce_contract' docker compose \
  -f '/Users/lijianqiang/Documents/odoo18e_llm/BeeSmart Agent/dev-env/ipcc03-l2/compose.yaml' \
  -f '/Users/lijianqiang/Documents/odoo18ce_contract/compose.ipcc03-l2.override.yaml' \
  exec -T odoo python3.11 /workspace/odoo-bin shell \
  -c /tmp/odoo-ipcc03-l2.conf -d odoo18ce_contract --no-http <<'PY'
exec(open('/workspace/bee_addons/wd_contract/tests/concurrent_contract_warning_check.py', encoding='utf-8').read())
PY
```

初次尝试用 `docker compose run` 传入 Shell 子命令被 Odoo 服务默认 entrypoint 拒绝，未进入 Shell、未改数据库；改用上述运行中容器的 `exec` 命令完成检查。脚本首次结果核验沿用了旧 Shell 快照，回滚只读快照后重跑得到成功证据。

额外接收人覆盖已由既有 `test_one_business_item_reuses_one_activity_across_reminder_milestones` 提供，无须增加重复用例：测试为有合同读取权的额外用户授予共享并配置接收，验证提前/截止里程碑共用一条 Activity、站内通知类型为 inbox；撤销其共享后，后续截止提醒不再发送给该用户。该用户没有因接收预警而获得权限。

并结合 CC-01 至 CC-04 全量回归验证现有档案、生命周期、文件版本、附件权限及 ONLYOFFICE 只读回调拒绝行为。日志中出现 `Contract file attachments are immutable; create a new version` 是 CC-04 负向测试预期拒绝，不是测试失败。

## 3. 静态及组件检查

- `python3 -m py_compile`：CC-05 Python 模型及测试文件通过。
- XML：模块 XML 共 16 个文件通过解析。
- `msgfmt --check`：`zh_CN.po`、`nl_NL.po` 均通过。
- `git diff --check`：通过。
- ORM 边界扫描：新增 warning/risk 模型及测试中未发现 `env.cr.execute`、`psycopg2` 或 `psql` 用法。
- 已执行升级并导入翻译：`-u wd_contract --i18n-overwrite` 成功，模块版本为 18.0.5.0.0。
- 服务用户 Cron 扫描的生命周期锁只递增 `lifecycle_revision`，不会改档案必填字段；本次补充代码对该锁专用写跳过无关的七项档案重验。普通写入、档案字段修改和其他受控操作仍保留必填验证。

## 4. 失败与重跑记录

迭代中曾出现并修复测试发现的问题；没有删除验收用例，也未放宽权限或业务约束。

| 日志阶段 | 结果 | 处理 |
|---|---|---|
| `cc05-test.log` | 43 项中 3 fail、1 error | 修正 Inbox 投递断言、候选刷新测试上下文及标签翻译。 |
| `cc05-test2.log` | 43 项中 1 fail | 补充 PO 条目对应的字段 XML ID。 |
| `cc05-test3.log` | 43 项中 1 error | 修正测试读取续约通知截止日的模型位置。 |
| `cc05-test4.log` | 43 项通过 | 消除测试对弃用权限检查 API 的使用，继续扩大验收覆盖。 |
| `cc05-final-test.log` | 46 项中 1 error | 修正服务用户不能读取系统设置模型时的 Cron 身份验证路径。 |
| `cc05-final-test2.log` | 46 项通过 | 受限调用路径校验后台身份，并由管理员测试核对 Cron 配置。 |
| `cc05-acceptance.log`、`acceptance2.log` | 模块加载失败 | 修复翻译文件格式及模块/源码引用信息。 |
| `cc05-acceptance3.log` | 46 项中 1 error | 修复归档恢复时无字段变化仍触发已通知 warning 重写的问题。 |
| `cc05-acceptance4.log` | **46 项通过** | 最终验收结果，无失败、无错误。 |
| `cc05-close-test.log` | 48 项中 1 fail、1 error | 补充测试暴露服务 Cron 锁写入的无关档案校验；权限回归夹具错误依赖实际 `base.user_admin` 的固定角色。修正锁专用校验条件并改用仅含 system group 的事务测试用户。 |
| `cc05-close-test2.log` | **48 项通过** | 完整 CC-01 至 CC-05 回归通过，0 failed、0 error。 |
| `concurrent_contract_warning_check.py` 首次运行 | 两路 worker 均提交；Shell 验证快照未刷新，结果读取暂时报空 | 对只读 Shell 事务执行 rollback 以刷新快照后再次运行。 |
| `concurrent_contract_warning_check.py` 最终运行 | **PASS** | 两个并发 Cron worker 均完成，最终一条 warning、一条 Activity；归档后保留一条取消历史。 |

中间失败均已修复并由后续完整验收覆盖。最终结果以 `acceptance4` 为准。

## 5. 未覆盖项与结论

- **真实 `ir.cron` 后台调度与实际提醒投递：未在 CC-05 执行。** 按冻结要求列为 CC-09 必需验收。为避免未经验证的提醒发送，8070 环境中的预警 Cron 保持停用；本次并发集成检查直接从受控 Odoo Shell 调用 Cron 方法，不等同后台调度验收。
- **完整浏览器端到端业务验证：未执行。** 按实施计划集中在最终集成 CC-09。
- **独立 Odoo CE 环境运行：未执行。** 本次环境是共享 Odoo 18 开发镜像，CC-00 的 CE 兼容性证据限制仍有效。
- 不设置专项 AI 风险识别或提取准确率指标；CC-05 不实现 AI 风险识别。

**结论：CC-05 自动化及组件测试 PASS；CC-01 至 CC-04 全量回归 PASS；CC-05 正式关闭；CC-06 READY。** 真实后台调度、CE 独立运行和最终浏览器验收仍按原计划安排，不阻止 CC-06 开始。
