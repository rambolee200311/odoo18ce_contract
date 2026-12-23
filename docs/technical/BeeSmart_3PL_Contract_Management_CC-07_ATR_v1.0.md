# BeeSmart 3PL Contract Management — CC-07 自动化测试报告（ATR）v1.0

| 项目 | 值 |
|---|---|
| CC | CC-07 历史合同导入 |
| 需求/设计基线 | SRS v1.4、Business Decisions v1.4（U-25）、TDD v1.6、Implementation Plan v1.5、CC-07 v1.0 |
| 日期 | 2026-12-23（Asia/Shanghai） |
| 环境 | Docker Odoo 18 开发容器；数据库 `odoo18ce_contract`；模块 `wd_contract` |
| 结果 | **PASS — 自动化与组件验收通过；CC-07 正式关闭待用户评审** |
| HVR | 未执行完整浏览器 HVR，按冻结工作包安排留待 CC-09 |

## 1. 验收范围

核验 CC-01 至 CC-06 回归及 CC-07 的原生 Odoo `base_import` 集成、登记草稿与签署事实、失败行修正重试、成功行不覆盖、未知币种、批次和附件权限、关联合同独立 ACL、原生导入动作上下文、并发重复导入幂等。未测试真实历史合同文件，也未创建或修改固定测试主数据。

## 2. 自动化结果

### 2.1 全量回归

最终执行命令：

```sh
WD_CONTRACT_REPO_ROOT=/Users/lijianqiang/Documents/odoo18ce_contract docker compose \
  -f '/Users/lijianqiang/Documents/odoo18e_llm/BeeSmart Agent/dev-env/ipcc03-l2/compose.yaml' \
  -f '/Users/lijianqiang/Documents/odoo18ce_contract/compose.ipcc03-l2.override.yaml' \
  run --rm --no-deps odoo -d odoo18ce_contract -u wd_contract --i18n-overwrite \
  --test-enable --test-tags /wd_contract --log-handler=odoo.tests.result:INFO \
  --stop-after-init --http-port=8092
```

最终结果：**65 tests；0 failed；0 errors**。最后一次全量测试在新增“来源缺少签署事实不得套用默认值”用例后执行；单次升级及回归约 14 秒，另有环境启动时间。该范围包括 CC-01 至 CC-06 全量回归及 CC-07 自动化/组件用例。

| 验收项 | 结果 | 证据 |
|---|---|---|
| 模块升级与完整回归 | PASS | Odoo 输出：`0 failed, 0 error(s) of 65 tests` |
| 原生 Import 动作携带批次上下文 | PASS | 新增事务测试验证客户端 `import` 动作、目标模型及批次 ID |
| 历史导入状态 | PASS | 导入记录始终为登记草稿；`Signed`/`Unsigned` 映射保留签署事实；草稿未启动生命周期或预警 |
| 未知币种 | PASS | `ZZZ` 保留在行审计说明，合同币种为空，不回退 EUR；普通建档 EUR 默认未改变 |
| 修正同批失败行 | PASS | 第一次错误行失败；同一行键在修正文件后第二次成功，指纹更新，创建单条合同 |
| 成功行保护 | PASS | 同行换内容后标记跳过；原合同名称、签署状态与 EUR 币种均未被覆盖 |
| 批次/附件权限 | PASS | 发起人和公司合同管理员可访问；其他负责人无权；通过核心附件 `check("read")` 验证源附件访问 |
| 缺失签署事实 | PASS | 来源签署状态缺列/空值时失败待补，不使用合同新建默认“未签署”；未创建合同 |
| 关联合同权限隔离 | PASS | 批次发起人可读批次，但当合同分配给另一负责人时不能读取该合同 |
| 重复导入及唯一约束 | PASS | Odoo Shell 两个独立 ORM cursor/事务并发相同原文件；唯一一条合同创建成功，另一行进入失败审计 |
| XML / Python / 翻译格式 | PASS | 所有 XML 解析、修改 Python 文件 `py_compile`、中荷 PO `msgfmt --check` 和 `git diff --check` 均通过 |

### 2.2 Odoo Shell 并发组件验证

以 `odoo-bin shell -c /tmp/odoo-ipcc03-l2-shell.conf -d odoo18ce_contract --no-http --shell-interface=python` 运行 `wd_contract/tests/concurrent_contract_import_check.py`。脚本只使用 Odoo ORM：两个独立 cursor、两个持久批次、同一源 CSV 字节和同一原始合同编号；用 ORM 查询核实最终数量。

最终有效并发对：批次 **53**、**54**；批次 53 为 `partial`，批次 54 为 `done`，结果状态为 `failed` 与 `succeeded`，合同数量为 **1**。成功合同为 ID **1363**、编号 `CT20261201403`、登记状态 `draft`，来源批次 54、来源行 `CSV:00000002`。两批文件 SHA-256 相同（`4b31ce52c773ff35aa180b2eb62b07f20bf84ad3fce8ae4a8295307dc07ef791`）；失败行被 ORM 唯一性校验转为批次错误，不重复创建。测试用原始合同编号及临时文件名均为合成数据。两批使用相同内容也通过有限 filestore 碰撞重试完成来源快照。

并发验证运行约 2 秒。预期的唯一约束冲突由 ORM 保存点捕获并转成失败行，因此 Odoo 日志出现数据库唯一键错误级别诊断；该行在批次内有审计结果，不是未捕获的测试错误。该测试没有通过 SQL/psql 查询或写数据库。

### 2.3 运行中的发现与修复

首轮升级曾因新翻译条目缺少 Odoo `#. module: wd_contract` 注释而中止，修复格式后升级成功。原生导入测试最初使用 Many2one 子字段映射，Odoo 正确拒绝“间接创建关联记录”；测试改为映射现有状态、币种和用户记录。最终 65 项均通过。

首次同字节并发试跑暴露 Odoo filestore 在两个事务同时首次写入同一哈希文件时可能读到未完成内容。实现增加了仅针对 Odoo 明确 filestore 碰撞的 3 次有限、保存点隔离重试；非该错误仍立即失败。随后两轮使用完全相同文件的并发 Shell 验证通过。早期试跑留下批次 25/26（合同 1197 成功、另一空批次保留）、不同文件内容并发批次 27/28（合同 1198 成功）、同字节并发验证批次 43/44（合同 1307 成功）；这些审计批次与测试合同均未删除，详情见 IHR。

全量回归会执行 CC-04 附件只读拒绝用例，日志中出现预期的 ONLYOFFICE callback 拒绝信息：“Contract file attachments are immutable; create a new version.”；其余测试全部通过。

## 3. 必需项矩阵与未覆盖边界

| 工作包要求 | 状态 | 限制/说明 |
|---|---|---|
| 只新增一个持久导入模型 | PASS | 唯一新增 `wd.contract.import.batch`；合同原模型仅增加导入来源字段及币种草稿处理 |
| 复用 Odoo 原生解析、映射、预检、UI | PASS | `base_import` 的解析、映射、Test 和导入客户端动作；自研代码只做批次上下文、权限、行级审计和幂等适配 |
| 并发重复导入 | PASS | 同一原始编号 + 同字节文件，两事务只允许创建一条 |
| 改文件后原批次重试 | PASS | 相同稳定行标识、不同源文件指纹，修复失败行后成功 |
| 附件授权 | PASS | ORM 核心附件访问校验通过；未做浏览器 `/web/content` 下载端到端验证 |
| 未知币种 | PASS | 留空并审计原始值，不套用默认 EUR |
| 普通独立 CE 验证 | NOT IN SCOPE | 当前开发镜像不是独立纯 CE 证据；留待 CC-09 验证 |
| 完整 HVR / 真实历史合同导入 | NOT RUN | 留待 CC-09；本次仅使用合成测试数据 |

## 4. 结论

**CC-07 自动化与组件验收 PASS；CC-08 READY。** CC-01 至 CC-07 的全量自动化/组件测试通过，必需并发、修正重试、附件权限和未知币种验证均通过。没有必需项处于 `BLOCKED` 或 `INCOMPLETE`。本报告不替代用户对 CC-07 的正式关闭评审，也不授权实施 CC-08。

---

文档结束 — CC-07 ATR v1.0
