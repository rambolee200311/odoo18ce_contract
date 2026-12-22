# BeeSmart 3PL Contract Management — CC-03 ATR v1.1

**Artifact:** Automated Test Report (ATR)  
**Work package:** CC-03 Lifecycle, Renewal and Change Management v1.0  
**Date:** 2026-12-22 (Asia/Shanghai)  
**Target:** Docker Odoo 8070, database `odoo18ce_contract`, module `wd_contract` 18.0.3.0.0

## 1. Result

**ATR conclusion: PASS. CC-03 is formally closed by the user.** The full module/regression suite previously completed with 30 post-install tests, 0 failures and 0 errors. This v1.1 supplement adds and passes the three missing concurrency groups. Together with the previously passed renewal-vs-expiry race, the evidence covers the lifecycle races required by the frozen CC-03 work package and the user's closure review.

The runtime is Odoo 18 Enterprise (`18.0+e-20250619`), not Community Edition. Real CE runtime validation remains a CC-09 requirement.

## 2. Baseline full automated suite

Executed against the target database:

```sh
WD_CONTRACT_REPO_ROOT="$PWD" docker compose \
  -f "/Users/lijianqiang/Documents/odoo18e_llm/BeeSmart Agent/dev-env/ipcc03-l2/compose.yaml" \
  -f compose.ipcc03-l2.override.yaml run --rm --no-deps odoo \
  -d odoo18ce_contract -u wd_contract --test-enable --test-tags /wd_contract \
  --stop-after-init --log-level=test
```

Observed final result:

```text
30 post-tests in 2.04s, 5449 queries
wd_contract: 34 tests 2.04s 5449 queries
0 failed, 0 error(s) of 30 tests
```

The suite includes CC-01/CC-02 full regression and CC-03 lifecycle tests. It upgraded `wd_contract` to 18.0.3.0.0. The full suite was not rerun for this v1.1 evidence supplement because no module source changed after that run; the added standalone concurrency harness was executed directly and compiled.

## 3. Concurrency acceptance evidence

### Previously passed: renewal confirmation vs expiry

The separate [baseline concurrency harness](../../wd_contract/tests/concurrent_contract_lifecycle_check.py) used independent Odoo ORM cursors and Odoo's `odoo.service.model.retrying` request transaction boundary. Renewal confirmation completed; the expiry attempt did not mark the renewed period expired. Odoo serialization conflicts were rolled back and retried. No direct SQL was used.

### Follow-up: same candidate, date edit, void and termination

Harness: [concurrent_contract_lifecycle_followup_check.py](../../wd_contract/tests/concurrent_contract_lifecycle_followup_check.py). It reused retained contracts 197 and 222 and their temporary owners. Each contender used its own Odoo ORM cursor; an ORM lifecycle row update held the competing transaction point; the operation ran through Odoo's native `retrying` boundary. No SQL, direct cursor query, or generic concurrency framework was added.

Command and shell input:

```sh
WD_CONTRACT_REPO_ROOT="$PWD" docker compose \
  -f "/Users/lijianqiang/Documents/odoo18e_llm/BeeSmart Agent/dev-env/ipcc03-l2/compose.yaml" \
  -f compose.ipcc03-l2.override.yaml exec -T odoo \
  python3.11 /workspace/odoo-bin shell -c /tmp/odoo-ipcc03-l2.conf \
  -d odoo18ce_contract --no-http
```

```python
exec(open('/workspace/bee_addons/wd_contract/tests/concurrent_contract_lifecycle_followup_check.py').read())
```

Observed output:

```text
CC03_FOLLOWUP_CONCURRENCY_PASS {
  'same_candidate_confirm': {'confirm_a': 'completed', 'confirm_b': 'completed'},
  'renewal_vs_main_end_edit': {'confirm': 'completed', 'date_edit': 'completed'},
  'renewal_vs_void': {'confirm': 'completed', 'void': 'completed'},
  'renewal_vs_termination': {
    'terminate': 'completed',
    'confirm': 'blocked by current lifecycle facts'
  }
}
```

The harness asserts final persisted facts, not merely that both calls returned:

| Race | Required invariant checked | Result |
|---|---|---:|
| Same candidate confirmed in two transactions | One candidate row remains; its confirmed snapshot matches the single current cycle update; repeat confirmation creates no duplicate fact | PASS |
| Renewal confirmation vs main end date edit | The edit wins in this run; the unconfirmed candidate is stale or the already confirmed period remains earlier than the explicitly edited end date; no partial transaction | PASS |
| Renewal confirmation vs void | The final contract is `voided`, with one immutable void event; any renewal history remains retained and cannot restore validity | PASS |
| Renewal confirmation vs early termination | The final contract is `terminated`, the actual termination date and one immutable event agree; confirmation is blocked by final lifecycle facts in this run | PASS |
| Renewal confirmation vs automatic expiry | The confirmed new cycle is not marked expired based on the old end date | PASS (baseline harness) |

Odoo logged serialization failures under the intentionally contended ORM transactions; the configured native retry boundary resolved these conflicts. No new concurrency abstraction was introduced. The first follow-up harness setup attempt did not pass because the candidate was not committed before worker cursors read it and the shell cleanup held a stale snapshot. The harness setup/cleanup was corrected; the complete follow-up run above passed. No failed race result was treated as passing evidence.

## 4. Retained business test records

The following are explicitly retained test fixtures, not master data. Both contracts are archived (`active=False`); all renewal and formal change history remains. No record was physically deleted. The temporary owner users are inactive.

| Contract | Company | Final validity/date | Retained history | Temporary owner |
|---|---:|---|---|---|
| ID 197, “CC-03 ORM concurrency fixture” | 5 | `voided`; main end `2031-12-22`; archived | renewal IDs 8, 24, 25, 26; void event ID 16; candidate/history rows retained | User ID 231, “CC-03 Parallel Lifecycle Owner”, login `wd_contract_cc03_parallel_c0df204ee2`, inactive |
| ID 222, “CC-03 ORM concurrency fixture” | 5 | `terminated`; actual termination `2026-12-22`; main end `2027-11-30`; archived | renewal IDs 13, 27; termination event ID 17; candidate/history rows retained | User ID 246, “CC-03 Parallel Lifecycle Owner”, login `wd_contract_cc03_parallel_ab56990c6d`, inactive |

Each record's notes explicitly state that it is a retained, archived CC-03 concurrency fixture and must not be deleted. The temporary users are also retained as inactive audit identities.

## 5. Other checks and limits

| Check | Result |
|---|---|
| Python compilation, including the follow-up harness | PASS |
| 12 XML files parsed | PASS (baseline run) |
| `zh_CN.po`, `nl_NL.po` `msgfmt --check` | PASS (baseline run) |
| Runtime translated field-label assertions | PASS (baseline run) |
| CC-01/CC-02 regression | PASS, included in the full suite above |
| Fixed master data | PASS, read-only ORM audit confirms expected companies 5/6/7, My Company ID 1 retained, EUR ID 125, 7 categories and 13 statuses |
| Actual background scheduler polling | NOT RUN in CC-03; moved to mandatory CC-09 evidence by user direction |
| Browser HVR/UAT and Odoo CE runtime | NOT IN CC-03; required in CC-09 |

The current test runtime reports `max_cron_threads=0`, so scheduled background polling is disabled. The cron job body and least-privilege execution identity were tested, but that is not evidence of an actual background scheduler dispatch. The current Docker configuration was not modified. Implementation Plan v1.1 makes a real background dispatch mandatory for CC-09; until then, CC-09 cannot pass.

### Cron evidence required in CC-09

CC-09 must show that an actual Odoo background scheduler claims and runs the expiry job, with the configured `ir.cron.user_id`, allowed companies, and audit actor verified. Shell direct invocation, `method_direct_trigger()`, or merely inspecting the Cron row is insufficient. Use an isolated test execution/temporary runtime option without persistently editing the current Docker configuration; do not run unrelated project Cron jobs. Missing evidence is `BLOCKED`/`INCOMPLETE`.

## 6. Closure disposition

- CC-03 required automation and concurrency acceptance: **PASS**.
- Fixed master data, Docker configuration, other projects and physical history: **preserved**.
- CC-04 readiness: **READY**, subject to separate review of the draft work package.
- CC-03: **formally closed by the user, status PASS**.

---

**Report ends — CC-03 ATR v1.1**
