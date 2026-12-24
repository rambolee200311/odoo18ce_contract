# CC-09 Odoo 18 CE 验证证据 v1.0

| 项目 | 内容 |
|---|---|
| 状态 | `PASS`（独立 CE 门禁）：清洁安装、升级至 `a505a76`、78 项合同模块回归及负责人/无权用户浏览器 smoke 通过 |
| 目标主机 | SSH `ubuntu@3.79.7.8` |
| 目标数据库 | `odoo18ce_cc09_ce_20261223`（独立验证库；不迁移本地历史记录 ID） |
| Odoo | Community `18.0`，Python `3.11.18`；未加载 `web_enterprise` |
| 初始清洁安装 | Git `main` commit `f2c2cbb`；后续按 `a505a76` 升级和回归 |
| 最终验证运行版 | Git `main` commit `a505a76`，隔离发布目录 `/home/ubuntu/cc09/releases/a505a76` |
| Addons Path | `/www/wwwroot/odoo18ce/odoo/odoo/addons,/www/wwwroot/odoo18ce/odoo/addons,/home/ubuntu/cc09/releases/a505a76,/home/ubuntu/cc09/ce-addons`；项目 release 排在前面，ONLYOFFICE 插件沿用隔离 CE addons path |
| 本地 Docker | Odoo 8070 用于日常开发/回归；不作为 CE 证据 |

## 1. 实际验证

### 1.1 清洁 CE 环境与模块安装/升级

- 在 SSH 主机上使用现有 Odoo Community 源码 `/www/wwwroot/odoo18ce/odoo/odoo-bin` 和 Python 3.11.18，建立独立 CE 验证上下文及数据库 `odoo18ce_cc09_ce_20261223`；不影响同主机的 EE HVR 实例和数据库 `odoo18ce_cc09_hvr_20261223`。
- 仅暴露 Odoo Community core/addons 与隔离的 `/home/ubuntu/cc09/ce-addons`。项目模块从已推送的 Git `main` commit `f2c2cbb` 部署；ONLYOFFICE 插件使用现有独立路径，不添加 EE addons 根目录。
- 对新数据库执行 `wd_contract` 安装（无演示数据），之后以 `-u wd_contract` 执行升级及模块测试。
- Odoo Shell ORM 查询返回版本 `18.0`，`wd_contract` 与 `onlyoffice_odoo` 状态均为 `installed`，三个核心模型 `wd.contract`、`wd.contract.warning`、`wd.contract.risk` 均已加载。`web_enterprise` 未在 CE Addons Path 中发现，也未安装。
- 按已确认固定主数据基线在新 CE 库初始化公司、业务伙伴、语言及币种；通过 ORM 对业务键核对，不复用本地记录 ID。My Company 保留。该 CE 验证库未导入本地 HVR 测试合同。

### 1.2 自动化回归

首次完整回归在 ONLYOFFICE 回调负向测试中暴露 fixture 缺陷：测试用例未给 `jwt_utils.encode_payload` 提供本测试密钥。修复仅涉及项目测试夹具，且已提交到 Git main；测试从真实环境获取密钥的依赖改为本测试专属临时密钥，并在同一测试中 patch 校验端。

CE Addons Path 中现有 ONLYOFFICE 插件声明了 Python `pyjwt` 依赖；首次运行发现 CE 虚拟环境缺少该包。仅在隔离 CE 虚拟环境安装与同主机已运行集成环境一致的 `PyJWT 2.15.1`，未修改其他运行环境。

| 运行 | 结果 | 说明 |
|---|---|---|
| 本地 Docker `odoo18ce_contract` | 71 项通过，0 failed，0 error | 修复测试夹具后验证；Odoo 服务恢复为 Up，8070 返回 303 登录重定向 |
| 远程独立 CE `odoo18ce_cc09_ce_20261223` | 71 项通过，0 failed，0 error | Odoo 日志 `/tmp/cc09-ce-test6.log`；71 post-tests，约 27.12 秒，15,289 queries；命令使用 `-u wd_contract --test-enable --test-tags /wd_contract --stop-after-init --workers=0 --max-cron-threads=0` |
| 实际 Odoo ORM/CE 模块检查 | 通过 | 输出：`release=18.0`；`onlyoffice_odoo=installed`、`wd_contract=installed`；三个核心模型加载计数为3 |

### 1.2.1 最新候选版本升级与最终回归

- 2026-12-24 将 CC-09 当前已推送候选 `a505a76` 的模块路径置于隔离 CE addons path 首位，对同一 CE 数据库 `odoo18ce_cc09_ce_20261223` 执行 `-u wd_contract --test-enable --test-tags=/wd_contract --stop-after-init --workers=0 --max-cron-threads=0`。
- 结果：**78 post-tests，0 failed，0 error**，日志 `/home/ubuntu/cc09/logs/cc09-ce-final-a505a76.log`。
- 随后只重启隔离 CE HTTP 进程并以同一 `a505a76` release 路径启动；未重建数据库、改 CE 配置或触发 Cron。远端端口18070只绑定独立 CE 测试库。
- 更新版本的负责人浏览器再次从 Contracts 默认工作台进入唯一测试合同 `CT20261200323` 的 Form；九卡片显示 All Contracts=1、其他8卡为0。无合同业务组的临时账号打开相同记录链接后，未显示合同详情，页面返回工作台并显示访问提示。两账号均在浏览器 UI 登出。
- 截图：[a505a76 CE 工作台](evidence/cc09/CE_Owner_Workbench_a505a76_20261224.png)、[a505a76 CE 合同表单](evidence/cc09/CE_Owner_Contract_Form_a505a76_20261224.png)、[a505a76 CE 无权访问](evidence/cc09/CE_NoAccess_Workbench_Denied_a505a76_20261224.png)。未修改合同318业务字段。

自动化执行期间未直接访问 PostgreSQL。仅通过 `odoo-bin shell` 和 Odoo ORM 检查数据库模块与模型状态；没有运行真实 Cron 的 CE 测试任务，避免与独立调度验收混淆。

## 2. 必需证据清单

| 项目 | 实际结果 | 状态 |
|---|---|---|
| Odoo Community 版本/运行版 | Odoo `18.0`；ORM 核实 `web_enterprise` 不在 CE addons 中 | PASS |
| Python 版本 | `3.11.18` | PASS |
| Odoo core/addons path、第三方依赖 | 社区 addons 与隔离项目 addons path；现有 ONLYOFFICE 插件；补齐其声明的 PyJWT 依赖 | PASS（测试运行条件） |
| 独立数据库/隔离 | `odoo18ce_cc09_ce_20261223` 独立于 EE HVR DB；未迁移本地记录 ID | PASS |
| 固定主数据基线 | 在新数据库按业务键由 ORM 初始化；未改原本地固定主数据 | PASS（初始基线） |
| `wd_contract` 从 Git main 清洁安装 | 新建独立 CE 验证库后由 commit `f2c2cbb` 安装 | PASS |
| 模型、ACL/Record Rules、视图基础兼容性 | 71 项合同模块自动化回归通过 | PASS（自动化覆盖范围） |
| 支持版本模块升级 | 在独立 CE 验证库执行 `-u wd_contract` | PASS |
| CC-01 至 CC-08 自动回归 | 当前 CE 71 项合同模块 suite 通过；独立 CE 不含历史数据库组件测试记录 | PASS（CE 模块 suite）；历史 CC-01–08 独立报告继续作为各自证据 |
| CE 普通用户浏览器 smoke | 负责人165登录、工作台→卡片→List View→合同 Form；无权用户166访问合同地址后被重定向并显示权限提示 | PASS |
| CE 最终候选版本升级及核心回归 | `a505a76`，78 post-tests，0 failed，0 error | PASS |
| 最新版本普通负责人浏览器 smoke | 工作台→唯一合同 List View→合同 Form | PASS |
| 最新版本无权用户拒绝访问 | 无合同业务组用户直接请求相同记录，返回工作台权限提示、不显示合同内容 | PASS |

### 1.3 普通用户浏览器 smoke

- 通过临时本机 SSH 隧道访问独立 CE `18070`，使用普通合同负责人测试账号165登录；浏览器落在 Odoo Inbox，打开 Contracts 默认首页后看到 `Contract Management Workbench`。
- 工作台在公司上下文显示 All Contracts 1、其它状态卡片0；点击 All Contracts 后进入 List View，仅见一条 `CC09 CE Browser Smoke TEST`（合同318、编号CT20261200323）；再点击记录进入合同 Form，确认公司、负责人、签署/有效/履约状态字段、默认 EUR、Contract Documents 上传入口均正常呈现。没有对该合同作业务修改。
- 登出负责人后，以仅有 Internal User 等基础组、没有合同业务组的测试账号166登录；打开已知的合同318地址后，页面返回 Contracts 工作台，并显示“Unable to load the workbench with your current access.”，没有显示合同详情或附件。随后从 UI 登出测试账号。
- 截图：[负责人合同详情](evidence/cc09/CE_Owner_Contract_Form_20261224.png)、[无权用户被拒绝](evidence/cc09/CE_NoAccess_Workbench_Denied_20261224.png)。临时浏览器页面保持登录页状态；仅用 Odoo Shell ORM 核对账号身份、公司和组，未用 SQL。没有触发 Cron。

## 3. 证据路径与复核命令摘要

- CE 完整回归日志：远程 `/tmp/cc09-ce-test6.log`。
- 社区 Odoo 入口：`/www/wwwroot/odoo18ce/odoo/odoo-bin`。
- 项目部署路径：`/home/ubuntu/cc09/releases/f2c2cbb/wd_contract`，CE addon symlink 指向该目录。
- 回归摘要的实际 Odoo 日志：`71 post-tests in 27.12s`，`0 failed, 0 error(s) of 71 tests`。
- ORM 检查摘要：`release=18.0`；仅 `onlyoffice_odoo`、`wd_contract` 在目标模块检查中返回 installed；三个核心模型均加载。

## 4. 结论

独立 Odoo 18 CE 的清洁安装、模块升级、`a505a76` 上的78项模块自动化回归及负责人/无权用户浏览器 smoke 均已通过，故独立 CE 门禁为 `PASS`。真实远程 HVR、Cron 专项、附件权限与日志安全仍为 CC-09 独立门禁；OnlyOffice 实际预览已明确延期，不属于当前阻断项。CC-09 整体仍为 `IN PROGRESS`。
