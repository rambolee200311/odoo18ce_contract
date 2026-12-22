# 本模块只加载合同基础模型和自动化测试，依赖限定在 Odoo Community 核心能力。
from .hooks import post_init_hook
from . import models
