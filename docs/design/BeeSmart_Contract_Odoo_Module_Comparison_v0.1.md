# BeeSmart 3PL ERP — Odoo 合同管理模块横向分析报告

| 项目 | 内容 |
|---|---|
| 版本 | v0.1 |
| 日期 | 2026-12-22 |
| 平台 | Odoo 18 CE |
| 需求基准 | BeeSmart Contract SRS v0.3 |
| 状态 | 技术选型参考 |

## 1. 核心结论

建议独立开发 `wd_contract`，不将 OCA Agreement、Agreement Legal 或 Contract 设为强制依赖。复用 Odoo 原生服务、BeeSmart Agent 和 ONLYOFFICE，借鉴 OCA 的档案、版本、预警及周期计算设计。

| 对比项 | OCA Agreement | OCA Contract | BeeSmart Contract |
|---|---|---|---|
| 定位 | 商业协议管理 | 周期性合同计费 | 合同档案、期限、续约及履约风险 |
| 主模型 | `agreement` | `contract.contract` | TDD 确定 |
| 财务依赖 | 较轻 | 深度关联会计 | 本期不执行财务业务 |
| AI | 基础源码未体现 | 基础源码未体现 | 复用 BeeSmart Agent |

## 2. OCA Agreement

源码：[OCA/agreement 18.0](https://github.com/OCA/agreement/tree/18.0)，[主模型](https://github.com/OCA/agreement/blob/18.0/agreement/models/agreement.py)。

| 字段 | 含义 | 适用性 |
|---|---|---|
| code | 协议编号 | 调整唯一性规则 |
| name | 名称 | 适用 |
| partner_id | 相对方 | 适用 |
| commercial_partner_id | 商业主体 | 借鉴 |
| company_id | 签约公司 | 适用 |
| agreement_type_id | 协议类型 | 扩展 |
| is_template | 模板标识 | 不直接采用 |
| domain | 销售或采购 | 不足以覆盖全部分类 |
| signature_date | 签署日期 | 适用 |
| start_date / end_date | 起止日期 | 区分原始与当前期限 |
| active | 归档标识 | 适用 |

基础模型继承 `mail.thread` 和 `mail.activity.mixin`。编号约束为 `unique(code, commercial_partner_id, company_id)`，与 BeeSmart 全局唯一原则不同。基础模型未体现三个独立状态维度及原始期限与续约周期分离。

## 3. OCA Contract

源码：[OCA/contract 18.0](https://github.com/OCA/contract/tree/18.0)，[主模型](https://github.com/OCA/contract/blob/18.0/contract/models/contract.py)。

核心关系涉及 `contract.template`、`contract.contract`、`contract.line`、`contract.modification` 和 `account.move`。合同负责人、标签、币种、付款条件及变更记录值得参考。

`_compute_date_end()` 根据合同明细计算结束日期，`_recurring_create_invoice()` 围绕周期性发票生成。BeeSmart 的期限应来自合同约定，而非计费明细。

不建议直接复用的原因：

- 会计、产品及计费周期耦合较深。
- 模板主要复用计费参数，而非 Word 合同文件。
- 周期开票不等同于合同续约。
- 相对方订阅及消息发送逻辑需要评估是否符合首期内部通知边界。
- 日期默认值可能不适合缺失日期的历史台账。

## 4. OCA Agreement Legal

源码：[agreement_legal](https://github.com/OCA/agreement/tree/18.0/agreement_legal)，[Manifest](https://github.com/OCA/agreement/blob/18.0/agreement_legal/__manifest__.py)。

前次静态分析记录版本为 18.0.1.5.0，Beta，依赖 contacts、agreement、product、web；未固定 commit，版本应以实际选型时源码为准。

| 组件 | 建议 |
|---|---|
| Stage | 借鉴，不采用单一阶段替代三个状态 |
| Type / Subtype | 借鉴分类 |
| Section / Clause / Recital / Appendix | 参考内容组织，不强制首期独立建模 |
| Report | 不替代 ONLYOFFICE |
| Create Agreement Wizard | 借鉴模板生成交互 |
| Cron / Sequence | 借鉴预警和编号设计 |

OCA Legal 偏向结构化章节、条款和附录生成合同报告；BeeSmart 采用原始 Word/PDF 文件、Agent 提取和生成、ONLYOFFICE 编辑及归档的路线，不另建正文拼装引擎。

## 5. 权限机制

Agreement 基础多公司规则允许 `company_id=False` 或公司属于 `company_ids` 的记录。BeeSmart 正式合同应明确签约主体，不直接沿用无公司合同跨公司访问设计。

- 使用 Odoo ACL、Record Rules 实现公司隔离及角色权限。
- 合同负责人和授权查阅人员按授权范围访问。
- 附件访问与合同授权一致；工作台计数与列表使用相同授权条件。
- Agent 独立授权及 Business API 授权不可被用户确认绕过。
- 不另建权限引擎。

## 6. 值得借鉴的设计

### 6.1 到期预警

[Agreement Legal 主模型](https://github.com/OCA/agreement/blob/18.0/agreement_legal/models/agreement.py) 中 `_compute_to_review_date()` 计算提醒日期，`_alert_to_review_date()` 创建 Activity。前次分析记录 Cron 每20分钟执行。

潜在局限：仅匹配当天提醒日期可能漏掉中断期间的事项；已有其他 Activity 可能影响提醒；分类级负责人配置不够灵活；主要针对到期；root Cron 需要关注通知接收权限。这些属于静态分析风险，未通过运行测试确认。

BeeSmart 应维护独立预警事项记录，使用 Activity 提醒，支持漏跑补查、幂等、历史保留及多类截止日期。

### 6.2 周期计算

[contract_recurring_mixin.py](https://github.com/OCA/contract/blob/18.0/contract/models/contract_recurring_mixin.py) 使用 `dateutil.relativedelta` 处理日、周、月及年度等周期。借鉴日历计算方法，不继承计费周期模型。

示例（假设结束日包含在期限内）：原始周期 2026-01-01 至 2026-12-31，一年续约候选周期为 2027-01-01 至 2027-12-31。负责人确认前不更新当前周期。月末、闰年及截止日口径待业务确认和 TDD 明确。

### 6.3 版本管理

Agreement Legal 涉及 `version`、`revision`、`parent_agreement_id`、`previous_version_agreements_ids`、`signed_contract` 及 `create_new_version()`。其复制合同、归档旧版本的方式值得参考，但 BeeSmart 不必每次修订文件都复制合同档案。

区分合同档案、文件版本、续约记录及合同变更记录，保持档案编号稳定。

## 7. SRS 功能覆盖比较

定性评价：匹配 / 部分匹配 / 未体现或不匹配，仅限已分析源码。

| 功能 | Agreement | Legal | Contract |
|---|---|---|---|
| 合同分类 | 部分 | 匹配 | 部分 |
| 合同档案 | 匹配 | 匹配 | 部分 |
| 三类状态 | — | 部分 | — |
| 期限管理 | 部分 | 部分 | 部分 |
| 续约管理 | — | 部分 | 部分 |
| 历史版本 | — | 匹配 | 部分 |
| 附件管理 | — | 部分 | — |
| 期限预警 | — | 部分 | — |
| 合同模板 | 部分 | 部分 | 部分 |
| 履约风险 | — | — | — |
| 合同工作台 | — | — | — |
| AI 辅助 | — | — | — |
| 多公司 | 匹配 | 匹配 | 匹配 |
| 周期性开票（非本期） | — | — | 匹配 |

## 8. 技术路线比较

| 维度 | 继承 Agreement | 继承 Legal | 独立 wd_contract |
|---|---|---|---|
| 基础字段开发 | 少 | 少 | 少量新增 |
| 核心业务开发 | 较大 | 较大 | 较大 |
| 业务逻辑冲突 | 较少 | 较多 | 无外部合同模型冲突 |
| 数据模型控制 | 部分 | 部分 | 完整 |
| 第三方依赖 | 少 | 较多 | 最少 |
| Agent / ONLYOFFICE | 适配 | 适配 | 自主设计 |
| 升级维护 | 跟踪 OCA | 跟踪 OCA | 自主控制 |
| 推荐 | 可考虑 | 不优先 | 推荐 |

## 9. 候选数据模型

以下仅供 TDD 评估，不作为冻结模型定义。

| 候选模型 | 职责 |
|---|---|
| `wd.contract` | 合同档案、主体、币种、三个状态、原始及当前期限 |
| `wd.contract.category` | 分类 |
| `wd.contract.document` | 文件及版本 |
| `wd.contract.renewal` | 续约记录 |
| `wd.contract.change` | 变更及终止 |
| `wd.contract.warning` | 预警事项 |
| `wd.contract.risk` | 履约风险 |
| `wd.contract.template` | 模板 |
| `wd.contract.warning.rule` | 预警规则 |

直接复用 `res.company`、`res.partner`、`res.currency`、`ir.attachment`、`ir.sequence`、`mail.activity`、BeeSmart Agent、ONLYOFFICE。

工作台作为默认首页，使用统一 ORM 查询口径实现九类卡片、权限过滤和列表跳转，不为每个分组增加状态字段或独立统计模型。

## 10. 许可证及维护风险

前次分析涉及 AGPL-3.0 源码。直接复制、修改或集成前应逐模块核实 Manifest、文件许可证及相应义务。独立实现通用业务设计可减少第三方代码依赖，但不能据此自动认定不存在许可证义务。

## 11. 最终建议

| 对象 | 建议 |
|---|---|
| OCA Agreement | 借鉴基础档案与主体设计 |
| OCA Agreement Legal | 借鉴分类、签署、版本及提醒 |
| OCA Contract | 借鉴周期计算、币种及变更记录 |
| Odoo ORM / Mail / Activity / ACL / Record Rules | 直接复用 |
| BeeSmart Agent | 复用框架，提供合同专属 Business API 和 Skill |
| ONLYOFFICE | 直接复用 |
| 合同核心模型及工作台 | 独立开发 |

## 12. 研究限制

本文件整理自上一轮核心源码静态横向分析，未在本次文件导出时重新获取或验证源码。未完整审查所有子模块、测试、前端视图及其他第三方合同项目，未进行安装运行验证，未固定源码 commit。相关方法、版本、Cron 和许可证细节应在 TDD 选型时复核。报告不构成完整第三方模块技术审计，不扩大 SRS 范围，也不新增独立技术验证阶段。
