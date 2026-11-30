# Workflow changelog — v2.0

Source: ai-workflow-file-suggestions.md; previous in-chat v1 draft; POS audit dated 2026-11-26. No product scope or application changes. 39 labeled suggestions (9 X, 13 B, 8 C, 9 D).

| Suggestion ID | Decision | Reason |
|---|---|---|
| X1 | Accepted | Permanent family IDs; mapping below |
| X2 | Accepted | Shared S1/S2/S3 scale |
| X3 | Accepted | Evidence required for PASS |
| X4 | Adapted | Independent review before merge; human critical spot-check |
| X5 | Adapted | Stop for critical/task-blocking defects; record unrelated debt |
| X6 | Accepted | LITE/FULL gates |
| X7 | Accepted | AGENTS owns rules; plans/reviews reference IDs |
| X8 | Accepted | Individual plans under docs/plans |
| X9 | Adapted | CI target; absent CI never claimed enforced |
| B1 | Accepted | Critical block first |
| B2 | Adapted | Trusted repo instructions distinguished from untrusted data; preserve user work |
| B3 | Accepted | Evidence-based handover |
| B4 | Adapted | Physically reconcile nested conflicts; do not assume precedence |
| B5 | Accepted | Pending specs block affected sensitive work |
| B6 | Adapted | Explicit approval of plan revision; LITE authorized task proceeds |
| B7 | Adapted | Serious first or repeated mistake; prefer tests/constraints |
| B8 | Adapted | Concise root and pending markers; no unverified loader limit |
| B9 | Adapted | Audit-backed commands and placeholders for unknowns |
| B10 | Adapted | Recommended settings only; actual configuration pending |
| B11 | Adapted | Authorized price inputs allowed; checkout totals server-owned |
| B12 | Accepted | Target invariants not precedent |
| B13 | Accepted | Condensed coverage with review pointers |
| C1 | Accepted | Sensitive CRUD included in FULL |
| C2 | Adapted | Draft plan edits allowed; owner explicit approval before implementation |
| C3 | Accepted | Expected files and scope gate |
| C4 | Accepted | Rule IDs and task-specific controls |
| C5 | Adapted | Tests first for testable behavior; appropriate verification otherwise |
| C6 | Accepted | Evidence and human critical recheck |
| C7 | Accepted | Separate plan history |
| C8 | Accepted | Optional traceability metadata and evidence reference |
| D1 | Accepted | Applicability map through section headings |
| D2 | Accepted | Independent review and severity gate |
| D3 | Adapted | Grouped fast checks, applicable only |
| D4 | Accepted | AI-specific scope/API/test checks |
| D5 | Accepted | Rule references; missing spec blocks PASS |
| D6 | Adapted | CI tags denote intended automation, not installed CI |
| D7 | Accepted | Structured finding format |
| D8 | Accepted | RLS/views, approval, validation, synthetic fixtures and recovery |
| D9 | Accepted | Optional requirement/audit IDs |

## Original numbered rules → stable IDs
Never renumber or reuse retired IDs.

| v1 rule | v2 ID |
|---|---|
| 1 | TEN-01 |
| 2 | AUTH-01 |
| 3 | TEN-02 |
| 4 | TEN-03 / TEN-02 |
| 5 | TEN-04 |
| 6 | TEN-05 |
| 7 | TEN-05 |
| 8 | AUTH-01 |
| 9 | AUTH-02 |
| 10 | TEN-06 |
| 11 | TEN-07 |
| 12 | MON-01 |
| 13 | MON-01 |
| 14 | MON-02 |
| 15 | MON-03 |
| 16 | MON-03 |
| 17 | MON-04 |
| 18 | MON-04 |
| 19 | MON-05 |
| 20 | MON-06 |
| 21 | INV-01 |
| 22 | TXN-01 |
| 23 | TXN-01 |
| 24 | INV-02 |
| 25 | INV-03 |
| 26 | INV-02 |
| 27 | INV-03 |
| 28 | TXN-02 |
| 29 | INV-04 |
| 30 | INV-05 |
| 31 | TXN-03 |
| 32 | PAY-01 |
| 33 | PAY-01 |
| 34 | PAY-02 |
| 35 | PAY-03 |
| 36 | PAY-02 |
| 37 | INV-04 |
| 38 | AUD-01 |
| 39 | AUTH-02 / AUD-01 |
| 40 | AUD-02 |
| 41 | AUD-03 |
| 42 | AUD-02 |
| 43 | OFF-01 / TXN-04 |
| 44 | TXN-04 |
| 45 | OFF-01 |
| 46 | OFF-02 |
| 47 | OFF-02 |
| 48 | OFF-03 |
| 49 | AI-01 |
| 50 | AI-01 |
| 51 | AI-02 |
| 52 | FISC-01 |

## Other retained sections
Security → SEC/AUTH/TEN; dependencies → DEP; testing → TST; workflow → WF/DB; done → REV; documentation → DOC. Product context, stack and pitfalls retained in AGENTS.md.

## Remaining verification
The 2026-11-27 read-only verification confirmed instruction readability, repository paths, declared commands and installed executable/package presence. Runtime commands, DB roles and durable Codex settings/MCP allowlist remain unverified. Test infrastructure, CI, security scanning and disposable PostgreSQL are NOT ESTABLISHED. No production or legal compliance certification. Supporting specifications remain PENDING.

## 2026-11-27 — Authorized documentation corrections

- Root command guidance now uses `.\.venv\Scripts\python.exe` from the repository root, separating verified path/package presence, declared scripts, historical 2026-11-26 execution evidence and commands NOT RUN. Bare Python resolved globally during inspection.
- Replaced testing/CI/disposable database command placeholders with NOT ESTABLISHED and explicit approval, tooling, fixture, environment and evidence prerequisites. Recorded these as implementation milestone 0 prerequisites, without authorizing implementation.
- Replaced duplicated frontend rules with concise local guidance that incorporates all root requirements and preserves the existing `frontend/CLAUDE.md` reference.
- Corrected root README endpoint from `/health` to the existing `/` response; it is not a DB/dependency readiness check.
- Standardized frontend setup on npm, the existing package-lock.json and approval-gated `npm ci`; documented declared scripts and the existing type-check command.
- Clarified that read-only inspections/reviews need no persisted plan unless explicitly requested; subsequent changes still follow LITE/FULL gates.
- Kept master/module, architecture, money, permissions, security, offline, UI/UX and operations specifications explicitly PENDING. Stable rule IDs, product requirements and approval gates are unchanged.
- Added the LITE task record at `docs/plans/2026-11-27-workflow-documentation-corrections.md`. Application source, dependencies, migrations, historical audits and production infrastructure were outside scope; no installs, DB access, commit or push were authorized.

## 2026-11-29 - Commercial POS/ERP workflow and documentation inventory

- Scope/authority: owner's eight-step documentation-only request. Files: AGENTS.md, PLANS.md, code_review.md, frontend/AGENTS.md, docs/README.md, docs/workflow-consistency-review-2026-11-29.md, docs/plans/2026-11-29-commercial-workflow-update.md and this changelog. Status REVIEW; owner acceptance pending.
- Corrected root initial branch direction to one operational branch with individual employees; strengthened configurable commercial use and reuse. PKR/Asia-Karachi remain configurable defaults; no hardcoded business/industry/financial policy authorized.
- Corrected obsolete "Master v2.0/module specs not supplied" inventory to actual Master v2.2, 04A-J v1.1 and TS-01-10 v1.0 draft availability. Added docs/README.md with actual paths, versions, purposes and known approval status; missing architecture/roadmap remain pending.
- Added DOC-04-08 for document responsibilities, explicit approval/conflict handling, reference-driven familiarity, screenshot-free original designs, shared authoritative services, traceability, controlled revisions and sensitive-reference privacy. Existing rule IDs and definition text preserved; no IDs renumbered/retired.
- Extended LITE/FULL templates with module/requirement/spec/reference/version/approval fields, reuse, dependencies, UI states, original-design decisions, acceptance mapping, documentation impact and feature traceability table. Existing FULL approval gates unchanged; current LITE task only, no future implementation plan.
- Extended review checklist with scope completeness, reference/original-design consistency, shared services, server authority, no duplicate posting, normal/failure states and sensitive-reference checks. Existing security checks, severity scale, independent review and PASS evidence unchanged.
- Extended frontend guidance for tokens/components, sidebar/list/form/dialog patterns, keyboard/scanner, responsive/accessibility and full state handling while inheriting root safeguards.
- Read-only specification findings and exact evidence are in the consistency review. Reasons: stale Master register/branch status, broken reference paths, private archive risks, unresolved contracts and policy/release gaps must be visible before implementation; no product/technical specs or audit files were rewritten.
- Outstanding: document approvals and canonical Master format, sanitized reference publication, architecture/roadmap, precision/costing/credit/returns/subscription/approval/fiscal policies, M0 infrastructure and independent review. Archived indexes mark images private/unsanitized; no image contents displayed or extracted.
- Verification: see the consistency review's exact-command record for rule/checklist preservation, protected-file hashes, archive/link inventory, documentation whitespace and git diff checks. Initial UTF-8 output attempt failed with UnicodeEncodeError; rerun explicitly configured UTF-8 successfully. Runtime, legal, image fidelity, DOCX parity, Mermaid rendering and independent review NOT RUN. No production readiness claim.
- Existing user changes preserved; no application/schema/migration/dependency/environment changes, installations, production access, commit/push/merge/deploy. Historical changelog evidence above is dated history, not current approval or execution evidence.

## 2026-11-29 - Controlled corrections D01-D05

- Owner accepted the preceding workflow update and authorized this stage. Current correction remains REVIEW; no full Master/spec implementation approval inferred.
- Master v2.3 records canonical Markdown, historical DOCX, confirmed initial single branch/multiple employees and future readiness; correct actual functional v1.1 and technical v1.0 registers. Original untracked v2.2 Markdown preserved outside active docs; old filename is a historical locator.
- All twenty specs retain behavioral/technical version and receive dated documentation revision r1: current Master citations and reference indexes; 04H subscription-incorporation and TS-02/TS-03 availability wording corrected. No D06-D12 contracts/policies changed.
- Added public docs/references/README.md and ten module indexes; private original ZIPs moved to narrowly ignored .local-only/pos-references/archives/ after safety-copy/hash validation. One canonical private screenshot per SHA256; module-05 overlap reconciled. Original archives/indexes preserved; no images visually verified, sanitized or published.
- Added narrow .gitignore protection plus defensive legacy ZIP rule. Updated AGENTS.md inventory, docs/README.md, current LITE plan and new correction record; original consistency report/prior plans/audit remain unchanged.
- D01/D02/D05 resolved in documentation scope; D03 index links resolved, D04 local Git protection resolved; sanitized image publication pending owner review. D06-D12 remain open for later architecture/policy/roadmap stages.
- Verification, counts, hashes, file inventory and limitations: see docs/documentation-corrections-d01-d05-2026-11-29.md. Existing engineering IDs/gates preserved. No application, dependencies, migrations, production access, commit/push/deploy or legal/runtime verification.

## 2026-11-30 - Document 06 planning-baseline acceptance and M0 preparation

- Owner accepted Document 06 v1.0/doc-r3 as an adaptable implementation planning baseline. D11 is resolved for roadmap sequencing; D12 remains open for approved M0 and later plans and executed evidence. Proposed first-release deferrals and final launch scope remain unapproved. No blanket requirements, implementation, merge or commercial release approval follows.
- Updated the roadmap status, review record, documentation index and root inventory without changing feature IDs, accepted Document 05 architecture or product policy. Prepared a focused M0 FULL draft for separate approval. No application code, migrations, dependencies, deployment configuration, Git staging or commit changed in this documentation task.
