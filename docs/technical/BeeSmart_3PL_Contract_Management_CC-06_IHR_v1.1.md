# BeeSmart 3PL Contract Management — CC-06 实施记录（IHR）v1.1

| 项目 | 结果 |
|---|---|
| 状态 | **PASS；CC-06 正式关闭** |
| 日期 | 2026-12-22 |
| 目标环境 | Odoo Docker 8070，Compose 项目 `ipcc03-l2` |
| 目标数据库 | `odoo18ce_contract` |
| 实施报告 | [CC-06 ATR v1.1](BeeSmart_3PL_Contract_Management_CC-06_ATR_v1.1.md) |
| 工作包 | [CC-06 v1.0](BeeSmart_3PL_Contract_Management_CC-06_v1.0.md) |

## 1. 实施过程

1. 按通用 `odoo-docker-dev` Skill、项目 `Docker-Odoo-Development-Guide.md` 与 CC-06 v1.0 核验 Docker/Odoo 环境及 Agent 源码，不改 Agent 底层源码。
2. 通过 `odoo-bin shell` Odoo ORM 只读核验 `odoo18e_llm` Provider 参数：现有 API Key 与 Model 已配置，Base URL 为空。来源事务回滚；目标库此前三项参数均未设置。
3. 用户明确授权后，在一个 Odoo Shell 进程中仅读取来源库的必要 Provider 参数，通过目标库另一个 Odoo ORM Environment 写入 API Key/Model 参数。没有打印参数值、写入来源库或拷贝价格数据。目标 Base URL 仍为空，Agent 使用默认端点。
4. 目标库通过 Odoo Shell ORM 复核唯一可用的持久合同负责人用户为 ID 2。该用户有目标公司访问权、负责人组以及 System Administration 组；以该 UID（`env.su=False`）创建合同 ID 937 和文档 ID 143。来源文件为已授权 SHBH PDF，大小 1,772,080 bytes；附件 `check_access('read')` 成功。
5. 首次 Runtime 调用遇 Hosted CI 开关关闭而在 Responses 前失败；AI Run 38 保留，Usage Ledger 记录 0 Responses。第二次临时启用 Hosted CI 后，旧合同适配器把 `code_interpreter` 文件事件也拒绝；Run 39 的 Responses stream 中断、计量 pending，Agent 成功删除其远端临时文件。没有 Odoo Function/Business API 调用。
6. 源码核验确认 PDF Runtime 自动把本次附件作为 Hosted CI 文件输入；`code_interpreter.in_progress` 事件已表示 Provider 侧文件处理启动，而 Odoo Function 的 `tool/running` 事件位于 `_execute_tool` 前。为符合“允许现有文件处理、禁止业务副作用”的 CC-06 目标，调整合同适配器与提示：允许 Hosted CI 处理本次文件，仍在任何 Odoo Function/Business API 执行前停止；Local Data Workspace 保持关闭。同步更新 TDD v1.5、Implementation Plan v1.4 和 CC-06 v1.0 的技术边界澄清及测试覆盖。
7. 增加自动化边界测试：允许 Provider 文件解释器事件，模拟 Odoo Business API 函数事件后生成器立即终止，函数副作用代码未运行。模块升级前先停止常驻 Odoo，执行完整测试后再恢复：

   ```sh
   WD_CONTRACT_REPO_ROOT=/Users/lijianqiang/Documents/odoo18ce_contract docker compose \
     -f '/Users/lijianqiang/Documents/odoo18e_llm/BeeSmart Agent/dev-env/ipcc03-l2/compose.yaml' \
     -f '/Users/lijianqiang/Documents/odoo18ce_contract/compose.ipcc03-l2.override.yaml' \
     run --rm --no-deps odoo -d odoo18ce_contract -u wd_contract --i18n-overwrite \
     --test-enable --test-tags /wd_contract --log-handler=odoo.tests.result:INFO \
     --stop-after-init --http-port=8092
   ```

   实际结果 **57 tests loaded, 0 failed, 0 errors**。一次性测试容器正常退出；常驻 `odoo` 服务以原 Compose 配置重启并保持运行。
8. 为最后一次真实 PDF 调用，仅在请求期间将目标 `wd_agent.hosted_ci_runtime_enabled` 设为 `True`。Local Data Workspace 保持 `False`。以用户 ID 2 发起提取；运行结束后 `finally` 将 Hosted CI 恢复为原值 `False`。Agent 从 `contract.ai.customer_logistics` 发布 Skill 版本 1 读取规范，完成一次 Responses。Usage Ledger 记录 4 次 Provider-hosted CI 调用、0 次 Odoo Function、14,269 输入 Token、2,090 输出 Token、37,048 ms；目标库没有对应价格表，精确费用未知。
9. 最终用户审核只选择 `summary` 一项，以带标签的 `review_summary` 输入字段编辑候选并通过 `action_confirm()` 写入。合同字段更新和 AI Run 确认快照在同一 Odoo ORM 事务提交。ORM 复核合同值、快照 after、用户、来源 checksum 和版本一致。
10. 删除容器 `/tmp/cc06-live-sample.pdf` 并确认文件不存在。数据库中的受控测试合同、文档附件、两条失败运行和一条确认运行保留作审计；数据库记录由 ORM 创建，未删除/改写既有主数据。

## 2. 实际交付与数据边界

### 文件变更

- `wd_contract/models/contract_ai_run.py`：允许现有 Provider Code Interpreter 读取当前附件；所有 Odoo Function/Business API 仍在 Odoo `_execute_tool` 前阻断。
- `wd_contract/tests/test_contract_ai.py`：验证 Provider 文件处理事件可继续、Odoo Function 业务副作用不能触发。
- `wd_contract/i18n/zh_CN.po`、`wd_contract/i18n/nl_NL.po`：更新拦截错误翻译。
- `docs/technical/BeeSmart_3PL_Contract_Management_TDD_v1.5.md`、`Implementation_Plan_v1.4.md`、`CC-06_v1.0.md`：记录真实 Runtime 的附件工具边界和授权例外。
- `docs/technical/BeeSmart_3PL_Contract_Management_CC-06_ATR_v1.1.md`：自动化与 Provider 集成实测。
- `AGENTS.md`：更新 CC-06 PASS、CC-07 Draft 状态和目标测试库 Provider 状态。

### 数据库与配置

- `wd_contract` 保持 18.0.6.0.0；`wd_agent` 18.0.1.0.62；`onlyoffice_odoo` 18.0.5.3.0。
- 目标库保留本次授权复用的 Provider API Key/Model 参数。无明文值进入命令输出、日志文件、文档或 Git。来源 `odoo18e_llm` 仅读取，未修改。
- `wd_agent.hosted_ci_runtime_enabled=False`，Local Data Workspace 保持 `False`；不存在持续启用的 Hosted CI 通道。
- 已发布六类 Skill 与此前分类映射未改动。
- 真实组件样本：合同 ID 937、文档 ID 143、AI Run ID 38/39/46；ID 46 confirmed。只写入一项人工修改后的摘要；保留失败/中断历史，不重复确认或删除记录。
- 未改用户/角色、固定测试主数据、Other DB、Provider 价格表、Agent/ONLYOFFICE 源码、Docker/Compose 配置或容器镜像。

## 3. 验证结果与遗留边界

- **CC-06：PASS。** 自动化、真实 Provider/文件/Skill/Runtime、JSON 归一、候选修改、用户确认写入、Usage Ledger 和运行审计均完成。
- **Odoo 工具安全：PASS。** 实际响应没有调用 Odoo Function；自动化测试验证意外 Business API/Function 会在实际执行前终止。Provider 侧 Hosted CI 只读取当前 Run 文件，不访问 Odoo 业务记录。
- **费用统计：部分。** Usage/token/时长完整，但目标数据库缺少该模型及 Hosted CI 的价格版本，Ledger 以 `rate_missing`/`cost_status=partial` 留痕；没有估算费用或复制价格数据。
- **最小权限现场角色限制：** 目标库唯一已持久化 owner 用户同时拥有 System Administration 组。实际确认 UID 2 不是 Odoo superuser，但该调用本身不能代表一个没有系统管理员组的 owner；普通 owner/reader 权限隔离由自动化用例覆盖。未创建/改造用户规避该限制。
- **Runtime 日志：** 现有 `wd_agent` 日志会做常见密钥/PII 脱敏，但保留其他请求/响应诊断内容。真实请求日志仍由原有 Docker/Odoo 日志机制留存；未修改第三方源码或篡改日志。ATR/IHR 不包含运行输出或合同条款。
- 未执行完整浏览器 HVR，未实施 CC-07。最终 Docker 检查显示容器 `bee-smart-ipcc03-l2-odoo-1` 为 `Up`，端口映射仍为 `127.0.0.1:8070->8069/tcp`；`http://127.0.0.1:8070/web/login` 返回 HTTP 303 登录重定向，服务可达。

## 4. CC-07 结论

**CC-07 READY。** 已独立形成 [CC-07 v0.1 Draft](BeeSmart_3PL_Contract_Management_CC-07_v0.1.md)。本次没有安装/配置导入功能、导入合同数据或运行 CC-07 测试；等待 CC-07 工作包评审。

---

文档结束 — CC-06 IHR v1.1（PASS）
