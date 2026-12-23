# BeeSmart 3PL Contract Management — CC-06 自动化与集成测试报告（ATR）v1.1

| 项目 | 结果 |
|---|---|
| 状态 | **PASS；CC-06 正式关闭** |
| 日期 | 2026-12-22 |
| 目标环境/数据库 | Docker Odoo 8070 / `odoo18ce_contract` |
| 模块 | `wd_contract` 18.0.6.0.0 |
| Agent | `wd_agent` 18.0.1.0.62 |
| 工作包 | [CC-06 v1.0（含经授权 Runtime 澄清）](BeeSmart_3PL_Contract_Management_CC-06_v1.0.md) |
| 实施记录 | [CC-06 IHR v1.1](BeeSmart_3PL_Contract_Management_CC-06_IHR_v1.1.md) |

## 1. 自动化及回归测试

项目级 Compose 环境中停止常驻 Odoo，再执行一次性模块升级和全量 `/wd_contract` 测试；完成后恢复常驻服务。命令：

```sh
WD_CONTRACT_REPO_ROOT=/Users/lijianqiang/Documents/odoo18ce_contract docker compose \
  -f '/Users/lijianqiang/Documents/odoo18e_llm/BeeSmart Agent/dev-env/ipcc03-l2/compose.yaml' \
  -f '/Users/lijianqiang/Documents/odoo18ce_contract/compose.ipcc03-l2.override.yaml' \
  run --rm --no-deps odoo -d odoo18ce_contract -u wd_contract --i18n-overwrite \
  --test-enable --test-tags /wd_contract --log-handler=odoo.tests.result:INFO \
  --stop-after-init --http-port=8092
```

结果：**57 项测试加载，0 failed、0 error**。包括 CC-06 归一、审核/显式覆盖、ACL、快照、失败留痕和 Runtime 工具边界测试，以及 CC-01 至 CC-05 全量回归。新工具边界测试证明 Provider Code Interpreter 文件事件可以完成附件解析；遇到任意 Odoo Function/Business API 事件时，在 `_execute_tool` 前关闭 Runtime，模拟业务函数副作用没有发生。

静态检查：Python `py_compile` 通过；本次视图/安全/分类数据 XML 3 个文件可解析；简中、荷兰语 PO 2 个文件可解析；`git diff --check` 通过。Odoo 模块升级成功加载数据库元数据。OnlyOffice callback 日志中的 immutable attachment 拒绝是 CC-04 既有负向回归的预期结果。

## 2. 真实 Provider 组件集成

用户于 2026-12-22 明确授权只读复用 `odoo18e_llm` 已有 Provider，并在本测试库配置；来源参数经 Odoo Shell ORM 仅读取，目标参数经 Odoo Shell ORM 写入，来源事务回滚。只把现有 API Key 与模型参数写入目标 `ir.config_parameter`；来源 Base URL 为空，目标保持为空并使用 Agent 默认端点。未输出、记录或提交密钥，也未修改来源数据库、Agent 源码、其他 Provider、Docker 配置或固定测试主数据。

本次选用已有 PDF `欧仓协议-World Depot_SHBH_总公司.pdf`（1,772,080 bytes）。测试合同/文档由已持久化用户 ID 2 在 CO01 公司下通过 ORM 创建：合同 ID 937、文档 ID 143。该用户属于合同负责人组且 `env.su=False`，但同时拥有 System Administration 组；没有修改用户或权限。附件访问检查成功。自动化测试另覆盖普通 owner 与未授权 reader 的拒绝路径。

目标库 PDF Runtime 需要 `wd_agent.hosted_ci_runtime_enabled=True`。该开关只在请求运行期间临时启用并在 `finally` 中恢复为 `False`；`wd_agent.local_data_workspace_enabled` 全程保持 `False`。Agent Runtime 仅给 Provider Code Interpreter 当前 Run 上传的附件；合同提取的 Odoo Function/Business API 保持阻断。

### 调用及重试历史

| AI Run / Message | 结果 | Usage Ledger | 处理 |
|---|---|---|---|
| 38 / 2 | Hosted CI 关闭，Runtime 在 Responses 前失败 | 0 Responses、0 Token、0 Function；Conversation 创建成功 | 原失败记录保留；无 Provider Responses 费用 |
| 39 / 3 | 旧实现把 Hosted CI 文件事件也拦截，Response stream 中断 | 1 Response pending verification；Token/函数/CI 计量未知，费用 pending/partial | 保留审计；上传文件由 Agent 清理（HTTP DELETE 200）；无已记录 Odoo Function 调用 |
| 46 / 4 | **完成** | 下表 | 提取/确认成功；Provider 文件由 Agent 清理（HTTP DELETE 200） |

成功调用记录：

| 指标 | 结果 |
|---|---|
| Provider / Model | OpenAI Responses API / `gpt-6-luna` |
| 实际响应 | 1 completed Response，HTTP 200 |
| Agent Runtime 用时 | 37,048 ms（外层 Shell 方法 38,177 ms） |
| Input / cached input / output / total tokens | 14,269 / 2,999 / 2,090 / 16,359 |
| Provider-hosted Code Interpreter | 4 calls；仅处理当前 PDF 文件容器 |
| Odoo Function / Business API | 0 calls；Usage Ledger 已完整确认计数 |
| AI 输出归一 | Schema 1.0；18 个候选，12 extracted、4 missing、2 unclear；11 个来源引用；概要 491 字符 |
| 费用 | **未能核定**：Usage Ledger `cost_status=partial`，五类成本行均 `rate_missing`；没有导入或复制价格表，未估算费用 |

无专项准确率评估，也未输出候选合同事实供准确率判定。候选正文与合同原文不写入此报告。

## 3. 用户确认、事务及权限验证

- Runtime 用当前持久用户 ID 2 创建并运行 Agent Thread/Message；Usage Ledger 的用户/公司/任务记录由 Agent 既有独立 cursor 提交，目标消息 ID 4 对应 `task_status=completed`、`usage_status=complete`。
- 公开 Skill `contract.ai.customer_logistics` 已由当前用户成功加载，Knowledge Manifest 记录为 manual selection、发布版本 1，且 manifest 已持久化。合同附件及文件版本校验成功。
- 用户最终审核只保留 `summary` 一项：先从 AI 候选复制到审核字段，再通过普通 `review_summary` 表单字段增加人工核验标记。字段 inverse 写入审核 JSON；通过当前用户 ORM `action_confirm()` 确认。
- 合同 ID 937 的 `summary` 更新值与人工修改后审核值完全一致。AI Run ID 46 为 `confirmed`；确认人为用户 ID 2；不可变快照的 before 为空、after 与档案一致，并记录来源文档版本 1 及 checksum。
- 确认写入和快照在同一 Odoo ORM 事务中提交；没有部分写入。合同主数据、用户组和固定测试主数据没有修改。
- 实际运行提供了 Code Interpreter，但没有 Odoo Function 调用。自动化边界测试验证若 Agent 请求 Odoo/Business API，事件在 `_execute_tool` 前终止，函数副作用不会发生。

## 4. 数据、日志及遗留边界

- 目标库 Provider API Key/Model 参数已按本次授权持久配置；Hosted CI 开关已恢复关闭，Local Data Workspace 仍关闭。`wd.contract.ai.run` IDs 38、39、46 保留失败/中断/确认历史；合同 937 与文档 143 保留作组件审计样本。
- 容器 `/tmp/cc06-live-sample.pdf` 已删除；数据库中经授权上传的 CC-04 附件保留用于运行审计。
- 目标实例 Odoo Runtime 记录包含 Agent 请求/响应诊断事件。现有 Agent `sanitize_for_log` 会处理常见凭据和 PII，但仍保留其他请求/响应内容；本次未改 Agent 日志策略。报告不复制日志正文或合同事实。
- 真实用户 ID 2 具有 System Administration 组；本次没有另建或修改用户。常规 owner/reader 的最小权限拒绝另由自动化测试覆盖，不宣称本次真实 Provider 调用由非管理员 owner 执行。
- Provider 使用量已完整记录；费用因为目标库缺价格版本而无法核算。该点不影响候选/确认链路，但实际费用仍未知。
- 未执行完整浏览器 HVR，按 CC-06 v1.0 安排；未运行 CC-07 实施测试。

## 5. 结论

**CC-06 PASS，正式关闭。** 自动化和 CC-01 至 CC-05 回归通过；真实 Provider、附件、Skill、Runtime、归一、候选人工修改及确认写入均完成；Usage Ledger 和业务写入审计可核验。没有任何 Odoo Function/Business API 被执行。审计保留了两个先前失败运行和一个成功确认运行。真实浏览器端完整 HVR 仍按冻结计划安排在 CC-09；费用需在目标库存在可用价格表后才能显示精确值。

---

文档结束 — CC-06 ATR v1.1（PASS）
