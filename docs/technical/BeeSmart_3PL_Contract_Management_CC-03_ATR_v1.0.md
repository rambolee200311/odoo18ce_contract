# BeeSmart 3PL Contract Management — CC-03 ATR v1.0

**Artifact:** Automated Test Report (ATR)  
**Work package:** CC-03 Lifecycle, Renewal and Change Management v1.0  
**Date:** 2026-12-22 (Asia/Shanghai)  
**Target:** Odoo 18 test environment, database odoo18ce_contract, module wd_contract 18.0.3.0.0

## 1. Result

**ATR conclusion: PASS.** The final Odoo test run reported 30 post-install tests, 0 failures and 0 errors (Odoo test statistics: 34 tests). It included the CC-01/CC-02 regression suite and all CC-03 lifecycle tests. The independent ORM concurrency check also passed after Odoo's native transaction retry handled serialization conflicts.

The runtime is an Odoo 18 Enterprise build (18.0+e-20250619), not a Community Edition runtime. This is implementation evidence only; the planned real CE installation and regression remain a CC-09 gate.

## 2. Commands and evidence

### Module upgrade and full automated suite

The executed command was:

    WD_CONTRACT_REPO_ROOT="$PWD" docker compose -f "/Users/lijianqiang/Documents/odoo18e_llm/BeeSmart Agent/dev-env/ipcc03-l2/compose.yaml" -f compose.ipcc03-l2.override.yaml run --rm --no-deps odoo -d odoo18ce_contract -u wd_contract --test-enable --test-tags /wd_contract --stop-after-init --log-level=test

Final Odoo result:

    30 post-tests in 2.04s, 5449 queries
    wd_contract: 34 tests 2.04s 5449 queries
    0 failed, 0 error(s) of 30 tests

This command upgraded the installed module from 18.0.2.0.0 to 18.0.3.0.0. Earlier attempts exposed real issues; the resolution history is recorded in the IHR.

### ORM concurrency acceptance

The test harness is [concurrent_contract_lifecycle_check.py](../../wd_contract/tests/concurrent_contract_lifecycle_check.py). It was executed through Odoo Shell against the same target database. Command:

    WD_CONTRACT_REPO_ROOT="$PWD" docker compose -f "/Users/lijianqiang/Documents/odoo18e_llm/BeeSmart Agent/dev-env/ipcc03-l2/compose.yaml" -f compose.ipcc03-l2.override.yaml exec -T odoo python3.11 /workspace/odoo-bin shell -c /tmp/odoo-ipcc03-l2.conf -d odoo18ce_contract --no-http

Shell input:

    exec(open('/workspace/bee_addons/wd_contract/tests/concurrent_contract_lifecycle_check.py').read())

Observed result:

    CONCURRENT_CONTRACT_LIFECYCLE_PASS
    contract_id=222, renewal_id=13, renewal_confirmed=confirmed
    validity_status=valid, main_end_date=2027-11-30, archived=True
    owner_user_id=246, service_user_id=191
    operations=renewal confirmed; expiry ran as configured cron user

Two independent ORM transactions competed while a third ORM transaction held the contract row through the model's lifecycle lock method. PostgreSQL raised serialization failures for the competing stale snapshots. Odoo's odoo.service.model.retrying request transaction boundary rolled back and retried them. Renewal then confirmed, the new 2027 end date remained valid, and the old period was not marked expired. No direct SQL was used by the harness.

### Static and localization checks

| Check | Result |
|---|---|
| Python syntax: python3 -m compileall -q wd_contract | PASS |
| XML structure: Python ElementTree, 12 XML files | PASS |
| Chinese catalog: msgfmt --check -o /dev/null wd_contract/i18n/zh_CN.po | PASS |
| Dutch catalog: msgfmt --check -o /dev/null wd_contract/i18n/nl_NL.po | PASS |
| Diff whitespace: git diff --check | PASS |
| Runtime translations: automated field-label assertions for zh_CN and nl_NL | PASS |

## 3. Acceptance matrix

| Area | Evidence | Result |
|---|---|---:|
| Independent signature, validity and fulfillment states | Status-dimension validation; protected ordinary writes; signed status requires explicit all-signatories confirmation | PASS |
| Expired restoration | Authorized controlled expired → valid operation records a reason; ordinary status maintenance cannot do it | PASS |
| Termination and void | Dedicated actions require date/reason as applicable; ordinary status action cannot restore terminated or voided; change events are immutable | PASS |
| Supplement events | Event history records without silently changing period/status; write/delete attempts are rejected | PASS |
| Calendar renewal dates | Month-end, leap-year, next-day start, candidate editing, idempotent generation and explicit confirmation covered | PASS |
| Stale candidate handling | Source date changes prevent confirmation until explicit refresh | PASS |
| User-selected expiry rule | Unconfirmed candidate does not block expiry and remains retained; confirming after expiry does not auto-restore validity | PASS |
| Date boundary and cron business access | Same-day stays valid; previous day expires; only validity changes; task method runs as configured ordinary service user and writes Chatter under that user | PASS |
| Cron company scope and privilege boundary | Service account scoped to company IDs 5/6/7; lacks contract admin and system groups; arbitrary contract writes rejected | PASS |
| Immutable history and transaction atomicity | Confirmed renewal/change mutation denied; injected audit-message failure rolls renewal and termination event/state back within Odoo savepoint | PASS |
| CC-01/CC-02 regression | Existing security, group-combination, company boundary, registration, archive, transfer, sequence and configuration tests rerun in the same suite | PASS |
| Chinese/Dutch labels | New lifecycle field translations asserted in Odoo fields metadata | PASS |

## 4. Runtime limits and stage boundaries

- The approved test container has max_cron_threads=0; its background scheduler does not poll scheduled actions. The cron record is active and daily, and the job body was exercised with the configured cron user's identity and the cron_id context used by Odoo's scheduler. Actual unattended scheduler polling is not claimed as tested in this container.
- Odoo cron method_direct_trigger() is unsuitable for the least-privilege service user in this build because it attempts to write ir.cron.lastcall as that user, which has no Settings ACL. The scheduled job itself does not receive those broad settings permissions. Testing therefore invoked the job body as the configured user and verified the cron context, without adding cron ACLs or using superuser for business writes.
- Browser HVR/UAT is not part of CC-03; full browser verification remains in CC-09.
- Odoo CE runtime compatibility remains unverified until CC-09.

## 5. Fixed master-data check

Read-only Odoo Shell ORM verification found the confirmed companies unchanged (IDs 5, 6, 7), retained My Company at ID 1, EUR at ID 125, 7 contract categories and 13 statuses. No master-data record was created, deleted or modified for these tests.

The two durable concurrency fixtures are business test records, not master data. Both were archived through ORM, and their temporary owner users were deactivated. Their IDs and retained history are listed in the IHR.

**ATR disposition: PASS; submitted for user review.**

---

**Report ends — CC-03 ATR v1.0**
