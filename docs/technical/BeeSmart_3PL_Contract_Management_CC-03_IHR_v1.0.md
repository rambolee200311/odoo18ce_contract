# BeeSmart 3PL Contract Management — CC-03 IHR v1.0

**Artifact:** Implementation History Report (IHR)  
**Work package:** CC-03 Lifecycle, Renewal and Change Management v1.0  
**Date:** 2026-12-22 (Asia/Shanghai)  
**Target:** Docker Odoo 8070, database odoo18ce_contract  
**Outcome submitted:** CC-03 PASS; CC-04 READY

## 1. Execution summary

CC-03 implemented lifecycle state operations, current and original period handling, renewal candidates and confirmation history, termination/void/supplement events, controlled expiry, permissions and immutable audit records. Only the two planned persistent models were added: wd.contract.renewal and wd.contract.change. Odoo's native transient wizard is used for interactive lifecycle entry.

The user confirmed on 2026-12-22 that an unconfirmed renewal candidate does not block expiry: the contract expires on the confirmed main end date, the candidate remains, and the user separately restores an expired contract after confirming a renewal. This is recorded in the frozen [CC-03 v1.0 work package](BeeSmart_3PL_Contract_Management_CC-03_v1.0.md).

## 2. Implementation record

| Time (Asia/Shanghai) | Activity and evidence |
|---|---|
| 15:18 | First one-shot upgrade exposed an EE-only res.partner.autopost_bills not-null issue when XML directly created a user. Upgrade transaction failed and rolled back. The module was changed to create the normal service account in a post-init ORM hook, dynamically applying the partner default only when the runtime provides that field; cron remains inactive until an administrator configures companies. |
| 15:19 | Module upgrade succeeded. For the already-installed target database, Odoo Shell ORM created the ordinary service account and configured cron ID 33. No database was created/dropped; no container was rebuilt. |
| 15:20–15:22 | Initial automated runs exposed protected-state expectation mismatches, missing test import, a direct-trigger Settings ACL limitation, missing Chatter author address, a test assertion form unsupported by Odoo's test helper and invalid date fixtures. Each was corrected; no CC-01/02 security constraint was removed. |
| 15:23 | First independent concurrency probe produced a serialization conflict and showed the service user must not read ir.cron to verify its identity. The leftover test contract was isolated by ORM update/archive; its temporary owner was deactivated. |
| 15:25 | Added exact service-user XML identity validation and Odoo's service.model.retrying boundary to the concurrency harness. Independent renewal and expiry operations passed; serialization conflicts were retried by the native Odoo request mechanism. A second concurrency fixture was archived after the check. |
| 15:27 | Full 34-test run after locale catalog cleanup passed: 29 post-install tests, 0 failures, 0 errors. |
| 15:28 | Added injected audit failure rollback test for both renewal confirmation and termination event. Final full run passed: 34 Odoo test statistics, 30 post-install tests, 0 failures, 0 errors. |
| 15:27–15:29 | Read-only Odoo Shell ORM audit verified installed module/version, configured cron account, fixed master-data markers and retained test fixtures. The Odoo service was restored and http://127.0.0.1:8070/web/login returned HTTP 303. |

## 3. Changed deliverables

### Design and project records

- Replaced draft CC-03 with frozen [CC-03 v1.0 work package](BeeSmart_3PL_Contract_Management_CC-03_v1.0.md), including the user's resolved candidate/expiry decision, ordinary service user, immutable histories and Odoo concurrency retry boundary.
- Updated [AGENTS.md](../../AGENTS.md) to record CC-03's implementation and review status.
- Added this independent IHR and [CC-03 ATR v1.0](BeeSmart_3PL_Contract_Management_CC-03_ATR_v1.0.md).

### Module source

- Bumped wd_contract to 18.0.3.0.0; kept CE core dependencies.
- Extended wd.contract with actual termination date and an internal ORM lifecycle revision; implemented guarded lifecycle services in models/contract_lifecycle.py.
- Added only wd.contract.renewal and wd.contract.change as persistent business models.
- Added a hidden minimal lifecycle service group and company-scoped ACL/record rules. The cron account cannot create contracts, administer the module, or access system settings.
- Added an install hook that creates a normal internal service user with an .invalid email address and an inactive daily cron. It starts in the main company only; the cron stays inactive until explicit company scope is configured.
- Added lifecycle transient wizard and views, plus renewal candidate/history screens.
- Added Odoo automation and a standalone ORM concurrency harness. The harness uses independent Odoo cursors and the native odoo.service.model.retrying boundary; it contains no direct SQL.
- Updated Chinese and Dutch translations; removed duplicate PO message definitions and validated both files with msgfmt.

## 4. Target database changes and retained test records

All database access and preparation were performed through Odoo Shell and Odoo ORM. No psql, psycopg2, direct database connection, env.cr.execute() or SQL query was used by the implementation or audit scripts.

### Module/runtime configuration

- wd_contract: installed version 18.0.3.0.0.
- Dedicated normal service user: ID 191, login wd_contract_lifecycle_service, active; companies [5, 6, 7]; group group_contract_lifecycle_service; no Contract Administrator or Settings group; no password supplied. Author address is contract-lifecycle-service@example.invalid and cannot receive mail.
- Daily expiry cron: ID 33, active, user_id=191, model wd.contract, method _cron_mark_expired_contracts().
- The container's max_cron_threads=0 means scheduled background polling remains disabled in this test runtime. The job body was invoked as user ID 191 with the configured cron_id context. No Docker configuration was changed.

### Archived concurrency test data

These are authorized business test records, not fixed test master data. They remain archived because renewal and change histories are intentionally immutable:

| Contract ID | Company | Validity | End date after check | Renewal history | Owner |
|---:|---:|---|---|---|---|
| 197 | 5 | valid | 2027-12-22 | renewal candidate ID 8, stale after isolation date update | temporary owner ID 231, inactive |
| 222 | 5 | valid | 2027-11-30 | confirmed renewal ID 13 | temporary owner ID 246, inactive |

Contract 197 was the isolated fixture left by the first failed concurrency probe. Its end date was moved into the future and it was archived via ORM; the candidate and audit history were retained. Contract 222 is the successful parallel renewal/expiry fixture; it was archived via ORM after validation. No physical deletion or master-data change was performed.

### Fixed baseline verification

Read-only ORM checks confirmed company IDs 5/6/7 retain their expected names, ID 1 My Company remains, EUR remains ID 125, and category/status counts remain 7/13. CC-01/CC-02 test fixtures were transaction-scoped and rolled back.

## 5. Environment and boundary review

- The Odoo 8070 container was stopped only for documented one-shot upgrades/tests and restored afterward. It remains the same container; no rebuild or removal occurred. Existing orphan containers were reported by Compose and left untouched.
- Odoo responded at 127.0.0.1:8070; /web/login returned HTTP 303 after restore.
- No Docker configuration, PostgreSQL database configuration, persistent volume, dependency project, Provider, external service or fixed master-data record was changed.
- No browser HVR/UAT, CE runtime test or user acceptance was performed; those remain at CC-09 by plan.
- Odoo core method_direct_trigger() tries to update ir.cron.lastcall under its configured execution user and thus requires Settings ACL in this source build. That method was not used to grant cron-user access to settings. The configured job body was tested as the exact ir.cron.user_id user with the scheduler cron_id context. The ordinary scheduler worker is disabled in this environment, so background polling itself remains unexercised.

## 6. ATR link and conclusions

See [CC-03 ATR v1.0](BeeSmart_3PL_Contract_Management_CC-03_ATR_v1.0.md) for exact commands, coverage and final results.

- **CC-03 implementation/automation:** PASS — submit for user review; this does not claim user closure.
- **CC-01/CC-02 regression:** PASS — 30 post-install tests, 0 failures/errors in final run.
- **Concurrency:** PASS — independent renewal and expiry transactions serialize through the Odoo ORM write point; Odoo native request retries handled serialization conflicts. Confirmed renewal history and current cycle remained consistent.
- **CC-04 readiness:** READY. CC-03 records and permissions are available for the next frozen work package. Full CE validation remains a CC-09 requirement.
- **CC-03 formal closure:** pending user review/approval.

---

**Report ends — CC-03 IHR v1.0**
