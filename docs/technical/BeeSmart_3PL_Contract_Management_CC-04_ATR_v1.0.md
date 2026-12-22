# BeeSmart 3PL Contract Management — CC-04 自动化测试报告（ATR）v1.0

| 项目 | 实测 |
|---|---|
| 日期 | 2026-12-22（Asia/Shanghai） |
| 目标环境 | Docker Odoo 18，`127.0.0.1:8070` |
| 目标数据库 | `odoo18ce_contract` |
| 模块 | `wd_contract` 18.0.4.0.0；`onlyoffice_odoo` 已安装 |
| 冻结基线 | SRS v1.2、Business Decisions v1.2、TDD v1.3、Implementation Plan v1.3、CC-04 v1.0 |
| 总体结果 | **PASS，已由用户正式关闭 CC-04**：自动化、CC-01/02/03 回归及 OnlyOffice PDF 浏览器组件验证全部通过。 |

## 1. 自动化测试

最终执行命令（Compose 项目目录；目标数据库明确指定）：

```sh
WD_CONTRACT_REPO_ROOT=/Users/lijianqiang/Documents/odoo18ce_contract \
docker compose \
  -f 'compose.yaml' \
  -f '/Users/lijianqiang/Documents/odoo18ce_contract/compose.ipcc03-l2.override.yaml' \
  run --rm --no-deps odoo \
  -d odoo18ce_contract \
  -u wd_contract \
  --test-enable \
  --test-tags /wd_contract \
  --i18n-overwrite \
  --stop-after-init \
  --http-port=8092
```

**最终结果：** 36 个选定测试通过，0 failures、0 errors，退出码 `0`；最终批次耗时约 12 秒。包含 CC-01、CC-02、CC-03 回归和 6 个 CC-04 文档/权限/翻译/callback 测试。

**重跑历史：** 初始三轮运行分别暴露翻译未导入、callback 测试 JWT 夹具不完整、响应断言类型错误；修正后完整 35 项回归通过。进一步审阅退出条件后，补充未共享/已撤销共享/跨公司文档读取拒绝测试，最终 36 项全量测试再次通过。没有删除用例、降低权限或修改固定测试主数据。

覆盖内容：

- CC-01/02/03 已交付模型和权限回归。
- CC-04 文档合同/公司绑定、版本链、独立附件、签署原件不可变、附件 ORM 写入/删除拦截。
- 负责人和共享只读用户访问；未共享、撤销共享、跨公司读取被拒绝；读者不能创建文件。
- 简体中文、荷兰语文档字段翻译。
- 现有 `onlyoffice_odoo` callback HTTP 路由负向安全测试：调用到达 callback；`ir.attachment.write()` 被合同附件保护拒绝；响应失败，附件原始字节和 checksum 未改变。仅外部文件下载返回在测试中 stub；Odoo callback 路由、ACL 和附件 ORM 保护实际执行。没有开发或修改 callback。

## 2. 静态与组件检查

| 检查 | 结果 | 证据/限制 |
|---|---|---|
| Python 编译 | PASS | 自研 Python/测试文件经 `py_compile`。 |
| XML 视图解析 | PASS | `lxml` 解析合同档案视图通过。 |
| `zh_CN.po` / `nl_NL.po` | PASS | `msgfmt --check` 均通过；最终模块升级后翻译用例通过。 |
| 模块安装与依赖 | PASS | `wd_contract` 18.0.4.0.0 与 `onlyoffice_odoo` 在目标库均为 installed。 |
| OnlyOffice callback 附件写保护 | PASS | 自动化请求既有真实 Odoo callback 路由；附件内容及 checksum 不变。 |
| OnlyOffice PDF 浏览器预览 | PASS | Codex 内置浏览器通过文档表单打开预览；OnlyOffice 画面显示合成 PDF 的第 1/1 页和预期文字。 |
| 外部数据库管理/列表隔离 | PASS | 临时实例限制到目标数据库并禁用数据库列表；ngrok 流量策略拒绝 `/web/database`，浏览器访问管理器返回非成功响应。 |
| 无令牌的直接附件访问 | PASS（拒绝访问） | 浏览器显示通用 500 错误页且没有 PDF 内容；现有插件日志为缺少安全令牌。未修改第三方模块。 |

## 3. OnlyOffice 与内置浏览器记录

- `onlyoffice_odoo` 已安装。目标库已有 Document Server 内/外地址、JWT header 和 JWT secret 参数；密钥值没有读取/输出。宿主 ngrok 配置有效但原先没有活动隧道。
- 经批准启动短时 HTTPS ngrok 隧道；以临时运行参数 `--db-filter='^odoo18ce_contract$' --no-database-list` 启动 Odoo，并通过临时 ngrok Traffic Policy 拒绝 `/web/database`。没有修改 Compose、Dockerfile 或持久 Docker 配置。
- 目标库 `onlyoffice_connector.doc_server_odoo_url` 仅在验证期间由 Odoo Shell ORM 设置为临时隧道地址；Document Server 成功取回带授权令牌的文件并在 OnlyOffice 浏览器 iframe 渲染合成 PDF。画面显示页数 `1 of 1` 及 `CC-04 OnlyOffice Preview Fixture`。
- 合同文档表单中的 `Preview PDF` 按钮可启动现有插件只读预览；集成配置为 `mode=view`、`edit=false`。现有保存 callback 已由自动化确认不能改写附件字节。
- 浏览器请求 `/web/database/manager` 时 ngrok 策略阻断请求，浏览器返回 `net::ERR_HTTP_RESPONSE_CODE_FAILURE`。其他数据库由 Odoo 的单库 `db-filter` 排除，数据库列表功能关闭。
- 未授权直连 `/onlyoffice/file/content/<attachment_id>` 且不带内部令牌时，浏览器仅显示通用 500 页面，无文件内容。目标库 Odoo 日志记录现有插件抛出“missing security token”；属于依赖模块当前拒绝方式，本次未修改第三方源码。
- 验证用专用用户登录浏览器，查看合同/文件记录并打开 OnlyOffice。隧道结束后已清除临时 Odoo 外部基址参数、停用该用户并归档测试合同。

## 4. 用例判定

| 验收项 | 结论 |
|---|---|
| 唯一新增持久业务模型 `wd.contract.document`、版本和附件隔离 | PASS |
| 公司、负责人、共享授权及撤销后的附件访问边界 | PASS（自动化） |
| 签署原件/已登记附件不可写、不可删 | PASS（自动化及 ORM callback 负向验证） |
| OnlyOffice 编辑 callback 不能覆盖合同附件 | PASS（真实 Odoo HTTP 路由自动化验证） |
| OnlyOffice Document Server 取回并在内置浏览器只读显示 PDF | PASS |
| 未授权浏览器访问数据库管理入口被隧道策略拒绝 | PASS |
| CC-01、CC-02、CC-03 全量回归 | PASS（36 项最终完整批次中） |
| i18n、静态检查 | PASS |

## 5. 结论

CC-04 全部必需自动化、附件权限和 OnlyOffice 组件验收通过，工作包结论 **PASS**。用户已批准本 ATR/IHR v1.0 并正式关闭 CC-04；`CC-05 READY/BLOCKED` 结论为 **READY**。

一个合成 PDF 验收文档依照已冻结的文件历史不可删除规则保留在测试库；其合同已归档、测试用户已停用，文档备注标明为测试夹具。固定测试主数据未改，真实合同样本未使用。`odoo18e_llm` 仅只读。测试完成后 ngrok 已关闭，临时外部基址已从目标库删除，原 8070 多数据库服务已恢复。

没有实施模板、Word 编辑/保存 callback、Agent 模板套用或合同生成；没有设置专项 AI 提取准确率指标；没有重开 CC-00 至 CC-03 或增加 CC。

---

文档结束 — CC-04 ATR v1.0（PASS）
