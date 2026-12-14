# Dashboard permission provisioning and coordinated enforcement — FULL revision 1

Status: REVIEW; FULL revision 1 implementation approved by owner. Date: 12 December 2026.
Baseline: `codex/m1-2-rls-tenant-context`, `3e42165`, plus preserved Phase 2/3 and benchmark/logout corrections. Additive migration `f38293a4b5c6` and coordinated enforcement are implemented. Agent database execution remains prohibited; owner-reported evidence and remaining rehearsal gates are recorded below.

## Authority and approved decisions

The owner explicitly approved on 12 December 2026: `report.dashboard` protects both workspace bootstrap dashboard data and `/reports/dashboard`; initially grant it only to protected Owner roles; Owners may explicitly grant it to custom roles through existing permission management; denied users retain authorized workspace functionality; no alternate endpoint/cache bypass; graceful frontend denial. The owner requested this separate migration task for review and prohibited applying migrations.

Document 05 v1.0/doc-r2 sections 4/6, Document 06 v1.0/doc-r3 M1, TS-01 v1.0/doc-r1 permission administration and TS-09 v1.0/doc-r2 M09-F01 provide structural traceability. The specific owner decision supersedes TS-09's proposed status only for this dashboard policy, not the rest of the report permission matrix. AUTH-01/03, TEN-01–06, AUD-01, DB-01, WF-02/05, TST-01–05 and REV-01 apply.

## Problem and scope

The current bootstrap and direct dashboard route require active verified tenant membership but no named report permission. The permission catalogue is allowlisted by `ADMIN_PERMISSIONS`; role service mutations separately restrict Owner-only checkout grants, invalidate session epochs and audit changes. Reuse these mechanisms without a new authorization engine. A permission row alone will not secure either endpoint; enforcement alone without provisioning will deny existing Owners. Coordinate the complete change.

Scope: one additive permission/grant data migration; permission catalogue and Owner-only grant protection; shared dashboard authorization inside verified tenant read transactions; bootstrap/direct API handling; permission-denied UI and cache invalidation; focused offline and later separately authorized disposable PostgreSQL validation. No financial posting, unrelated report permissions, product revisions, dependency changes, production operations or latency optimization.

## Migration design (not executable authorization)

1. Reinspect the Alembic graph and actual schema under a separately authorized disposable preflight. Current source graph ends at `f2718293a4b5`; select a new revision ID only when implementation is approved. Never edit an applied revision.
2. Within one migration transaction, lock permission/role/grant tables in the existing reviewed order before preflight and mutation. Inspect existing `report.dashboard` name/ID, tenant-consistent role grants and protected Owner flags. Stop on non-Owner pre-existing dashboard grants, identifier collisions or inconsistent ownership; do not silently revoke, rename or relabel history. Existing valid Owner grants can be preserved.
3. Insert the unique permission by name using the existing deterministic UUID namespace convention. Reuse the existing row ID if the same valid permission already exists. Add role_permissions by joining the inserted/existing permission to `roles.is_owner = true`, carrying each role's business_id. Do not infer Owner status from the display name, grant to platform actors, or seed any non-Owner/custom role.
4. No new tables or policies. Existing permissions classification, tenant-composite FKs, forced RLS and migration/runtime privilege separation remain. Run seeding only with reviewed migration privileges; do not weaken policies to make seed SQL succeed. Verify exact affected counts without exporting personal data.
5. No destructive automatic downgrade: forward recovery must preserve explicit grants/audit records. Do not revert to the old unprotected endpoints as rollback. If a failure occurs inside the migration, transaction rollback leaves the prior data intact; any post-cutover recovery requires a separately reviewed decision.

## Application and frontend companion design

- Add `report.dashboard` to the existing managed permission catalogue and grantable response. Only protected Owners may add/remove that permission through role creation/update. Preserve existing grant ceiling, tenant checks, last-Owner protection, stale-edit rejection, audit events and epoch invalidation. Non-Owners with roles.manage must not escalate this permission; retaining unchanged grants must follow the existing protected-permission pattern. No general role-policy redesign.
- Use one shared permission predicate for both dashboard data entry points within the already-open verified tenant transaction. No new provider call or checkout. Direct endpoint denies with 403 before aggregate SQL. Bootstrap returns the freshly verified actor, no report payload and explicit denied state without querying report totals. Authentication/revocation failures remain 401/403 as appropriate; do not downgrade them into ordinary dashboard denial. Platform users receive no tenant report.
- Inventory every HTTP path calling `dashboard_in_transaction`/`get_dashboard`, including bootstrap and wrappers, before implementation; require the same check for every dashboard-data entry point. Do not add an unprotected alternate route or use another report endpoint to populate a denied dashboard. Other independently authorized report workflows are not implicitly approved for changes by this plan; report any actual alternate-data bypass or policy conflict before scope expansion.
- Preserve identity-generation-bound query clients and no-store responses on both dashboard data routes, including denied responses. Bootstrap must not seed dashboard cache for denied actors. Direct-route 403 must suppress/remove stale dashboard display. Existing epoch changes on role edits and verified workspace retirement must discard cached data/late responses on revoked grants. No persisted permission authority.
- Keep sidebar and authorized modules usable. Reuse the dashboard shell/shared components for an accessible permission-denied message, no totals/charts and no retry loop. Do not redirect the entire workspace to login for dashboard-only denial. Direct deep links require the same handling. The module-09 public reference index has no sanitized screenshots; this narrowly scoped denial state uses the approved existing layout, not a new navigation design.

## Expected files and dependencies

One new `migrations/versions/*_dashboard_permission.py`; `app/auth/admin_policy.py`, `app/auth/permissions.py`, `app/services/role_service.py`, `app/routes/users.py`, `app/routes/reports.py`; dashboard/layout/query-provider/report API files only as needed for the explicit contract; focused backend/frontend tests; existing guarded migration/administration runners if needed for the authorized future test matrix. Existing owner-provisioning paths must be inspected so new businesses receive the same policy; if provisioning is still disabled, retain that limitation rather than inventing it. No dependency changes. Preserve the pre-existing dirty-tree work and keep benchmark files out of this group.

## Acceptance and performance

| Case | Required result |
|---|---|
| Fresh and populated disposable upgrade | One permission; all and only protected Owner roles initially granted; unrelated grants/financial rows unchanged; repeat-safe seed; conflict fixtures stop atomically |
| Authorized Owner / explicitly granted custom role | Both dashboard entry points return identical tenant-scoped results; no cross-tenant data |
| Denied custom role / absent permission | Direct 403; bootstrap actor still usable, report absent; no aggregate SQL, no cached totals, authorized module navigation works |
| Grant escalation / mutation | Owner can explicitly grant/revoke; non-Owner cannot add/remove it; audit recorded; stale updates rejected; epoch change invalidates existing sessions |
| Session/tenant boundary | Revoked/expired/inactive/foreign-tenant/platform actor cases remain denied; no SQL context leaks under runtime pool reuse |
| Cache/alternate path | Delayed response, bootstrap fallback, direct dashboard, deep link, refresh, role revocation, cross-tab change and identity switch cannot restore denied data |
| Performance | Preserve two HTTP-path DB checkouts for bootstrap and one provider verification; at most one additional bounded permission SELECT, independent of role/user count; no separate frontend permission HTTP call; no dashboard aggregate on denial |

Offline tests must fail before changes and pass afterward. PostgreSQL tests require actual restricted runtime roles, fresh/populated upgrades, conflict fixtures, tenant-scoped FKs/RLS and rollback; SQLite is not a substitute. Capture cold and warm p50/p95, SQL/checkouts and request counts on small/large synthetic fixtures when separately authorized. Existing stabilization targets apply; no invented clock results or authorization relaxation.

## Execution, deployment and recovery gates

This plan requires owner approval before migration/application implementation. Migration execution requires an additional verified disposable-target window, reviewed SQL, backup and isolated restore rehearsal, exact credentials/roles kept private, and independent review. No commands that connect or apply migrations are authorized by this document. CI execution needs its own permitted environment/Git workflow.

Coordinate permission provisioning with enforcement and cache-contract deployment under a reviewed cutover window. Do not advertise the candidate as secured while an older unprotected API instance remains reachable. An additive permission seed does not itself close the leak. Old application code also cannot safely manage the new grants until catalogue/Owner-only rules are deployed. Pause affected administration during cutover if required by the reviewed deployment plan. Production deployment and recovery remain separately authorized.

The preceding sections retain the approved design and cutover gates. Current execution evidence supersedes the draft's implementation-pending status below. No approval to execute a database operation is inferred from implementation approval.

## Implementation traceability and resume evidence

AUTH-01 / TS-09 M09-F01: `has_permission` and `dashboard_in_transaction` protect both HTTP entry points and the service wrapper. Bootstrap omits denied data but retains verified workspace identity. `app/main.py` applies no-store to both route responses. TEN-06: layout only seeds explicitly allowed data, query-provider retires denied dashboard queries, and dashboard denial unmounts the data observer while preserving module navigation. TS-01 custom-role management uses `OWNER_MANAGED_PERMISSIONS`, grant ceilings, audit and epoch invalidation. DB-01: additive `f38293a4b5c6` seeds only `is_owner` roles, reuses a valid named permission, rejects conflicting identities/grants/Owner mappings and refuses destructive downgrade. No application Owner-creation workflow was enabled; future provisioning must explicitly provision the managed permission catalogue, not rely on role-name bypass. Fresh rehearsal fixtures test Owner seeding at migration time, not a future provisioning API.

Owner-reported on resumption, 12 December 2026 (not independently re-executed by the agent):

- Backend: 63 M1 and four foundation tests passed. Frontend: 32 tests, TypeScript and production build passed.
- Alembic has one head, `f38293a4b5c6`; local benchmark remains at `f2718293a4b5`.
- Preflight: two protected Owner roles, no dashboard permission and no conflicts.
- Backup: `tests/foundation/.m0-backups/smb-pos-local-pre-dashboard-20261212-120233.dump`.
- Restore into `smb_pos_local_recovery` succeeded; all 28 table counts, ownership, ACLs, RLS flags, policies and revision matched. This is owner evidence; the agent did not inspect the database or rerun backup/restore.

## Recovery-only rehearsal tooling

New `tests/m1/dashboard_recovery_rehearsal.py` pins host `127.0.0.1`, port `55433`, database **smb_pos_local_recovery**, PostgreSQL 17, migrator/runtime roles and non-elevated privileges. It prompts privately for passwords, never loads dotenv or accepts a configurable database destination, and rejects conflicting benchmark/M0 modes. Both logins and protected table ownership/RLS are checked before writes. Existing benchmark validation and `migrations/env.py` remain unchanged by this resume work package: the benchmark launcher still cannot target recovery.

Cases, in order:

1. Fresh chain: rename recovery's public schema transactionally, create a temporary fresh public schema, execute the actual Alembic revision modules from base through the predecessor, and test the dashboard upgrade both empty and with two synthetic Owner/custom-role pairs. Roll back the entire schema transaction, restoring the original public schema. No DROP, TRUNCATE, production access or permanent synthetic seed.
2. Conflict savepoints: deterministic permission-ID collision, existing non-Owner grant, and platform profile attached to a protected Owner. Require the migration's specific P0001 rejection; compare pre/post fingerprints and unchanged predecessor revision. Roll back all fixture changes.
3. Existing valid permission with a different UUID: preserve its ID and seed only Owners; roll back.
4. Inject failure after migration writes and after revision bookkeeping. Require rollback of permission/grants/revision to the restored baseline.
5. Populated upgrade: execute the real dashboard migration, verify exact Owner grants, unchanged existing permissions/grants and repeat-safe seed. Verify unchanged unrelated owner-readable content and table ownership/ACL/RLS/policies, then commit **only recovery** at `f38293a4b5c6`.
6. Connect independently as the restricted runtime role; prove two-tenant Owner grants, missing-context denial, foreign-tenant read/write denial, and transaction-local cleanup on reuse of one physical connection. A failure here leaves recovery at the new revision and is reported BLOCKED; do not blindly repeat `--execute` or downgrade. `--verify-only` can rerun those checks at the new revision.

The harness executes real Alembic `upgrade()` modules and revision bookkeeping in one caller-owned transaction through the installed Alembic Operations API. It deliberately does not invoke `migrations/env.py` or broaden any existing destination guard. Ordinary deployment-env execution is a separate acceptance gate. Fresh/conflict/rollback cases never commit; the populated case does. Use an exclusive recovery window with no app connected. If interrupted before populated commit, transactional DDL rolls back on disconnect. If interrupted afterward, inspect/verify recovery; benchmark remains untouched.

Fingerprint limits: owner-readable tables are hashed without displaying row values, under `row_security=off` so filtered reads fail. FORCE-RLS financial tables are deliberately excluded from row hashing, rather than disabling their protection or adding bypass privileges. Their ownership/ACL/RLS/policies are checked; the dashboard migration contains no financial-table writes. Full 28-table restore equality remains the separately owner-reported evidence above, not a new harness claim.

## Independently executed offline checks for this resume package

- `.\.venv\Scripts\python.exe -m unittest tests.m1.test_dashboard_recovery_tooling tests.m1.test_local_benchmark_guard -v`: exit 0, 11 tests passed. Covers exact destination/role/mode rejection, unchanged benchmark exclusion of recovery, live-identity guard logic using synthetic rows, rollback orchestration, injected-failure sequencing and real offline Alembic SQL rendering. Mocked guard/orchestration tests do not prove live PostgreSQL semantics.
- `.\.venv\Scripts\python.exe -m tests.m1.dashboard_recovery_rehearsal --help`: exit 0; no credentials requested or database opened.
- AST parsing of the two new Python files and `git diff --check`: exit 0. Existing CRLF notices only.
- Rehearsal execution, live runtime RLS, database migrations, browser acceptance and independent reviewer sign-off: NOT RUN by agent. Prior full suites/build were not redundantly repeated. No application source, benchmark guard, dependencies or unrelated work changed in this resume slice.

## Next owner commands — PowerShell

Run offline verification now if desired:

```powershell
Set-Location 'C:\Users\rizwan\Desktop\SMB-POS'
& .\.venv\Scripts\python.exe -m unittest tests.m1.test_dashboard_recovery_tooling tests.m1.test_local_benchmark_guard -v
if ($LASTEXITCODE -ne 0) { throw 'Offline rehearsal regression failed' }
& .\.venv\Scripts\python.exe -m tests.m1.dashboard_recovery_rehearsal --help
if ($LASTEXITCODE -ne 0) { throw 'Rehearsal CLI failed' }
```

**Database commands below are for the owner's separately authorized execution only. Agent has not run them.** Use a clean terminal without LOCAL_BENCHMARK_MODE/M0_TEST_MODE/M0_RUNNER_TEST_MODE enabled. Confirm exclusive access to the already restored recovery database and retain the verified backup. No repeated backup/restore is necessary unless that state has changed.

```powershell
Set-Location 'C:\Users\rizwan\Desktop\SMB-POS'
# Changes ONLY the isolated recovery copy; prompts privately for two role passwords.
& .\.venv\Scripts\python.exe -m tests.m1.dashboard_recovery_rehearsal --confirm-database smb_pos_local_recovery --execute
if ($LASTEXITCODE -ne 0) { throw 'Rehearsal blocked; inspect status before retrying' }

# At the new recovery revision only. Includes denied write attempts in rolled-back transactions.
& .\.venv\Scripts\python.exe -m tests.m1.dashboard_recovery_rehearsal --confirm-database smb_pos_local_recovery --verify-only
if ($LASTEXITCODE -ne 0) { throw 'Runtime verification failed' }
```

Report sanitized case summaries and exit codes. Do not send passwords, URLs with credentials, raw SQL parameters or customer data. Do not use `alembic upgrade head` against the benchmark as a substitute; its migration execution remains separately gated.

## Browser acceptance after separately authorized application cutover

Browser validation is blocked while the guarded application database remains at the predecessor. The benchmark launcher must not be repointed at recovery. After a separately approved benchmark migration and matched API/frontend deployment, use the existing guarded launcher and already verified production build:

```powershell
# Backend terminal: only after the benchmark migration is separately approved/applied.
Set-Location 'C:\Users\rizwan\Desktop\SMB-POS'
& .\.venv\Scripts\python.exe -m tests.m1.run_local_benchmark_api
# Frontend terminal; reuse the completed build.
Set-Location 'C:\Users\rizwan\Desktop\SMB-POS\frontend'
npm.cmd run start
Start-Process 'http://localhost:3000/login'
```

- Protected Owner: dashboard totals load; bootstrap indicates allowed; direct dashboard returns 200; both responses are no-store. No extra permission-discovery HTTP call.
- Custom employee without grant: login/workspace/navigation remains usable; dashboard shows denial with no metrics and no retry loop; direct API is 403; bootstrap has null dashboard/false allowed.
- Owner explicitly grants/revokes report.dashboard on a custom role: audit and session-epoch invalidation remain; sign in again when required. Custom-role manager cannot add/remove this protected permission.
- After revocation or tenant switch, cached totals disappear; late responses, another date range, deep link, reload and another tab cannot restore denied data.
- Platform actor receives no tenant dashboard. Both synthetic tenants remain isolated.
- Logout uncertainty keeps quarantine/retry; stale logout cannot affect the next session. No success claimed before confirmed revocation.

Stop this work package after tooling handover. Independent review, owner-run rehearsal and subsequent separately authorized cutover/browser results remain required; only owner marks COMPLETE.

## Targeted review and owner rehearsal evidence — 12 December 2026

Owner-reported, not independently witnessed: all nine recovery rehearsal checks passed; recovery advanced to `f38293a4b5c6`; post-commit restricted-runtime verification passed. Owner corrected the fresh synthetic business INSERT to supply `status='active'` and added sanitized PostgreSQL diagnostics. Exact invocations and owner-provided terminal output were subsequently supplied and are recorded below; these are not agent-executed PASS results.

### Owner-provided recovery transcripts and TST-01 reassessment

Documentation-only update, 12 December 2026. Exact execution invocation:

```powershell
& .\.venv\Scripts\python.exe -m tests.m1.dashboard_recovery_rehearsal --confirm-database smb_pos_local_recovery --execute
```

Owner-provided terminal output:

```text
PASS fresh: complete Alembic chain, empty and two-Owner seeds, custom roles excluded; rolled back
PASS id-collision: intended rejection, no partial changes; fixture rolled back
PASS non-owner-grant: intended rejection, no partial changes; fixture rolled back
PASS platform-owner: intended rejection, no partial changes; fixture rolled back
PASS existing permission identity preserved; rolled back
PASS atomic rollback after operations
PASS atomic rollback after version
PASS populated: additive Owner grants, unchanged unrelated content/security; recovery committed at f38293a4b5c6
PASS restricted runtime: two tenants, missing context, foreign read/write denial and pooled reuse
```

Reported exit-status evidence: the command was followed by a PowerShell nonzero exit-code guard, and PowerShell returned to its normal prompt without triggering that guard. This supports successful execution; no numeric exit code or exact guard text was explicitly captured in the supplied transcript.

Exact subsequent verification invocation:

```powershell
& .\.venv\Scripts\python.exe -m tests.m1.dashboard_recovery_rehearsal --confirm-database smb_pos_local_recovery --verify-only
```

Owner-provided verification output:

```text
PASS restricted runtime: two tenants, missing context, foreign read/write denial and pooled reuse
```

The verification invocation has no separately supplied exit-status capture or guard outcome; its output is corroborating evidence, not a separately established TST-01 command PASS. The guarded execution already includes the same post-commit restricted-runtime checks.

Reassessment: the exact execution command, safe output and reported nonzero-guard outcome resolve the recovery documentation blocker raised by the independent source review. GO for controlled local benchmark acceptance cutover, subject to the existing owner-authorized window, unchanged verified backup/preflight state and stopped application/administration traffic. No additional read-only verification is required solely to close this documentation gap. This supersedes that review's evidence-based NO-GO, not the remaining acceptance gates. Ordinary Alembic environment execution, live two-tenant API/browser grant/revoke and stale-session/cache checks, and performance measurements remain to be recorded during local acceptance. No merge/release or production readiness approval is implied.

Evidence attribution: the preceding source review was independent of implementation; this follow-up only records owner-provided transcripts and reassesses its documentation blocker. No database access, migration, test execution or application changes were performed for this update. The earlier same-conversation review limitation below remains historical attribution for that earlier review.

Independently inspected in this review: the fixture now supplies active status; diagnostics print SQLSTATE and schema/table/column/constraint names, not statement parameters, detail or row contents. The migration locks before checking conflicts, inserts only the named permission and protected Owner grants, and uses the surrounding Alembic PostgreSQL transaction for revision/data atomicity. No RLS policies or financial rows are changed. Both dashboard HTTP callers and the service wrapper reach the shared tenant-scoped permission check. Protected-grant mutation checks, grant ceilings, audit and epoch invalidation remain. Bootstrap denial retains the actor; direct denial suppresses cached totals; identity retirement cancels pending reads and disposes the scoped query client.

Findings: no S1/S2 implementation defect identified in the reviewed scope. Outstanding acceptance evidence: real browser grant/revoke, cross-tab and delayed-response behavior; cold/warm timing and small/large fixture budgets; ordinary Alembic deployment-env execution (the recovery harness invokes revision modules). Existing offline tests cover permission denial and grants, denied cache removal, late results and identity replacement; they do not establish live browser behavior. FORCE-RLS financial rows are outside rehearsal content hashing as documented above. Future Owner creation remains disabled, not validated as a provisioned workflow.

Reviewer limitation: this is a targeted source review by the same conversation's agent, not a fresh-session/different-reviewer REV-01 sign-off. No tests, builds, database operations or application edits were performed in this review. Recommendation: technically GO for a controlled local benchmark acceptance cutover, but execution remains gated on owner authorization and the plan's independent-review requirement; no merge/release GO. Obtain the fresh reviewer sign-off before running the following commands. Retain the verified backup and stop application/administration traffic for the cutover. If the benchmark changed since backup/preflight, repeat those gates first.

### Exact owner-only cutover commands (after those gates)

This invokes the existing guarded Alembic environment, pins the revision and checks the predecessor. Password entry is private; no URL is printed. Use a clean PowerShell terminal. Do not run the recovery `--execute` command again: recovery is already at the new revision.

```powershell
Set-Location 'C:\Users\rizwan\Desktop\SMB-POS'
@'
import os
from getpass import getpass
from sqlalchemy import create_engine, text
from sqlalchemy.engine import URL
from alembic import command
from alembic.config import Config
from app.database.local_benchmark_guard import MIGRATOR, verify_local_connection
if any(os.getenv(k) == '1' for k in ('M0_TEST_MODE', 'M0_RUNNER_TEST_MODE')):
    raise SystemExit('Conflicting database modes; use a clean terminal')
if getpass('Type smb_pos_local_benchmark to authorize this local cutover (hidden): ') != 'smb_pos_local_benchmark':
    raise SystemExit('Cancelled')
os.environ['LOCAL_BENCHMARK_MODE'] = '1'
url = URL.create('postgresql+psycopg', username=MIGRATOR,
    password=getpass('Local migrator password: '), host='127.0.0.1', port=55433,
    database='smb_pos_local_benchmark')
os.environ['LOCAL_BENCHMARK_MIGRATOR_URL'] = url.render_as_string(hide_password=False)
engine = None
try:
    verify_local_connection(os.environ['LOCAL_BENCHMARK_MIGRATOR_URL'], MIGRATOR)
    engine = create_engine(url, hide_parameters=True, connect_args={'sslmode':'disable','connect_timeout':5})
    with engine.connect() as conn:
        if conn.execute(text('SELECT version_num FROM public.alembic_version')).scalar_one() != 'f2718293a4b5':
            raise RuntimeError('Unexpected starting revision; stop and inspect')
    command.upgrade(Config('alembic.ini'), 'f38293a4b5c6')
    from tests.m1.dashboard_recovery_rehearsal import check_grants
    with engine.connect() as conn:
        if conn.execute(text('SELECT version_num FROM public.alembic_version')).scalar_one() != 'f38293a4b5c6':
            raise RuntimeError('Unexpected final revision')
        check_grants(conn)
    print('PASS benchmark revision and exact Owner grants')
except Exception as exc:
    raise SystemExit('BLOCKED: ' + type(exc).__name__ + '; inspect revision before retry; no automatic downgrade') from None
finally:
    if engine is not None: engine.dispose()
    os.environ.pop('LOCAL_BENCHMARK_MIGRATOR_URL', None)
'@ | & .\.venv\Scripts\python.exe -
if ($LASTEXITCODE -ne 0) { throw 'Cutover blocked; do not start application or blindly retry' }
```

After success, use the backend/frontend launch commands and browser checklist above. Run the browser launch in a third terminal because `npm.cmd run start` remains in the foreground. Validate both synthetic tenants through the guarded runtime API, Owner/custom-role grant/revoke and stale-session denial before declaring local acceptance. The recovery-only verifier must not be repointed at benchmark.

## Owner local acceptance and final review — 13 December 2026

Status remains REVIEW. The owner now reports benchmark migration f38293a4b5c6 applied with exact protected Owner grants verified; this supersedes the historical predecessor/cutover-pending statements above. Do not repeat the cutover command. Tenant A/B Owners accessed their respective dashboards. Denied employees could not access metrics; explicit Owner grant enabled the synthetic cashier after re-login, revocation removed access, and two active tabs logged out immediately in that observed run. Authenticated bootstrap retained the active actor with dashboard_allowed=false/dashboard=null. Direct authenticated GET /reports/dashboard returned 403, "Dashboard permission required", and Cache-Control: private, no-store. Owner identified missing PUT in CORS allow_methods, added it without broadening origins/headers, restarted, verified OPTIONS 200 and successful role updates. Cashier was restored to dashboard-denied via UI.

These are owner-reported manual observations, not agent-executed or newly transcript-backed command PASS results. Successful-response headers, delayed-response and cross-tenant/session browser races, alternate ranges/deep links/reload, non-Owner protected-grant refusal and runtime audit/epoch evidence remain live acceptance gaps; no unexecuted case is marked passed. The observed immediate logout does not prove universal latency (focus/visibility/30-second polling also applies).

The [targeted closure record](2026-12-12-targeted-baseline-corrections.md#targeted-closure-review--13-december-2026) holds current automated evidence, exact offline PowerShell regression/build commands and replacement coordinated staging allowlists. New tests cover PUT preflight allow/deny boundaries without DB/auth calls, success no-store headers and both routes rejecting stale session epochs despite a current grant. Existing Owner-only mutation, delayed-response and cache-isolation tests are reused. No application/migration edits or database access were performed by the agent in this closure; no new security decision was needed. Full-bundle review and owner completion remain separate gates; no production readiness claim.
