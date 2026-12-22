# BeeSmart 3PL Contract Management — CC-04 实施记录（IHR）v1.0

| 项目 | 实际记录 |
|---|---|
| 日期 | 2026-12-22（Asia/Shanghai） |
| 工作包 | CC-04 v1.0，合同文件档案、版本管理、权限和 ONLYOFFICE PDF 预览 |
| 环境 | Docker Odoo 18，常驻服务 `127.0.0.1:8070`；Compose 项目 `ipcc03-l2`；项目 override 挂载 `wd_contract` |
| 数据库 | `odoo18ce_contract`；参数源 `odoo18e_llm` 只读 |
| 对应 ATR | [CC-04 ATR v1.0](BeeSmart_3PL_Contract_Management_CC-04_ATR_v1.0.md) |
| 结果 | **CC-04 正式关闭 PASS；CC-05 READY** |

## 1. 实施时间线

1. 按冻结的 SRS v1.2、Business Decisions v1.2、TDD v1.3、Implementation Plan v1.3 和 CC-04 v1.0，以及已生效的一次性授权开展实施。
2. 使用既有项目级 Compose override 将本项目 `wd_contract` 源码只读挂入 Odoo addons path；没有修改其他项目源码或第三方源码。
3. 安装既有 `onlyoffice_odoo`，升级 `wd_contract` 至 18.0.4.0.0；增加唯一持久模型 `wd.contract.document`、合同文件视图、ACL/Record Rules、附件不可变保护、测试和英/中/荷翻译。
4. 执行模块自动化和 CC-01/02/03 全量回归。初始迭代修复翻译加载及 callback 测试夹具/断言；后来补充共享撤销、未共享用户和跨公司读取拒绝测试。最终 36 个用例全部通过。
5. 用 Odoo Shell ORM 检查 OnlyOffice 参数。原配置已有 Document Server 地址和 JWT 参数；目标库的 Odoo 文件服务外部地址初始为空。用户批准短时受限隧道后，设置临时 Odoo HTTPS 文件基址。
6. 停止常驻 Odoo，启动临时 Odoo：仅 `odoo18ce_contract` 的 `db-filter`、`--no-database-list`，端口只绑定宿主 `127.0.0.1:8070`。临时 ngrok Traffic Policy 拒绝所有 `/web/database` 请求。启动时沙箱先返回本地 bind 权限错误，获授权后经受控提权启动成功。
7. 创建专用 CC-04 浏览器测试用户及合成 PDF 测试合同/文档；通过 Codex 内置浏览器进入合同文档表单并点击 `Preview PDF`。OnlyOffice 成功显示 1 页合成 PDF；数据库管理器请求被隧道策略拒绝；无令牌直接附件请求未返回 PDF 内容。
8. 关闭 ngrok 隧道和临时 Odoo 实例，ORM 清除临时 Odoo 外部基址、停用测试用户并归档测试合同。恢复原常驻 8070 服务并完成只读核验。

## 2. 代码及基线交付

- `wd_contract/models/contract_document.py`：新增唯一持久模型 `wd.contract.document`；文件合同/公司绑定、版本信息、父合同权限检查、签署原件及所有已登记附件不可变保护；下载和现有 OnlyOffice PDF 预览动作；阻止附件层直接修改/删除和现有 callback 覆盖。
- `wd_contract/views/contract_document_views.xml`：文档列表/表单、版本历史、新版本、下载和预览入口。
- `wd_contract/security/contract_rules.xml`、`wd_contract/security/ir.model.access.csv`：公司规则及管理员、负责人、共享只读用户权限。
- `wd_contract/tests/test_contract_document.py`：文档版本和不可变、共享读写、授权撤销、未共享、跨公司隔离、翻译及真实现有 callback 路由负向验证。
- `wd_contract/__manifest__.py`、模型/测试加载声明及 `wd_contract/i18n/zh_CN.po`、`nl_NL.po`：依赖、数据文件及简中/荷兰语翻译。
- 冻结业务/技术基线：Business Decisions v1.2、SRS v1.2、TDD v1.3、Implementation Plan v1.3、CC-04 v1.0；U-24 与第一/二期范围一致性核对见[冻结摘要](BeeSmart_3PL_Contract_Management_Phase1_Scope_Change_Summary_v0.2.md)。

没有修改 ONLYOFFICE 插件、Document Server 或 BeeSmart Agent 源码；没有开发编辑保存 callback、Word 编辑、模板或合同生成能力。

## 3. 测试数据与数据库影响

- 数据库检查、配置和测试记录建立/清理均通过目标库 `odoo18ce_contract` 的 `odoo-bin shell` 和 Odoo ORM。未使用 psql、psycopg2、直连数据库或 `env.cr.execute()`。
- `odoo18e_llm` 仅 ORM 只读检查。没有在该库安装模块、修改参数或写业务数据；secret 没有输出。
- 目标测试库安装 `onlyoffice_odoo`，升级 `wd_contract`，新增模型/视图/ACL/Record Rules/翻译，并临时设置 `onlyoffice_connector.doc_server_odoo_url`。该外部地址在隧道关闭前已通过 ORM 删除；最终只读检查确认该键不存在，其他 Document Server/JWT 配置保留且未读取密钥。
- 测试用公司为既有 `res.company(5)`「BeeSmart Logistics B.V.」，没有创建或修改公司、币种、分类、状态等固定测试主数据。
- 浏览器验收临时用户：ID `343`，已设为 inactive。验收合同：ID `384`，已归档。合成 PDF 文档：`wd.contract.document(21)`，附件 ID `2227`。文档备注已标注为 synthetic CC-04 preview fixture。
- 文档模型按冻结数据完整性规则禁止物理删除；因此该一页合成 PDF 档案保留一条。对应合同已归档、用户已停用，不是固定主数据或真实业务合同。测试自动化创建的数据在测试事务内回滚。
- 没有修改 Docker Compose、Dockerfile、持久卷或第三方项目配置；没有删除数据库/容器/卷。没有更改固定测试主数据或既有用户权限。

## 4. OnlyOffice 与隧道安全实测

- 使用宿主已安装的 ngrok 3.39.13；配置文件有效。获批后启动临时动态 HTTPS 隧道，域名仅在临时目标库运行参数中使用，不写入 Python、XML、JavaScript、预置数据或 Git。隧道运行约 4 分钟 20 秒后关闭；具体动态地址不作为持久配置记录。
- 临时 Odoo 只匹配 `^odoo18ce_contract$`，并使用 `--no-database-list`；进程只通过 `127.0.0.1:8070` 本地绑定。临时 ngrok Traffic Policy 对 `/web/database` 路径返回拒绝；浏览器管理器请求为 `net::ERR_HTTP_RESPONSE_CODE_FAILURE`。没有将共享数据库列表/管理入口暴露在公网。
- 测试账号通过 Contracts → Contract Documents 打开 `CC-04 OnlyOffice Preview Fixture`。点击 `Preview PDF` 后，已有 `office.beesmartsys.eu` Document Server 通过临时 HTTPS 文件基址读取带插件内部授权令牌的测试附件，并在浏览器 iframe 显示 1/1 页和预期标题文字。
- 现有预览路由提供 `mode=view` 和 `edit=false`，浏览器显示 OnlyOffice PDF viewer。现有编辑 callback 自动化路径不能写入合同附件，字节和 checksum 未变。
- 未授权直接请求文件内容路由且不带内部令牌时，浏览器显示通用 `500 Internal Server Error`，没有返回 PDF 内容。Odoo 日志确认是现有 ONLYOFFICE 插件缺少安全令牌的拒绝异常；本次没有修改依赖模块。报告将这项既有 HTTP 错误状态如实记录为“内容访问拒绝”，不宣称插件返回 403。
- 未验证第二期 Word 在线编辑或 callback 保存功能；这些不属于 CC-04。

## 5. 服务恢复及最终状态

- 临时 ngrok 会话已收到正常 stop 请求并退出；临时 Odoo run 容器已停止。
- 原 Compose Odoo 容器 `bee-smart-ipcc03-l2-odoo-1` 已由 `docker compose up -d odoo` 恢复；最终 `compose ps` 显示 `Up`，宿主端口仍为 `127.0.0.1:8070`。
- 恢复后配置仍为原多数据库模式，临时 `db-filter`、`--no-database-list` 和 ngrok Traffic Policy 均未写入 Compose/Odoo 常驻配置。
- 恢复后通过 Odoo Shell ORM 只读确认：目标库正确；`doc_server_odoo_url` 参数不存在；验收用户 inactive、验收合同 archived、文件档案保留 1 条。只读事务以 rollback 结束。
- 临时 Traffic Policy 文件位于 `/private/tmp`，不属于项目配置；实施结束时清理。

## 6. 结论与交接

**CC-04 状态：已正式关闭 PASS。CC-05：READY。** 用户于 2026-12-22 批准本 ATR/IHR v1.0 并正式关闭 CC-04。文件/权限自动化、CC-01/02/03 全量回归、现有 callback 附件写保护、OnlyOffice 真实浏览器 PDF 渲染和隧道数据库管理隔离均已验证。

第一/二期分界保持冻结：CC-04 仅文件档案与 PDF 只读预览；模板、Word 编辑/回调、Agent 模板套用和合同生成仍属第二期。未增加 CC、未修改 CC-00 至 CC-03 结果。

---

文档结束 — CC-04 IHR v1.0（实施记录；正式关闭 PASS，CC-05 READY）
