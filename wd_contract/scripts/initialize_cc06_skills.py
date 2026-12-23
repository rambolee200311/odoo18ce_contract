"""使用 Odoo Shell ORM 初始化缺失的 CC-06 Business Skills。"""

from odoo.exceptions import UserError


# 六类内容来自冻结 SRS 的提取范围；已有已发布 Skill 和用户修改均不覆盖。
skill_specs = [
    {
        "code": "contract.ai.customer_logistics",
        "name": "Contract Extraction — Customer Logistics",
        "scope": "Customer logistics, warehousing, transport, freight forwarding and customs contracts.",
        "body": """# Customer Logistics Contract Extraction

Extract only facts stated in the attached customer logistics agreement. Focus on parties, original/current term dates, renewal method and notice, services, pricing and settlement, service levels/KPIs/IT SLA, cargo ownership and release/operating authority, insurance, liability, termination, governing law and notices. Preserve clause meaning without giving legal advice. List missing or conflicting facts for user review; never infer a legal result or write Odoo records. Return only the fixed CC-06 JSON schema requested by the user message.""",
    },
    {
        "code": "contract.ai.supplier_services",
        "name": "Contract Extraction — Supplier Services",
        "scope": "Outsourced transport, warehousing and other supplier service contracts.",
        "body": """# Supplier Service Contract Extraction

Extract only text-supported facts about the service scope, subcontracting, service standards, KPI/SLA, pricing and settlement, payment conditions, insurance, liability, breach termination, renewal and notice. Identify missing or inconsistent terms without choosing between them. Do not provide a legal conclusion or write Odoo records. Return only the fixed CC-06 JSON schema requested by the user message.""",
    },
    {
        "code": "contract.ai.rental",
        "name": "Contract Extraction — Rental",
        "scope": "Warehouse, property and equipment lease contracts.",
        "body": """# Rental Contract Extraction

Extract the leased property/equipment, delivery and return obligations, term dates, renewal and termination notice, rent, deposit, payment, maintenance, insurance, liability and notices. Preserve units, amounts and dates as written. Mark unclear or absent facts for review. Do not interpret legal effect or write Odoo records. Return only the fixed CC-06 JSON schema requested by the user message.""",
    },
    {
        "code": "contract.ai.procurement",
        "name": "Contract Extraction — Procurement",
        "scope": "Equipment and consumables procurement contracts.",
        "body": """# Procurement Contract Extraction

Extract only stated goods/specifications, quantities, prices and currencies, delivery, acceptance, payment, warranty, change, termination and dispute terms. Keep conditions and exceptions attached to their clauses. Mark missing or conflicting data for user review; do not infer business decisions or write Odoo records. Return only the fixed CC-06 JSON schema requested by the user message.""",
    },
    {
        "code": "contract.ai.insurance",
        "name": "Contract Extraction — Insurance",
        "scope": "Logistics, cargo and warehousing insurance contracts.",
        "body": """# Insurance Contract Extraction

Extract the named insured, insurance period, covered property and scope, limits, deductible, exclusions, claim process, notice period, premium/payment and liability terms. Quote or locate source clauses where available. Do not conclude coverage for a real claim or provide legal advice. Do not write Odoo records. Return only the fixed CC-06 JSON schema requested by the user message.""",
    },
    {
        "code": "contract.ai.confidentiality_other",
        "name": "Contract Extraction — Confidentiality and Other",
        "scope": "Confidentiality agreements and explicitly mapped other contract categories.",
        "body": """# Confidentiality and Other Contract Extraction

For confidentiality agreements, extract covered information, exclusions, permitted purpose/use, disclosure controls, duration and survival, security, liability, governing law and notice. For another category, use only its stated subject matter and clauses; do not apply logistics assumptions. If the category-specific focus is not clear, flag it for user review. Do not make legal/business decisions or write Odoo records. Return only the fixed CC-06 JSON schema requested by the user message.""",
    },
]

required_models = {"wd.agent.knowledge.document", "wd.agent.knowledge.version", "wd.contract.category"}
missing_models = required_models - set(env.registry.models)
if missing_models:
    raise UserError("CC-06 Skill initialization requires installed models: %s" % ", ".join(sorted(missing_models)))

# 发布公共 Business Skill 需要既有 Agent knowledge.manage 权限；不调整用户组或 Agent 授权。
manager = env["res.users"].browse(2).exists()
if not manager or not manager.has_group("base.group_system"):
    manager = env.user if env.user.has_group("base.group_system") else env["res.users"]
if not manager or not manager.exists() or not manager.has_group("base.group_system"):
    raise UserError("The current administrator lacks the existing knowledge.manage capability.")

category_skill_codes = {
    "category_customer_logistics": "contract.ai.customer_logistics",
    "category_supplier_services": "contract.ai.supplier_services",
    "category_rental": "contract.ai.rental",
    "category_procurement": "contract.ai.procurement",
    "category_insurance": "contract.ai.insurance",
    "category_nda": "contract.ai.confidentiality_other",
    "category_other": "contract.ai.confidentiality_other",
}
initialized_categories = []
for xmlid, code in category_skill_codes.items():
    category = env.ref("wd_contract.%s" % xmlid, raise_if_not_found=False)
    if not category:
        continue
    if not category.business_skill_code:
        category.write({"business_skill_code": code})
        initialized_categories.append(xmlid)
    elif category.business_skill_code != code:
        # 已有用户映射保持不变；运行时按实际映射解析，不覆盖管理员配置。
        print("CATEGORY_MAPPING_RETAINED=%s:%s" % (xmlid, category.business_skill_code))

knowledge = env["wd.agent.knowledge.document"].with_user(manager)
versions = env["wd.agent.knowledge.version"].with_user(manager)
created_codes = []
existing_codes = []
published_codes = []
for spec in skill_specs:
    matches = knowledge.with_context(active_test=False).search([("code", "=", spec["code"])], limit=2)
    if len(matches) > 1:
        raise UserError("Duplicate Business Skill code: %s" % spec["code"])
    document = matches[:1]
    if document:
        if document.kind != "skill" or document.visibility != "public":
            raise UserError("Existing code is not a public Business Skill: %s" % spec["code"])
        existing_codes.append(spec["code"])
        if document.current_published_version_id:
            continue
    else:
        document = knowledge.create({
            "code": spec["code"],
            "name": spec["name"],
            "kind": "skill",
            "visibility": "public",
            "scope": spec["scope"],
            "active": True,
        })
        created_codes.append(spec["code"])
    version = versions.create({
        "document_id": document.id,
        "version_no": document._next_version_number(),
        "state": "draft",
        "markdown_body": spec["body"],
        "change_summary": "Initial CC-06 contract extraction Skill; user-maintained and versioned in BeeSmart Agent.",
    })
    version.action_publish()
    published_codes.append(spec["code"])

print("CC06_SKILL_CONFIG_CREATED=%s" % ",".join(created_codes))
print("CC06_SKILL_CONFIG_ALREADY_EXISTS=%s" % ",".join(existing_codes))
print("CC06_SKILL_CONFIG_PUBLISHED=%s" % ",".join(published_codes))
print("CC06_CATEGORY_SKILL_MAPPINGS_INITIALIZED=%s" % ",".join(initialized_categories))
