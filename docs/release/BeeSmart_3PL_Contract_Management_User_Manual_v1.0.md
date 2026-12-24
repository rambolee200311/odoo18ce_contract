# BeeSmart 3PL 合同管理用户手册 v1.0

适用版本：`wd_contract` 18.0.7.0.12（Odoo 18）。本手册按业务用户日常操作编写；菜单文字以英文界面为准，模块另提供简体中文和荷兰语界面。

## 1. 使用前先了解

合同模块默认打开 **Contract Management Workbench（合同管理工作台）**。工作台让你先查看合同分布和待办，再进入合同记录。用户能看到什么、能否修改，取决于合同角色、所属公司、负责人关系及有效共享。

### 主要角色

| 角色 | 常见操作 |
|---|---|
| 合同管理员 | 管理被授权公司中的合同、分类/状态设置及档案；具体权限仍受允许公司范围约束。 |
| 合同负责人 | 维护本人有权合同，处理续约/终止，录入风险、上传文件、维护普通附件分类。 |
| 预警接收人 / 风险责任人 | 收到相关内部事项，并只读查看被授权合同与附件；责任身份本身不赋予合同编辑或风险写权。 |
| 合同相关人 / 授权查阅人员 | 依有效共享和人员关系只读查看、预览和下载。不能编辑合同、确认续约、终止、上传文件或变更附件分类。 |

合同负责人是单人。预警接收人与风险责任人可以多人，默认包含负责人；同一用户因两种关系获得的只读访问取并集。预警接收人可在合同 Form 直接维护；风险责任人从合同下每条风险记录的主/额外责任人汇总显示。新增人员时，系统自动授予该合同及附件只读访问，但仍要求用户有效、具备合同业务角色且允许访问该公司。两种人员关系都移除后，系统会撤销由关系产生的共享读取权；独立共享另行计算。

风险责任人不能在合同层面单独添加或移除，必须在对应风险记录中维护。已解决或关闭的风险记录不可普通编辑，因此仅由此类历史风险关系产生的读取权可能继续存在；合同主页没有独立的历史风险责任关系撤销入口。管理员不得直接改共享技术记录绕过风险历史约束。该边界与用户对“移除后自动撤权”的预期如有冲突，应在 UAT 明确后按实际缺陷或业务规则变更处理。

独立只读共享须由合同负责人或合同管理员按组织的授权流程办理，系统会记录授权和撤销审计；普通共享用户不能自行转授权。合同相关人因预警/风险职责获得的读取权由系统自动维护。若当前部署未提供独立共享的用户操作入口，请联系合同管理员处理，不要直接编辑技术记录。

### 三种合同状态互相独立

- **签署状态**：合同是否完成签署，基于真实签署事实由有权用户维护。
- **有效状态**：待核实、待生效、有效、已到期、已终止、已作废等法律/期限记录状态。系统只按已确认主终止日自动完成有效到期变更。
- **履约状态**：未开始、履行中、已完成、已暂停或待核实，依据实际履行情况人工维护。

已到期不等于已终止或已作废。未确认续约候选不会阻止到期；续约确认只确认周期，合同仍为已到期，恢复有效需授权用户另行确认。合同到期、终止、作废或归档不会自动关闭履约风险。

## 2. 打开工作台和查找合同

从 Odoo 应用启动器进入 **Contracts**。工作台默认首页显示固定九卡片：All Contracts、Valid Contracts、Expiring Soon、Expired、Pending Signature、Voided、Renewal Confirmation Due、Overdue Items、Performance Risks。

![最终版九卡片工作台与筛选器](../technical/evidence/cc09/HVR05_Workbench_Risk_Card_20261224.png)

1. 在 Company、Category、Contract Owner 选择范围；可填写 Main End Date From/To。
2. 点击卡片打开对应合同列表；卡片数字按用户有权访问的合同去重计算，列表使用同一查询条件。
3. 点击合同名称进入 Form。返回工作台会保留本次浏览会话的筛选并刷新数据。
4. 点击 **Refresh** 重新读取计数及事项；**Clear Filters** 清空本次筛选。
5. 在 Recent Items / 近期需处理区域查看续约确认、合同期限、warning 和 risk 待办。风险逾期与 warning 逾期含义不同。

卡片分组可以重叠。逾期未处理卡片只统计有逾期且仍待处理 warning 的合同，按合同去重；逾期风险可以出现在近期事项中，不并入该卡片。临近到期按合同适用预警天数计算，默认 30 天，不是写死的卡片期限。

## 3. 新建合同草稿

在工作台或合同列表点击 **New**。先保存草稿可先取得全局唯一合同编号；草稿可以缺少仍待核实的业务信息。

1. **填写主体与责任：** Contract Name、我方 Company、Counterparty Name/Contact、Contract Owner。先确认当前公司切换器和允许公司。
2. **填写分类与货币：** 选择 Category。币种默认 EUR；合同使用其他币种时选择真实币种，金额按该币种录入。历史导入币种未知时保留空值待核实，不能用 EUR 替代来源事实。
3. **补人员：** 负责人默认进入 Warning Recipients 与 Risk Responsible。合同负责人/管理员可在合同 Form 的 Additional Warning Recipients 中添加有效业务用户。风险责任人不是合同级输入项；打开某条 Performance Risk，在其未关闭时维护 Primary Risk Responsible / Additional Risk Responsible Persons。系统从全部风险记录汇总 Risk Responsible Persons。Contract Related People 是预警接收人和风险责任人的去重并集，只读显示。
4. **记录业务状态和日期：** 签署、有效、履约三个状态分别处理。记录签订/生效/原始期限及当前主终止日期；不确定日期留空并说明待核实，不推算。
5. **保存：** 草稿信息可后续补齐。正式登记时系统检查必填项：合同名称、分类、我方公司、对方名称、负责人、币种和明确签署状态。正式档案登记后仍可修改，但必须保持完整必填条件。

![合同主页责任人员和基础档案](../technical/evidence/cc09/HVR02_Owner_Documents_Restored_20261224.png)

负责人变更通过 **Transfer Owner** 操作。系统要求新负责人是有效、有对应合同角色且获准访问该合同公司的人；本 CC 创建的未完成档案补充活动会随负责人转交并保留历史，不会自动给旧负责人留下共享权限。

## 4. 合同主页管理文件

打开合同 Form 后，在 **Contract Documents** 区域直接看到所有有文件的分类分组，不需要点击文件夹卡片。分类是附件的 Document Type 值，不是磁盘目录或可配置文件夹；没有附件的分类不显示。

![合同主页多个文件分类、附件卡片、OnlyOffice 图标和下载入口](../technical/evidence/cc09/HVR09_Owner_Full_Sample_20261224.png)

### 上传文件

1. 点击合同主页右上角 **Upload**。
2. 在 Document Type 中选择分类；默认 **Other**。
3. 点击文件选择框，可一次选择多个文件；核对文件名后点 **Upload**。
4. 成功后页面重新加载附件分组。每个卡片显示原生文件类型图标、名称、格式、OnlyOffice Widget 和下载按钮。
5. 只读合同相关人不能看到或执行上传操作。

上传正式签署原件时将 Document Type 选为 **Signed Original**；文件保存后即受只读保护。签署原件不可通过改分类解除保护。

### 查看、预览和下载

- 点击 OnlyOffice 图标可进入已配置插件提供的预览组件；能否在线打开还取决于目标环境 Document Server、HTTPS、JWT 和文件回调网络配置。
- 点击下载图标获取文件。下载和预览始终受合同读取权限控制。
- CC-09 UAT 环境的验收范围仅确认 OnlyOffice Widget 图标和下载入口；远程在线预览不在该轮复验范围，CC-04 已有预览验收记录。

### 维护分类和版本

![附件卡片右侧菜单中的改分类入口](../technical/evidence/cc09/CC09_HVR_Contract_Document_Change_Type_Menu.jpg)

1. 有写权的合同负责人或合同管理员，在普通附件卡片右侧点击 **⋮**。
2. 选择 **Change Document Type**，在弹窗中选目标分类并保存。
3. 分类保存后该卡片自动移动到新分组，合同 Chatter 留有分类修改记录。此操作不更换文件、不重新上传、不产生新版本。
4. 已标记为 **Signed Original** 的签署原件不可移动或覆盖。修订文件请打开 **Open Archive** 或合同文档记录并使用 **Add New Version** 建立新版本，保留原版本链。
5. 共享只读用户/合同相关人可以查看、预览和下载，但不能上传、改分类、加版本或改合同。

若卡片上没有 `⋮`，先确认该文件不是 Signed Original，再确认当前登录用户是该合同负责人或授权合同管理员，并且合同仍可写。该菜单不会对普通共享读取角色开放。

## 5. 正式登记和档案补充

草稿核对无误后点击 **Register**。正式登记要求七项基础信息完整（见 §3）。附件、日期、金额可缺失，但系统会保留待补/待核实提醒。合同不完整时根据屏幕提示补齐字段，或确认不适用；不得填入没有合同依据的值。

正式登记后的记录可按权限编辑；必填项不得清空。合同编号、变更历史、附件版本和来源记录保留。正式档案一般不物理删除；错误记录应通过 **Void** 填写作废原因，正常完成的记录使用 **Archive**。归档隐藏于默认工作台/列表查询，**Restore** 可恢复查询可见性；归档不会关闭未完成履约风险或抹去业务历史。

![合同生命周期状态与可用登记操作](../technical/evidence/cc09/hvr04-lifecycle-status-redacted-20261223.png)

## 6. 期限、续约与生命周期

### 自动到期

到期 Cron 依据已确认的 Main End Date 将有效合同转为 Expired。未确认续约候选不阻止到期。合同日期未核实或缺失时不生成推测到期结果。Expired、Terminated、Voided 分别表示期限结束、提前终止、档案作废。

### 确认续约候选

1. 打开卡片 **Renewal Confirmation Due** 或合同 **Renewal History**。
2. 核对候选的开始/结束日、合同周期条款与依据；系统候选供负责人审核，不会自动成为新当前周期。
3. 负责人可以修订候选，再执行 **Confirm Renewal**。确认人、确认时间、旧周期及新周期进入历史。
4. 如果合同已 Expired，确认续约不会自动恢复 Valid。核实合同仍然有效后，有权用户通过 **Record Lifecycle Action → Restore an Expired Contract** 单独恢复并确认依据。

续约候选周期根据当前结束日次日和日历周期生成。月末或闰年无对应日时按目标月末截尾。合同约定的不续约通知截止日与系统提前预警天数是两个独立项目；前者按合同内容维护，后者用于安排内部任务。

![续约候选及合同约定通知期限](../technical/evidence/cc09/hvr03-renewal-candidate-20261223.jpg)

### 终止、作废和补充协议

打开合同后点击 **Record Lifecycle Action**，在向导中选择操作并填写事实与依据：

- **Record Early Termination**：根据已核实的提前结束事实记录日期、原因和依据；保留合同及附件历史。
- **Void a Contract Record**：仅用于档案错误或不再成立，必须说明原因；不等同于正常履行终止。
- **Record a Supplement**：记录补充协议日期、说明和相关附件。系统保留原期限和变更历史，并重新计算未完成预警；已完成事项历史不被改写。
- 未确认续约不阻止自动到期，候选记录留在 Renewal History 中，供负责人后续处理。

![提前终止操作后的状态与审计记录](../technical/evidence/cc09/hvr04-termination-audit-redacted-20261223.png)

## 7. 预警事项处理

预警主要包括临期、合同约定通知截止及续约确认事项。负责人是默认接收人，其他收件人可以配置，但必须具备对应公司和合同读取权限。

1. 从工作台近期事项或 **Warning Items** 打开提醒。
2. 阅读事项标题、来源日期和合同要求，必要时打开合同/附件核实。
3. 在截止日当天仍可处理；次日成为逾期。逾期事项不会每天重复推送。
4. 使用 **Mark Handled** 填写实际处理结果；取消事项时填写取消原因。
5. 若合同期限、负责人与终止状态变化，系统只重算未完成事项，并保留已处理/取消历史。同一业务提醒不重复生成待办。

系统第一期仅提供 Odoo 内部提醒和 Activity，不代表已经向合同对方发送法律通知或外部邮件。

![预警从待处理到已处理的记录](../technical/evidence/cc09/hvr03-warning-handled-detail-20261223.png)

## 8. 人工履约风险

履约风险由业务人员发现和记录，AI 不自动认定风险。

1. 从合同 Form 的 **Performance Risks** 创建，或进入菜单 **Performance Risks**。
2. 填写风险标题、分类、事实/条款依据、发现日期、等级、处理措施、目标日期和责任人。
3. 每条风险记录的负责人默认是合同负责人。合同负责人/管理员可在该风险仍为 Pending 或 In Progress 时指定其他有效且具备合同业务角色、允许访问本公司的用户；保存时系统自动授予其该合同及附件只读权。该授权不赋予合同编辑权或风险写权。风险责任人由风险记录汇总，不可在合同 Form 单独维护。
4. 按实际进度更新 Pending / In Progress 等处理状态；关闭时记录处理结果/说明。
5. 风险处理逾期与合同到期、warning 逾期分别管理。合同到期、终止、作废、归档不会自动关闭风险。

工作台 **Performance Risks** 卡片统计存在未解决风险的合同并去重；风险事项也可显示在近期事项中。

![风险事实、等级、责任人及处理状态](../technical/evidence/cc09/HVR02_Test_Risk_Resolved_UI_20261224.png)

## 9. AI 辅助提取

仅在 BeeSmart Agent、Provider 与对应合同 Business Skills 已配置，且当前用户具有合同写权限时使用。

1. 打开合同附件档案，选择允许读取的 PDF，点击 **Extract Contract Details with AI**。
2. 系统按合同分类选用 Skill；AI 返回候选字段、概要、注意事项及可用来源。原文依据用于人工定位，不能代替用户查阅原件。
3. 在审核页并排检查当前档案值和候选值；修正、补充或清空不采用的候选值。
4. 若需要覆盖已填写字段，明确勾选覆盖确认。
5. 点 **Confirm and Apply** 后系统再次检查用户权限、字段白名单、类型及业务约束；确认快照保留在 AI Extraction History。

AI 不能更新合同生命周期/签署/履约状态，不能替用户建立正式风险，也不能自动作法律或业务判断。请始终以原始合同和业务审核为准。调用失败时核对 Agent 权限、Skill 发布状态、Provider 配额及附件访问；未确认的数据不会写入正式档案。

![合同主页 Agent 入口和 AI Extraction History 页签；截图未展示候选审核表单](../technical/evidence/cc09/HVR09_Owner_Full_Sample_20261224.png)

CC-06 的真实 Provider 调用、候选修改和确认写入见 [CC-06 ATR v1.1](../technical/BeeSmart_3PL_Contract_Management_CC-06_ATR_v1.1.md) 与 [IHR v1.1](../technical/BeeSmart_3PL_Contract_Management_CC-06_IHR_v1.1.md)。本次可用证据目录中没有保留 AI 候选审核表单的真实浏览器截图；现有 HVR-09 截图只显示合同的 AI Extraction History 页签，不能代表候选审核界面。本手册不以该图冒充审核截图，也不为补截图重新调用 Provider。

## 10. 历史合同导入

历史导入建议由公司合同管理员或授权负责人执行。批次及源文件只对发起人和目标公司管理员可见，关联合同仍执行独立权限。

请先下载[导入模板 v1.0](BeeSmart_Contract_Import_Template_v1.0.xlsx)，并按[中文导入指南 v1.0](BeeSmart_Contract_Import_Guide_v1.0.md)准备字段和运行原生预检。模板里的 `Contracts` 是空白导入页；其他页仅供字段参考和合成示例。

1. 进入 **Import Batches** 建立批次，选定目标公司并上传整理好的 Excel。
2. 点 **Open Odoo Import** 使用原生导入器映射字段、预览数据并检查行错误。
3. 修正来源文件后在原批次点 **Retry Failed Rows**。成功行不会再次创建或覆盖，批次按稳定行号记录失败、成功和跳过结果。
4. 所有导入合同以 Draft 登记状态建立；有来源证据的签署事实可保留，缺失信息为空/待核实。未完成正式登记前不参与生命周期与预警。
5. 导入币种无法匹配时保留原值及异常说明，合同币种留空，不使用新建合同 EUR 默认填补。
6. 疑似重复只提醒用户复核，不自动合并、覆盖或删除主体/档案。

![CC-09 原生导入批次完成结果](../technical/evidence/cc09/HVR10_Native_Import_Batch_Completed_20261224.png)

## 11. 管理员配置

- **用户与公司：** 在 Odoo 用户管理中分配最少业务角色和公司。系统管理员不隐式拥有合同访问权。
- **分类：** Contracts → Configuration → Contract Categories。维护分类名及默认 warning 天数；合同级值可覆盖分类值，空值使用系统默认 30 天。
- **状态：** Contracts → Configuration → Contract Statuses。状态维度不可混淆；被业务记录引用的语义不能重定义或物理删除。
- **Scheduled Actions：** 确认两个合同 Cron 使用普通 `Contract Lifecycle Service` 用户且其公司范围恰好覆盖负责处理的公司，再启用；不使用 Administrator/超级用户。
- **Agent/Provider：** 使用现有 BeeSmart Agent 管理 Provider 和 Business Skill。模块预置六类合同 Skill code；发布/启用 Agent 对应 Skill 并确认分类映射可用。自定义分类再由管理员补充映射。Provider 密钥不可写入普通备注或共享文档。
- **合同 Business Skill：** 在 Agent 知识模型、现有权限和 Provider Runtime 已安装并确认后，系统管理员可按[部署指南 §6](BeeSmart_3PL_Contract_Management_Deployment_Guide_v1.0.md#6-自动初始化与管理员手工配置)的 Odoo Shell 命令运行 `scripts/initialize_cc06_skills.py`。该脚本只补缺失的合同 Skill 与空分类映射，不覆盖已发布内容或用户配置；不调用 Provider。
- **OnlyOffice：** 通过现有 `onlyoffice_odoo` 管理入口配置 Document Server URL/JWT 和附件访问；JWT 密钥仅由授权运维人员配置。合同主页卡片上的 OnlyOffice 图标来自插件，网络/服务不可用时图标出现不代表预览服务器已连通。
- **语言：** 为用户启用所需 Odoo 语言，用户个人偏好可切换 English、简体中文或 Nederlands。
- **备份：** 使用 Odoo 18 官方备份流程同时保护数据库与 filestore。部署、备份、升级和故障恢复步骤见[部署指南](BeeSmart_3PL_Contract_Management_Deployment_Guide_v1.0.md)。

## 12. 业务用户 UAT 环境

第一期业务 UAT 在发布报告记录的独立 HVR Odoo 环境执行，包含十份既有 HVR 合同及其附件和历史；不是本地开发库，也不是 CE 清洁安装 smoke 库。浏览器入口和 SSH 转发命令见[发布报告 §3](BeeSmart_3PL_Contract_Management_Phase1_Release_Report_v1.0.md)。由环境管理员通过受控渠道提供业务用户账号，不在本手册写入密码。测试样本有些字段仍待业务用户按合同原件核实；AI 候选不能代替该核实。

## 13. 用户遇到问题时

- **看不到合同/卡片：** 核对用户当前公司、Contract Owner/管理员角色、合同是否归档及共享是否仍有效。无权限是保护行为，不应使用他人管理员账号代替。
- **无法上传或改分类：** 确认合同负责人/管理员写权限、登录会话有效及文件不是签署原件。连续失败请记录操作时间、合同号和脱敏错误交管理员排查。
- **续约候选不准确：** 负责人依据合同条款修改候选后再确认；不要把候选当作自动续约事实。
- **提醒未出现：** 管理员核对 Cron 是否已启用、服务账号公司范围和日期是否经过业务核实。
- **附件预览打不开：** 先检查下载权限；OnlyOffice 服务需管理员核对 URL/TLS/JWT 和文件可访问性。不要把文件设为公开。
- **AI 结果不完整：** 回到原始合同查证，手工补充并按最终事实确认。系统不承诺专项提取准确率。

## 附录 A：业务界面截图

本手册采用 CC-09 最终版真实浏览器 HVR 截图。截图中的测试合同和账号名称仅用于演示；业务操作以目标组织的正式记录、角色和配置为准。

![合同人员角色区与公司/分类/状态](../technical/evidence/cc09/HVR02_Owner_Documents_Restored_20261224.png)

![按文件分类显示多个附件和 OnlyOffice Widget](../technical/evidence/cc09/HVR09_Owner_Full_Sample_20261224.png)

![合同附件卡片菜单](../technical/evidence/cc09/CC09_HVR_Contract_Document_Actions_Visible.jpg)

![合同附件分类变更后 Chatter 审计记录](../technical/evidence/cc09/HVR02_Owner_Documents_and_Risk_20261224.png)

![预警与续约历史处理界面](../technical/evidence/cc09/hvr03-renewal-candidate-20261223.jpg)
