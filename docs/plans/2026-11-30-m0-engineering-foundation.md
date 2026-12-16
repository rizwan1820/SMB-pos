# M0 Engineering Foundation — focused FULL plan

**Task:** M0 / D12 foundation; **date:** 30 November 2026 (Asia/Karachi); **branch:** `main`; **baseline HEAD:** `198a84635ce378bb89b25e4281ea0586732253a3`; **revision:** 2; **status:** M0.1 REVIEW, M0.2 baseline evidence accepted but acceptance incomplete, M0.3 IN_PROGRESS with local gates/workflow prepared, M0.4 partial backup evidence with restore pending. Document 06 v1.0/doc-r3 is the owner-accepted adaptable planning baseline. The owner authorized path-limited documentation staging checks for commit review; no commit or unapproved dependency installation is authorized.

## 1. Immediate objective and repository evidence

Make the retained FastAPI/Next.js application reproducibly testable against an isolated PostgreSQL database, with synthetic two-tenant data, safe baseline checks, CI/security checks and a proven fresh/upgrade/restore path. M0 measures actual development velocity; it does not implement M1 tenancy repairs, M2 posting changes or later business features.

The repository has `.venv/Scripts/python.exe`, `frontend/node_modules`, `frontend/package-lock.json`, `app/` routes/services/models and 20 Alembic revisions. `tests/` and `.github/` are absent. `pytest`, `ruff` and `mypy` are not installed in the inspected venv; `psql`, `pg_ctl` and `docker` were not found on the inspected PATH. Existing frontend lint/type commands were audit-run on 26 November; no M0 business, browser, PostgreSQL or CI result is established. `app/database/connection.py` requires `DATABASE_URL` and SSL, and `migrations/env.py` imports that engine; verify an isolated connection strategy before attempting migrations. The worktree has unrelated tracked changes and untracked AI/evaluation files; preserve all of them.

**Trace:** Master v2.3 `MPR-18.01–.03`, `MPR-19.01–.03`; accepted Document 05 v1.0/doc-r2; Document 06 v1.0/doc-r3 M0/0.1–0.4; audit S14/S15 and D12; root `AGENTS.md` TEN-03–05, SEC-04, DEP-01–03, WF-01–05, DB-01, TST-01–03, REV-01–03. No new functional feature ID is delivered in M0. Relevant UI references: N/A, infrastructure/test work only.

## 2. Scope and expected implementation files after separate approval

| Work | Expected paths and boundary |
|---|---|
| 0.1 Baseline | Read existing `AGENTS.md`, `PLANS.md`, `code_review.md`, `frontend/AGENTS.md`, `requirements.txt`, `frontend/package.json`, `frontend/package-lock.json`, `alembic.ini`, `migrations/`, `app/database/`, `docs/audit/` and the accepted architecture/roadmap. Record safe commands, versions, existing failures and Git status without changing source. |
| 0.2 Isolated DB | New `tests/conftest.py` and focused `tests/foundation/` fixtures/tests; optionally a minimal `app/database/connection.py` or `migrations/env.py` configuration change **only if** the chosen disposable DB cannot be used safely without it, and only within this approved plan. No new or edited Alembic revision; no production credentials/data. |
| 0.3 Checks/CI | Candidate `requirements-dev.txt` with verified pinned test/static tools; `frontend/package.json` and `frontend/package-lock.json` only if an approved browser runner is needed; `.github/workflows/m0-ci.yml` only if GitHub Actions is the approved CI host. Use a different exact CI path only after revising this plan. No existing dependency upgrades. |
| 0.4 Recovery | `tests/foundation/test_migrations.py`, `tests/foundation/test_tenant_isolation.py`, `tests/foundation/test_posting_baseline.py`, and a concise `docs/operations/m0-disposable-db.md` for isolated setup, fresh/upgrade/backup/restore/reset evidence. These tests characterize current behavior; expected legacy failures stay visible and do not become release PASS. |

Exclude M1/M2 repairs, schema design/new migrations, production or shared database access, deployment changes, business-policy selection, private reference files and AI smoke tests. Scope expansion requires a revised FULL plan. Reuse existing Alembic, SQLAlchemy sessions, frontend scripts and UI components; build one synthetic fixture and one PostgreSQL/browser harness for later milestones.

## 3. Decisions genuinely required for M0

| Decision | Recommended fast choice and evidence needed | When required |
|---|---|---|
| Disposable PostgreSQL target and roles | **Controlled M0 decision, 30 November 2026:** use a separate Supabase Cloud development/test project with synthetic data, distinct migration and non-owner runtime logins, and a fail-closed project/connection allowlist. The existing application's PostgreSQL is owner-reported as 17.6; verify the new project's major version and actual role privileges before use. Defer local PostgreSQL and Docker. See §9. | Before cloud provisioning, seeds, migrations or DB tests. Independent no-database M0 checks may continue. |
| Test/static/browser tools and dependency install | Approve a narrowly pinned dev-only tool set after publisher/license/transitive/script/compatibility inspection. Candidate: pytest for backend; a frontend browser runner selected against installed Next/React; a backend static checker and secret/dependency scanners. Reuse installed packages where adequate. Record exact package/version/registry before installation; no blanket package approval inferred. | Before adding or installing tools. Existing no-install checks can run after plan approval. |
| CI service and safe credentials | Select the repository CI host and approve a disposable DB strategy, required checks, least-privilege test secrets and redaction. If GitHub Actions is chosen, use the scoped workflow path above. | Before CI configuration or remote execution; local harness work can proceed first. |

No credit, costing, tax, fiscal, branch, UI or first-release deferral decision is required to start M0. Those remain gates for affected milestones. Owner approval of this plan is a separate prerequisite for M0 source edits and installs.

## 4. Design and safeguards

| Invariant | M0 control/evidence |
|---|---|
| TEN-03–05 / AUTH | Two synthetic tenants and users; exercise RLS with actual non-owner runtime role, transaction-local tenant context and pooled-connection reset. Record current failures without silently changing M1 behavior. |
| MON / INV / TXN | Characterize existing Decimal, stock and checkout/receipt/return rollback, concurrency and idempotency gaps with isolated fixtures; never claim target behavior PASS from a known legacy violation. No business posting implementation in M0. |
| DB-01 | Alembic only; inspect static graph, then fresh and upgrade paths solely on verified disposable databases. Capture schema/history/reconciliation and rollback or forward-recovery evidence; do not edit applied revisions. |
| SEC / DEP / AUD | Synthetic data and safe logs only. Verify dependency provenance and pinning before approval/install; scan without publishing secrets. No AI in posting paths or `test_llm.py` execution. |
| WF / TST / REV | Exact commands, exit codes, safe excerpts and baseline failures; independent fresh-session review and owner M0 acceptance. CI configuration is not proof that CI ran. |

## 5. Small implementation sequence and acceptance

1. **0.1 Baseline:** Inventory source, lockfiles, migration graph and available executables; run only approved no-install checks. Record failures and time spent. Acceptance `M0-AC-01`: reproducible command/evidence register, original Git changes preserved, no credential exposure.
2. **0.2 DB and fixtures:** Verify the approved database is disposable, set non-owner runtime and migration roles, create/reset synthetic two-tenant fixtures. Acceptance `M0-AC-02`: fresh isolation check, wrong-tenant denial and pooled-context test results under non-owner role; failures are reported rather than waived.
3. **0.3 Tests and CI:** Add approved minimal backend unit/integration/concurrency tests, frontend/browser smoke for tenant switch and checkout, static checks and scans; configure approved CI. Acceptance `M0-AC-03`: checks run locally and in CI with exact logs/exits; a failing critical legacy invariant is a visible blocker for later release, not a skipped test.
4. **0.4 Migration/recovery:** Test Alembic fresh and upgrade paths on disposable DB, backup, reset and restore; rehearse failure and cleanup. Acceptance `M0-AC-04`: same synthetic counts/references after restore, no write to shared/production target, documented recovery limits.
5. **Review/handover:** Independent reviewer inspects actual diff, reruns or witnesses critical database checks, and records PASS/FAIL/BLOCKED/NOT RUN. Owner alone accepts M0 completion. Measure actual engineering hours and re-baseline Document 06 estimates.

Before execution, record exact commands in the plan verification table. Candidate existing no-install commands: `node node_modules/eslint/bin/eslint.js .` and `node node_modules/typescript/bin/tsc --noEmit --incremental false` from `frontend/`; `.\.venv\Scripts\python.exe -m alembic heads` and `.\.venv\Scripts\python.exe -m alembic history` from root only after confirming import/environment behavior. Test/browser/scan commands depend on approved tools and must not be invented as current PASS evidence. `test_llm.py` is excluded because it may call an external API.

## 6. Verification and handover status at draft

| Check | Status / evidence |
|---|---|
| Repository inventory | Static inspection only: missing `tests/`, `.github/`, local pytest/ruff/mypy and PostgreSQL/Docker commands; existing venv, node_modules, lockfile and migrations found. |
| Documentation baseline allowlist | 63 existing distinct paths; 0 prohibited paths in the explicit list. 60 Markdown files and 290 local links checked, 0 missing links. Limited text scan found no obvious private-key, AWS, GitHub-token or `sk-` token pattern. Historical DOCX still needs human content review before staging. |
| Roadmap static validator | `.\.venv\Scripts\python.exe .local-only/pos-references/document-history/2026-11-30-document-06-before-doc-r3/validate_doc_r3.py` exit 0: 60 Master, 100 feature, 33 workflow, 261 audit IDs, 41 packages, 0 errors; static only. |
| Git staging check | `git diff --cached --name-only` exit 0 with empty output; nothing staged. `git diff --check` exit 0 for tracked files, with existing line-ending notices; it does not inspect untracked docs. |
| Backend/frontend business tests, RLS, concurrency, migrations, restore, browser, CI/scans | **NOT RUN** for this plan. Exact commands/exits are required during approved execution. |
| Independent implementation review | **NOT RUN**; fresh reviewer required before M0 completion. |
| Scope and approval | **DRAFT**; no implementation, install, DB write, staging, commit or deployment authorized by this document. |

## 7. Separate durable Git documentation-baseline proposal

The active documentation and rule files are presently untracked or modified. A path-limited baseline should be staged only after explicit owner authorization and a final privacy/link check. The exact proposed allowlist is below; it is **not staged**. `docs/references/**/README.md` are public textual indexes, not the private images or archives. The historical v2.2 DOCX is included because active docs link to it; it had no embedded media, email or phone-like strings in a limited local ZIP/XML scan, but a human must still inspect the artifact before staging. If the owner excludes it, revise the links in `docs/README.md` and the v2.2 locator first. The original Phase 1 PDF is already tracked and needs no new staging.

```text
.gitignore
README.md
AGENTS.md
PLANS.md
code_review.md
frontend/AGENTS.md
frontend/README.md
docs/README.md
docs/workflow-changelog.md
docs/workflow-consistency-review-2026-11-29.md
docs/documentation-corrections-d01-d05-2026-11-29.md
docs/architecture/Document_05_System_Architecture_v1.0.md
docs/requirements/Document_03_Master_Product_Requirements_v2.2.docx
docs/requirements/Document_03_Master_Product_Requirements_v2.2.md
docs/requirements/Document_03_Master_Product_Requirements_v2.3.md
docs/roadmap/Document_06_Implementation_Roadmap_v1.0.md
docs/roadmap/Document_06_Review_Resolution_2026-11-30.md
docs/audit/01_EXECUTIVE_SUMMARY.md
docs/audit/02_PHASE1_REQUIREMENTS_AUDIT.md
docs/audit/03_ERP_EXPANSION_GAP_ANALYSIS.md
docs/audit/04_DATABASE_AND_ARCHITECTURE_AUDIT.md
docs/audit/05_API_AND_FRONTEND_INVENTORY.md
docs/audit/06_SECURITY_AND_DATA_INTEGRITY_AUDIT.md
docs/audit/07_WORKFLOW_AND_TESTING_AUDIT.md
docs/audit/08_FEATURE_MATRIX.csv
docs/audit/09_IMPLEMENTATION_READINESS.md
docs/functional-specifications/Document_04A_Business_Configuration_v1.1.md
docs/functional-specifications/Document_04B_Products_and_Pricing_v1.1.md
docs/functional-specifications/Document_04C_Inventory_and_Stock_Management_v1.1.md
docs/functional-specifications/Document_04D_Financial_Transaction_Foundation_v1.1.md
docs/functional-specifications/Document_04E_Purchasing_and_Supplier_Accounts_v1.1.md
docs/functional-specifications/Document_04F_POS_and_Customer_Accounts_v1.1.md
docs/functional-specifications/Document_04G_Invoices_Returns_and_Refunds_v1.1.md
docs/functional-specifications/Document_04H_Payments_Expenses_and_Accounting_v1.1.md
docs/functional-specifications/Document_04I_Reporting_and_Notifications_v1.1.md
docs/functional-specifications/Document_04J_FBR_Integration_and_Operations_v1.1.md
docs/technical-specifications/TS-01_Business_Configuration_v1.0.md
docs/technical-specifications/TS-02_Products_and_Pricing_v1.0.md
docs/technical-specifications/TS-03_Inventory_and_Stock_Management_v1.0.md
docs/technical-specifications/TS-04_Financial_Transaction_Foundation_v1.0.md
docs/technical-specifications/TS-05_Purchasing_and_Supplier_Accounts_v1.0.md
docs/technical-specifications/TS-06_POS_and_Customer_Accounts_v1.0.md
docs/technical-specifications/TS-07_Invoices_Returns_and_Refunds_v1.0.md
docs/technical-specifications/TS-08_Payments_Expenses_and_Accounting_v1.0.md
docs/technical-specifications/TS-09_Reporting_and_Notifications_v1.0.md
docs/technical-specifications/TS-10_FBR_Integration_and_Operations_v1.0.md
docs/plans/2026-11-27-workflow-documentation-corrections.md
docs/plans/2026-11-29-commercial-workflow-update.md
docs/plans/2026-11-29-d01-d05-documentation-corrections.md
docs/plans/2026-11-29-system-architecture-reconciliation.md
docs/plans/2026-11-30-m0-engineering-foundation.md
docs/reference/README.md
docs/references/README.md
docs/references/module-01/README.md
docs/references/module-02/README.md
docs/references/module-03/README.md
docs/references/module-04/README.md
docs/references/module-05/README.md
docs/references/module-06/README.md
docs/references/module-07/README.md
docs/references/module-08/README.md
docs/references/module-09/README.md
docs/references/module-10/README.md
```

Exclude `requirements.txt`, `app/services/ai/`, `evals/`, `test_llm.py`, `.local-only/pos-references/`, `.env`, caches, generated files and any ZIP/unsanitized image. Do not use `git add .` or `git add docs/`. Approval to stage this allowlist and approval to commit it are separate from M0 implementation approval; inspect the staged diff and path list before any commit. No push/merge is proposed.

## 8. M0.1 execution record — 30 November 2026

**Owner-reported startup evidence:** The owner reports that the existing backend, Swagger UI, frontend, login and dashboard start and work manually. This is valuable operational observation, **not an agent-run test, tenant-isolation result or database-readiness PASS**. No production data or existing database was accessed during this M0.1 session.

**Measured agent time:** 06:37:21–06:47:17 UTC (11:37:21–11:47:17 Asia/Karachi), **9 minutes 56 seconds** of this M0.1 execution session through the staged-diff review checkpoint; the owner's earlier manual startup time is unknown and excluded. This is observed wall-clock effort, not the roadmap estimate or elapsed approval wait.

| Check / exact command | Exit / safe result | Status and limit |
|---|---|---|
| `.\.venv\Scripts\python.exe --version`; `node --version`; `npm --version` | 0 each: Python 3.13.2, Node v26.5.0, npm 9.8.1 | PASS for installed versions only. |
| `.\.venv\Scripts\python.exe -m pip check` | 0: `No broken requirements found.` | PASS for installed Python dependency metadata. |
| `pip list --format=json` versus `requirements.txt` exact pins | Initial PowerShell comparison was malformed (reported only one installed package, exit 1); corrected comparison exit 0: 61 declared pins, 62 installed packages, 0 missing/mismatched pins. | PASS after correction; first failure was check-script parsing, not a dependency failure. `requirements.txt` remains modified/uncommitted and was not staged. |
| `npm ls --depth=0` from `frontend/` | 0: declared Next 16.3.1, React 19.2.8, TypeScript 5.9.3, TanStack Query 5.102.2 present; seven extraneous installed transitive packages reported. | PASS for current installation resolution; extraneous packages are existing state, not silently removed. |
| `node node_modules/eslint/bin/eslint.js .` from `frontend/` | 0: 0 errors, 17 warnings (unused values, hook dependency and image warnings). | PASS with existing warnings; no fixes made. |
| `node node_modules/typescript/bin/tsc --noEmit --incremental false` from `frontend/` | 0, no output. | PASS static type check; no build/runtime claim. |
| Python `ast.parse` over `app/**/*.py` and `migrations/**/*.py` | 0: 88 Python files parsed. | PASS syntax-only check, no imports or DB access. |
| `.\.venv\Scripts\python.exe -m alembic heads`; `... -m alembic history` | 0 each: single head `8f1e2d3c4b5a`; 20 revisions listed. | PASS static migration graph; no `current` or `upgrade`, no existing DB contacted. |
| `Test-Path .env` and `git check-ignore -v .env .venv frontend/node_modules .local-only/pos-references` | 0: root `.env` exists and is ignored; venv, node_modules and private references ignored. | PASS environment hygiene check; `.env` content was not read. |
| `Get-Command docker,psql,pg_ctl`; Docker Desktop/PostgreSQL install-path checks | No command found; common Docker Desktop and PostgreSQL paths absent. | Historical M0.1 observation; local provisioning is now deferred under §9. No install attempted. |
| `npm config get registry` | 0: configured registry is `http://registry.npmjs.org`. | Existing configuration; verify/approve a trusted HTTPS registry before any dependency installation. No config change made. |
| Historical v2.2 DOCX archive/XML preflight | First inline command had PowerShell quoting errors; corrected read-only check exit 0: 37,483 text characters, 19 ZIP members, 0 embedded media/macros/external relationships/email/mobile/credential markers. | Limited structural/privacy preflight, not proof all content is public. |
| `git diff --cached --check` and staged-path comparison to §7 | 0: 63 staged paths exactly match 63-path allowlist, no extras/missing; staged whitespace check clean. | PASS staging scope. Staged diff: 63 documentation/rule files, 15,172 insertions, 15 deletions, including one historical DOCX; no application/dependency file staged. No commit. |

The initial `git add` attempt failed with `.git/index.lock` permission denied in the workspace sandbox (exit 128). The approved elevated retry succeeded, exit 0; no other paths were staged. A staged text-pattern scan found no obvious private-key, AWS, GitHub or `sk-` token marker; a no-match `git grep` exit 1 is expected. The staged historical DOCX still warrants human spot-check before commit. The owner's running-app observation and these static checks do not establish M0 completion or production readiness.

**Immediate M0.2 requirements:** owner creates a separate Supabase Cloud test project, confirms its PostgreSQL 17.x version and connection mode, and arranges distinct migration/non-owner runtime credentials and synthetic Auth users. Apply the fail-closed project guard before any write. The existing running database is excluded. Local PostgreSQL and Docker are deferred. Dependency/CI choices in §3 remain pending; no install or CI configuration occurred. M0.1 owner acceptance and a separate commit approval remain outstanding.

## 9. Controlled M0.2 Supabase Cloud decision — 30 November 2026

The owner supersedes the earlier native Windows PostgreSQL choice with a **separate Supabase Cloud development/test project**. The existing application project and database are excluded from all M0 tests. The owner reports that its PostgreSQL version is **17.6**; the new project's actual server version must be read and compared before migration. Defer local PostgreSQL and Docker until a test genuinely requires them. This changes M0 infrastructure only; accepted Documents 05 and 06 remain unchanged.

**Immediate owner setup actions (no cloud project or database command has been executed by this agent):**

1. Create a new Supabase project named clearly for disposable SMB-POS development/testing in the intended organization/region. Record its **project reference** and project URL, never its password or keys in chat/Git. Keep it separate from the running application project; do not copy customer/business data. Review the plan's cost/backup tier before creation.
2. In the new project's Dashboard, confirm `SHOW server_version;` returns PostgreSQL **17.x** (ideally 17.6) and record the full result without secrets. Confirm the new project reference differs from the existing project reference. Do not change the existing project. If the major differs, stop migration until compatibility is assessed.
3. In the new project's **Connect** dialog, identify its direct database endpoint and whether the laptop has IPv6 reachability. Use a direct connection for Alembic, `pg_dump` and restore where available; if IPv6 is unavailable, evaluate the **session pooler** endpoint for tests that support it. Do not use transaction pooling for session/transaction-context, lock, migration or backup assertions. Keep TLS enabled; the app currently uses `sslmode=require`. Verify the server certificate/CA strategy before claiming authenticated TLS.
4. Create distinct migration and non-owner runtime database logins **inside the new project only**, with separate strong credentials, no superuser, no `BYPASSRLS` and no shared application-project credentials. Verify their actual `rolsuper`, `rolbypassrls`, table ownership, grants and effective `current_user` through each connection. Grant runtime only the schema/table/sequence privileges required after migration; it must not own tenant tables. If the managed service restricts a required grant or role property, record the blocked acceptance test and resolve it before PASS.
5. Provide the new project **reference and URL only** for the connection allowlist, plus the selected test tier and whether direct IPv6 works. Store database passwords and Supabase Auth keys locally in ignored **test-only** configuration or an approved secret manager. Use synthetic Auth users and two synthetic businesses; disable external email/SMS or use safe test recipients. Do not put a service-role key in the frontend.
6. Before any Alembic, seed or test write, implement and exercise a fail-closed guard that compares the resolved project reference, host, database, login and a disposable-project marker with an explicit allowlist; reject the existing application's project and database. Verify `current_database()`, `current_user`, server address/port and server version on the actual connection. The repository's root `.env` belongs to the running app and must remain untouched. `migrations/env.py` imports the app engine, so test-only environment injection and this guard must be proven before the first `alembic current` or `upgrade`.

**Cloud acceptance allocation:** A fresh, empty project can exercise the existing Alembic chain, synthetic two-tenant fixtures, non-owner RLS/permission checks, rollback, pooled-context isolation, concurrent transactions, lock ordering and idempotency characterization. Record legacy failures as failures, not as M0 PASS. A separate disposable project or a verified reversible reset/restore procedure is needed to test an upgrade from an older revision without corrupting the fresh-test baseline. Use direct PostgreSQL connections for native dump/restore if available; verify a synthetic logical backup and restore **into a separate disposable target** with counts/references checked. Supabase-managed daily backups/PITR depend on plan tier and are not presumed. Never invoke a remote reset against the existing project.

**Explicitly unverified until infrastructure/evidence exists:** full fresh-plus-upgrade isolation if only one cloud project is available; logical restore if direct database access or a separate restore target is unavailable; managed PITR/physical-backup recovery if the chosen tier lacks it; deterministic network-partition/failover testing; and any requirement that depends on controlling server files, extensions or superuser settings denied by Supabase Cloud. These remain BLOCKED/NOT RUN, not waived. Local PostgreSQL or Docker may be reconsidered only for a demonstrated gap. Supabase Auth is available in the new project for isolated integration checks; direct SQLAlchemy connections still do not automatically populate `auth.uid()`, so trusted transaction-local tenant context must be tested explicitly.

Independent M0 work may continue now: no-install static checks already recorded in §8, review of the existing migration graph and tests/CI dependency provenance, and implementation of guards/fixtures after the applicable M0 source-edit and dependency approvals. No cloud provisioning, migration, data write, installation or application edit is authorized by this documentation decision alone.

**Independent static progress this session:** inspected `app/database/connection.py`, `migrations/env.py` and Supabase Auth call sites without reading `.env` or connecting to a database. The engine enforces `sslmode=require`; Alembic imports it, so a test-only environment override alone is insufficient protection without the project guard. A text search of all current Alembic revisions found no RLS policy, `auth.uid()`, `auth.users` or extension creation; real non-owner tenant isolation is therefore an unverified target invariant, not a baseline PASS. No source file or database was changed by this inspection.

## 10. M0.2 execution record — isolated Cloud project

**Owner-provided identity:** `SMB-POS-TEST`, reference `xpxgiwexmvjwgqamadnq`, URL `https://xpxgiwexmvjwgqamadnq.supabase.co`, PostgreSQL 17.12, Free plan; owner confirms separation from the existing project. This supersedes §9's setup-pending wording. Project identity/version are owner-reported until independently read from a verified test connection. PostgreSQL major 17 matches the owner-reported existing 17.6 major; patch versions differ.

**Implemented:** `.env.test` is ignored and contains no credentials yet; `.gitignore` explicitly excludes it. `app/database/m0_test_guard.py` pins the project reference, URL, database, role, port and TLS; a live check reads database/user/version/role privilege metadata before use. `migrations/env.py` now refuses online migration commands without `M0_TEST_MODE=1`, the private project confirmation, a matching migrator URL and a successful live guard check. `tests/foundation/m0_two_tenant_fixture.py` defines fixed, synthetic businesses, roles and profiles and checks Alembic head before atomic insertion; it has **not run**. The root `.env` was neither read nor edited. `tests/foundation/test_m0_guard.py` exercises offline rejection cases. These are M0 safety controls, not a claim that cloud connectivity or RLS has passed.

**Exact owner setup, confined to the new test project:**

1. In the `SMB-POS-TEST` Dashboard, copy the **Direct connection** endpoint if IPv6 works; otherwise copy the **Session pooler** endpoint. For custom roles, use `smb_pos_m0_migrator` and `smb_pos_m0_runtime` as the direct usernames, or `<role>.xpxgiwexmvjwgqamadnq` for session pooling. Port must be 5432; database must be `postgres`. Do not use transaction pooler port 6543.
2. In the **test project's** SQL Editor, create the roles without embedding passwords in saved SQL: `CREATE ROLE smb_pos_m0_migrator LOGIN NOINHERIT NOSUPERUSER NOCREATEDB NOCREATEROLE NOBYPASSRLS;` and the same statement for `smb_pos_m0_runtime`. Grant `CONNECT ON DATABASE postgres` to both. Grant `USAGE, CREATE ON SCHEMA public` to the migrator, and `USAGE ON SCHEMA public` to runtime. Set distinct strong role passwords using an approved password-safe Dashboard control if available, or an interactive `psql` `\password` session; do not paste password SQL into the Dashboard editor or chat. If no safe password-setting method is available, report this blocker before proceeding. Verify role flags and memberships; runtime must not own tables or inherit privileged roles.
3. Open the ignored `.env.test` **locally**. Set `M0_TEST_CONFIRM_PROJECT_REF=xpxgiwexmvjwgqamadnq`. Put the migrator URL in `M0_TEST_DATABASE_URL` and runtime URL in `M0_TEST_RUNTIME_DATABASE_URL`, replacing any placeholder password with the correctly URL-encoded distinct password. Keep `M0_TEST_PROJECT_REF` and `M0_TEST_PROJECT_URL` as supplied. Do not copy values from root `.env`; do not send either URL to chat. The file is ignored, but keep local file permissions restricted to the owner.
4. Tell the agent only that the file is configured and whether direct or session mode was selected. The next operation is `.\.venv\Scripts\python.exe -m app.database.m0_test_guard`, which prints role/mode/version without credentials. Only after both role checks pass may `M0_TEST_MODE=1` be set for `alembic current` and `alembic upgrade head`. Runtime table/sequence grants and synthetic fixtures follow migration, then wrong-tenant and RLS tests. The existing application project is never a target.

| Check / exact command | Result | Status |
|---|---|---|
| `.\.venv\Scripts\python.exe -m unittest discover -s tests/foundation -p test_m0_guard.py -v` | Exit 0; 3 offline guard tests passed. | PASS for URL/config rejection logic only. |
| `.\.venv\Scripts\python.exe -m alembic heads` | Exit 0; one head `8f1e2d3c4b5a`. | PASS static graph; no DB connection. |
| `.\.venv\Scripts\python.exe -m alembic current` without M0 test mode | Exit 1, `M0 migration requires explicit test mode`; no DB connection. | PASS fail-closed denial. |
| `.\.venv\Scripts\python.exe -m app.database.m0_test_guard` | Exit 1, `Test project confirmation missing`; no DB connection. | BLOCKED pending private test configuration and roles. |
| `Resolve-DnsName db.xpxgiwexmvjwgqamadnq.supabase.co` | Exit 0; one IPv6 address resolved. | PASS for DNS only. |
| `Test-NetConnection` to direct endpoint port 5432, including approved network retry | Command exit 0 but TCP result `False`; the hostname check also reported resolution failure. | FAIL for direct TCP reachability from this laptop; session pooler host/credentials are next. |
| `git check-ignore -v .env.test`; `git diff --check` | Exit 0 each; `.env.test` ignored; no whitespace errors. | PASS repository hygiene. |
| Direct/session connectivity, role privilege verification, migrations, synthetic fixtures, RLS, concurrency, backup/restore | Not executed; no credentials or role evidence available locally. | NOT RUN/BLOCKED pending steps above; Free tier managed PITR remains unavailable. |

**Owner setup update:** The owner reports that both roles and minimal schema/database grants were created in `SMB-POS-TEST`, their privilege flags matched the requested non-owner configuration, and separate passwords were set with interactive `psql`. The owner reports a successful TLS session-pooler connection with `current_database() = postgres`, `current_user = postgres`, and PostgreSQL 17.12. The agent independently verified `C:\Program Files\PostgreSQL\17\bin\psql.exe --version` exit 0 (`psql 17.12`) and TCP reachability of `aws-0-ap-southeast-2.pooler.supabase.com:5432` after an approved network retry (`True`). These owner-reported SQL results are not yet agent-verified role connections.

The ignored `.env.test` now contains the exact session-pooler URL templates for `smb_pos_m0_migrator.xpxgiwexmvjwgqamadnq` and `smb_pos_m0_runtime.xpxgiwexmvjwgqamadnq`, with `CHANGE_ME_` placeholders. The guard rejects those placeholders before network access: `.\.venv\Scripts\python.exe -m app.database.m0_test_guard` exit 1, `BLOCKED: Missing test password`. The owner must enter distinct URL-encoded passwords locally; no secret is requested in chat. After that, verify both guarded role connections before any migration or fixture write.

**Connection attempt after owner-reported configuration:** `.\.venv\Scripts\python.exe -m app.database.m0_test_guard` again exited 1 with `BLOCKED: Missing test password`. A metadata-only inspection of the exact repository file found that both URL values still contain `CHANGE_ME_` placeholders; no URL or password was printed, and no network/database connection occurred. The owner was asked to correct `C:\Users\rizwan\Desktop\SMB-POS\.env.test`. Offline guard tests reran (exit 0, 3/3), static Alembic head check reran (exit 0, `8f1e2d3c4b5a`), and `git diff --check` passed. Migration, fixture and live role/RLS checks remain NOT RUN pending the corrected private file.

**Guarded cloud execution after the owner saved the file:** Both roles passed `.\.venv\Scripts\python.exe -m app.database.m0_test_guard` (exit 0, session pooler, PostgreSQL 17.12, database `postgres`); the guard checked effective role, non-superuser and non-`BYPASSRLS` flags. A normal sandbox attempt could not connect; the approved network retry succeeded without exposing credentials. `.\.venv\Scripts\python.exe -m tests.foundation.m0_db_preflight` exited 0: no application tables, migrator had schema CREATE and runtime did not. Guarded `alembic current` exited 0 with no revision. These are live read-only checks against the pinned test project, not evidence of tenant isolation.

**Migration failure and recovery evidence:** With `M0_TEST_MODE=1`, guarded `.\.venv\Scripts\python.exe -m alembic upgrade head` entered the existing chain and failed (exit 1) while creating `ix_stock_receipts_business_receipt_date`: the session-pooler server closed the connection unexpectedly. No secret appeared in the recorded output. No retry was made. A fresh guarded `alembic current` exited 0 with no revision; a fresh preflight exited 0 with no application tables and correct role privileges. Read-only diagnostics showed `statement_timeout=2min`, `idle_in_transaction_session_timeout=0`, `transaction_timeout=0`, and zero inspected application tables. The cause of the disconnect is not proven; Supabase recommends direct connections for migrations, while this laptop's direct IPv6 path was unreachable. Synthetic fixtures, RLS, concurrency and restore remain **NOT RUN**. M0.2 is **BLOCKED** on a safe migration connection/transaction strategy; do not claim schema or tenant-isolation PASS.

**Proposed narrow recovery for owner approval:** On the same verified disposable project, invoke one existing Alembic revision per new process/session (`alembic upgrade +1`), stopping on the first error and reading `alembic current` before any further action. This shortens each pooler session and commits only completed revisions; it makes a partially migrated disposable schema possible, so the script must resume from the recorded revision and never reset automatically. No migration files, data, accepted architecture or roadmap change. A direct connection from a verified IPv6-capable network is the alternative preferred by Supabase for migrations. Because the one-shot baseline migration failed, WF-03 and PLANS.md require owner approval of this recovery choice before another write attempt.

**Approved recovery and M0.2 results:** The owner explicitly approved separate guarded sessions per existing revision. The agent reconfirmed both roles on `SMB-POS-TEST` (PostgreSQL 17.12, database `postgres`, non-superuser/non-`BYPASSRLS`) and the empty schema/role boundary. `tests/foundation/m0_stepwise_migrate.py` then invoked each of the 20 unchanged Alembic revisions in its own process. Exit 0: all 20 recorded revisions matched, and the expected table/column/index/foreign-key additions extracted from each revision were found after each step; final head `8f1e2d3c4b5a`. The stock-receipt revision that failed in the one-shot attempt passed with 12 checked schema objects. No migration file was altered. This proves a fresh migration path on the isolated test project; an upgrade from populated earlier revision remains NOT RUN.

`tests/foundation/m0_schema_audit.py` exit 0: 20 application tables at head, all migrator-owned, **0/20 RLS-enabled**, initially **0/20 runtime SELECT grants**. A guarded grant assigned runtime **SELECT only** on those exact 20 application tables, excluding `alembic_version` and all write/schema privileges. The repeat audit exited 0 with **20/20 runtime SELECT grants** and still **0/20 RLS-enabled**. `tests/foundation/m0_two_tenant_fixture.py` exit 0: two fixed synthetic PKR businesses, roles and profiles inserted in one transaction. `tests/foundation/m0_two_tenant_checks.py` exit 1: fixture counts/currency and runtime privilege boundary PASS, but **TEN-03 FAIL** because non-owner runtime could read both tenant rows; no RLS policy exists in the current migrations. This is an existing S1 tenant-isolation defect for M1, not an M0 permission-test PASS or a reason to add unapproved product RLS in M0.

`tests/foundation/m0_transaction_checks.py` exit 0: synthetic insert rollback left no row; concurrent row-lock probe returned SQLSTATE `55P03` and released its holder; a transaction-local synthetic marker did not leak across one reused pool connection. These are PostgreSQL harness checks, not proof of application posting/tenant-context correctness. Supabase Auth integration, actual app RLS/tenant context, populated upgrade, logical backup/restore and Free-tier PITR are NOT RUN/BLOCKED by their affected milestones. The existing application database was never addressed by these commands; private `.env.test` remains ignored, and no secret was printed or staged.

## 11. Owner-limited M0.2 acceptance and M0.3 quality gate

The owner accepted the reported M0.2 migration, fixture, rollback and lock results **as baseline evidence only**. M0.2 is not fully accepted: `M0-AC-02` wrong-tenant denial fails. TEN-03 is a confirmed **S1 stop-ship defect**: no current application table has RLS and the non-owner runtime can read both synthetic tenants. Do not waive this failure or use the M0 synthetic transaction-local marker as proof of application tenant-context propagation. RLS policy design, trusted transaction-local tenant context, full non-owner runtime DML grants and positive/negative tenant acceptance tests belong to M1 under accepted Documents 05/06. `tests/foundation/m0_two_tenant_checks.py` is the repeatable no-context/wrong-ID regression: exit 1 until the runtime is denied both tenant rows. M1 must also add tests with an authenticated tenant A context, denied tenant B IDs and pooled-context reset; this M0 regression alone cannot establish TEN-03 PASS.

M0.4 still requires a populated older-revision upgrade rehearsal, isolated logical backup/restore and reconciliation; Free-tier managed PITR is unavailable. These are NOT RUN, not waived. No local PostgreSQL or Docker is introduced by this status.

**M0.3 no-install work:** `tests/foundation/run_m0_static_checks.ps1` reuses the installed Python venv and frontend Node modules. Exact command `& .\tests\foundation\run_m0_static_checks.ps1` exited 0: `pip check` reported no broken requirements; three guard unit tests passed; 98 Python files parsed; frontend ESLint exited 0 with 0 errors/17 existing warnings; TypeScript `tsc --noEmit --incremental false` exited 0; the gate reported PASS. This is static/local evidence only. The separate guarded tenant regression was rerun and exited **1** as expected: fixture and read-grant checks passed, but `RLS=False`, two no-context tenant rows visible, and a cross-tenant ID visible. Existing frontend warnings were not silently fixed. `npm run build` was NOT RUN: its `next/font/google` import may require external font retrieval and build output is a separate check. Browser runner, backend lint/type tool, secret/dependency scanner and CI runner are not installed/configured; no PASS is claimed for them.

The Git remote is GitHub, making GitHub Actions a practical CI host, but the owner has not selected/approved the host, external setup actions or clean-runner dependency installation (`npm ci` and pinned Python install). No `.github/workflows/` file was created or CI run. The existing `requirements.txt` is modified outside this M0 task and remains unstaged; the workflow must use the reviewed committed dependency baseline. A focused approval of CI host/actions/install commands and any new browser/static/scanner dependencies is required before configuring or running those portions of M0.3.

## 12. M0.3 CI implementation and partial M0.4 backup evidence

The owner approved GitHub Actions, clean-runner installs from existing pinned Python requirements and the frontend lockfile, and official actions pinned to immutable SHAs. `.github/workflows/m0-ci.yml` now has backend, frontend and explicit red TEN-03 stop-ship jobs. It uses `contents: read`, checkout with `persist-credentials: false`, no secrets or database URLs, and pinned official release commits: checkout `3d3c42e5aac5ba805825da76410c181273ba90b1`, setup-python `6d4fd22b20465ccc0f7354476588e8df7c9ca0e0`, setup-node `949feb2413d6458794dcd2491c4babbbce0c15c1`. The workflow installs the existing requirements and lockfile, runs `pip check`, offline guard tests, Python syntax/Alembic static checks, frontend lint/types and build. TEN-03 remains a failing separate CI job until M1 adds guarded runtime denial evidence. No CI job contacts a database, and no CI execution is claimed before authorized Git commit/push.

**Local verification:** the first `NEXT_PUBLIC_API_URL=http://127.0.0.1:0; npm run build` failed (exit 1) because sandboxed network access could not fetch Geist/Geist Mono from Google Fonts. The approved network retry exited 0: Next 16.3.1 compiled, TypeScript finished and 19 pages generated; the API URL stayed on unreachable loopback. `npm run lint` exited 0 with 0 errors and 17 existing warnings. The generated `.next/` is ignored. YAML parsed successfully with three jobs, four full 40-character official action SHAs and `contents: read`; `git diff --check` exited 0. `requirements.txt` has 61 exact pins in the present worktree, while HEAD has an older pinned set; the user-modified file is not staged. `pip install --dry-run --no-index -r requirements.txt` exited 0 with all 61 requirements already satisfied locally. The frontend lockfile has one existing install-script package (`unrs-resolver` 1.12.2, MIT, `postinstall.js` calling `napi-postinstall`); no new package was introduced. **CI NOT RUN**; clean-runner installation and build remain unverified until the workflow is committed and run. Browser runner and scanners require separate dependency approval.

**M0.4 partial:** `tests/foundation/m0_backup.py` verified the guarded test project at PostgreSQL 17.12 and Alembic head, exactly 20 application tables plus `alembic_version`, and only the six synthetic business/role/profile rows before using PostgreSQL 17 `pg_dump` against `public`. Exit 0: an ignored 51,543-byte custom-format archive was created under `tests/foundation/.m0-backups/`, and `pg_restore --list` found synthetic business table data. No restore was run; no separate disposable restore target exists yet. The archive is local-only and ignored, not a durable off-site backup or recovery PASS. Populated upgrade rehearsal and restore/reconciliation remain M0.4 gates. No production or existing application database was contacted.

## 13. Controlled M0.4 runner recovery decision — 1 December 2026

Supabase's two-project Free limit blocks a third project. The owner will not upgrade, pause or delete either existing project. The earlier third-project recovery proposal is superseded. Keep both Supabase projects untouched. Use a fresh **PostgreSQL 17 service container on a GitHub-hosted Ubuntu runner** for the M0.4 rehearsal, separate from the existing Windows static-check jobs. Pin the PostgreSQL image by immutable digest after verifying its publisher and PostgreSQL 17 version. Do not pass `.env`, `.env.test`, Supabase URLs, passwords or keys to this job. Give the job read-only repository permission; use temporary trust authentication only within the loopback-bound disposable service and do not claim password-authentication coverage. GitHub-hosted service containers require Linux and are destroyed with the job; they do not require Docker Desktop on the laptop.

**Disposable-target gate before any write:** use two fixed allowlisted names in a fresh runner-only service (`m0_upgrade`, `m0_restore`) and separate migration/runtime roles; bind PostgreSQL to the runner loopback only; require an explicit `M0_RUNNER_TEST_MODE=1` marker and an exact loopback host/port/database/role allowlist; check `current_database()`, `current_user`, server version, non-`BYPASSRLS` runtime privilege, empty expected schema and zero Supabase host strings. Reject external hosts and all existing project references. Keep this runner guard separate from the pinned Supabase guard; never relax the latter. No migration, seed, reset or restore may run before the live identity check. Use synthetic data only and stop on any state mismatch.

**Rehearsal order:** (1) install from the existing pinned Python requirements and use runner-provided PostgreSQL 17 client tools or an explicitly approved pinned client; (2) apply an initial subset of the unchanged Alembic revisions to the guarded empty runner DB; (3) insert only schema-valid synthetic records, record counts/references and revision; (4) apply remaining revisions one per guarded session, checking recorded revision and schema after each; (5) create a runner-local `pg_dump --format=custom --no-owner --no-acl` archive, restore it into a second freshly created guarded runner database, and reconcile revision, table inventory, row counts, key references and roles. Do not upload the dump as a public artifact or commit it. Stop on migration/restore failure and preserve safe logs without credentials.

**Existing archive compatibility:** the ignored local archive is 51,543 bytes, custom format, dump version 1.16-0, 131 TOC entries, created by `pg_dump` 17.12 from PostgreSQL 17.12; local PostgreSQL 17.12 `pg_restore --list` exited 0 on 1 December. This proves archive readability locally, **not** successful restoration of those exact bytes on the runner. A runner-generated archive tests the same PostgreSQL 17 custom-format path and synthetic schema. To claim exact-archive restore, approve a private, integrity-checked one-time transfer to the runner without staging the archive or exposing it in logs; otherwise mark that narrower check NOT RUN. PostgreSQL 17 minor-version differences and extension availability must be recorded, not assumed equivalent to Supabase 17.12.

**Cloud-specific limits:** standard PostgreSQL does not verify Supabase managed backups/PITR, platform restore permissions, pooler disconnect/recovery behavior, Supabase Auth propagation, cloud RLS runtime grants, or managed service operational recovery. These remain separate Supabase-specific or policy gates; a runner PASS cannot close them. TEN-03 remains confirmed S1 failing until M1 RLS and trusted tenant context are verified under the actual non-owner role. M0.2 remains baseline evidence, not full acceptance.

**Approval before CI source edits or execution:** approve adding a PostgreSQL 17 container image pinned by digest to a separate M0.4 job, and any PostgreSQL client installation if the runner's installed client is not compatible. No new application dependency is proposed. The repository is public, so standard GitHub-hosted runner compute is currently free under GitHub's published policy; confirm account billing settings and any image-pull/storage limits before execution. No cost-bearing runner or artifact storage is authorized by this paragraph. Keep the existing CI stop-ship job red and independent of the M0.4 rehearsal.

## 14. M0.4 runner implementation record — 1 December 2026

The owner approved the disposable PostgreSQL 17 GitHub Actions rehearsal, two runner-only databases, existing approved dependency installation and synthetic writes, with separate approval required before commit/push. The implementation is confined to `.github/workflows/m0-ci.yml`, `migrations/env.py`, `app/database/m0_runner_guard.py`, `tests/foundation/m0_runner_recovery.py`, `tests/foundation/test_m0_guard.py` and this record. The official PostgreSQL 17.12 Linux/amd64 image is pinned to `sha256:e711be2c7ff64c9eb8883fc87571621be6caa2f943d825a49e5d20ac5b0221d7`. The service maps only runner loopback port 55432 and uses temporary trust authentication within the isolated job; it does not verify password authentication. No Supabase variables or real credentials enter the job. PostgreSQL client backup/restore tools come from the pinned service image, so no additional client package is installed. Live guard checks precede role/database creation, migration and restore. The older populated revision is `4e7a9c2b1f6d` (17/20), which already has `businesses.currency`; three unchanged revisions then run to head. The second temporary database receives a runner-created custom archive. The existing ignored Supabase synthetic archive is neither transferred nor uploaded.

**Local verification before commit:** `.\.venv\Scripts\python.exe -m unittest discover -s tests/foundation -p test_m0_guard.py -v` exit 0, 4/4 tests including runner target rejection. `& .\tests\foundation\run_m0_static_checks.ps1` exit 0: pip metadata clean, 4/4 guard tests, 101 Python files parsed, frontend ESLint 0 errors/17 existing warnings, TypeScript passed. Python AST parsing of the four changed/new Python files separately exited 0. PyYAML BaseLoader parsed four workflow jobs and the pinned PostgreSQL service/loopback mapping, exit 0. `git diff --check` exit 0. `pg_restore --list` on the existing ignored 17.12 archive exited 0 earlier, but exact-archive restore is NOT RUN. The GitHub runner job, populated upgrade and restore are **NOT RUN until the reviewed changes are committed and pushed with separate owner approval**. Local Docker/actionlint are absent; no Supabase database was accessed during implementation. TEN-03 remains a separate failing CI job and S1 stop-ship requirement. A runner PASS will not establish Supabase managed recovery, pooler or Auth behavior.

**First CI execution after approved commit `752c4f7`:** run `46583338016` started the pinned PostgreSQL 17.12 service successfully, but the recovery job failed in `actions/setup-python` before dependency installation or database writes: Python `3.13.2` was unavailable for the selected Ubuntu 26.04 image. The populated upgrade and restore remained NOT RUN. The workflow-only correction changes this job to the supported Python `3.13` release line; the Windows backend job keeps its already verified `3.13.2`. Re-run evidence follows after CI execution. TEN-03 remained visibly failing.

**Second CI execution at `dc865ff`:** run `46583589030` selected Python 3.13.18 and installed the existing pinned requirements. The pinned PostgreSQL 17.12 service and bootstrap identity/empty-state check passed. The first migration/runtime role connection verification failed with a deliberately generic guard message before any Alembic revision or fixture write; populated upgrade and restore remain NOT RUN. A narrow diagnostic change now reports only exception type and SQLSTATE (if present), never a URL/password, to locate the failure in the next run. TEN-03 remains red. No Supabase connection was attempted.

**Third CI execution at `5e272ab`:** run `46584183416` passed the pinned service bootstrap check again; role identity verification failed with `ValueError` before migration or fixture writes. PostgreSQL's `inet` text can include a CIDR suffix, while Python `ip_address()` accepts only a bare address. The runner guard now strips an optional prefix before validating the private server address; it still fails closed on a missing or non-private address. This is an inference from the exception type, not yet a demonstrated root cause; the next CI run must confirm it. TEN-03 remains red.

## 15. Final M0 evidence for owner review — 1 December 2026

Commit `585a579` / GitHub Actions run `46584489884`: `python -m tests.foundation.m0_runner_recovery` exited **0** on the Ubuntu runner. Safe job output: `PASS bootstrap` (digest-pinned loopback PostgreSQL 17.12, empty target), `PASS roles` (two isolated databases and non-owner runtime checks), `PASS older revision` (two synthetic tenants, roles and profiles at `4e7a9c2b1f6d`), three separate `PASS upgrade` lines (`6b9d2f4a8c1e`, `7c3a1d9e5b2f`, `8f1e2d3c4b5a`), `PASS populated upgrade` (head schema and tenant relationships preserved), and `PASS restore` (second database at head with expected table inventory, row counts and references). The pinned service container was removed at job completion. Backend job **PASS** (clean pinned install, pip check, 4 guard tests, Python parse, Alembic graph); frontend job **PASS** (npm ci, lint with existing warnings, Next typegen, TypeScript and build). `tenant-isolation-stop-ship` **FAIL as designed**; overall workflow remains red. Neither Supabase project was contacted by the runner job.

**Acceptance boundary:** M0.4 standard-PostgreSQL populated upgrade and runner-local logical backup/restore rehearsal are PASS. The exact ignored Supabase-origin synthetic archive was not transferred/restored; Supabase managed backup/PITR, pooler failure recovery and Auth behavior remain NOT RUN or unavailable on the Free tier. M0.2 remains baseline evidence, not full tenant acceptance: TEN-03 is confirmed S1, with non-owner cross-tenant reads on the existing schema. M0.3 backend/frontend mechanical CI passes, but browser integration, vulnerability package triage and approved secret/dependency scanning are not established. M0 is ready to supply an engineering baseline for M1 planning; it is **not fully accepted, merge-ready or commercially releasable**. Only the owner can mark it COMPLETE. Existing unrelated worktree changes remain outside the M0 commits.
