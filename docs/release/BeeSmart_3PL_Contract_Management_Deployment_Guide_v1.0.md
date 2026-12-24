# BeeSmart 3PL 合同管理部署指南 v1.0

适用于将 `wd_contract` 18.0.7.0.12 安装到 Odoo 18 Community Edition。本文提供可在目标部署机上执行的命令模板；执行前由运维人员把变量设置为本环境的真实值。不要把开发/HVR 数据库、账号、主机路径或密钥复制到生产环境。

## 1. 环境要求

- **Odoo：** Odoo 18 CE，代码、Python 依赖和 PostgreSQL 版本须与采用的 Odoo 18 部署发行一致。独立交付验收使用 Odoo 18.0 Community、Python 3.11.18；这是本次验证事实，不表示其他 Python 版本自动兼容或不兼容。
- **Python/OS：** 使用 Odoo 18 官方安装方式配置的虚拟环境和 `requirements.txt`。按 Odoo 18 支持的平台安装；不要把系统 Python 与 Odoo 虚拟环境混用。
- **PostgreSQL/filestore：** 使用 Odoo 18 所需数据库服务；数据库和同库 filestore 必须共同备份、共同恢复，并保持数据库名/filestore 配对。
- **直接 Odoo 依赖：** manifest 声明 `base`、`mail`、`web`、`base_import`、`onlyoffice_odoo`。前四项为 Odoo 核心应用；`onlyoffice_odoo` 必须由组织批准的现有插件源码安装并加入 addons path。它不是 Odoo Enterprise 专属功能，但属于本模块安装依赖。
- **可选集成：** BeeSmart Agent 与其 Provider/Business Skills 用于 AI 辅助提取；不构成 manifest 硬依赖。未部署 Agent 时，不得配置假 Provider；合同台账、生命周期、预警和风险仍可独立运行。
- **版本：** 本指南对应模块版本 `18.0.7.0.12`、源码提交 `0db0320`。实际部署使用经组织审核和发布的 Git tag/commit，不直接跟踪未审查的工作分支。

## 2. 取源码与准备运行变量

以下为 POSIX shell 命令模板。运维应先进入受控代码工作区，再设定路径；本文不指定某台机器的绝对目录。

```sh
export ODOO_BIN="/your/odoo/source/odoo-bin"
export ODOO_CONF="/your/odoo/config/odoo.conf"
export ADDONS_PATH="/your/odoo/addons,/your/approved/third-party/addons,/your/release/addons"
export DB_NAME="your_contract_database"
export BACKUP_FILE="/your/secure/backup/location/${DB_NAME}-before-wd-contract.zip"
```

`ADDONS_PATH` 必须同时包含 Odoo 核心 addons、组织批准的 `onlyoffice_odoo` 插件及 `wd_contract` 所在 addons 根目录。配置文件中的 PostgreSQL 密码、主密码、Provider Key 和 OnlyOffice JWT 密钥使用权限受控的 Secret 管理，不写入源码、命令历史或交付文档。

部署前确认：

1. 目标数据库是专用且已备份的数据库；生产数据迁移/恢复须走组织批准的变更窗口。
2. 当前服务绑定地址、`dbfilter`、`list_db`、反向代理及 TLS 符合组织安全策略；不可为方便安装而公开数据库管理页面。
3. `onlyoffice_odoo` 已安装且与 Odoo 18 兼容；该模块在 Apps 中可见。
4. 工作区的 `wd_contract/__manifest__.py` 版本与计划发布版本匹配，源码为受控 release tag/commit。

## 3. 备份与回滚

在升级或首次安装前创建可恢复备份。Odoo 18 的官方数据库 CLI 使用 Odoo 数据库子命令，ZIP 备份包含数据库及 filestore；请查看 [Odoo 18 CLI 文档](https://www.odoo.com/documentation/18.0/developer/reference/cli.html) 中 `db dump`/`db load` 的当前选项。

```sh
"$ODOO_BIN" -c "$ODOO_CONF" db dump "$DB_NAME" "$BACKUP_FILE"
test -s "$BACKUP_FILE"
```

恢复演练应在隔离数据库执行，不要覆盖唯一生产副本。示例：

```sh
export RESTORE_DB="your_isolated_restore_database"
"$ODOO_BIN" -c "$ODOO_CONF" db load "$RESTORE_DB" "$BACKUP_FILE"
```

回滚时停止目标 Odoo 服务，将升级前的 `wd_contract` 源码恢复到原发布版本，再按组织的 Odoo 数据库恢复流程把备份恢复到隔离验证库，核对附件可读取后才切换服务。若模块升级已修改数据库结构或数据，单纯回退 Python 源码不足以回滚；必须恢复同一时间点的 DB 与 filestore 备份。不要手动删除数据库目录或单独恢复 filestore。

## 4. 首次安装

先停止或维护目标服务，确保同一数据库只由一个安装进程更新。安装命令：

```sh
"$ODOO_BIN" -c "$ODOO_CONF" -d "$DB_NAME" \
  --addons-path="$ADDONS_PATH" \
  -i wd_contract --stop-after-init --log-level=info
```

命令结束后启动/恢复 Odoo 服务。Systemd 示例（只有在该主机确实用 systemd 管理时使用）：

```sh
export ODOO_SERVICE="your-odoo-service"
sudo systemctl restart "$ODOO_SERVICE"
sudo systemctl --no-pager --full status "$ODOO_SERVICE"
```

容器或其他服务管理器须使用自身批准的重启流程替代上述 systemd 命令。

## 5. 升级

部署新 release 前备份数据库与 filestore，确认模块依赖版本。升级模块数据和 assets：

```sh
"$ODOO_BIN" -c "$ODOO_CONF" -d "$DB_NAME" \
  --addons-path="$ADDONS_PATH" \
  -u wd_contract --stop-after-init --log-level=info
```

成功后重启服务并执行第 10 节的部署后检查。升级失败时保存日志，按第 3 节从同一时点 DB/filestore 和源码版本恢复。

## 6. 自动初始化与管理员手工配置

### 安装时自动完成

- 载入模块内预置的合同分类、三类状态语义、基础预警配置、合同编号序列、ACL/Record Rules、视图、菜单及 i18n 文件。
- 建立 `Contract Lifecycle Service` 普通服务用户，并创建到期和预警两个 `ir.cron` 任务。
- 两个 Cron **初始保持停用**，避免安装后未经环境确认就自动修改记录或创建提醒。
- Odoo `noupdate` 配置用于保留管理员后续在界面所做的配置调整；升级前仍应检查自定义配置并备份。

### 必须由系统管理员/合同管理员完成

1. **公司和基础数据：** 启用本组织需要的币种、公司、联系人、合同分类。默认币种为 EUR；多币种可在 Odoo 启用，创建合同前确认合同公司和所选币种正确。不要将 `My Company` 或测试主数据自动作为正式业务主体。
2. **用户与角色：** 在用户设置中按职责最小授权合同管理员、合同负责人或授权查阅角色，并设置允许公司。系统管理员身份不会自动授予合同业务访问权。普通合同用户应使用业务账号，不使用共享管理员账号。
3. **人员关系：** 指定每份合同的单一负责人；负责人默认是预警接收人和风险责任人。可增加其他接收人与风险责任人。系统计算去重后的合同相关人并自动同步只读访问；用户仍须符合公司范围和合同业务角色条件。移除最后一个关系后系统撤销该关系来源的读取权，其他独立共享不受影响。
4. **状态和分类：** 核对业务需要的分类、状态显示名称和预警提前天数。可按受控治理维护，但不能将签署、有效、履约三个状态维度混成一项，也不能将状态语义映射到错误维度。工作台固定九卡片不支持用户自定义。
5. **Cron：** 配置已创建的 `Contract Lifecycle Service` 用户，仅赋予需要处理的公司范围及模块所需 Lifecycle Service 组；将两个计划任务的执行用户设为该普通服务用户，检查公司访问范围/审计身份后分别启用。不得设置为 Administrator/超级用户，不要用 `sudo` 绕过 ACL。默认周期为每日。先在非生产库观察至少一次真实调度、到期处理和内部提醒，再按业务日历管理生产启用。
6. **站内提醒：** 首期是 Odoo 内部提醒/Activity，不需启用外部邮件、短信或 webhook。若组织配置 Odoo 邮件，只按组织邮件策略处理，不把它当作本期必需通道。
7. **Agent Skill（使用 AI 时）：** 先安装并验证组织现有 BeeSmart Agent、Provider Runtime 和 Business Skill 模块。模块预置六类标准 Skill code（`contract.ai.customer_logistics`、`contract.ai.supplier_services`、`contract.ai.rental`、`contract.ai.procurement`、`contract.ai.insurance`、`contract.ai.confidentiality_other`）；管理员应确认同名 Skill 已在 Agent 中发布且权限/Provider 可用。自定义类别需单独映射。验证当前用户对合同/附件的读取权限、Agent 授权、费用限制及工具执行边界。不得在本模块复制 Provider Key，也不得让 Agent 直接写正式合同。AI 结果需用户审核、修订及确认；合同字段最终由模块 ORM 复核。
8. **OnlyOffice：** `onlyoffice_odoo` 插件需已安装。将组织的 Document Server URL、JWT 配置和允许访问的 Odoo 附件地址设置在已有插件/系统设置中；密钥由 Secret 管理保存，不写业务代码。验证合同附件权限、原生 OnlyOffice Widget、下载；生产在线预览依组织的 TLS/代理/回调方案单独验证。禁止将测试 ngrok 地址硬编码到模块。
9. **语言：** 确保 Odoo 中 English、Simplified Chinese (`zh_CN`) 和 Dutch (`nl_NL`) 已安装/启用；用户在个人设置选择界面语言。英文为原始基准，模块翻译位于 `wd_contract/i18n/`。

## 7. 数据访问和权限边界

- 遵循 Odoo ACL、Record Rules、当前用户公司范围和合同业务角色；附件列表、下载、预览、AI 和导入批次也须执行相同边界。
- 负责人可维护合同；公司合同管理员按授权范围管理；共享/相关人依各自来源只读。风险责任人的职责不会授予合同写权限或风险记录写权限。
- 正式档案、文档版本、生命周期和确认历史不得通过数据库工具直接修改或删除。运维检查通过 Odoo UI 或 `odoo-bin shell` 使用 ORM；禁止 `psql`、Python 直接数据库连接及 `env.cr.execute()`。
- 分类变更须从合同主页受控动作完成并留下 Chatter 审计。不能使用直接 `write`、RPC、管理员或共享用户绕过已签署原件保护。
- 生产部署不导入 HVR 测试合同、HVR 账号、测试附件或测试数据库快照。

## 8. 语言和翻译更新

日常升级通过模块 `-u` 载入 release 自带资源。若运维单独编辑/翻译词条，应遵守英文源文并通过 Odoo i18n 流程导入受审核的 PO 文件。不要直接修改第三方 `onlyoffice_odoo` 或 Agent 源码来调整其翻译。

## 9. 部署后检查

以管理员和至少一个合同负责人、一个只读用户分别登录目标环境，完成以下检查：

1. Apps 显示 `BeeSmart Contract Management` 已安装，模块版本为 18.0.7.0.12；菜单打开默认 Contract Management Workbench。
2. 用户公司、角色和记录访问范围符合分配；无业务组用户尝试访问合同记录时被拒绝。
3. 可建立草稿；正式登记时必填项校验有效；EUR 默认且可选择允许的其他币种。
4. 合同 Form 显示负责人/相关人员、三个独立业务状态、合同附件分组及历史页签。
5. 负责人可上传多文件、查看类型/文件名/格式/OnlyOffice 图标/下载并变更普通文件分类；只读用户不能上传、改分类或执行写操作。
6. 签署原件只读，修订以新版本保存；附件下载和版本沿用合同权限。
7. 配置后的两个 Cron 为正确普通服务用户运行，运行日志/Chatter 中审计用户明确；未配置前保持停用。
8. 创建测试预警、风险及续约候选后检查工作台卡片计数和列表一致；测试数据使用专用非生产记录。
9. English、简体中文、荷兰语基本界面文字正确；上传/下载、OnlyOffice widget 和现有 AI Skill 映射（若启用）可用。
10. 备份文件存在且非空；恢复演练在隔离目标库完成，DB 与附件 filestore 成对可读。

## 10. 常见故障处理

| 现象 | 检查与处理 |
|---|---|
| `onlyoffice_odoo` module not found | 将组织批准且与 Odoo 18 匹配的插件 addons 目录加入 addons path；更新 Apps List 后再安装，不删依赖声明。 |
| `wd_contract` 未显示 | 检查自研 addons 路径、文件权限、模块目录名、manifest 语法和 Odoo 服务日志；重新更新 Apps List。 |
| 模块安装报 Python/模型错误 | 核对运行服务使用的虚拟环境与 Odoo `requirements.txt`，查看完整安装日志；不要在运行中的生产库反复尝试。 |
| 用户看不到合同或附件 | 核对登录用户的合同业务组、允许公司、负责人/共享关系及有效状态；不要通过设 public、加入管理员组或 `sudo` 修复。 |
| 负责人无法上传 | 先确认会话仍有效、合同本身可写及文件大小限制；刷新登录后重试。若持续失败，收集请求/服务日志并核对 ACL 与 Record Rules，不要放宽规则。 |
| 分类修改菜单不显示/被拒绝 | 仅普通附件且负责人或合同管理员可改；相关人/共享只读者、签署原件不会显示操作。检查有效业务权限，不直接写字段。 |
| Cron 没运行 | 检查 Odoo worker/cron 线程、计划任务 active、下次运行时间、服务用户组/公司范围和任务日志；执行用户不得改为 Administrator 来绕过。 |
| OnlyOffice 图标存在但预览失败 | 图标只表明附件组件扩展已加载；检查 Document Server 地址、TLS、JWT、服务端文件访问/回调及反向代理配置。不要在模块代码硬编码临时域名。 |
| AI 提取不可用 | 检查 Agent/Provider 服务、Skill 发布状态、分类 Skill code、附件读取权和当前用户授权/配额。AI 是可选辅助功能，不能绕过人工确认；台账生命周期不依赖 AI。 |
| 翻译缺失 | 确认目标语言已启用并升级模块翻译；核对 `zh_CN.po`、`nl_NL.po` 源版本。 |
| 升级失败或附件缺失 | 暂停流量，保留日志；校验备份与 filestore 配对，在隔离实例恢复。不要单独复制/删除文件存储或通过 SQL 改记录。 |

## 11. 与交付证据的关系

本指南描述产品安装和维护，不代替 CC 验收报告。最终业务决策、部署版本和 UAT 环境见[发布报告](BeeSmart_3PL_Contract_Management_Phase1_Release_Report_v1.0.md)；使用说明见[用户手册](BeeSmart_3PL_Contract_Management_User_Manual_v1.0.md)。
