# 先加载参考数据模型，再加载主档案和共享服务，确保关系定义可解析。
from . import contract_category
from . import contract_status
from . import contract
from . import contract_share
from . import contract_owner_transfer_wizard
from . import contract_lifecycle
from . import contract_lifecycle_wizard
# CC-04 通过单一档案模型保存合同附件和版本，附件保护与回调安全共用 ORM 边界。
from . import contract_document
from . import contract_warning
from . import contract_risk
