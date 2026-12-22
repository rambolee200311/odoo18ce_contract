# BeeSmart 3PL Contract Management — 第一期范围修订与冻结摘要 v0.2

| 项目 | 内容 |
|---|---|
| 日期 | 2026-12-22 |
| 状态 | 冻结基线核对摘要 |
| 当前基线 | SRS v1.2、Business Decisions v1.2、TDD v1.3、Implementation Plan v1.3、CC-04 v1.0 |
| 执行记录 | [CC-04 ATR v1.0](BeeSmart_3PL_Contract_Management_CC-04_ATR_v1.0.md)、[CC-04 IHR v1.0](BeeSmart_3PL_Contract_Management_CC-04_IHR_v1.0.md) |

## 1. 冻结的第一期与第二期边界

第一期 CC-00 至 CC-09 数量及既有划分不变；CC-00 至 CC-03 的关闭状态不变。CC-04 仅新增 `wd.contract.document`，实现合同文件档案、分类、上传/下载、版本历史、签署原件只读保护、附件权限及复用现有 ONLYOFFICE Document Server 的 PDF 只读预览。CC-06 仅实施 AI 合同条款辅助提取和候选结果审核/确认。

模板档案及模板版本、Word 在线编辑和保存回调、Agent 模板套用、合同草稿/文件生成及生成结果归档仍保留为第二期需求。本期不得开发、配置或验收这些能力；不删除其既有需求，也不新增第一期 CC。

## 2. U-24 到期规则

Business Decisions U-24 与 SRS、TDD、Implementation Plan 的生命周期和 UAT 口径一致：未确认续约候选不阻止合同按当前确认的主终止日期自动到期；到期后候选保留；确认续约候选只确认续约周期，不自动恢复合同有效状态；到期合同如需恢复有效，由授权用户另行确认。该行为已由 CC-03 交付，本次只同步文档并纳入后续回归/UAT，不重开 CC-03。

## 3. 冻结文档一致性核对

| 文档 | 冻结版本 | 核对结果 |
|---|---:|---|
| [SRS](../design/BeeSmart_3PL_Contract_Management_SRS_v1.2.md) | v1.2 | 第一/二期范围、U-24 生命周期及 UAT 验收口径一致；保留第二期原有需求。 |
| [Business Decisions](../design/BeeSmart_3PL_Contract_Management_Business_Decisions_v1.2.md) | v1.2 | U-23 记录期次边界，U-24 记录已确认续约/到期规则；Q-01 至 Q-09 及既有业务原则不变。 |
| [TDD](BeeSmart_3PL_Contract_Management_TDD_v1.3.md) | v1.3 | CC-04 单一文档模型、附件不可变和 OnlyOffice PDF 预览边界一致；不开发编辑回调；ngrok 只作为环境连通手段。 |
| [Implementation Plan](BeeSmart_3PL_Contract_Management_Implementation_Plan_v1.3.md) | v1.3 | CC-04、CC-06、CC-09 范围及 U-24 回归口径一致；CC-00 至 CC-09 数量不变。 |
| [CC-04 工作包](BeeSmart_3PL_Contract_Management_CC-04_v1.0.md) | v1.0 | 第一阶段验收仅为文件档案/权限/只读 PDF 预览及现有 callback 的负向安全验证；模板与 Word 功能留给第二期。 |

## 4. CC-04 执行边界及实际状态

- OnlyOffice 插件现有编辑回调经真实 Odoo HTTP 路由自动化验证：写入被模型边界拒绝，响应失败，合同附件字节与校验和保持不变；没有开发编辑回调，也没有修改第三方源码。
- 测试通过 Odoo ORM 将已配置的 Document Server 地址、JWT header/secret 安全配置到 `odoo18ce_contract`；密钥值未输出。源库 `odoo18e_llm` 仅只读访问。
- ngrok 只作为测试环境连接方式，不进入业务源码、视图、测试或预置数据。冻结摘要首次记录时没有活动隧道，OnlyOffice PDF 真实浏览器预览及隧道隔离验收当时为 `BLOCKED`。之后用户批准短时受限隧道并完成缺项验收；当前结果以本摘要的“执行结果补记”及独立 ATR/IHR 为准。
- 自动化测试和 CC-01/02/03 回归通过；详细测试边界、服务状态和遗留事项见独立 ATR/IHR。启动新公网隧道会扩大测试服务外部访问面，须先明确访问限制与批准，不能以本次测试授权推定该风险已确认。

## 5. 版本治理

SRS v1.0/v1.1、Business Decisions v1.0/v1.1、TDD v1.0/v1.1/v1.2、Implementation Plan v1.0/v1.1/v1.2 以及 CC-04 v0.1/v0.2 均保留为历史版本。当前冻结基线为 SRS v1.2、Business Decisions v1.2、TDD v1.3、Implementation Plan v1.3、CC-04 v1.0。首次冻结核对的阻断记录保留为当时状态；后续验收事实记录在独立 ATR/IHR 中，不改写历史结果。

## 6. 执行结果补记（2026-12-22）

- 按用户批准启动短时受限 ngrok HTTPS 隧道。临时 Odoo 仅允许 `odoo18ce_contract`，禁用数据库列表；隧道策略拒绝 `/web/database`。未修改持久 Docker/Compose 配置。
- Codex 内置浏览器通过合同文件表单打开现有 OnlyOffice PDF 预览，实际显示一页测试 PDF；数据库管理入口请求被策略拒绝。无内部令牌的文件内容请求未返回 PDF 内容，现有插件日志为缺少安全令牌。
- CC-04 最终自动化回归 36 项通过，包含 CC-01/02/03 回归。OnlyOffice 预览和隔离缺项已完成；用户已批准 ATR/IHR v1.0 并正式关闭 CC-04，状态 `PASS`；CC-05 `READY`。
- 隧道及临时 Odoo 已停止，临时外部文件基址已通过 ORM 清除，常驻 `127.0.0.1:8070` 多数据库服务已恢复。测试用户已停用、合同已归档；一条合成 PDF 文件档案按不可物理删除规则保留，固定主数据未修改。

---

文档结束 — 范围修订 v0.2（冻结核对摘要及执行结果补记）
