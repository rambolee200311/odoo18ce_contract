# BeeSmart 3PL Contract Management — CC-04 工作包 v1.0

- **状态：** 已冻结并正式关闭；实施结论 `PASS`（用户批准，2026-12-22；证据见独立 ATR/IHR v1.0）
- **工作包：** 合同文件档案、版本历史、附件权限及 ONLYOFFICE PDF 预览
- **前置工作包：** CC-00、CC-01、CC-02、CC-03 已关闭并 PASS；关闭状态不变
- **目标环境：** 项目级 Compose override、Docker Odoo 8070、`odoo18ce_contract`
- **冻结基线：** SRS v1.2、Business Decisions v1.2、TDD v1.3、Implementation Plan v1.3
- **授权机制：** 冻结后沿用现有一次性开发测试授权
- **记录要求：** 独立提交 ATR/IHR；结论供 CC-05 READY/BLOCKED 评审

> 第一阶段仅实现一个 `wd.contract.document` 持久业务模型及文件管理/安全边界，并使用现有 OnlyOffice 插件和 Document Server 对 PDF 做只读预览。不得重部署 Document Server、开发编辑保存功能或修改第三方源码。Word/模板功能保留到第二期。

## 1. 目标、范围与明确排除项

在已交付合同档案、权限、公司隔离、归档及审计机制之上，建立合同文件的分类档案、上传/下载、版本历史、正式签署原件只读保护和附件访问控制。复用 Odoo `ir.attachment` 保存文件内容，复用现有 OnlyOffice 插件及 Document Server 做 PDF 只读预览。

### 本 CC 第一阶段实施

- 只新增持久模型 `wd.contract.document`，关联一个合同及一个 Odoo `ir.attachment`；公司和 ACL 范围从合同继承并在服务端校验。
- 支持合同文件分类/类型、显示名称、逻辑版本、新旧关系、上传人/时间和必要备注。新增修订作为新附件/新版本登记，不覆盖签署原件或既有文件历史。
- 提供文件上传、权限内下载和版本历史浏览；合同归档/恢复不删除文件或版本记录。
- 正式签署原件只能按权限下载或 PDF 只读预览；禁止普通 `write()`/RPC 替换附件内容、在线编辑或删除逻辑记录。
- 按当前合同 ACL、Record Rules、公司范围、负责人和共享授权校验文件列表、上传、下载和预览。撤销共享后新请求立即拒绝。
- 在 `odoo18ce_contract` 安装并配置已存在的 `onlyoffice_odoo` 插件，使用现有 OnlyOffice Document Server，验收 PDF 只读预览、文件读取权限及既有编辑回调无法修改合同附件。
- 复用 Docker 中已存在的 ngrok 作为测试环境连接手段，使 Document Server 能读取测试 Odoo 上受控 PDF 文件。实际 HTTPS 域名只从运行时配置读取，不得硬编码到业务代码、测试、视图或预置参数。不得实现编辑器保存/写入回调。

### 第二期保留需求（第一期不建模、不实施、不验收）

- `wd.contract.template` 与模板档案、模板版本及分类默认模板字段。
- Word 模板在线编辑、编辑保存回调、模板版本管理。
- Agent 模板套用、合同草稿/合同文件生成、生成结果附件归档。
- 所有第二期需求仍保留在 SRS，待另行计划与工作包；不得因本次延期而删除。

### 其他明确排除

- 不新增 OnlyOffice proxy、编辑器、文件服务、callback handler、token service 或通用集成层；只在 wd_contract ORM 附件写入边界增加不可变保护，阻断现有 callback 对合同附件的覆盖。
- 不部署/重建/升级现有 Document Server，不新增 ngrok 服务或域名，不改 `odoo18e_llm` 数据库参数。
- 不执行 Agent/Office Engine 文件处理、AI 提取、模板生成、电子签署或合同审批。
- 不将附件 `public` 化，不使用长期公开 URL 替代访问规则，不因安全测试失败而放宽 ACL。

## 2. 现有组件、地址和运行前核验

### 2.1 已有证据

- CC-00 已只读检查现有 `onlyoffice_odoo` v5.3.0 源码。`get_config`、文件读取和 callback 路径会执行附件级权限/token 检查，但不能假定其自动执行自定义合同父记录的 Record Rule；目标测试库当时未安装插件，Document Server 连通性未验证。
- 用户确认当前 Odoo Docker 已安装 ngrok，OnlyOffice 预览需要域名访问。执行时核验现有隧道及 HTTPS 域名，将域名仅保存在测试运行配置；不在业务代码中写入域名。
- 经用户要求，通过 Odoo Shell ORM 对单独的 `odoo18e_llm` 只读检查发现：`onlyoffice_connector.doc_server_inner_url` 与 `onlyoffice_connector.doc_server_public_url` 均为 `https://office.beesmartsys.eu`；`onlyoffice_connector.doc_server_odoo_url` 为 `http://172.31.36.66:8069`；JWT header 为 `Authorization`，secret 参数已配置。具体 secret 从未输出。
- 以上参数只作为现有服务的安全复用参考，不证明 `odoo18ce_contract` 的插件安装状态、Odoo base URL、ngrok 隧道状态或 Document Server 连通性。

### 2.2 CC-04 执行时的复核及配置边界

1. 只读核验 Docker 内现有 ngrok 配置/活动状态和实际 HTTPS 域名；不输出 ngrok 凭证。实际域名仅写入测试运行配置，不作为业务代码常量。确认用户浏览器、Document Server 网络都可访问该域名。
2. 在 `odoo18ce_contract` 安装配置现有 `onlyoffice_odoo` 插件及 PDF 预览所需参数；不重新部署 Document Server，不改 `odoo18e_llm` 现有配置。
3. 通过受控 Odoo ORM 流程从已授权配置源安全复用 Document Server 地址、JWT header/secret 到目标库所需参数。secret 不进入 shell 参数、环境输出、日志、截图、ATR/IHR 或 Git；只记录“已配置/验证”状态。
4. 若 `doc_server_odoo_url` 或对应 Odoo 基地址使用内网 IP，且 Document Server 无法从自身网络访问，目标库改用经实测可达的 ngrok HTTPS 域名；不把原内网地址直接当作公网回调地址。
5. 测试隧道期间验证未授权外部请求不能访问数据库管理器/数据库列表或合同附件；同时保证已授权 PDF 读取和 OnlyOffice 预览正常。无法兼顾访问安全与 PDF 服务时，OnlyOffice 验收标为 `BLOCKED`。

如现有插件不能在不改第三方源码、不开发新集成组件且不降低权限的前提下证明附件安全，提交实际证据并保持预览入口关闭；不得自行扩展为新集成项目。

## 3. 模型与文件规则

### `wd.contract.document`（本 CC 唯一持久业务模型）

- 关联合同、附件、文件类别/类型、逻辑版本标识及前序版本；保留创建人和创建时间。
- 附件须为 private；合同/公司关系由父合同确定。客户端不能把附件关联到别的合同/公司，不能更改文件状态来绕过签署只读。
- 文件上传或新版本登记须由当前合同写权限主体执行。授权只读共享用户只可访问合同权限允许查看的文件，不能上传/换版。
- 正式签署原件及已登记历史附件保持内容不可变；任何修订创建新的 `ir.attachment` 和新的逻辑版本，旧文件保留。禁止模型/附件 `unlink()`。
- 不另建模板、模板版本、附件版本行、分享、令牌或其他持久模型；不新增第二份文件二进制存储。

## 4. OnlyOffice PDF 预览及附件安全

- 仅开放支持格式中已实测的 PDF 只读预览。DOCX 等 Word 文件第一期只允许按权限上传、下载和保留版本；不显示在线编辑入口。
- 通过现有插件与 Document Server 预览 PDF；Odoo 文件 URL 使用运行时配置的测试 HTTPS 域名可达，OnlyOffice 使用源配置的既有 Document Server 地址/JWT 机制。
- 预览与下载均重新核验当前用户、父合同访问权、公司范围、显式共享状态和文件版本。猜测 attachment ID、直接文件 URL、跨公司请求、撤销共享后请求均不得返回内容。
- 正式签署原件即使用户可编辑合同其他字段也只能只读预览/下载。普通草稿 PDF 同样不提供编辑保存功能；不存在第一期 Word 保存回调验收。
- 预览加载失败应给出可理解提示；合同档案及按权限直接下载仍可用。错误不得包含 secret、内部 IP、文件服务器路径或其他合同文件信息。
- 通过现有 `onlyoffice_odoo` callback 保存路径提交合法格式的安全测试请求，断言调用最终 `ir.attachment.write()` 时被合同附件保护拒绝，响应失败且附件字节、校验和、名称及关联不变。此为对既有组件的安全回归，不新增或重写 callback endpoint。
- Document Server 到 Odoo 的文件读取通过测试环境运行时 HTTPS 域名验证。负向调用现有编辑保存 callback，确认其不能改写合同附件字节；只验证既有路径被 ORM 层拒绝，不实现 callback 功能。

## 5. 自动化及组件验收

目标数据库仅为 `odoo18ce_contract`。所有数据库读写通过 Odoo ORM/测试事务；`odoo18e_llm` 只读，不修改固定测试主数据。CC-01、CC-02、CC-03 全量回归继续保留。

### 5.1 模型与文件流程

- 每个文件有合同、类别、上传人/时间和版本历史；权限主体正确关联；新版本创建独立附件并保留旧版本字节/记录。
- 文件分类、上传/下载、版本浏览在负责人、管理员、共享只读用户和未授权用户权限矩阵下正确工作。
- 正式签署原件及任何已登记合同附件通过 UI、RPC、直接附件 ID 和现有 OnlyOffice callback 路径都不能被修改或删除；归档合同仍保留文件历史。
- 仅 `wd.contract.document` 为 CC-04 新增持久模型；测试确认不存在模板模型、模板版本或编辑 callback 组件。

### 5.2 ONLYOFFICE 与 ngrok

- 确认目标库插件版本、安装状态、PDF 支持、Document Server 可达性和目标参数已配置；不得输出 secret；确认运行时域名未写入业务代码。
- 通过真实 ngrok HTTPS 域名验证现有 Document Server 能读取 `odoo18ce_contract` 内获授权的 PDF 并完成只读预览。
- 用至少一个获授权公司合同 PDF 验证预览；用不同公司/不同记录/撤销共享后的访问请求验证拒绝且无文件内容泄露。
- 通过隧道请求数据库管理器和数据库列表应按安全要求拒绝外部未授权访问；测试范围不得暴露共享数据库或其他项目。
- 本 CC 不实现 Word 编辑、模板版本、编辑保存 callback 功能、模板套用和合同生成；这些属于第二期。只对现有插件 callback 执行负向安全验证。PDF 预览失败、域名不可达、callback 写入保护或附件权限未证明时，CC-04 不得 PASS。

### 5.3 回归、国际化和交付

- 运行 CC-01/02/03 自动化回归及 CC-04 模型/权限/PDF 组件测试；报告真实测试数、结果和失败重跑历史。
- 英文源界面、`zh_CN`/`nl_NL` 翻译完整；自研 Python/XML/JS/测试代码含有必要中文注释。
- 独立 ATR/IHR 记录目标 DB、插件/Document Server 事实、ngrok 域名（脱敏）、秘密处理方式、权限测试、ORM 数据影响和服务状态。
- 完整浏览器端到端验收安排在 CC-09；CC-04 组件/页面必要连接被阻断时明确标 `BLOCKED`/`INCOMPLETE`，不得宣称已通过。

## 6. 退出条件

1. 文件档案、分类、上传/下载、版本历史、签署原件只读及附件权限全部通过；仅新增 `wd.contract.document`。
2. 现有插件与 Document Server 通过 ngrok HTTPS 域名完成 PDF 只读预览；未授权访问被拒绝，数据库管理入口未被隧道未授权暴露。
3. 不实施模板、Word 在线编辑/保存回调、Agent 模板套用或合同生成；不重部署服务器、不开发 OnlyOffice 集成组件、不修改 `odoo18e_llm` 配置。
4. CC-01/02/03 回归、国际化、中文注释、测试和 ATR/IHR 全部满足计划要求，固定测试主数据未变。
5. CC-05 READY/BLOCKED 结论有证据；现 CC-05 READY，且用户已依据 ATR/IHR v1.0 正式关闭 CC-04。

任一必需安全、PDF 访问或权限验收 `BLOCKED`/`INCOMPLETE` 时，CC-04 不得标记 PASS。第二期未实现功能不计入本 CC 的验收失败，也不得被伪装成本期已交付。

## 7. 与旧版及第二期的关系

- 本文件 v1.0 冻结并执行；v0.1/v0.2 保留为历史评审文件，不能把旧版本中 Word/模板内容误认为第一期实施范围。
- SRS v1.2 保留 FR-05/FR-06 的模板/生成需求并明确延至第二期；Business Decisions v1.2 记录 U-23/U-24；TDD v1.3 和 Implementation Plan v1.3 同步调整模型、CC-06、CC-09 和验收边界。
- 第二期启动前单独评估模板模型、Word 编辑与保存 callback 对文件版本/签署只读/OnlyOffice权限的影响，形成新工作包并经用户评审冻结。

---

**文档结束 — CC-04 v1.0 冻结实施版；已正式关闭 PASS，执行证据见独立 ATR/IHR**
