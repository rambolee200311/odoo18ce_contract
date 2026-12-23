# CC-01 测试只通过 ORM 创建事务内用户/合同，不改动固定测试主数据。
from . import test_contract_security
from . import test_contract_lifecycle
# CC-04 覆盖合同附件版本、权限、不可变及现有 OnlyOffice callback 写入拒绝。
from . import test_contract_document
# CC-05 覆盖单事项多里程碑、通知截止日期隔离、人工风险和权限撤销边界。
from . import test_contract_warning_risk
from . import test_contract_ai
# CC-07 验证原生 base_import、批次行幂等/修正、未知币种及源附件权限。
from . import test_contract_import_batch
from . import test_contract_workbench
