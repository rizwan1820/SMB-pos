# M1.1 performance addendum — revision 1

## Metadata and authority

- Date: 2 December 2026, Asia/Karachi. Owner: repository owner.
- Branch: `codex/m1-1-identity-tenant-cache`; HEAD: `585a579`.
- Tier: FULL; status: IN_PROGRESS. Owner explicitly approved performance addendum revision 1 on 2 December 2026: "Proceed with guarded profiling, focused performance fixes, and before/after verification." This authorizes the bounded implementation and guarded tests below, not commits or scope expansion.
- Preserve the existing dirty M1.1 implementation, tests, migration, manifests and unrelated AI/evaluation work. No staging, commit, install, migration, production access, merge or deployment.
- Documentation-only work is authorized by the current request: record successful owner browser acceptance and make performance an ongoing feature acceptance consideration.

## 1. Objective, baseline and traceability

Complete the requested performance acceptance before closing M1.1. Retain the parent plan's accepted architecture/roadmap and M1.1 identity/cache scope, TEN-01/02/06/07, AUTH-01/03, SEC-04, OFF-03, TST-01–03 and REV-01–03. This adds no product or financial policy and does not approve pending functional drafts. Reuse existing components, actor resolver, request-specific auth clients, revocation service and guarded test infrastructure.

Static inspection (not runtime timing) identifies these profiling candidates:

| Path | Observed work | Measurement required |
|---|---|---|
| Login page → app layout | Login POST → page `/me` → navigation → layout `/me` → dashboard request | Request waterfall, navigation/render time, duplicate actor verification |
| App layout revalidation | Focus and visibility handlers both call `verify(true)`; transition storage changes can trigger further calls; hidden-current verification retires cache and changes provider key | Burst request counts, discarded responses, workspace remounts/dashboard refetches |
| Authenticated API | Revocation lookup; new Supabase client/get_user; separate actor session with profile/business/role queries | Client construction, Auth network, connection acquisition/pre-ping, SQL and transaction cleanup |
| Logout | Revocation lookup → provider get_user → provider local sign_out → durable revocation commit → cookies/navigation | Each stage and full user-visible duration; do not report success before revocation completes |
| Dashboard | Auth boundary followed by four aggregate queries | Auth vs SQL vs API/browser time; retain tenant predicates and money semantics |

The owner's historical ~5-second login is anecdotal. No measured baseline, improvement or target PASS exists yet. Browser acceptance is recorded in the parent plan as owner-reported success on 2 December.

## 2. Scope and exact expected files

Candidate application edits only when measurements justify them: `app/auth/actor.py`, `app/auth/dependencies.py`, `app/auth/supabase_auth.py`, `app/auth/session_revocation.py`, `app/services/user_service.py`, `app/routes/users.py`, `frontend/app/login/page.tsx`, `frontend/app/(app)/layout.tsx`, `frontend/components/session-cache.ts`, `frontend/components/ui/app-header.tsx`.

Test/evidence scope: existing `tests/m1/test_actor.py`, `tests/m1/test_auth_boundaries.py`, `frontend/tests/session-layout.test.tsx`, `frontend/tests/session-cache.test.mjs`; new guarded profiling helper `tests/m1/m1_performance_probe.py` and performance-specific regression tests if needed; this addendum and parent acceptance record. Test-only instrumentation may wrap existing SQLAlchemy/HTTP calls without modifying global production logging. Dashboard/report service and DB connection configuration are inspection/profiling only; changes there require a concrete measured proposal if necessary.

Exclude broad refactors, dependencies, schema/index changes, new caching policy, RLS implementation, auth provider configuration, financial calculations and UI redesign. Reference screenshots/layout design: N/A, preserve existing UI. Dependencies: reuse installed Python timing/unittest, SQLAlchemy events, HTTP client, Node tests and Vitest; verify their installed APIs before use.

## 3. Measurement protocol

1. Verify `.env.test` project identity using `m0_test_guard`, live non-owner runtime identity and pinned SMB-POS-TEST Auth URL before importing app modules or making requests. Never fall back to application `.env`. Reuse only approved synthetic actors; obtain credentials through private hidden input or an already guarded session, never chat/logs. No administrative Auth or database changes.
2. Instrument monotonic durations and counts only: frontend handler/render/navigation, API wall time, client construction, provider sign-in/get_user/sign-out, DB physical connect versus pooled acquisition/pre-ping, query round trips, commit/rollback. Do not log SQL parameters, tokens, cookies, email, URLs containing secrets or response data. Separate overlapping spans; do not sum them as independent latency.
3. Capture unchanged baseline before fixes: one cold run plus at least ten warm login/logout cycles, dashboard loads and visible-tab revalidations, with identical synthetic data, machine/network, browser, server mode and date filter. Report sample count, median, p95 and range; label small-sample p95 and cold results. Measure production frontend build separately from dev compilation so build overhead is explicit. Bound traffic; no load testing.
4. Define login end-to-end as submit to verified usable workspace, reporting dashboard-data-ready separately. Logout is click to server-confirmed revocation and cleared protected UI/login screen; immediate hiding alone is not successful logout. Revalidation ends at verified usable workspace. Count `/login`, `/me`, `/logout`, dashboard and provider requests per flow and bursts (focus+visibility, cross-tab changes, timer overlap).
5. Retain sanitized summaries only. Raw HAR/profiles can contain credentials and must not be committed or printed. If live credentials/browser instrumentation are unavailable, mark those measurements BLOCKED; mocked tests are never infrastructure timing evidence.

## 4. Bounded implementation and invariants

Select only changes supported by the baseline: eliminate redundant login-page verification by letting the guarded app layout perform verification/routing; coalesce equivalent in-flight revalidations within the same generation without reusing results across transitions; collapse profile/business/role resolution into a tenant-consistent joined query preserving every denial; reuse network transport only if installed client APIs permit request-private auth state and concurrency isolation. These are candidates, not promises to implement all of them.

No auth-result/revocation TTL cache, longer revalidation interval, unchecked JWT authority, shared mutable auth session, skipped membership checks or early-success logout. Every protected request still verifies revocation and identity. Actual identity/privilege/session transitions hide protected content, retire sensitive cache and reject late bodies. Same-generation coalescing must not swallow a later session change. Network/provider failure remains fail-closed. Do not hold DB transactions while calling Supabase. No changes to financial posting, audit immutability or tenant filters. MON/INV/TXN financial changes, PAY, AI, FISC, migration/deployment: N/A to this scope.

Recovery: revert only this task's individual edits, preserving prior remediation and all user work. No database rollback or deployment is involved.

## 5. Acceptance and verification

| ID | Acceptance |
|---|---|
| PERF-01 | Before/after component timings and request counts for login/logout/revalidation/dashboard under identical guarded conditions; no invented improvements. |
| PERF-02 | Aim for login 1–2 seconds and logout <1 second; report median and p95 separately. Any miss must name the measured limiting stage and infrastructure dependency; no false PASS. |
| PERF-03 | Duplicate verification/workspace loads reduced where demonstrated, with event-burst regression coverage. |
| PERF-04 | Invalid/expired/revoked token, inactive profile/business, tenant-role mismatch, platform separation, concurrent login/logout, delayed response/body, identity/role switch, cross-tab invalidation and provider failure retain denial/cache guarantees. |
| PERF-05 | Live retained-access/revoked-refresh denial and sibling-session survival rerun on SMB-POS-TEST, with manual/private execution evidence distinguished from agent-observed runs. |
| PERF-06 | Relevant checks pass; focused review of changed performance paths only, followed by owner browser spot-check. No open-ended audit cycle. Existing TEN-03 gate remains explicit. |

Planned commands (verify safety and installed executables before running): root `.\.venv\Scripts\python.exe -m unittest discover -s tests/m1 -p "test_*.py"`; frontend `node --experimental-strip-types --test tests/session-cache.test.mjs`, `node node_modules/vitest/vitest.mjs run`, `node node_modules/typescript/bin/tsc --noEmit --incremental false`, `node node_modules/eslint/bin/eslint.js .`, `npm run build`; `git diff --check`. Live guard/probe/replay commands must use explicit test-only settings; inspect tests for import-time environment effects before execution. No `test_llm.py` execution.

Record exact command, exit, safe output and status for every executed check. All performance measurements, new regression runs, live replay rerun and focused review are currently NOT RUN. New migration validation is N/A here; the parent's outstanding fresh/upgrade validation remains open rather than waived.

## 6. Execution and handover

- [x] Inspect git status, instructions, parent approval, auth/session flow, guard and test entry points.
- [x] Record owner browser smoke success with evidence limitations.
- [x] Record ongoing feature-performance acceptance requirement in workflow documents.
- [x] Owner approval of this FULL addendum revision 1.
- [ ] Guarded baseline profiling, targeted regression, measured fixes and matched after runs.
- [ ] Focused changed-path review, owner spot-check and final acceptance/commit-readiness report.

Current outcome: documentation and static profiling map only. No source edits, dependency changes or database/network test operations performed for this addendum. M1.1 is not closed or newly declared commit-ready. Only the owner marks COMPLETE and separately authorizes a commit.

### Approved execution — baseline evidence, 2 December 2026

The paragraph above records the draft-stage outcome and is superseded by this approved execution record. Application source remains unchanged while the owner captures the private-terminal Auth/API baseline. The owner selected private-terminal execution rather than sharing credentials. Browser inventory found no connected browser host ("browser access host is unavailable"); no browser timing evidence is inferred from the in-process probe.

| Check / exact command | Exit | Result |
|---|---|---|
| `.\.venv\Scripts\python.exe -m unittest discover -s tests/m1 -p 'test_*.py'` with explicit synthetic localhost DB and synthetic.invalid Auth settings | 0 | Existing baseline 17/17 PASS; no live application database accessed. |
| Frontend `node --experimental-strip-types --test tests/session-cache.test.mjs` | 0 | Existing cache baseline 5/5 PASS; existing module-type warning. |
| Frontend `node node_modules/vitest/vitest.mjs run` | 0 | Existing mounted layout baseline 6/6 PASS. Initial sandbox run could not load esbuild configuration; approved outside-sandbox rerun succeeded. |
| `.\.venv\Scripts\python.exe -m tests.m1.m1_performance_probe --database-only --label before` | 0 | Guarded non-owner SMB-POS-TEST; 1 cold + 10 warm samples. Initial sandbox run blocked; approved network rerun succeeded. |
| `.\.venv\Scripts\python.exe -m unittest tests.m1.test_actor` | 1 | New performance regression intentionally fails: 3 SELECTs vs required 1; seven other SQL-backed actor tests pass. Replaced fake-session actor fixtures with real synthetic SQLite queries, preserving prior denials and adding missing-record/platform cases. |
| Frontend `node node_modules/vitest/vitest.mjs run` after adding focus-burst tests | 1 | New coalescing regression intentionally fails: 3 calls including initial mount vs expected 2; eight other tests pass. |
| `.\.venv\Scripts\python.exe -m unittest tests.m1.test_auth_client_isolation` under synthetic settings | 1 | New TLS-context reuse expectation fails before implementation; concurrent private-state isolation passes. |

Measured database baseline (milliseconds, warm n=10; p95 nearest rank, small sample): actor total median **2230.53**, p95 **2533.40**, range **1921.94–2533.40**; 30 SQL round trips across 10 actor resolutions, median round trip **400.36**; pool acquisition including health check median **359.72**, health check **359.66**. Cold actor total **14140.64**, physical connection **5238.93**, pool acquisition including first-connection setup **11609.98**. Nested spans overlap and must not be added. SQLAlchemy transaction setup/cleanup and network latency are included in total; query round trips do not establish pure server execution time.

Auth-client construction without Auth network: warm median **569.90 ms**, p95 **703.22 ms** (10 samples). An isolated installed-SDK experiment with separate HTTP/Auth clients sharing only the verified TLS context measured warm median **0.30 ms**, maximum **5.31 ms**; first client **304.54 ms**, excluding initial TLS-context creation. This experiment is not an end-to-end after result. HTTPX 0.28.1 and Supabase 2.31.0 installed sources confirm public `httpx.create_ssl_context`, private `httpx.Client`, and `ClientOptions.httpx_client`; no dependency change is needed.

Read-only EXPLAIN diagnostic rerun (same command, exit 0): three query server execution times **0.034 / 0.094 / 0.033 ms**, versus warm network SQL round-trip median **421.72 ms**. Actor warm total median **2261.90 ms**, p95 **2906.76 ms**; client construction warm median **704.74 ms**, p95 **817.33 ms**. Network/setup overhead dominates these synthetic membership queries; no index or DB-pool policy change is justified by this evidence. The first and diagnostic baseline samples are recorded separately rather than pooled opportunistically.

The owner clarified that the private-terminal Auth/API probe had not yet been run (the earlier "Blocked or failed" answer was not a failed execution). Exact working-directory command and hidden prompt instructions were supplied. Backend source is held unchanged pending that result. Frontend changes do not affect the probe's explicit `--login-me-count 2` baseline sequence.

Frontend implementation: removed login-page `/me` (layout still verifies and routes platform users before rendering); coalesced only overlapping same-generation focus/visibility/timer checks; hide/inert the existing workspace during focus verification, preserving its mounted cache only when the verified actor/role/platform boundary is unchanged. Explicit session signals, identity changes and errors still unmount/retire cache; abort `/me` on invalidation/unmount and reject old response generations. Navigation within the app does not re-run `/me`.

Frontend `node node_modules/vitest/vitest.mjs run`: exit 0, **13/13 PASS** after changes, including login failure, duplicate request regression, same-actor workspace preservation, role-change replacement, explicit invalidation during pending focus, concurrent transitions, delayed responses, and ordinary page navigation. TypeScript `node node_modules/typescript/bin/tsc --noEmit --incremental false`: exit 0. Baseline build `npm run build` with `NEXT_PUBLIC_API_URL=http://localhost:8001`: initial sandbox font-fetch failure, approved external-access rerun exit 0 (compile 2.8s, TypeScript 9.5s); this precedes the frontend edits and is not the final build. Baseline ESLint exit 0, 17 existing warnings.

Post-change frontend build: `npm run build` with `NEXT_PUBLIC_API_URL=http://localhost:8001`, exit 0 (compile 2.8s, TypeScript 7.0s, 19 static pages generated); post-change ESLint `node node_modules/eslint/bin/eslint.js .`, exit 0, same 17 existing warnings. No dependencies or application backend files were changed in this execution segment. The backend single-query/TLS performance tests remain intentionally red pending implementation after the owner supplies the private Auth/API baseline; they are not waived or presented as passing. Live before/after API, provider replay rerun, actual browser processing/timings, and focused review remain pending. M1.1 is not commit-ready at this intermediate checkpoint.

### Backend continuation authorized — 2 December 2026

The owner reported the before probe completed successfully and explicitly authorized backend optimization, including dashboard queries/transaction overhead and safe HTTP transport reuse. This supersedes the earlier backend hold. The owner supplied the following sanitized summary (one cold and ten warm samples); complete output remains in the owner's terminal, so these are owner-reported measured results, not independently captured command exits. No baseline rerun was requested or performed for this continuation.

| Operation | First API sample ms | Warm median ms | Warm p95 ms |
|---|---:|---:|---:|
| Login | 7424.89 | 3330.15 | 7489.43 |
| Dashboard | 6649.39 | 7477.48 | 12480.68 |
| First /me | 4371.75 | 4748.39 | 9134.46 |
| Second /me | 4621.79 | 5209.79 | 10035.61 |
| Logout | 3973.23 | 4814.61 | 5425.60 |
| Revalidation | 4419.30 | 4813.38 | 8829.13 |

Additional owner evidence: Auth construction approximately 540–558 ms/request; dashboard eight SQL statements and three checkouts/sample; pool ping warm medians approximately 324–405 ms; cold physical DB connection 1880.16 ms. All sampled logouts denied retained access; guarded non-owner SMB-POS-TEST status PASS. In-process API timing excludes browser and browser-to-API network.

Updated requested warm API aims: login/logout <1500 ms, dashboard <2000 ms, revalidation <1000 ms where feasible. Original user-visible targets are separate; an API timing must not be called browser completion time.

**Concrete scope/design:** Add `app/services/report_service.py` and its existing `tests/m1/test_report_tenant_aggregates.py` to implementation scope under the owner's explicit dashboard authorization. Four existing dashboard aggregates become one statement containing independent aggregate subqueries, preserving all current tenant/date/status/Decimal semantics and preventing join multiplication. Membership uses one profile/business/role join with the same active-status and platform exception predicates. HTTPX `HTTPTransport` owns the shared socket pool only; fresh HTTP/Supabase clients own cookies, headers, storage and Auth state for every request. A non-owning transport adapter permits closing private clients without closing other requests' sockets. The process closes the pool at exit. Configured environment/system proxies retain HTTPX's own routing with private transports (TLS context still reused); no proxy bypass, certificate disablement, auth-result cache or session sharing. Existing installed public HTTPX/Supabase APIs were inspected. Tests include concurrent requests, cookie/token separation, pool lifecycle and proxy fallback.

No database engine/pool/isolation settings, migration, RLS policy or financial calculation changes are introduced. The revocation read remains before provider verification and membership remains after verified identity; these checks have independent short transactions, with no database transaction held during provider calls. Remaining checkout/ping/transaction overhead is measured rather than removed by bypassing these boundaries. No original application database access.

Dashboard regression established expected failure before implementation: `.\.venv\Scripts\python.exe -m unittest tests.m1.test_report_tenant_aggregates` under synthetic settings, exit 1: eight statements for two dashboards instead of two; semantic fixture test PASS. After backend changes, full synthetic M1 suite passed **28/28**, exit 0 (same discover command as above). Earlier actor/TLS performance regressions now pass. Added dashboard cases preserve fractional quantities, cancelled/out-of-range exclusion, empty results, other-tenant amounts and other-tenant stock movement exclusion.

### Owner after-probe and final performance assessment — 2 December 2026

The owner reported the guarded after probe passed with one cold and ten warm samples, and all sampled logouts denied retained access. The figures below are owner-reported sanitized in-process API timings; complete output and exact exit code remain in the owner's terminal. Browser rendering and browser-to-API latency were not measured. The login request sequence changed from two `/me` calls to one, so total user-visible login improvement is larger than the `/login` operation alone; do not add medians as if their samples were paired.

| Operation | Before warm median ms | After warm median ms | Improvement | After warm p95 ms | Requested warm aim |
|---|---:|---:|---:|---:|---|
| Login API | 3330.15 | 2253.13 | 32.3% | 3975.71 | <1500: **NOT MET** |
| Dashboard API | 7477.48 | 4953.68 | 33.8% | 8194.32 | <2000: **NOT MET** |
| First `/me` | 4748.39 | 3900.80 | 17.9% | 4354.33 | <1000: **NOT MET** |
| Logout API | 4814.61 | 4312.95 | 10.4% | 5208.79 | <1500: **NOT MET** |
| Revalidation API | 4813.38 | 3916.90 | 18.6% | 5046.98 | <1000: **NOT MET** |

Cold login rose from **7424.89** to **10078.49 ms**; the latter includes an expensive initial database acquisition. This is a real regression in the supplied one-sample cold comparison, with high network variability and no local browser timing. Auth client construction fell from approximately **540–558 ms** to **<1 ms**. Dashboard now makes three SQL round trips and three pool checkouts instead of eight round trips and three checkouts. Login makes one round trip/checkout. Revalidation and logout each make two round trips/checkouts. The separate read-only actor probe measured warm median **2261.90 → 1670.19 ms** across two different network windows; p95 changed **2906.76 → 3094.53 ms**, so tail latency has not improved consistently. Actor SQL statements fell from three to one; server EXPLAIN execution remained submillisecond, while network round trips and pool health checks remained hundreds of milliseconds.

**Remaining checkout assessment:** A protected read currently checks the durable revocation table before asking Supabase Auth, then reads active profile/business/role membership after the verified identity. These two database uses are separated by a provider network call. Combining them would hold a database connection and transaction open during that call, or move the revocation lookup after provider verification. Neither is a straightforward safe reduction within this focused task. Logout similarly checks durable revocation before provider sign-out and commits the token hash afterward; the write cannot be merged into the first transaction without holding it across provider I/O or claiming revocation before provider confirmation. Dashboard's third checkout is its authorized aggregate after auth; eliminating it requires passing an open request transaction through the endpoint and would still need clear ownership/RLS context, so it is deferred. A pool pre-ping or transaction rollback change needs measured stale-connection safety and M1.2 transaction-local RLS design; no such setting is changed here. No Auth-result cache, revocation TTL or longer revalidation interval was introduced.

The current Windows development client reaches a remote Supabase database over a high-latency path; this likely dominates the tiny server SQL execution times. It is an inference from measured round trips, not evidence that deployed users will meet targets. Plan a production-like benchmark with API, database and Supabase Auth in the same region under the real restricted runtime role, production build, TLS/proxy configuration and representative synthetic data. Capture cold and at least 30 warm samples, median/p95, pool checkout/ping, provider time, SQL calls, dashboard-data-ready and click-to-hidden/logout-confirmed browser timing; rerun revocation/tenant denial. Review connection pool and provider latency only if that benchmark still misses targets. Do not claim performance acceptance from this development test.

The required synthetic M1 suite was rerun after the owner result: `.\.venv\Scripts\python.exe -m unittest discover -s tests/m1 -p 'test_*.py'` with explicit synthetic localhost DB and synthetic.invalid Auth variables, exit 0, **28/28 PASS**. Guarded tenant and live provider replay results, final frontend gate and focused independent review are recorded separately when completed. Existing M1.2/TEN-03 stop-ship and migration fresh/upgrade evidence remain open. The branch is not yet ready for a commit or M1.1 COMPLETE decision.

Final focused checks this cycle: `.\.venv\Scripts\python.exe -m tests.m1.m1_guarded_integration`, exit 0, non-owner runtime resolved both synthetic fixture and browser actors at `a61b2c3d4e5f`; `.\.venv\Scripts\python.exe -m tests.m1.m1_direct_record_access`, exit 0, both own-tenant reads 200, cross-tenant direct/profile IDs 404 and search empty. Frontend `node node_modules/vitest/vitest.mjs run`, exit 0, 13/13; `node --experimental-strip-types --test tests/session-cache.test.mjs`, exit 0, 5/5 (existing module-format warning); `git -c core.safecrlf=false diff --check`, exit 0. Existing TypeScript/build/lint checks after the frontend edits are recorded above. These checks validate changed behavior and guarded tenant boundaries; they do not establish production latency or database RLS. No further speculative performance source edit was made after the owner's after probe.

Final review preparation: focused diff and regression evidence are ready for a fresh independent reviewer and owner spot-check. Live provider refresh replay was proven earlier before this transport change, but has **NOT RUN after** that change; the owner must rerun `tests.m1.m1_live_auth_replay` privately to verify retained access denial, revoked refresh denial and sibling-session survival with the pooled transport. The post-performance browser smoke and independent review also remain NOT RUN. No commit/stage/merge/deploy occurred. Commit readiness: **BLOCKED** pending those checks and owner acceptance; M1.2/TEN-03 remains a separate stop-ship release gate.

### Owner closeout evidence and pre-release deferral — 2 December 2026

**Final focused review update:** A fresh independent reviewer found an S1 false-success path when a revoked access cookie coexisted with a live refresh cookie. The approved-scope fix refreshes and verifies the same session before sign-out, rejects a mismatched refresh with 401, and records the new token revocation only after provider confirmation. Focused independent re-review APPROVED; synthetic M1 tests 30/30 PASS after correction. A revoked but unexpired access cookie currently fails closed on logout (401), a pre-release UX limitation without false success. Because this is a subsequent session-security source change, the earlier owner-reported live replay PASS remains historical evidence and a final-version private replay is required before marking the revised logout path live-verified. The new disposable CI job validates fresh and populated upgrade to `a61b2c3d4e5f` but is NOT RUN until authorized Git/CI execution. TEN-03's deliberately red CI gate remains separate.

**Final owner verification and Git authorization:** The owner reported the final live replay after the logout correction: `PASS: smb_pos_m0_runtime on guarded postgres; retained access denied, revoked refresh replay denied, sibling access and refresh retained.` This is owner-reported verification, with the exact command `.\.venv\Scripts\python.exe -m tests.m1.m1_live_auth_replay`; its terminal exit status was not observed by the agent. The owner authorized staging only the reviewed M1.1 manifest, committing/pushing the M1.1 development branch, and running required GitHub CI. No merge, deployment or original application DB access is authorized. The owner conditionally approved the prepared M1.2 FULL plan after successful M1.1 verification; TEN-03 remains open until database-level positive/negative RLS and context tests pass.

The owner completed a post-optimization functional browser smoke check and the private live Supabase replay test after the transport change. The exact owner-reported replay result was `PASS: smb_pos_m0_runtime on guarded postgres; retained access denied, revoked refresh replay denied, sibling access and refresh retained.` This supersedes the preceding NOT RUN statement for live replay. The test command's exit status was not independently observed, so the evidence is explicitly owner-reported. Browser functionality passed; the owner observed slow logout completion, prolonged blank “Verifying session...” display, and slow dashboard data loading. The owner accepts these only for continued development, not commercial release.

Track all three as **mandatory pre-release work**, proposed for the release hardening milestone after M1.2 tenant enforcement and before commercial release. Preserve the current user-visible targets (login 1–2 s, logout <1 s where infrastructure permits) and API aims (warm login/logout <1.5 s, dashboard <2 s, revalidation <1 s). Acceptance requires a production-like backend, PostgreSQL and Supabase Auth in the same region, representative synthetic data, production frontend build, at least 30 warm runs plus cold starts, median/p95 and request counts. Logout: click to server-confirmed revocation and cleared protected UI, median <1 s and p95 <1.5 s; retained access/refresh replay denied and sibling session retained. Verification screen: initial and focus revalidation to usable protected content, median <1 s and p95 <2 s, no blank screen lasting >2 s, no stale tenant data or extra workspace remount. Dashboard: data-ready after verified login/navigation, warm API median <2 s and p95 <3 s, UI data-ready median <3 s and p95 <4 s; tenant totals and Decimal values unchanged. Record limits if the same-region benchmark still misses; unmet targets remain FAIL, never PASS. No further optimization is authorized or performed in this closeout.

The final M1.1 commit manifest is prepared in `2026-12-02-m1-1-commit-manifest.md`. The current `.github/workflows/m0-ci.yml` has a deliberately red TEN-03 job, and its populated upgrade/restore runner is pinned to the previous M0 head `8f1e2d3c4b5a`; it does **not** validate fresh or populated upgrade of M1.1 revision `a61b2c3d4e5f`. No green CI run for the uncommitted M1.1 diff is available. These are outstanding verification gates, not waived by browser/replay success. A fresh independent reviewer of the latest performance and migration changes is also still required by REV-01. M1.1 source behavior is ready for that review; commit readiness and COMPLETE remain BLOCKED until review, M1.1 migration validation and applicable CI evidence are recorded. TEN-03 remains open and deliberately red for M1.2.
