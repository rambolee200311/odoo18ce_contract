# CC-01 测试只通过 ORM 创建事务内用户/合同，不改动固定测试主数据。
from . import test_contract_security
from . import test_contract_lifecycle
# CC-04 覆盖合同附件版本、权限、不可变及现有 OnlyOffice callback 写入拒绝。
from . import test_contract_document
