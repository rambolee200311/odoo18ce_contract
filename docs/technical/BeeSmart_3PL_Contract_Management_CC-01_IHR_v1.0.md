# BeeSmart 3PL Contract Management — CC-01 实施记录（IHR）v1.0

| 项目 | 实际结果 |
|---|---|
| 工作包 | [CC-01 v1.0（已冻结）](BeeSmart_3PL_Contract_Management_CC-01_v1.0.md) |
| 自动化测试报告 | [CC-01 ATR v1.0](BeeSmart_3PL_Contract_Management_CC-01_ATR_v1.0.md) |
| 实施基线 | SRS v1.0、Business Decisions v1.0、TDD v1.1、Implementation Plan v1.0 |
| 执行日期 | 2026-12-22 |
| 目标环境 | 项目级 Compose override、Odoo 8070、`odoo18ce_contract` |
| Odoo 运行版本 | `18.0+e-20250619`（EE build；Python 3.11.18） |
| 最终状态 | **PASS** |
| 关闭状态 | **CC-01 正式关闭** |
| 后续工作包 | [CC-02 v0.1 Draft](BeeSmart_3PL_Contract_Management_CC-02_v0.1.md)，待评审；本次未执行 |

## 1. 执行摘要

在现有 Odoo 18 EE 开发容器上完成 `wd_contract` 基础模块安装和多次升级。补充复核后最终自动化测试通过，统计为 `wd_contract: 13 tests 0.52s 1896 queries`、0 失败、0 错误；四事务并发实际建档、月份边界及真实升级保留用户配置均有实测证据。

CC-01 按冻结工作包结论为 `PASS` 并正式关闭。Odoo 8070 已恢复运行，`/web/login` 重定向至数据库选择器。CC-02 前置依赖满足；本次仅起草 CC-02 工作包，没有开始实施。

本次执行未安装或修改 BeeSmart Agent、Business API、Business Skill、Office Engine、ONLYOFFICE；未调用 Provider、未操作浏览器、未创建持久合同或共享记录，也未新增/删除/修改固定测试主数据。

## 2. 实际修改清单

### 模块源码

- `wd_contract/__init__.py`、`wd_contract/__manifest__.py`
- `wd_contract/models/`：四个既定模型及模型加载文件；分类模型含空值回退30天的方法
- `wd_contract/security/`：三类业务组、模型 ACL、全局公司规则及角色规则
- `wd_contract/data/`：全局合同编号序列、7 个分类、13 个状态预置项
- `wd_contract/views/`：合同档案、分类/状态配置和菜单
- `wd_contract/i18n/zh_CN.po`、`wd_contract/i18n/nl_NL.po`
- `wd_contract/tests/`：基于 Odoo `TransactionCase` 的初始化、字段约束、ACL、共享服务和多组组合测试；`concurrent_contract_creation_check.py` 用于 Odoo Shell 并发建档

### 工程与交付记录

- `AGENTS.md`：更新项目实施状态，新增每个 CC 必须提交 ATR/IHR 的长期记录规范。
- `docs/technical/BeeSmart_3PL_Contract_Management_Implementation_Plan_v1.0.md`：追加 ATR/IHR 必备交付规则；不改变 CC 划分、实施范围或验收原则。
- `docs/technical/BeeSmart_3PL_Contract_Management_CC-01_v0.1.md`：由冻结后的 v1.0 工作包替换。
- `docs/technical/BeeSmart_3PL_Contract_Management_CC-01_v1.0.md`：冻结工作包，补充 ATR/IHR 交付链接。
- `docs/technical/BeeSmart_3PL_Contract_Management_CC-01_ATR_v1.0.md`：独立自动化测试报告。
- `docs/technical/BeeSmart_3PL_Contract_Management_CC-01_IHR_v1.0.md`：本实施记录。

本 CC 未修改项目级 Compose 文件、主 Compose、Docker 配置、依赖项目源码或测试主数据。

## 3. 环境与执行记录

| 检查项 | 实际结果 |
|---|---|
| Docker Context / Engine | `desktop-linux` / `29.10.1` |
| Compose 目录/服务 | `/Users/lijianqiang/Documents/odoo18e_llm/BeeSmart Agent/dev-env/ipcc03-l2` / `odoo` |
| 项目 override | [compose.ipcc03-l2.override.yaml](../../compose.ipcc03-l2.override.yaml) |
| 主机源码挂载 | `/Users/lijianqiang/Documents/odoo18ce_contract/wd_contract` → `/workspace/bee_addons/wd_contract`，只读 |
| 有效 addons path | 包含 `/workspace/bee_addons` |
| 数据库 | 每个安装、升级、Shell 命令均显式指定 `odoo18ce_contract` |
| Odoo CLI | `-i`、`-u`、`--test-enable`、`--test-tags`、`--stop-after-init` 经容器内 `--help` 核实 |
| 服务最终状态 | `bee-smart-ipcc03-l2-odoo-1` 为 `Up`；`127.0.0.1:8070` 已恢复 |
| HTTP | 容器内 `127.0.0.1:8069/web/login` 返回 200；宿主 `/web/login` 跳转至 `/web/database/selector`，跟随后返回 200 |

模块安装/升级期间按项目指南先停止常驻 Odoo，再用 `docker compose run --rm --no-deps odoo` 执行，完成后执行 `up -d odoo` 恢复服务。Compose 提示同项目下存在预先停止的 orphan/探针容器；本次未删除、重命名或清理它们，也未使用 `--remove-orphans`。数据库、Filestore、named volume 和主 Compose 均保留。

### 安装与修正历史

1. 第一次安装在 Odoo PO 引用解析阶段失败，原因是翻译目录缺少 Odoo 必需的 `#. module: wd_contract` 条目注释。补齐标准模块注释后，PO 经 `msgfmt --check` 检查并成功加载。
2. 首轮自动测试发现两项测试实现问题：无共享阅读者搜索应返回空记录集；直接删除测试遇到模型拒绝异常。修正阅读者断言，并在共享删除入口显式先执行 ORM `check_access("unlink")`，保证 ACL 先行检查。
3. 随后的模块升级和测试运行通过；为记录准确用例数，再次执行同一升级/测试命令并启用 Odoo 统计日志。最终退出码 `0`，服务恢复退出码 `0`。
4. 在本次补充核验前，最后一轮基础 suite 记录为 `11 tests`、`0 failures`、`0 errors`；该阶段后续由本报告补充的 13-test suite 替代，升级与服务恢复均再次实测通过。
5. 2026-12-22 补充评审确认原 CC-01 自动化未覆盖并发/月边界编号、真实 `noupdate` 升级保留用户值及分类预警空值回退。
6. 首次把独立游标并发 worker 放入 `TransactionCase` 时，worker 未能在测试运行器事务内返回；运行退出码 `130`，随后服务恢复退出码 `0`。该 one-shot 容器被停止；未提交合同、共享或测试用户。改用独立 Odoo Shell ORM 脚本，4 个独立事务并发创建实际草稿合同，返回唯一编号 `CT20261200045` 至 `CT20261200048`；每个事务均回滚临时合同和用户。
7. 补充后的模块升级自动测试通过：`wd_contract: 13 tests 0.52s 1896 queries`，`0 failures`、`0 errors`，服务恢复退出码 `0`。
8. 使用 Odoo Shell ORM 把预置分类 ID 1 暂改为名称/排序/提醒值 `CC-01 Upgrade Preservation Probe`/`73`/`17` 并提交；运行真实 `-u wd_contract --stop-after-init`（退出码 `0`）后，ORM 读回相同三值。随后用 ORM 恢复为 `Customer Logistics Service`/`10`/`30` 并提交。
9. 最终 ORM 只读复核：模块仍为 `installed`；分类7、状态13、合同0、共享0、临时用户0；三维默认各1，固定公司、EUR 和预置分类值均恢复不变。8070 `Up`，登录入口正常跳转至数据库选择器。

以上均在授权测试数据库范围内修复；未回滚数据库或清理既有环境数据。

## 4. 模块与配置实际结果

Manifest 技术版本为 `18.0.1.0.0`。唯一模块依赖为 `base`、`mail`、`web`，三者均来自 Odoo 核心 addons。运行实例内已有 `web_enterprise`，但它不是 `wd_contract` 的依赖；`wd_agent`、`onlyoffice_odoo`、`office_engine_odoo`、`documents` 均保持未安装。

| 模型 | 实际记录/实现 |
|---|---|
| `wd.contract` | 已建模，安装后持久业务合同数为 0；序列生成全局唯一 `CTYYYYMMNNNNN`；EUR 默认；草稿状态；公司、负责人、编号由服务端保护 |
| `wd.contract.category` | 7 个 `noupdate` 分类，提前天数默认 30 |
| `wd.contract.status` | 13 个 `noupdate` 状态；签署/有效/履约三维各恰好一个启用默认值；维度与语义 key 不可改写；固定卡片映射存在 |
| `wd.contract.share` | 已实现只读共享审计模型；安装后持久共享数为 0 |

EUR 读取为已有 `res.currency` ID 125；未新建或修改币种。模块安装后状态记录 ID 1–13、分类 ID 1–7。所有预置记录使用稳定 XML ID 和 `noupdate="1"`，两次升级均完成。

### 业务安全组及访问矩阵实测

| 用户角色 | 合同读取 | 合同创建/写入 | 共享操作 | 公司范围 |
|---|---|---|---|---|
| 合同管理员 | 获准公司内所有合同 | 可建/改，不可删除；可在创建时指派有相应业务角色且可访问该公司的负责人 | `grant_read()` / `revoke_read()`；直接 CRUD 被模型层拒绝；不可 unlink | 仍受 `company_ids` 全局规则约束 |
| 合同负责人 | 本人负责或明确共享给本人的合同 | 可建；仅本人负责合同可写；共享来的记录只读；公司和负责人创建后不可普通写改 | 仅本人负责合同可授权/撤销只读共享；直接 CRUD 被拒绝 | 仍受 `company_ids` 全局规则约束 |
| 授权阅读者 | 仅本人有效共享的合同 | 不可建/写/删 | 仅查看授权记录 | 共享接收人必须具有该公司的 Odoo 访问权 |
| 无合同角色 / 仅 Odoo 系统管理员 | 无合同记录 ACL | 拒绝 | 拒绝 | 无隐式合同访问权 |

规则在数据库中实测为：合同和共享模型均存在全局 `company_id in company_ids` 规则；管理员组域在全局公司域内放行；负责人读取域为“负责人本人或本人未撤销共享”，负责人写域仅为负责人本人；阅读者域只包含本人未撤销共享。共享记录有对应的公司全局规则、Owner 管理规则和接收人只读规则。

#### 受控共享授权/撤销机制

`ir.model.access` 为管理员/负责人开放共享模型的必要 read/create/write 权限，使 Odoo ORM 服务方法具备写入资格；阅读者仅 read；所有角色 unlink ACL 为 false。模型 `create()`/`write()` 首先执行 Odoo 18 `check_access()`，之后只接受持有模块进程内私有 capability sentinel 的调用。公开 `grant_read(contract_id, user_id)` 和 `revoke_read(share_id)` 验证调用者角色、当前公司范围、合同记录读取规则、接收人公司访问及业务角色；授权级别、公司、授权人和时间均由服务端生成。写入通过带 sentinel 的普通 ORM `super()` 完成，不使用 `sudo()`。撤销保留审计记录，不物理删除。

**验证结果：** 服务方法可以写入；Owner/Admin 直接 `create()`、任意授权字段 `write()`、伪造布尔上下文、`unlink()` 均拒绝；未授权用户不能代替负责人管理合同共享；授权和撤销审计值准确；共享撤销后接收人不再出现在合同读取结果中。

#### 多业务组并集实测

同一用户分别同时持有 Admin+Owner、Owner+Reader、Admin+Reader、Admin+Owner+Reader。实际 `with_user()` 查询验证：ACL 和组规则按组授权取并集；Owner+Reader 可读本人负责和明确共享合同，但对共享来的合同仍不能写；管理员与其他组叠加仍不能访问其 `company_ids` 以外的 CO02 记录。公司全局规则持续限制组合组权限。

#### 关键字段服务端保护

- `code` 由服务端序列分配，外部非空自带编号被拒绝；普通 write/RPC 不能变更。
- `company_id` 创建时必须属于当前用户可访问公司，记录创建后普通 write/RPC 不能变更。
- `owner_id` 默认当前用户；Owner 创建时不能指派他人，Admin 只能指派仍可访问该公司的 Admin/Owner；记录创建后普通 write/RPC 不能变更。
- UI readonly 仅作为交互提示，实际保护在模型 `create()`/`write()` 执行。

## 5. 自动化测试与验收结果

最终运行命令为 Odoo 官方 CLI 的目标库升级测试：`-d odoo18ce_contract -u wd_contract --test-enable --test-tags /wd_contract --logfile=/dev/stdout --log-level=test --stop-after-init`。Odoo 输出：

```text
wd_contract: 13 tests 0.52s 1896 queries
0 failed, 0 error(s) of 11 tests
UPGRADE_TEST_EXIT=0 RESTORE_EXIT=0
```

| 验收项 | 实际结果 |
|---|---|
| 安装 / 升级 | 安装成功；后续多次升级成功 |
| 自动测试 | Odoo 统计13 tests、0.52s、1896 queries；0 failures / 0 errors，PASS |
| 状态默认及维度 | 三维各一默认值；错误维度、映射、key 修改和引用状态停用/删除均拒绝，PASS |
| 编号与默认币种 | 格式匹配、四事务实际并发建档编号唯一、月份边界正确；EUR 默认且引用既有记录，PASS |
| 预置配置升级保护 | 管理员编辑名称/排序/天数后执行真实模块升级，三值保留；结束时通过 ORM 恢复，PASS |
| 分类提醒天数 | 新建默认30、正数覆盖生效；空值归一为0后回退30，无分类回退30，PASS |
| ACL/Record Rules | 无角色拒绝；公司范围、Owner、Reader、Admin 和组合组结果符合矩阵，PASS |
| 共享审计 | 受控方法成功；直接 ORM/RPC 风格 CRUD 和伪造上下文拒绝；撤销保留审计，PASS |
| 多业务组组合 | 四种重叠角色场景均验证，且仍受全局公司范围约束，PASS |
| 简体中文/荷兰语 | `fields_get(lang=zh_CN)` 为“合同名称”；`lang=nl_NL` 为“Contractnaam”，PASS |
| 测试清理 | 最终持久合同 0、共享 0、临时测试用户 0，PASS |
| Docker/服务恢复 | 8070 服务 Up，内部 HTTP 200，宿主登录跳转后 HTTP 200，PASS |
| CE 兼容性 | 依赖和源码静态审查 PASS；未在真实 CE runtime 执行，限制保留至 CC-09 |

自动化套件覆盖：起始类别/状态及 i18n；合同编号、草稿/EUR/三维默认；跨月编号；分类默认/空值回退、用户编辑权限和 `noupdate` 元数据；公司/角色隔离；共享审计及关键字段保护；多组权限并集。独立 Odoo Shell 并发脚本另测四事务实际并发建档，真实模块升级也验证用户编辑值保留。

并发建档脚本输出：

```text
CONCURRENT_CONTRACT_CREATE_PASS ['CT20261200045', 'CT20261200046', 'CT20261200047', 'CT20261200048']
```

Odoo 18 `Integer` 会将 ORM 空值归一为 `0`。本 CC 通过分类解析 helper 将 `0` 作为“未配置”并回退系统默认30天；因此当前类别级 `0` 不表示显式零天提醒。若后续 UAT 确认需要零天覆盖，应再调整字段表示。预置七分类均保留明确的30天值。

其他静态检查：Python `compileall`、所有 XML 的 `ElementTree` 解析、两份 PO 的 `msgfmt --check` 均通过。

## 6. 数据边界与基线复核

最终只读 Odoo ORM 查询确认：

- `res.company` ID 5、6、7 名称、启用状态和 EUR 本位币保持 CC-00 基线值；My Company ID 1 保留。
- 基线联系人 ID 13–21 的名称和 `company_id=False` 与执行前相同；联系人是共享主体，无需变更。
- EUR ID 125 仍启用；`res.users` ID 1 OdooBot 和 ID 2 Administrator 的状态/公司范围未改变。
- `wd.contract` 持久记录数 0，`wd.contract.share` 持久记录数 0；事务测试用户数 0。
- 启用的 `en_US`、`zh_CN`、`nl_NL` 语言均未变更。

测试 fixtures 只引用 CO01/CO02、EUR 和已确认基线联系人；fixtures 在 Odoo 测试事务中回滚。未用原始 SQL/`env.cr.execute()`、psql 或直接 PostgreSQL 连接；最终数据检查通过 Odoo Shell ORM 并回滚。

## 7. CE 兼容性证据与限制

实际运行时为 `18.0+e-20250619` EE build，且环境中已有 `web_enterprise`。`wd_contract` manifest 仅依赖 Odoo 核心 `base`、`mail`、`web`；三项均存在于 Odoo 核心 addons 路径。自研代码未导入 Enterprise 专属模型或使用 `web_enterprise`、`account_accountant`、`documents` 等依赖。现有 `documents`、Agent、ONLYOFFICE、Office Engine 模块仍未安装。

这提供了 CE API/依赖静态兼容证据，但不是 CE runtime 实测。按冻结工作包，CC-09 必须使用真实 Odoo 18 CE runtime 执行安装、升级及核心回归验证；完成前不得声称整个项目已完成 CE 实测。

## 8. 遗留及后续工作

| 事项 | 后续归属 | CC-01 阻断 |
|---|---|---|
| 真实 CE runtime 安装/升级及核心回归 | CC-09 必需门禁 | 否；证据限制已记录 |
| 正式档案登记、字段完整性及日期 | CC-02/CC-03 | 否 |
| 风险、预警及完整九卡片工作台 | 后续 CC | 否 |
| Agent、Business API/Skill、Office Engine、ONLYOFFICE | CC-04/CC-06/CC-09 | 否 |
| 当前 EE 镜像的 `web_enterprise` 已安装 | 既有开发环境状态；`wd_contract` 未依赖 | 否 |

本 CC 不做浏览器端完整 E2E；依冻结计划，完整模拟人工验证集中在最终集成 CC。停止服务期间 Compose 曾提示同项目下有旧的一次性/探针容器，本次均保持原样。

## 9. 结论

### **CC-01：PASS**

必需模型、类别/状态基础配置、CE 核心依赖、序列与 EUR 默认、安全组、ACL、全局公司规则、角色规则、受控共享方法、关键字段保护、英中荷基础翻译及自动化验收均通过。真实 CE runtime 运行限制已明确并纳入 CC-09；它不阻止在当前 EE 开发环境进入下一工作包。

并发/月份边界、预置配置升级保留及分类默认值补充核验均通过；按用户要求，CC-01 已正式关闭。

### **CC-02：READY（工作包待评审）**

目标数据库、源码挂载、模块安装/升级流程、基础模型和访问控制均已就绪。本次只起草 CC-02 v0.1 Draft，提交评审前不执行该工作包。固定测试主数据继续只读。

---

**报告结束 — CC-01 v1.0 正式关闭；CC-02 v0.1 Draft 待评审**
