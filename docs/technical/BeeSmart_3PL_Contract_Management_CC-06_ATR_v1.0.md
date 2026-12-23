# BeeSmart 3PL Contract Management — CC-06 自动化测试报告（ATR）v1.0

| 项目 | 结果 |
|---|---|
| 状态 | **BLOCKED（自动化/组件回归 PASS；真实 Provider 集成必需项 BLOCKED）** |
| 日期 | 2026-12-22 |
| 测试数据库 | `odoo18ce_contract` |
| 模块 | `wd_contract` 18.0.6.0.0 |
| Agent | `wd_agent` 18.0.1.0.62 |
| 预置工作包 | [CC-06 v1.0](BeeSmart_3PL_Contract_Management_CC-06_v1.0.md) |
| 技术基线 | [TDD v1.5](BeeSmart_3PL_Contract_Management_TDD_v1.5.md) |

## 1. 环境与执行命令

使用既有项目级 Compose override 和 Odoo Docker 8070 实例。测试镜像为 `local/beesmart-odoo:ubuntu24-python311-arm64`；该共享镜像不构成独立 Odoo CE 运行证据。

```sh
WD_CONTRACT_REPO_ROOT=/Users/lijianqiang/Documents/odoo18ce_contract docker compose \
  -f '/Users/lijianqiang/Documents/odoo18e_llm/BeeSmart Agent/dev-env/ipcc03-l2/compose.yaml' \
  -f '/Users/lijianqiang/Documents/odoo18ce_contract/compose.ipcc03-l2.override.yaml' \
  run --rm --no-deps odoo -d odoo18ce_contract -u wd_contract --i18n-overwrite \
  --test-enable --test-tags /wd_contract --log-handler=odoo.tests.result:INFO \
  --stop-after-init --http-port=8092
```

最终运行摘要：Odoo 报告 **57 tests loaded, 0 failed, 0 errors**。其中 CC-06 9 项自动化覆盖与 CC-01 至 CC-05 回归一并运行。测试中记录 `Contract file attachments are immutable; create a new version` 的 OnlyOffice callback 错误是 CC-04 只读保护的预期负向测试，不是测试失败。

## 2. CC-06 自动化及组件结果

| 验收点 | 结果 | 证据 |
|---|---|---|
| 固定 Schema 归一、无关字段忽略、局部错误待核实 | PASS | 覆盖未知字段忽略、缺值和类型错误隔离、来源伪造 document ID 丢弃 |
| 全局格式错误拒绝 | PASS | 非 JSON、不支持 Schema 版本、无候选条目均拒绝进入可确认态 |
| 当前值/候选值与用户最终值审核 | PASS | ORM 测试核验审核值、显式覆盖、用户修订及部分字段保留；最终输入为带标签普通 Odoo 字段，inverse 汇入唯一 `review_values` JSON |
| 显式覆盖已有值及不可变确认快照 | PASS | 未勾选覆盖时拒绝；确认后快照留存 before/after、用户和来源版本；重复确认、修改快照、删除均拒绝 |
| 白名单、字段类型、陈旧值与原子写入 | PASS | 非白名单字段/日期格式错误/审核期间档案变化拒绝，且合同无部分写入 |
| 权限隔离 | PASS | 未授权只读用户不能读取或创建运行；确认再次检查合同、附件、公司和当前 ACL |
| Agent 工具调用前拦截 | PASS | 假事件流在 Runtime 首个 running-tool 事件处关闭，工具副作用未执行 |
| 失败留痕及重试 | PASS | 失败运行保留，新运行重试，不覆盖历史 |
| CC-01 至 CC-05 完整回归 | PASS | 同一 `/wd_contract` 套件内运行，0 failures、0 errors |
| Agent 真实 Provider 请求/响应组件 | **BLOCKED** | 目标数据库无既有 Agent Provider 配置参数；按边界未复制其他数据库配置或修改密钥 |
| 浏览器端真实 AI 审核 HVR | 按计划后移 | CC-06 不做全业务 HVR，安排 CC-09 使用真实 Provider 和授权样本验收 |

## 3. Provider 与数据访问结果

运行环境经 Odoo Shell ORM 复核：`wd_contract` 18.0.6.0.0、`wd_agent` 18.0.1.0.62、`onlyoffice_odoo` 18.0.5.3.0 均已安装；六个合同提取 Skill 已发布并由七个预置合同分类映射。目标库下列 Agent 配置键不存在：`wd_agent.openai_api_key`、`wd_agent.model_id`、`wd_agent.openai_base_url`。只检查键是否存在，未读取或输出任何密钥值。

因此没有向真实 Provider 发送请求，也未消耗 Provider Token/费用。Agent 源码确认缺少 API Key 时会在网络请求前报配置错误。未伪装 Mock 为真实 Provider 证据。真实调用、用时、Token 和费用在本 CC 均为“不适用/未发生”，须在目标库既有 Provider 可用后由 CC-09 记录。

最终 ORM 只读检查显示 `wd.contract.ai.run` 持久记录为 0；TransactionCase 创建的合同、附件、用户和 AI Run 随测试事务回滚。未改动固定测试主数据、既有用户角色、Agent 源码、Provider 配置、Docker 配置或其他数据库。

## 4. 静态与安装检查

- `python3 -m py_compile`：模型、自动化测试、Skill 初始化脚本通过。
- XML：AI 视图、AI 安全规则和分类数据文件通过 XML 解析；本次模块升级成功载入模块视图/安全数据。
- 简体中文及荷兰语 PO：Babel 解析通过。
- `git diff --check`：通过。
- 原生 Odoo `jsonb` 控件源码为只读文本展示，因此最终审核值改用带标签的普通可编辑表单字段；用户清空字段表示本次不应用该字段，不清除已有合同事实。对应字段 inverse、ORM 路径已在最终全量套件验证。
- 浏览器页面只检查服务可用性：宿主机 `curl -L http://127.0.0.1:8070/web/login` 返回 HTTP 200；未执行 AI 审核页面端到端操作。

## 5. 失败和重跑历史

1. 初始聚焦用例有 1 项错误：用例未勾选明确覆盖，却期望覆盖现有合同名称。此行为正是冻结约束要求；修正用例以勾选覆盖，不放宽服务端规则。随后聚焦 9 项通过。
2. 曾尝试在 TransactionCase 临时用户上直接探测 Agent Runtime。Runtime 的 Usage Ledger 使用独立 cursor，临时用户未提交导致 Ledger 外键失败；目标库同时缺 Provider Key，未发出 Provider 请求。该探索测试被移除，未作为通过证据；测试事务回滚，无残留数据。Agent 接口结论以已审阅源码和“工具执行前拦截”自动测试为依据。
3. 发现 Odoo 原生 JSONB 控件不可编辑后，补充可编辑字段和测试，重新升级模块并运行完整 57 项套件，0 failed、0 errors。
4. 首次宿主 HTTP 探测处于受限执行上下文，无法连接本机端口；改用授权宿主访问后确认 8070 返回 HTTP 200。Odoo 容器一直运行，未重建。

## 6. 结论

**自动化与组件回归 PASS；CC-01 至 CC-05 回归 PASS；CC-06 整体当前 BLOCKED。** 阻断仅为目标库缺少已授权可用的真实 Provider 配置，未执行真实 Agent/Provider 响应验证。不得据此宣称 CC-06 完整验收或关闭。CC-07 历史导入不依赖该 Provider，可进入下一工作包；CC-09 仍须解决 Provider 可用性并完成真实浏览器端端到端验收。CE 独立运行验证也仍在 CC-09 范围。

---

文档结束 — CC-06 ATR v1.0
