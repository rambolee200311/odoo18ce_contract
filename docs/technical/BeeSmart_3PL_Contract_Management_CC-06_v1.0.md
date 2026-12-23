# BeeSmart 3PL Contract Management — CC-06 工作包 v1.0

| 项目 | 内容 |
|---|---|
| 状态 | 冻结；按既有一次性实施授权执行 |
| 工作包 | AI 合同条款辅助提取 |
| 前置 CC | CC-00 至 CC-05 均已关闭且 PASS |
| 目标环境 | Odoo Docker 8070、`odoo18ce_contract`、项目 Compose override |
| 需求基线 | [SRS v1.3](../design/BeeSmart_3PL_Contract_Management_SRS_v1.3.md) |
| 业务决策 | [Business Decisions v1.3](../design/BeeSmart_3PL_Contract_Management_Business_Decisions_v1.3.md) |
| 技术设计 | [TDD v1.5](BeeSmart_3PL_Contract_Management_TDD_v1.5.md) |
| 实施计划 | [Implementation Plan v1.4](BeeSmart_3PL_Contract_Management_Implementation_Plan_v1.4.md) |
| TV-01 | 已结束；只引用其 Agent/Provider 行为观察，不新增专项 TV 或准确率指标 |
| 新增持久业务模型 | 仅 `wd.contract.ai.run` |
| 交付记录 | 独立 ATR/IHR；CC-01 至 CC-05 全量回归；给出 CC-07 READY/BLOCKED |

## 1. 目标与范围

复用现有 BeeSmart Agent 对用户有权读取的合同附件提取候选台账数据、合同概要、注意事项及可提供的来源定位。用户在合同模块统一核对当前值与候选值、编辑最终值并一次确认写入。AI 输出仅供阅读合同、辅助填写档案和了解主要条款；不作为法律解释或业务决定依据。

本 CC 只新增一个持久业务模型 `wd.contract.ai.run`。Agent 不写合同、不生成合同风险、不调整合同生命周期或状态。保留 SRS FR-05 确认的六类 Business Skill、固定 JSON Schema、合同附件安全和已有合同 ACL/Record Rules/ORM 业务约束。

不实施第二期模板/Word 编辑/合同生成/自然语言查询，不建立专项 AI 引擎、通用队列、异步回调/持久恢复、额外确认/审批框架、Dataset 副本或更多持久模型；不设置专项提取准确率指标；不修改 Agent/Provider/Business API/Business Skill/Office Engine/ONLYOFFICE 依赖源码或其 Provider 配置，不修改 Docker 配置或固定测试主数据。

## 2. Agent 源码接口核验与接入决定

CC-00 已核验 `wd_agent` v`18.0.1.0.62`。登录用户经 `wd_agent/controllers/main.py` 的 `/wd_agent/send`（`auth="user"`、CSRF）提交消息和文件；Controller 检查 Thread 写权限/公司范围，在 SSE 请求中调用 `wd.agent.runtime.run_turn(thread, message)`。`run_turn` 按当前 ORM 用户核对 `agent.use` 和预算，上传当前 Message 的附件、解析 Skill/Knowledge，调用既有 Provider Responses 流并更新 Agent Usage Ledger。Provider 超时配置为 180 秒、SDK 自动重试为 0；该接口是请求内同步机制，无已核实的脱离请求队列、持久任务恢复或异步回调接口。

目标库实施时先安装已有 `wd_agent` 模块。合同服务在当前已认证用户 ORM 请求中创建 Agent Thread/Message 并调用与 Controller 相同的 `run_turn`。Message 关联已通过 CC-04 读取权限检查的原附件，不重新上传/复制合同附件。通过 Agent Thread 的手工 Skill 选择字段提交分类对应、已发布且当前用户可读的 Business Skill。合同服务另行执行 Controller 所做的 Thread 公司/写权限检查；`run_turn` 再核验 Agent capability 和预算。

选择此请求内调用是因为 `/wd_agent/send` 的上传参数会在 Agent Message 下新建附件副本，不符合复用不可变合同文件和避免副本的设计。直接调用既有 Runtime 方法使用同一 Provider、文件处理、Skill 解析、Usage Ledger 和请求生命周期，不构建另一请求/Provider 层。请求期间界面等待；Agent/Provider 失败和超时可见；每次重试创建新的 AI Run 并保留旧失败记录。运行中断时不承诺后台恢复。

`run_turn` 的通用工具列表包括数据读取工具及当前已启用 Business API；附件 Run 还会提供现有 Provider-hosted Code Interpreter。该解释器只接收本次 Run 上传的授权合同附件，用于 Provider 侧文件解析；Provider 的 `in_progress` 事件表示解析已经开始，不能声称在解释器启动前拦截。合同提取提示允许该文件处理，但禁止操作其他记录。合同适配器必须在任意 Odoo Function/Business API 的首个 `tool/running` 事件处关闭生成器；Agent 源码确认此事件位于 Odoo `_execute_tool` 前。Local Data Workspace 保持关闭，合同模块不注册合同写入 Business API，也不向 Agent 提供合同写入能力。若 Runtime 事件顺序/接口改变导致不能在 Odoo 函数分发前中止，或文件工具能访问本次附件以外的数据，CC-06 必须标记 BLOCKED，不得通过修改依赖源码补救。

六类 Skill 沿用 SRS FR-05：AI01 客户物流服务、AI02 供应商服务、AI03 租赁合同、AI04 采购合同、AI05 保险合同、AI06 保密及其他。沿用 `wd.contract.category.business_skill_code` 选择现有 Business Skill；不匹配、不唯一、未发布或当前用户无权读取时安全失败。不硬编码合同分类 Prompt。Business API 不参与此提取链路：Agent 不需搜索或修改合同业务数据，因而不增加合同 API、API 调用层或工具授权特例。

## 3. 单一结果模型及审计

`wd.contract.ai.run` 一行代表一次提取请求、候选审核及最终确认。记录合同/公司、CC-04 来源文档和版本/附件 checksum、发起人/时间、Skill code、Agent Thread/Message 引用、Schema 版本、候选 JSON、概要、注意事项、可用来源引用、运行/审核/失败/确认状态、最终用户确认快照和错误摘要。不得保存 Provider 密钥、完整合同文本或未经归一的全量 Provider 原始响应。

失败重试创建新记录，不覆盖先前候选或确认记录。已确认记录禁止再次写入或删除。确认快照包含写入字段的写前值与最终值、确认用户、确认时间和源文件版本。没有第二个持久任务、字段明细、尝试记录或确认模型；Agent 自有 Thread/Message/Usage Ledger 是现有依赖能力，不在合同模块复制。

Schema v1.0 延续 TDD/SRS：

```json
{
  "schema_version": "1.0",
  "candidate_data": [
    {"field_key": "main_end_date", "value": "2027-03-31", "status": "extracted"}
  ],
  "contract_summary": "",
  "attention_notes": [],
  "source_references": []
}
```

- 顶层或候选项中的无关字段忽略；仅识别合同档案字段白名单中的 `field_key`。
- `candidate_data` 是数组，每项值必须为字符串或 null；状态为 `extracted`、`missing`、`conflict`、`unclear`。
- 缺少值标为 `missing`；单个字段类型/状态局部错误或无法确认时标为 `unclear`、不填入默认待写值并提示核实；其余有效候选可继续显示。
- JSON 整体不可解析、Schema 主版本不支持或无有效候选数组时，本次标为失败；不产生可确认档案写入。
- 摘要和注意事项按字符串类型归一。来源引用可选；仅保留当前来源附件的页码、条款位置和短摘录，不接收模型指定的任意 attachment/document id。
- 宽松归一不等于宽松写入。最终写入重新校验字段白名单、字段类型、关联值、合同公司/访问权限和全部 Odoo 业务约束。

## 4. 用户审核、覆盖及确认

1. 合同负责人或其他当前合同写权限用户从合同文件记录发起提取。服务端检查当前用户对父合同的写权限、文档读取权、文件 checksum、公司访问范围及 Agent `agent.use` 能力。
2. 运行请求按现有 Agent 同步 Runtime 执行。只发送所选合同附件和分类 Skill；不创建公开链接、不复制文件、不进行合同业务查询或写操作。
3. 合同模块保存规范化候选、概要/注意事项和运行错误，并打开 AI Run 审核表单。审核页并列展示 AI 候选值和当前档案值；用户通过带标签的 Odoo 字段修改、补充或清空本次拟写入值，字段 inverse 合并到唯一 `review_values` JSON。清空表示不写该字段。原生 `jsonb` 控件只用于展示，不承担编辑。
4. 对已有字段，用户必须先看到当前值及候选值；若最终值将不同于当前值，须勾选明确覆盖现有值的开关。用户对整个本次修改只点击一次合同模块“确认并写入”。不再执行 Agent 的第二个确认流程。
5. 服务端重新核验合同/文档/附件权限、当前公司、源附件 checksum、字段白名单/类型、字段值及业务规则。若审核页打开后当前合同字段值已变化，要求重新审核，不以陈旧页面覆盖。所有值先整体验证再通过当前用户 ORM 的合同服务方法写入；任何异常整笔回滚。
6. 正式登记合同继续遵守七项必填约束；草稿允许未完成。受控服务不得写合同编号、公司、负责人、分类、签署/有效/履约状态、登记状态、共享授权、续约/变更历史、实际终止日或其他权限/生命周期字段。档案日期与主终止日期仍受既有 ORM 生命周期/预警联动保护。
7. 最终快照保存 before/after 与用户/时间/源文件版本。仅当前 `review` 运行可修改审核值和确认；确认记录不可重复确认或普通修改。用户之后重新提取时新建记录，旧快照留存。

## 5. 模型权限

- AI Run 需全局公司域并继承父合同 ACL/Record Rules：管理员按公司范围、负责人按本人/显式共享规则、授权只读用户按已生效共享规则读取。最终以 `contract.check_access()` 和 `document.check_access()` 服务端复验为准。
- 只有当前具备合同写权限的用户可创建运行、修改审核值、重试或确认；共享只读权限不能创建运行或写入。
- ordinary RPC `create/write/unlink` 不得设置状态、候选原文、发起人、来源记录、确认人或确认快照。只允许当前合同写权限用户在未确认运行上编辑最终审核字段；其余响应与确认记录由受控模型方法管理。物理删除禁用。
- 不使用 `sudo()` 执行合同/文件读取、合同档案写入、Skill 读取或确认。Agent 自身按当前用户检查 capability、公司预算及附件读取权限。
- 当前用户/访问公司/附件权限在运行启动及确认时重新检查。指定 Skill 必须当前用户可读。撤销合同共享后不能读取历史 AI Run/候选/附件或继续确认。

## 6. 测试范围及退出条件

### 自动化与组件测试

- 模型创建、用户/公司绑定、ACL/Record Rules、无权合同/附件/跨公司附件、共享撤销和签署文件权限拒绝。
- 运行使用当前用户、合同公司、同一 CC-04 只读附件及已发布分类 Skill；没有创建附件副本。
- Agent Runtime 成功响应可被归一；无关 JSON 字段忽略；局部无效字段转待核实而不丢失其他结果；不可解析 JSON/不支持版本/无候选结构失败。
- Provider-hosted Code Interpreter 只用于读取本次附件；Runtime 返回 Odoo Function/Business API 请求时，服务端在 `_execute_tool` 前关闭调用，业务函数未执行、合同档案无写入。
- 审核页显示当前值与候选值；用户修改/补充/移除最终字段；显式覆盖才改变已有值；用户只确认部分字段时其他字段保持不变。
- 非法字段、类型、日期、币种、金额/业务约束、必填项、源版本/值变化和 ACL 撤销都拒绝确认，且合同没有部分写入。
- 成功确认写入精确等于用户最终值，快照包含 before/after/actor/time/source；确认记录不能修改、删除或二次应用；重试产生新行并保留失败历史。
- `wd_agent`/Provider/预算/附件上传/调用超时异常可见且不影响合同档案；不依赖后台队列、异步回调或任务恢复。
- 保留 CC-01 至 CC-05 全量回归；不变更固定测试主数据、不调整既有用户权限。

### 通过/阻断

自动化及组件用例全部通过，且合同归档写入只有单一、受当前用户权限保护的用户确认入口，方可将 CC-06 代码和安全验收标记 PASS。真实 Provider 成功调用不是准确率 KPI，但如目标库没有已配置的现有 Provider，相关实时组件验收须单列 `BLOCKED`；不得复制 `odoo18e_llm` Provider 配置、显示密钥、假称 Mock 为真实调用或修改依赖配置。此环境限制不能抹去其他 ATR 实测证据；CC-07 结论应明确该限制对后续开发/最终验收的影响。

CC-06 不做完整浏览器业务 HVR。真实 Provider 下五份真实合同的用户端到端候选审核及最终数据核对仍按 CC-09 计划执行，不设专项提取准确率门槛。存在必需验收项 `BLOCKED`/`INCOMPLETE` 时不得宣称完整 CC-06 验收全部 PASS；ATR/IHR 必须分别记录实测与限制。

---

## 7. CC-06 实际 Runtime 边界澄清及本次补充授权

2026-12-22 用户明确授权在 `odoo18ce_contract` 安全复用 `odoo18e_llm` 既有 Provider 设置、调用真实 Provider 并使用一份已有合同 PDF；该具体授权只覆盖本次测试，不修改来源库、不输出密钥。源码核验发现 PDF 附件输入会向 Provider-hosted Code Interpreter 提供当前 Run 的上传文件 ID。此文件解析是既有 Agent Runtime 路径；为完成 PDF 提取，可在一次请求期间启用目标库 Hosted CI，随后恢复原值。Local Data Workspace 保持关闭。

该解释器只为 Provider 侧读取当前授权 PDF；它不能调用 Odoo ORM/Business API。合同适配器允许 `code_interpreter` 事件继续，但对任意 Odoo Function/Business API 仍在其执行函数 `_execute_tool` 之前阻断。本澄清不改变用户确认、权限边界、合同写入流程或新增模型范围。

文档结束 — CC-06 v1.0（冻结工作包，含经授权 Runtime 技术澄清）
