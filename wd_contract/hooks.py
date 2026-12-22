"""模块初装时创建默认禁用 cron 使用的普通服务账号。"""


def post_init_hook(env):
    # 初装时只授予主公司访问并保持 cron 停用；不因 CC-05 扩大服务用户公司或角色范围。
    service_user = env.ref("wd_contract.user_contract_lifecycle_service", raise_if_not_found=False)
    if not service_user:
        partner_defaults = {}
        if "autopost_bills" in env["res.partner"]._fields:
            partner_defaults["default_autopost_bills"] = env["res.partner"].default_get(
                ["autopost_bills"]
            ).get("autopost_bills", "ask")
        service_user = env["res.users"].with_context(
            no_reset_password=True, **partner_defaults
        ).create(
            {
                "name": "Contract Lifecycle Service",
                "login": "wd_contract_lifecycle_service",
                "email": "contract-lifecycle-service@example.invalid",
                "company_id": env.ref("base.main_company").id,
                "company_ids": [(6, 0, [env.ref("base.main_company").id])],
                "groups_id": [
                    (
                        6,
                        0,
                        [
                            env.ref("base.group_user").id,
                            env.ref("wd_contract.group_contract_lifecycle_service").id,
                        ],
                    )
                ],
            }
        )
        env["ir.model.data"].create(
            {
                "module": "wd_contract",
                "name": "user_contract_lifecycle_service",
                "model": "res.users",
                "res_id": service_user.id,
                "noupdate": True,
            }
        )
    # 两个日程任务共享现有最小权限服务用户；均保持关闭，待 CC-09 实际调度验收。
    for xmlid in ("wd_contract.ir_cron_contract_expiry", "wd_contract.ir_cron_contract_warnings"):
        cron = env.ref(xmlid, raise_if_not_found=False)
        if cron:
            cron.write({"user_id": service_user.id, "active": False})
