# Targeted baseline corrections — FULL revision 1

Date: 12 December 2026. Status: REVIEW. Dashboard provisioning/enforcement was subsequently approved and implemented; see the 13 December closure record below for current evidence and remaining gates.
Branch: `codex/m1-2-rls-tenant-context`. Baseline: `3e42165` plus the preserved 21 modified and nine untracked files inventoried in the preceding baseline review. No existing changes may be discarded or overwritten.

## Authority and scope

Owner requested only dashboard authorization, local benchmark Auth safeguards, and uncertain-logout recovery. Root AGENTS.md AUTH-01/03, TEN-01/02/06, SEC-04, WF-02/03/05, TST-01/04/05 and REV-01 apply. PLANS.md requires approval of this specific FULL plan before source edits. Document 05 v1.0/doc-r2 sections 4/6 and Document 06 v1.0/doc-r3 M1 are accepted architectural/planning baselines. TS-01 v1.0/doc-r1 and TS-09 v1.0/doc-r2 are structural contracts, not blanket implementation approvals. Relevant sources are the approved session constraints in `2026-12-02-m1-1-performance.md` and Phase 2/3 evidence in `2026-12-06-performance-stabilization.md`.

No REV-001–009, latency optimization, dependency changes, AI work, live database access, migrations, installs, commits, pushes or merges. Financial posting is unchanged. Existing architecture, verified actor transaction, shared query provider and logout boundary remain authoritative.

## Findings and decisions

### A. Dashboard: original proposal (policy accepted in execution record below)

TS-09 M09-F01 proposes `report.dashboard`; no approved dashboard grant matrix or permission seed was found in the inspected migrations/admin permission catalogue. `app/routes/users.py` bootstrap and `app/routes/reports.py` dashboard currently require verified tenant identity but no named dashboard permission. Protecting bootstrap alone leaves the direct endpoint open.

Recommended decision: approve `report.dashboard` for both paths; approve initial grants to protected Owner roles only, with explicit owner-managed custom-role grants through existing escalation controls. This is a proposal, not an inferred policy. Confirm who should receive the permission. Permission catalogue/grant provisioning requires a separately approved migration task; no migration is included here or will be applied. Without provisioning, enforcement would deny existing users too, including Owners. Do not silently use `users.read`, role names or platform status as substitutes.

After the decision, proposed application behavior: fresh permission lookup within the existing verified transaction; authorized bootstrap includes the current dashboard; unauthorized bootstrap returns the verified actor and explicit dashboard-unavailable state without querying totals. Direct dashboard access returns 403. Workspace navigation remains available; dashboard shows an accessible permission-denied state, without logging the actor out or repeatedly requesting denied data. Platform actors receive no tenant report. Reuse existing UI and no new navigation policy. Approval must explicitly cover this presentation and both routes. Preserve no-store, revoked-session denial, active membership and tenant filters. If necessary migration/provisioning cannot be authorized, leave this slice blocked and proceed only with B/C after plan approval.

### B. Benchmark initialization safeguard

Centralize a pure Auth configuration validator in `app/database/local_benchmark_guard.py`. Call it before Supabase client creation in local mode and reuse it from the launcher. Require explicit nonconflicting local mode, exact existing TEST project URL, absent admin key and a permitted public key shape. Reject secret/service-role keys, empty or malformed values, wrong-project legacy claims and unexpected key types, without echoing values. Legacy anon JWT claim inspection classifies configuration only; it is not cryptographic token verification. An opaque publishable key contains no locally verifiable project reference: pin the destination URL and state this limitation; do not claim offline key/project ownership proof or add a provider call. Retain existing verified local PostgreSQL target/role guard and normal-mode behavior.

Tests use synthetic keys and isolated imports/mocks, never `.env`, actual keys, PostgreSQL or provider requests. Prove rejection occurs before client construction, not merely in the launcher. Cover both supported public formats, invalid role/project/URL/type, admin key, conflicting mode, malformed JWT and normal-mode noninterference.

### C. Logout quarantine and retry

Remove the unconfirmed-revocation path that clears pending intent and returns to sign-in. Only confirmed success for the same intent and cookie generation may clear it. Preserve pending intent across reload/tabs and show explicit unconfirmed state for 401, missing cookies, network failure, malformed response and generation mismatch. Keep recovery guidance to a separate browser profile when cookies cannot complete revocation. Retain shared Web Lock and check intent/generation before sending and again before applying results. An obsolete operation must neither post against nor clear state for a newer session. No backend revocation semantics change, automatic retry loop, new token storage or claim of confirmed logout on error.

Regression cases: immediate protected-UI retirement; network/503/401 uncertainty retains intent; reload retains quarantine; safe same-generation retry can complete; queued stale logout never posts; delayed stale success cannot clear newer intent; cross-tab retirement; successful confirmed logout clears only its own intent. Update the stabilization plan to describe the implemented recovery precisely.

## Expected files and separate groups

Benchmark group: existing `app/database/local_benchmark_guard.py`, `app/auth/supabase_auth.py`, `tests/m1/run_local_benchmark_api.py`; new `tests/m1/test_local_benchmark_guard.py`. Existing benchmark wiring in `app/database/connection.py` and `migrations/env.py` remains preserved and belongs to this group, with no new migration changes.

Session/performance group: `frontend/components/logout-boundary.tsx`, `frontend/tests/logout-boundary.test.tsx`; `frontend/components/session-cache.ts` only if a minimal shared generation helper is necessary; relevant documentation. Preserve all pre-existing Phase 3 changes and dependent files as one coherent group.

Conditional dashboard group: `app/routes/users.py`, `app/routes/reports.py`, existing permission helper if required, dashboard/layout/query-provider files, `tests/m1/test_verified_read_budget.py` and focused frontend authorization tests. No work in this group before decision A is resolved and scope approved. Do not expand into other reporting permissions.

Documentation: this plan and the existing stabilization plan. Requirements.txt stays unstaged and unchanged. Phase 2 files remain a separate preserved group. Final handover will include explicit PowerShell file allowlists; do not use `git add .` or `git add -A`.

## Acceptance, traceability and verification

| ID | Source / invariant | Required evidence |
|---|---|---|
| BC-A | AUTH-01, TS-09 M09-F01, architecture section 6 | Approved permission/grants; allowed and denied bootstrap/direct routes; unauthorized actor keeps workspace; no dashboard SQL on denial; cross-tenant/revoked/platform denial |
| BC-B | SEC-04, TEN-04, benchmark isolation | Dedicated offline configuration and initialization tests; no client constructed for rejected configuration; no external connection |
| BC-C | AUTH-03/TEN-06, approved session plan | Quarantine/retry/reload/cross-tab and stale-operation tests; only confirmed same-generation result clears intent |
| BC-P | TST-04/05, Phase 2/3 budgets | Preserve two checkout bootstrap design; at most one additional bounded permission statement if approved; no new HTTP request for permission discovery; logout sends one request per deliberate attempt, none for stale generation |

Use failing regression tests first, then minimal corrections. Run synthetic offline M1 unittest discovery with dotenv disabled, synthetic process settings and PostgreSQL/network guards; foundation guard tests; frontend Vitest; TypeScript; ESLint; production build; Python syntax and diff checks. Verify installed commands before running and report exact commands/exits. Baseline from preceding review: 52 M1 tests, four foundation tests, 23 frontend tests; types/build/lint pass (11 unrelated lint warnings). Do not present those as post-change results.

Record offline timings/query/request counts where relevant. Live cold/warm p50/p95, SQL/checkout timings, RLS and browser acceptance are NOT RUN under this task's restrictions; existing recorded performance remains historical, not a claim of new cloud latency. No timing target can relax authorization. No changes to money/stock paths means posting benchmarks are N/A for these corrections.

Review actual diff for scope/preservation and credentials; independent fresh-session review remains required before merge. Only owner marks COMPLETE. The original draft had no source corrections; the execution record below supersedes its pending status.

## Owner approval and execution — 12 December 2026

Owner explicitly approved revision 1 for B/C and approved A's `report.dashboard` policy, initial protected-Owner grants, explicit Owner-managed custom-role grants, both API paths, workspace continuity and cache/alternate-path denial. Owner requested the [separate migration/enforcement task](2026-12-12-dashboard-permission-provisioning.md) for review and prohibited applying migrations. The policy proposals above are now accepted; dashboard implementation remains gated by that coordinated task.

Implemented B: shared validator before Supabase initialization and before launcher DB verification/server startup; exact TEST destination; public formats only; reject privileged/malformed/wrong-project legacy keys, admin key and mode conflicts. No credentials printed or provider calls added. Opaque publishable-key project ownership and JWT signatures are not verified offline. The remote provider remains identity authority.

Implemented C: removed unconfirmed return-to-sign-in escape; retained intent/quarantine on missing cookies, 401, failure and generation mismatch; check generation after HTTP completion as well as before sending. Only successful current intent/current generation clears quarantine. Retry is user-driven; browser-profile recovery guidance remains. Backend logout semantics and shared Web Lock unchanged.

Regression-first evidence: dedicated benchmark suite exited 1 against the prior implementation (unsafe keys accepted and validator missing); focused logout suite exited 1 with two failures (unconfirmed escape and stale success). After correction, offline M1 suite passed 56 tests and frontend suite passed 26 tests, exit 0. An additional launcher regression was then added; final results follow below. JSDOM reports unsupported full-document navigation on the confirmed-success test; state assertions still run. Real-browser redirect/replay is NOT RUN.

Files edited in this correction slice: `app/database/local_benchmark_guard.py`, `app/auth/supabase_auth.py`, `tests/m1/run_local_benchmark_api.py`, new `tests/m1/test_local_benchmark_guard.py`, `frontend/components/logout-boundary.tsx`, `frontend/tests/logout-boundary.test.tsx`, this plan, the stabilization plan and the new dashboard provisioning plan. Existing performance code, database/migration wiring, requirements.txt and experiments were preserved.

## Exact owner verification commands (PowerShell)

Run from the repository root. The inline backend harness disables dotenv, supplies synthetic settings and blocks PostgreSQL and ordinary outbound connection creation without changing files or parent-process environment. Windows asyncio internal socket pairs remain available. Do not substitute live probes or the benchmark launcher for these offline tests.

```powershell
Set-Location 'C:\Users\rizwan\Desktop\SMB-POS'
@'
import os, unittest
from unittest.mock import patch
os.environ.update(
    DATABASE_URL='postgresql+psycopg://offline:offline@127.0.0.1:1/offline',
    SUPABASE_URL='https://synthetic.invalid', SUPABASE_KEY='synthetic-test-only',
    SUPABASE_ADMIN_KEY='', LOCAL_BENCHMARK_MODE='0',
    M0_TEST_MODE='0', M0_RUNNER_TEST_MODE='0', FRONTEND_URL='http://localhost:3000')
import dotenv, psycopg, socket
with patch.object(dotenv, 'load_dotenv', return_value=False), \
     patch.object(psycopg, 'connect', side_effect=AssertionError('Live DB prohibited')), \
     patch.object(socket, 'create_connection', side_effect=AssertionError('Network prohibited')):
    suite = unittest.TestLoader().discover('tests/m1', pattern='test_*.py')
    result = unittest.TextTestRunner(verbosity=1).run(suite)
    raise SystemExit(not result.wasSuccessful())
'@ | & .\.venv\Scripts\python.exe -
if ($LASTEXITCODE -ne 0) { throw 'Offline backend regressions failed' }
& .\.venv\Scripts\python.exe -m unittest discover -s tests/foundation -p test_m0_guard.py -v
if ($LASTEXITCODE -ne 0) { throw 'Foundation guard tests failed' }
Push-Location frontend
try {
    node node_modules/vitest/vitest.mjs run
    if ($LASTEXITCODE -ne 0) { throw 'Frontend tests failed' }
    node --experimental-strip-types --test tests/session-cache.test.mjs
    if ($LASTEXITCODE -ne 0) { throw 'Standalone cache tests failed' }
    node node_modules/typescript/bin/tsc --noEmit --incremental false
    if ($LASTEXITCODE -ne 0) { throw 'TypeScript failed' }
    node node_modules/eslint/bin/eslint.js .
    if ($LASTEXITCODE -ne 0) { throw 'Frontend lint failed' }
    npm.cmd run build
    if ($LASTEXITCODE -ne 0) { throw 'Production build failed' }
} finally { Pop-Location }
git diff --check
if ($LASTEXITCODE -ne 0) { throw 'Diff whitespace check failed' }
git status --short
```

Build may need network permission for the existing Google Fonts; do not edit font configuration to hide failure. Generated `.next` artifacts may be refreshed. No backend server/live database command is needed.

## Historical staging allowlists — superseded by 13 December groups below

These commands are supplied for later owner use, not executed or authorized commits. Review each group before adding the next: `git add` accumulates groups in the same index. If committing separately, finish the chosen group before staging another. No reset, stash, `git add .` or auto-commit. Performance groups include preserved pre-existing work.

```powershell
# Benchmark infrastructure and its correction/tests.
git add -- app/database/local_benchmark_guard.py app/auth/supabase_auth.py app/database/connection.py migrations/env.py tests/m1/run_local_benchmark_api.py tests/m1/test_local_benchmark_guard.py
git diff --cached --stat
git diff --cached --check

# Phase 2 bounded reads and verification tools.
git add -- app/routes/products.py app/routes/customers.py app/services/product_service.py app/services/customer_service.py tests/m1/test_catalog_http_budget.py tests/m1/m1_catalog_db_probe.py
git diff --cached --stat

# Phase 3 workspace/session bundle, including quarantine correction.
git add -- app/routes/users.py 'frontend/app/layout.tsx' 'frontend/app/login/page.tsx' 'frontend/app/(app)/layout.tsx' 'frontend/app/(app)/dashboard/page.tsx' 'frontend/app/(app)/settings/users/page.tsx' frontend/components/query-provider.tsx frontend/components/session-cache.ts frontend/components/logout-boundary.tsx frontend/components/ui/app-header.tsx frontend/tests/login-performance.test.tsx frontend/tests/session-layout.test.tsx frontend/tests/logout-boundary.test.tsx tests/m1/test_verified_read_budget.py tests/m1/m1_phase3_db_probe.py tests/m1/m1_browser_timing.js
git diff --cached --stat

# Shared dated documentation after the referenced code groups are reviewed.
git add -- docs/audits/2026-12-08-comprehensive-performance-audit.md docs/plans/2026-12-06-performance-stabilization.md docs/plans/2026-12-12-targeted-baseline-corrections.md docs/plans/2026-12-12-dashboard-permission-provisioning.md
git diff --cached --stat
git diff --cached --check
```

Requirements.txt is intentionally excluded. Phase 3 is NOT cleared for merge/release while dashboard authorization is open. No new migration belongs in these groups; the dashboard draft is documentation only. Independent review and live browser/revocation checks remain separate gates.

## Final verification evidence — 12 December 2026

| Check | Exact command / reference | Exit | Result |
|---|---|---:|---|
| Offline backend | The exact inline PowerShell/Python harness above | 0 | 57 tests, 4.086 seconds; includes five dedicated benchmark tests with configuration subcases |
| Foundation | `.\.venv\Scripts\python.exe -m unittest discover -s tests/foundation -p test_m0_guard.py -v` | 0 | Four tests, 0.035 seconds |
| Frontend | From frontend: `node node_modules/vitest/vitest.mjs run` | 0 | Seven files, 26 tests, 4.88 seconds; five logout tests |
| TypeScript | From frontend: `node node_modules/typescript/bin/tsc --noEmit --incremental false` | 0 | No diagnostics, including final fixture recheck |
| Changed-file ESLint | From frontend: `node node_modules/eslint/bin/eslint.js components/logout-boundary.tsx tests/logout-boundary.test.tsx` | 0 | No diagnostics, including final fixture recheck |
| Production build | From frontend: `npm.cmd run build` | 0 | Compiled in 4.9 seconds, TypeScript passed, generated 22/22 pages; later changes were test/documentation only |
| Python syntax | Venv `python -c` AST parse of the four changed Python files | 0 | `Python syntax PASS: 4 files` |
| Diff whitespace | `git diff --check` | 0 | Existing LF/CRLF notice only; no whitespace defects |
| Live DB/migration/browser/provider replay/CI | Not executed under task restrictions | N/A | NOT RUN; historical evidence remains historical |
| Independent review | Fresh-session/different-reviewer review | N/A | NOT RUN; required before merge |

The tightened delayed-response regression initially exposed cross-test fallback intent surviving component unmount (exit 1). Test cleanup now delivers the simulated storage reset to a mounted subscriber; the assertion that pending intent exists remains, and all tests pass. No application safeguard or test assertion was removed. JSDOM cannot execute full browser document navigation; live redirect and provider revocation remain unverified.

Static performance impact: no additional logout request, no automatic retry loop, no DB/provider changes; generation comparison occurs before POST and after its response. Benchmark validation executes at initialization, not per business request. Existing read budgets and backend regression suite remain passing. Live cold/warm p50/p95 and browser timings are NOT RUN, not implied by suite durations. No login optimization, financial posting or nine-revision work was performed.

## Targeted closure review — 13 December 2026

Status: REVIEW, not COMPLETE. The owner's current request authorizes focused final regression additions and evidence updates within the approved baseline; no new architecture/security policy is introduced. This record supersedes earlier pending dashboard approval/cutover statements and staging instructions, while retaining historical evidence attribution. No source implementation was changed in this review: the owner's existing PUT correction in app/main.py is preserved. Only tests/m1/test_dashboard_authorization.py and the three existing plans were edited. No database access, migrations, fixture changes outside in-memory tests, staging or commits occurred.

Manual evidence (owner-reported, not agent-executed): benchmark migration f38293a4b5c6 applied and exact protected Owner grants verified; both tenant Owners accessed their own dashboards; denied employees saw no metrics; Owner grant allowed the synthetic cashier after re-login, and revocation removed access. Two active employee tabs logged out immediately in the observed run. Active-actor bootstrap returned dashboard_allowed=false/dashboard=null; direct authenticated GET /reports/dashboard returned 403, detail "Dashboard permission required", Cache-Control: private, no-store. Owner added PUT to the existing CORS methods, restarted the backend, observed OPTIONS 200 and successful role updates. The cashier role was restored to dashboard-denied through the UI. No exact new command transcript/exit code was supplied for this report; it is manual acceptance evidence, not automated TST-01 PASS. The immediate two-tab observation is not a universal revocation-latency guarantee: visible workspace revalidation also uses focus/visibility and a 30-second timer.

Focused automated additions: authenticated PUT preflight (OPTIONS announces Authorization and Content-Type; preflight itself is unauthenticated), credential/origin response, untrusted-origin/header/method rejection, no DB/provider access during preflight; successful dashboard/bootstrap exact private/no-store headers; old-session epoch rejected by both HTTP paths even while a valid dashboard grant remains. Existing denied/missing-auth no-store tests, Owner-only create/add/remove restrictions, foreign/protected/stale role rejection, audit-call/epoch assertions, delayed dashboard suppression, range-cache removal, identity replacement, storage signals and session-cache body cancellation are reused. No duplicate test framework or dependency added. SQLite/mocks do not establish PostgreSQL RLS or persisted audit behavior.

Review result: no additional confirmed implementation defect in the requested scope. Owner-only grants use protected is_owner and the actor's own grant ceiling; role changes increment employee epochs; authenticated reads require matching persisted session epoch. Scoped provider remount/retirement and generation checks suppress old responses after invalidation. CORS origin/header allowlists remain unchanged. No latency optimization or nine-revision work. Test-only changes add no production requests/SQL; existing offline budgets remain enforced. Live cold/warm p50/p95 and scale-fixture timings remain NOT RUN in this closure.

Remaining acceptance: deliberately delayed dashboard/bootstrap responses across revocation and cross-session/cross-tenant switches in a real browser; alternate range/deep-link/reload after revocation; successful dashboard/bootstrap and denied-bootstrap headers in live responses; non-Owner protected-grant denial and persisted audit/epoch verification in the guarded runtime. Offline tests cover these mechanisms in part, not complete live acceptance. Existing recovery evidence remains owner-reported. No new database execution is requested here. The production build was pending at this historical checkpoint; the owner subsequently reported success on 14 December, before the S2 correction recorded below. Broad performance effort stays deferred. CI/security scan enforcement and a whole-bundle independent review are not newly established. This was a targeted review by the same conversation agent that made preceding test edits; it was not a fresh-session/different-reviewer REV-01 sign-off. Only owner marks COMPLETE; no merge/release/production readiness claim.

### Final regression commands

Use the complete PowerShell block under "Exact owner verification commands" above, now including the standalone .mjs cache suite (Vitest does not discover it), full frontend lint and the production build. It runs synthetic offline M1/foundation tests only, no live probes or migrations. Run from a normal owner terminal if esbuild parent-directory reads are sandbox-blocked. Preserve existing font configuration if build needs approved network access; report the actual result. Do not rerun historical cutover/recovery commands: owner reports benchmark already migrated.

### Replacement staging allowlists (prepared only; nothing staged)

These are explicit path inventories, not permission to stage/commit. Inspect full contents of new files and diffs before later owner-authorized staging; exclude requirements.txt, AI experiments, credentials/.env, backups, .local-only, generated artifacts and all other paths. Avoid directory-wide adds. Groups are review units for one coordinated baseline commit: shared evidence spans them, so do not commit partial code/evidence independently. If separate commits are desired, first split the shared evidence coherently. Group 3 deliberately combines intertwined Phase 3/session/dashboard files, migration, CORS fix and tests.

```powershell
$benchmark = @(
  'app/database/local_benchmark_guard.py', 'app/auth/supabase_auth.py',
  'app/database/connection.py', 'migrations/env.py',
  'tests/m1/run_local_benchmark_api.py', 'tests/m1/test_local_benchmark_guard.py'
)
$boundedReads = @(
  'app/routes/products.py', 'app/routes/customers.py',
  'app/services/product_service.py', 'app/services/customer_service.py',
  'tests/m1/test_catalog_http_budget.py', 'tests/m1/m1_catalog_db_probe.py'
)
$sessionDashboard = @(
  'app/auth/admin_policy.py', 'app/auth/permissions.py', 'app/main.py',
  'app/routes/users.py', 'app/services/report_service.py', 'app/services/role_service.py',
  'migrations/versions/f38293a4b5c6_dashboard_permission.py',
  'frontend/app/layout.tsx', 'frontend/app/login/page.tsx',
  'frontend/app/(app)/layout.tsx', 'frontend/app/(app)/dashboard/page.tsx',
  'frontend/app/(app)/reports/_lib/report-api.ts', 'frontend/app/(app)/settings/users/page.tsx',
  'frontend/components/query-provider.tsx', 'frontend/components/session-cache.ts',
  'frontend/components/logout-boundary.tsx', 'frontend/components/ui/app-header.tsx',
  'frontend/tests/login-performance.test.tsx', 'frontend/tests/session-layout.test.tsx',
  'frontend/tests/logout-boundary.test.tsx', 'frontend/tests/dashboard-authorization.test.tsx',
  'tests/m1/test_report_tenant_aggregates.py', 'tests/m1/test_verified_read_budget.py',
  'tests/m1/test_dashboard_authorization.py', 'tests/m1/test_dashboard_role_grants.py',
  'tests/m1/dashboard_recovery_rehearsal.py', 'tests/m1/test_dashboard_recovery_tooling.py',
  'tests/m1/m1_phase3_db_probe.py', 'tests/m1/m1_browser_timing.js'
)
$evidence = @(
  'docs/audits/2026-12-08-comprehensive-performance-audit.md',
  'docs/plans/2026-12-06-performance-stabilization.md',
  'docs/plans/2026-12-12-targeted-baseline-corrections.md',
  'docs/plans/2026-12-12-dashboard-permission-provisioning.md'
)
# Read-only review now; arrays above do not stage anything.
git diff --stat -- @benchmark @boundedReads @sessionDashboard @evidence
git diff --check
git status --short
# Later explicit staging authorization is required. No git add command is executed here.
```

The bounded-read HTTP fixture is reused by dashboard tests; benchmark guard is reused by recovery tooling. Keep these dependencies and all evidence in the coordinated baseline. The audit file is a historical pending artifact, not a newly performed audit; review/sanitize it before inclusion.

### Agent-executed final evidence — review begun 13 December, handover 14 December 2026

| Check | Exact command / reference | Exit | Evidence |
|---|---|---:|---|
| Offline M1 | Inline Python/PowerShell harness under Exact owner verification commands (same synthetic environment and guards) | 0 | 71 tests, 5.539s, OK |
| Foundation | `.\.venv\Scripts\python.exe -m unittest discover -s tests/foundation -p test_m0_guard.py -v` | 0 | 4 tests, 0.027s, OK |
| Frontend | From frontend: `node node_modules/vitest/vitest.mjs run` | 0 | 8 files, 32 tests, 9.50s; initial sandbox attempt exited 1 before tests because esbuild parent-directory access was denied; permitted retry passed |
| Standalone cache | From frontend: `node --experimental-strip-types --test tests/session-cache.test.mjs` | 0 | 5 passed; existing module-type warning |
| TypeScript | From frontend: `node node_modules/typescript/bin/tsc --noEmit --incremental false` | 0 | No diagnostics |
| Full frontend lint (initial) | From frontend: `node node_modules/eslint/bin/eslint.js .` | 1 | One react-hooks/globals error in dashboard test helper; 11 unrelated warnings |
| Whitespace | `git diff --check` | 0 | Only existing LF/CRLF notices |
| Build/live browser/DB/CI/scans | Not executed in this closure | N/A | NOT RUN; owner build command above; remaining live gaps documented |

The full-lint failure confirmed a focused test-only defect: Workspace assigned a module variable during render. Under the owner's explicit instruction to fix confirmed baseline defects, capture now occurs in useEffect; no assertions removed, lint suppression or application change. This adds frontend/tests/dashboard-authorization.test.tsx to files edited in this closure (already in the staging allowlist). Final rerun evidence follows. JSDOM's unsupported document-navigation notice remains a known limitation, not real-browser redirect verification.

Final reruns after the test-helper correction: frontend `node node_modules/vitest/vitest.mjs run`, exit 0, 8 files/32 tests, 7.88s; `node node_modules/typescript/bin/tsc --noEmit --incremental false`, exit 0, no diagnostics; `node node_modules/eslint/bin/eslint.js tests/dashboard-authorization.test.tsx`, exit 0, no diagnostics. `git diff --check`, exit 0, existing line-ending notices only; `git diff --cached --name-only`, exit 0, empty index. No pending implementation changes were staged.

Final full frontend lint rerun: from frontend, `node node_modules/eslint/bin/eslint.js .`, exit 0, 0 errors and 11 unchanged unrelated warnings. The initial error is resolved; full lint is now PASS with warnings. Commit readiness: regression-tested candidate ready for owner diff/staging review, not an unconditional closure/merge approval. The production build was pending at this checkpoint and is superseded by the historical owner evidence below; remaining live acceptance and independent reviewer/owner acceptance remain outstanding.


## S2 logout confirmation and S3 evidence correction ? 14 December 2026

Status: REVIEW within the owner-approved baseline correction scope; the owner explicitly authorized only these two review findings in the current request. No backend contract change, architecture, dependencies, database access or broader work is authorized. Files: frontend/components/logout-boundary.tsx, frontend/tests/logout-boundary.test.tsx and this plan. All three are already in the replacement 45-file allowlist; inventory and exclusions are unchanged.

Review findings: S2, logout previously cleared quarantine for any response.ok, including malformed 200, empty responses and unexpected 202; this violated section C's confirmed-completion requirement. S3, the handover still described the owner's completed build as outstanding. The preceding final review was by the same conversation agent that had made test changes, so it was not independent REV-01 sign-off. This correction likewise does not establish independent review; the earlier inaccurate fresh-session wording is corrected above.

Existing endpoint contract inspected at app/routes/users.py: POST /logout returns HTTP 200 with JSON {"message":"Logged out successfully"} after revoke_request_session and cookie expiration. Preserve this contract. Validate status 200 and exactly that one-field object before clearing quarantine. Treat parsing failures, null/array/wrong/extra-field payloads, empty bodies and other statuses as uncertain. Retain pre-send and post-header intent/generation checks, and recheck both after asynchronous body parsing before applying confirmation. Keep Web Lock, timeout, explicit retry, cross-tab quarantine and revoked-session safeguards unchanged. Performance: no added HTTP/DB/provider requests; only parsing the existing small response body and checking its shape. Live timings remain unmeasured; no posting paths changed.

### Historical owner-executed evidence preceding this correction

Owner reported independently executing the complete PowerShell regression/build block in this plan successfully on 14 December 2026. These results verify the pre-correction snapshot, NOT the newly modified logout code. They supersede the old build-pending statement, without being represented as agent executions or new post-correction full-suite results.

| Check | Owner-reported result |
|---|---|
| Offline backend | 71 passed, 5.582 seconds |
| Foundation | 4 passed |
| Frontend Vitest | 32 passed |
| Standalone cache | 5 passed |
| TypeScript | Passed |
| Full ESLint | 0 errors, 11 existing warnings |
| Production build | Successful, 22/22 pages generated |
| Git whitespace | Passed |

The exact historical commands are the complete block under Exact owner verification commands above. Successful completion is owner-reported; no fresh numeric exit-code transcript was supplied in this request. No full suite or production build will be rerun in this focused correction. Post-correction evidence is recorded separately below.


### Post-correction focused verification ? agent-executed, 14 December 2026

Commands below are from frontend unless specified. No backend suites, complete frontend suite or production build was rerun for this correction, as requested.

| Check | Exact command | Exit | Result |
|---|---|---:|---|
| Regression-first | `node node_modules/vitest/vitest.mjs run tests/logout-boundary.test.tsx` | 1 | 12 new cases failed, 5 existing cases passed before the fix; invalid 2xx cleared quarantine and body parsing was absent |
| Corrected focused suite | `node node_modules/vitest/vitest.mjs run tests/logout-boundary.test.tsx` | 0 | 17 passed, one file, 4.27s |
| TypeScript | `node node_modules/typescript/bin/tsc --noEmit --incremental false` | 0 | No diagnostics |
| Changed-file lint | `node node_modules/eslint/bin/eslint.js components/logout-boundary.tsx tests/logout-boundary.test.tsx` | 0 | No diagnostics |

Focused cases cover malformed/empty 200, empty 204, unexpected 202, null/missing/wrong/type-invalid/array/extra-field payloads, valid HTTP 200 confirmation on explicit retry, unchanged existing network/401/remount/cross-tab safeguards, delayed valid confirmation after a generation change, and intent/generation changes during JSON decoding. Prior synthetic 204 success fixtures now use the actual backend 200 payload. No assertion or protection was removed. Vitest used the permitted outside-sandbox invocation because esbuild previously required parent-directory access. JSDOM prints its existing unsupported full-document navigation notice on valid confirmation; tests establish quarantine state, not real-browser navigation or server revocation.

S2 is corrected and focused checks pass; S3 historical evidence and review attribution are corrected. Only the owner can mark COMPLETE. Independent fresh-session/different-reviewer sign-off and previously listed live acceptance gates remain outstanding. No new performance claim or production readiness claim. No changes to app/routes/users.py, backend revocation, dependencies, other pending work or the 45-file staging inventory. Nothing staged or committed.

Whitespace: root `git diff --check`, exit 0, no whitespace errors (existing LF/CRLF notices only). Because all three correction files are still untracked relative to HEAD, also inspected `git diff --no-index --check -- NUL frontend/components/logout-boundary.tsx`, the same command for `frontend/tests/logout-boundary.test.tsx`, and for `docs/plans/2026-12-12-targeted-baseline-corrections.md`: each exited 1 for differing files, with no whitespace-error diagnostics; component emitted an LF/CRLF notice. This expected no-index difference status is not reported as exit 0.

### Owner verification - 14 December 2026

- Frontend regression: 44/44 passed, including 17 logout tests.
- Standalone cache tests: 5/5 passed.
- Production build: 22/22 pages generated successfully.
- Normal logout: HTTP 200 with exact confirmation payload.
- Cross-tab logout: passed.
- Interrupted logout: blocked request, protected content hidden, retry displayed.
- Ordinary tenant switching: owner-confirmed pass.
- Throttled cross-tab logout: bootstrap cancelled, /me returned 401, login displayed.
- Authorized bootstrap and dashboard: HTTP 200, private, no-store.
- Unauthorized bootstrap: HTTP 200, dashboard_allowed false, dashboard null, private, no-store.
- Unauthorized dashboard: HTTP 403, private, no-store.
- Git whitespace verification: passed.

Development checkpoint candidate only.

Outstanding: explicit refresh/retry confirmation during logout
quarantine, retained-token replay, persisted audit attribution,
live non-Owner grant refusal, specific delayed-response races,
fresh independent review and CI verification.

Merge and production deployment remain unauthorized.
