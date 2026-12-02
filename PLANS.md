# PLANS.md — Task planning v2.0

AGENTS.md owns engineering rules. This file is a template, not task history.
Create one plan per task at `docs/plans/YYYY-MM-DD-task-name.md`; retain completed plans there.

Read-only inspections and reviews do not require persisted plans unless explicitly requested. Report scope, evidence, limitations and findings in the response. This exception does not authorize edits, installs, migrations or implementation; a subsequent change task follows the LITE/FULL rules below.

## Choose a tier (WF-02)
FULL: schema/migrations, auth/session/permissions, any changed tenant query/join/report/export/job, money/tax/pricing/discount/refund/credit, inventory, idempotency, numbering, audit, dependencies, offline, sensitive security or cross-module work. If unsure, FULL.
LITE: authorized non-sensitive UI, documentation or isolated presentation/refactor work without sensitive behavior changes. CRUD is not automatically LITE.

FULL: inspect and draft plan only; stop before application edits, installs or migrations. Owner must explicitly approve the specific plan/revision. LITE: proceed within authorized scope. Both obey WF-03 stop conditions. Scope expansion requires revised approval.
Status: DRAFT → APPROVED → IN_PROGRESS → REVIEW → COMPLETE; BLOCKED from any state. Only owner grants APPROVED/COMPLETE (LITE may enter IN_PROGRESS directly under task authorization). Record approval evidence. No approval by silence.

Severity: S1 stop-ship (blocks merge/release); S2 fix before release; S3 approved follow-up. Verification: PASS/FAIL/BLOCKED/NOT RUN/N/A. PASS requires command, exit status, safe output excerpt/test result; explain other statuses. Static inspection cannot prove runtime guarantees.

## LITE template
- Task / date / branch / baseline commit / status:
- Objective and acceptance criteria:
- Scope and exclusions:
- Expected files:
- Steps:
- Module ID / Master requirement IDs / functional and technical spec paths, versions and approval evidence (or justified N/A):
- Relevant screenshot/index paths or original design; reuse, dependencies, approved/pending decisions and UI states (see shared planning fields below):
- Feature traceability / acceptance mapping / required documentation changes:
- Relevant AGENTS.md IDs:
- Verification evidence (command, exit status, output, status):
- Review result / changed files / remaining risks / owner acceptance:

## FULL template
### Metadata
Task ID, title, date, owner, branch, baseline commit, plan revision, status, approval reference, optional requirement/audit IDs.

### 1. Objective and baseline
Problem, business value, existing behavior, evidence (file:line), reusable modules, baseline tests and risks. Record dirty worktree without exposing secrets.

### 2. Scope and expected files
In scope, exclusions, exact expected paths, API/UI/data changes. Stop before expanding approved scope; explain any additional files in handover.

### 2a. Requirements, references and design
Complete the shared planning fields and feature traceability table below for each applicable feature; link exact source sections and versions. Missing sensitive requirements block implementation.

### 3. Decisions
| Decision | Options | Recommendation / impact | Owner approval |
|---|---|---|---|
| | | | Pending |

### 4. Implementation design and invariants
| Rule family | Exact IDs | Proposed control / evidence | Status or N/A reason |
|---|---|---|---|
| TEN/AUTH | | | |
| MON/INV/TXN/PAY | | | |
| AUD/OFF/AI/FISC | | | |
| SEC/DEP/DB | | | |
| TST/WF/REV/DOC | | | |
Describe task-specific tenant context, permission/approval, audit, transaction boundaries, locking, idempotency, precision and history preservation. Link approved specs; missing sensitive specs block implementation.

### 5. Dependencies and environments
List package/version/purpose/registry/publisher/license/maintenance/compatibility/scripts/transitives and approval before install. Identify disposable DB and synthetic fixtures without credentials. No production changes.

### 6. Migration, deployment and recovery
Revision, constraints/RLS, backfill, compatibility, fresh/upgrade validation, backup, forward recovery and code rollback/feature flag. Define observability and alerts without PII. Production deployment requires separate approval.

### 7. Acceptance criteria
| ID | Given | When | Then | Test / evidence |
|---|---|---|---|---|
| AC-01 | | | | |
Include applicable failure/abuse cases: cross-tenant access, permission denial, concurrent operations, double-submit, network drop, callback replay, rollback. Use failing tests first for testable business changes; explain exceptions.

### 8. Implementation steps
- [ ] Inspect baseline and relevant rules.
- [ ] Resolve decisions and obtain approval.
- [ ] Add regression/acceptance tests.
- [ ] Implement approved small changes.
- [ ] Verify migrations and business invariants on isolated data.
- [ ] Run applicable tests, lint, types, build and scans.
- [ ] Independent review using code_review.md; resolve findings.
- [ ] Update relevant documentation and handover.

### 9. Verification
| Check | Exact command / test | Exit status | Safe output excerpt | Status / reason |
|---|---|---|---|---|
| Baseline | | | | NOT RUN |
| Business tests | | | | NOT RUN |
| RLS/permissions | | | | NOT RUN |
| Concurrency/retry | | | | NOT RUN |
| Migration | | | | NOT RUN |
| Lint/types/build | | | | NOT RUN |
| Security scans | | | | NOT RUN |
| Independent review | | | | NOT RUN |
Human re-runs or witnesses critical checks; record evidence. Never use real customer data or external AI smoke script as business test.

### 10. Progress and handover
Date, completed steps, blockers, revised approvals. Final: actual files changed, acceptance results, verification table reference, unverified behavior, dependencies, migration status, risks/severity, recovery path, next task, independent reviewer and owner acceptance. Only owner marks COMPLETE.

## Shared planning fields (LITE and FULL)

- Performance acceptance (owner direction, 2 December 2026): specify applicable user-visible latency targets, request/query counts, representative environment and before/after measurement method alongside functional/security acceptance; record measured results and remaining infrastructure limits, or explain N/A.
Use for applicable tasks; mark N/A with a reason for documentation-only or non-UI work. These fields do not change tier selection or approval gates.

- Module ID, stable feature IDs and Master requirement IDs; functional specification path/version/section and technical specification path/version/section. Record exact approval evidence separately from draft/proposed text.
- Applicable approved architecture and roadmap decisions; existing functionality, design tokens, shared components and authoritative services to reuse; cross-module dependencies and posting owner.
- Screenshot and index paths (archive/member if not materialized), availability and sanitization status; do not expose sensitive image content in the plan. Missing references are a gap, not permission to drop requirements.
- Approved versus pending decisions, dependencies and release scope; no silent selection between conflicting documents. Material new design/business decisions need owner approval before implementation.
- Proposed UI layout, fields, actions, navigation and interaction flow; for features without screenshots describe an original design consistent with existing patterns and its approval evidence.
- Loading, empty, validation, error, success and permission-denied states; keyboard/scanner, responsive and accessibility behavior where relevant. Ambiguous posting outcomes follow TXN-04.
- Acceptance mapping for normal, failure and applicable security/concurrency cases; required documentation revisions and affected IDs. Do not silently revise requirements to match code.

| Feature ID | Requirement source | Technical design | Reference or original design | Implementation scope | Acceptance test | Status |
|---|---|---|---|---|---|---|
| Stable ID | MPR ID + functional path/version/section + approval | Technical path/version/section + shared decision | Screenshot/index path or original design approval | Reuse, dependency, included/deferred with approval | Test ID + normal/failure evidence | Draft/approved/blocked; execution status separately |

The row above is template guidance, not an authorized feature. Preserve approved in-scope features; record explicit owner decisions for deferrals. Never create a future implementation task from a reference alone.
