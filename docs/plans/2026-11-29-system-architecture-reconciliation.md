# System architecture reconciliation and TS alignment — FULL draft

## Metadata

- Date: 2026-11-29; baseline: `198a846`; status: **REVIEW** after approved documentation revisions and narrow TS-10 closeout. Approval: owner's 2026-11-29 attached FULL-draft review for Document 05/TS-03–09 D06–D10, followed by the owner's TS-10/status/consistency/Git closeout instruction. Application, schema, installs, staging, production and deployment remain unauthorized. Only owner may mark COMPLETE after review.
- Scope: D06–D10 documentation contracts in Document 05/TS-03–10, status/index closeout and independent consistency pass. No application, schema, dependency, or deployment work is authorized.
- Existing dirty worktree is preserved. The owner authorized only the listed documentation edits; implementation remains separately gated.

## 1. Objective, sources, and limitation

The owner-accepted modular monolith direction was reconciled with the repository, Master Product Requirements v2.3, 04A–04J v1.1, TS-01–TS-10 v1.0, audit, workflow consistency review, D01–D05 record and Document 05. Document 05 §1's outdated source-availability statement was corrected in doc-r2. Accepted direction, completed structural documentation and unverified runtime detail are now distinct. Final owner acceptance is separate from implementation authorization.

## 2. Architecture compatibility and existing versus target

| Area | Existing evidence | Accepted direction / gap |
|---|---|
| Stack | `requirements.txt`, `frontend/package.json`, `app/main.py`, `frontend/app/` show FastAPI/SQLAlchemy/Pydantic/Alembic/PostgreSQL/Supabase and Next/React/TypeScript/Tailwind/shadcn/TanStack Query. | Compatible with modular monolith; extend existing code. No replacement stack needed. |
| Ownership | `app/routes/`, `app/services/`, `app/models/`, and migrations exist. | Shared inventory, pricing, financial, payment, permission, approval, and audit services are target capabilities, not present guarantees. Define single posting owner and adapter boundaries; avoid duplicate receipts, returns, and payment effects. |
| Tenant/security | `app/auth/dependencies.py:26` verifies Supabase user; `app/database/connection.py:21` creates ordinary SQLAlchemy sessions. | Transaction-local trusted tenant context, non-owner RLS and tenant-consistent FK constraints remain unproven. One initial branch/multiple employees/shared accounts is accepted; detailed branch design is pending. |
| Transactions | `app/services/order_service.py:241-259` locks products sorted, `:388-415` inserts order before locking business for invoice numbering, `:476` commits. Stock receipts and adjustments have different lock behavior. | Define one cross-module lock/commit protocol after inspecting FK locks; current code is baseline debt, not a template. |
| Frontend | `frontend/components/query-provider.tsx:6-23` creates shared QueryClient; POS query keys at `frontend/app/(app)/pos/page.tsx:45-49` are generic. | Reuse shared UI, scope sensitive caches by actor/business/branch and clear on context change. |
| Async/operations | No outbox/worker, Docker, Pytest, Playwright, or GitHub Actions configuration found in repository inventory. | Accepted direction, pending separate foundation plans and dependency approvals. Keep online-first; measure observability/deployment needs. |

Architecture contradictions and risks: TS-03/04/05/06/07 describe different first locks; TS-09 creates notification intent after commit despite atomic outbox direction. Existing invoice sequencing locks `businesses` after inserting a business-referencing order; FK `FOR KEY SHARE` and explicit `FOR UPDATE` interaction must be modeled and tested before adopting any global order. Migration history has single-column relationships; tenant-consistent composite FKs and RLS need a separate migration plan. API aliases need one domain owner and source uniqueness. No runtime, RLS, deadlock, or deployment guarantee is claimed from this inspection.

### Document 05 reconciliation findings

| Architecture section | Comparison and exact conflict | Proposed disposition |
|---|---|
| §1:9, §20:230 | Says current Master v2.3/doc-r1 files could not be compared; repository has Master v2.3 and 04A–J/TS-01–10. | Update source/evidence statement after approval; retain pending approval labels. |
| §4:47-62, §13:171 | Assigns single module owners and adapter endpoints. Existing routes/services have separate order, receipt, adjustment and return paths; duplicate endpoint ownership is not settled by current TS wording. | Map each public command to one posting owner and source uniqueness; adapters must not create parallel effects. |
| §6:92-96, §7:122 | Requires verified tenant context, RLS and tenant-consistent FKs. Existing SQLAlchemy session setup, migration FKs and indirect children do not establish these controls. | Mark target, not existing guarantee; separate schema/security FULL plan and actual non-owner tests. |
| §8:126-145 | Rank order is coherent as a proposal but TS-03–08 acquire party/source/item/obligation guards in differing order. Existing `order_service.py:388-415` inserts an order before business invoice lock; FK parent locks can precede explicit rank 6 numbering lock. | Do not freeze ranks until all explicit and implicit lock paths, including creation/FK locks, are enumerated and tested on PostgreSQL. Define caller ownership, complete retry and idempotency in all affected TS. |
| §10:155 | Rejects client `status`/`outstanding` and calculated totals, unlike TS-04:50-54,90-94 and TS-05:210-216 field lists; TS-06 preview/tender inputs need server-authority labels. | D06 targeted revisions; distinguish approved price override and purchase cost input from client totals; provider/manual bank evidence policy remains pending. |
| §11:159-161 | Covers one obligation ledger, schedule versions, allocations, missed/partial/reversed payments and new purchases more fully than TS-05. | D08 targeted TS-05 contract and tests; retain owner allocation/rescheduling decisions. |
| §12:167 | Paid/unpaid expense paths and payee/tax/account data exceed TS-08:21,210-215; 04H:23 requires them. | D09 targeted TS-08 contract after accountant policy. |
| §14:177 | Atomic source outbox conflicts with TS-09:229-233 post-commit creation of durable intent. | D10: commit source event with posting; worker derives notification intents after commit with dedupe/recovery. |
| §16-18:187-213 | Docker/CI/tests/worker and recovery targets are proposed. No matching configuration or verified runtime evidence in repo. | Retain as future foundation work; no performance, restore, portability or compliance claim. |

## 3. Proposed D06–D10 resolutions and targeted files

| ID / current status | Completed structural correction | Pending acceptance evidence |
|---|---|---|
| D06 / structurally revised; policy/runtime pending | TS-04, TS-05, TS-06: server owns settlement state, balances, credit availability, checkout pricing and conversions. Permit authorized master price entry and validated manual override with permission/audit. External confirmation requires approved evidence contract; client status and totals are advisory only. | Reject manipulated price/conversion/outstanding/status; verify override denial/approval and unconfirmed external payment cannot become settled. |
| D07 / structurally revised; PostgreSQL runtime unverified | TS-03–TS-08 and Document 05 §8: one caller-owned transaction and commit, shared posting service ownership, deterministic lock/resource ordering including parent and FK-related rows, durable scoped idempotency with fingerprint, bounded complete-transaction retry on deadlock/serialization, atomic outbox, network effects after commit. Exact ranks require FK path analysis and PostgreSQL validation. | Opposing purchase/sale/return/payment operations, duplicate submit, FK parent lock contention, deadlock retry, rollback, ambiguous response recovery, and no external I/O in transaction. |
| D08 / structurally revised; policy pending | TS-05: one supplier obligation per purchase source; derive running outstanding from posted obligations/payments/allocations. Version schedules; link scheduled and actual payments without duplicate liabilities; handle partial/missed payments, new purchases, reversals, and conditional forecasts. | New purchase, partial/missed installment, reversal, over-allocation, duplicate obligation, schedule version and forecast tests. Allocation/rescheduling and any fee/interest policy require owner decision. |
| D09 / structurally revised; accountant policy pending | TS-08: paid and unpaid expense recognition; payee, applicable tax fields, category/account mapping, obligation and later settlement, source uniqueness, reversal and audit. Use TS-04 financial posting ownership. | Paid/unpaid, partial/later settlement, tax attribution, duplicate recognition, reversal and permission tests. Account and tax mapping require accountant approval. |
| D10 / structurally revised; worker runtime unverified | TS-09: business posting commits durable source event/outbox atomically; post-commit worker creates/delivers tenant-scoped notifications idempotently with retries and crash recovery. Delivery failure never reverses posting. | Crash after posting commit, duplicate event, worker restart, delivery failure, recipient/permission isolation. |

Keep stable feature and requirement IDs. Revise only affected sections, advance versions with one active copy, archive prior versions safely, update references and a decision log. Do not silently change 04A–04J or Master requirements. D11 release sequencing and D12 approval/foundation coverage stay open for Document 06 and separate engineering foundation plans.

## 4. Decision register

| Decision | State/source | Affected modules | Gate |
|---|---|---|---|
| Existing stack, modular monolith, shared services, outbox/worker, Docker/Pytest/Playwright/GitHub Actions, progressive observability, online-first | Owner accepted in task | All | Architectural direction accepted; detailed contracts still pending. |
| Exact lock hierarchy, FK-aware ordering, posting ownership, retry/idempotency scope, adapter endpoint mapping | Structural protocol in Document 05 §§4/8/21 and TS-03–08; exact locks remain unverified | TS-03–TS-08 | Does not block Document 06 preparation; blocks affected implementation until PostgreSQL tests and approved FULL plans. |
| External payment confirmation evidence and manual override policy | Pending owner/provider decision | TS-04/06/07/08 | Blocks affected contract and implementation. |
| Supplier allocation, rescheduling, missed-payment treatment, fees/interest | Pending owner/accountant | TS-05/04 | Blocks supplier installment implementation. |
| Expense account/tax mapping and recognition policy | Pending accountant | TS-08/04 | Blocks expense contract and implementation. |
| One operational branch per business initially, multiple employees, shared business inventory and financial accounts, future multi-branch readiness | Owner accepted; Document 05 §1 and attached review | All | Initial product direction settled; branch implementation and future behavior require design/validation. |
| Fiscal/FBR obligations and retention | Pending owner/external verification | Cross-module/TS-10 | Blocks affected implementation and regulatory launch claims. |
| Worker topology, deployment targets, monitoring/latency SLOs | Pending measurement and separate plan | TS-09/operations | Blocks foundation implementation details, not this draft. |

## 5. Requirements, dependencies, and migration implications

References: AGENTS.md DOC-01–03, TEN-01–07, AUTH-01–03, MON-01–06, INV-01–05, TXN-01–04, PAY-01–03, AUD-01–03, WF-01–05, DB-01, TST-01–03; 04E installments, 04H expenses, 04I notifications; TS-03–TS-09; `docs/workflow-consistency-review-2026-11-29.md` D06–D12. Stable feature IDs were preserved; Document 05 §21 and TS-03–09 revision r2 map requirements to contracts to AT-D06–D10. Private screenshots named in owner review were inspected locally as visible-workflow evidence only; no images were published.

Dependencies for future Document 06: approved architecture/contracts and business policies → isolated PostgreSQL/test/CI/security foundation → verified identity/RLS/permissions and shared transaction/idempotency/outbox foundation → inventory/financial/payment primitives → purchasing/POS/returns/expenses → notification/reporting and regulated integrations. This is a prerequisite sketch, not a roadmap or release label. Any schema, RLS, tenant FK, invoice counter, outbox, or worker change needs its own approved FULL plan, fresh/upgrade migration validation, recovery path, synthetic fixtures and non-owner runtime tests. No packages or infrastructure are installed here.

## 6. Revision steps and acceptance gate

- [x] Inspect repository and relevant specifications; record compatibility and discrepancies.
- [x] Obtain exact Document 05 v1.0; compare section 8, module boundaries, endpoint ownership, security, migrations, deployment, branches, and test contracts.
- [x] Record owner's limited D06–D10 documentation approval and mandatory amendments. Pending policies remain gates for affected implementation, not for drafting Document 06.
- [x] Apply targeted documentation revision r2 to Document 05 and TS-03–TS-09; update dependent reference and acceptance mapping. Prior TS doc-r1 copies are in ignored `.local-only/pos-references/document-history/2026-11-29-before-d06-d10/`; one active copy per TS remains under `docs/technical-specifications/`.
- [x] Verify document links/IDs/version inventory and static checks; see verification below. Independent review and owner acceptance remain pending. Application work remains out of scope.

## 7. Verification and handover

| Check | Result |
|---|---|
| Repository/requirements inspection | Performed read-only; file:line evidence above. |
| Document 05 comparison | **PASS for static review**: repository file inspected, §§1–20; correction §21 added. No runtime guarantees tested. |
| Runtime tests, RLS, concurrency, migration, lint/build, scans | **NOT RUN**: documentation proposal only; no isolated DB or approved foundation. |
| Material TS revisions | **DONE for documentation**: TS-03–09 v1.0/doc-r2 targeted corrections; original feature IDs preserved. |
| Separate consistency pass and owner acceptance | **Static pass performed** for TS-03–10 versus Document 05; formal fresh-session reviewer and owner acceptance remain pending. |

Earlier static verification on 2026-11-29: local-link scan of Document 05, TS-03–09, index and plan exited 0 with `files=10 missing_local_links=0`; feature-ID comparison found `lost_ids=0` for seven TS files. Closeout checks below supersede these counts. No PostgreSQL, worker, payment, fiscal, browser, test or migration execution occurred. Git reports `docs/` as untracked, so ordinary `git diff --stat` does not display these documentation changes. Pre-existing tracked modifications and private reference files were preserved.

TS-10 was revised under the later closeout authorization: applicable fiscal submission now commits intent and source outbox atomically, with worker crash/lease/provider-uncertainty acceptance cases. Fiscal implementation and current legal policy remain unapproved. **Historical limitation:** Document 05 r1 prior bytes were not separately archived before its first r2 edits; its previous content was untracked. The active r2 file is preserved, but exact r1 restoration would require the owner's original copy. Do not fabricate or reconstruct it.

### Closeout consistency and Git review

| Contract | Independent static comparison to Document 05 | Remaining gate |
|---|---|---|
| TS-03 inventory | Caller-owned movement/projection/cost posting, ordered parent/source/item guards, no independent commit. Stale item-first diagram corrected. | Real PostgreSQL lock and stock concurrency tests; costing/UOM policy. |
| TS-04 finance | Server-owned balances/status, one obligation/payment/allocation/journal source, caller transaction and whole-transaction retry. | Payment evidence/account mapping and runtime tests. |
| TS-05 purchasing | One supplier AP source, versioned schedule and actual allocations; purchase uses global order. Stale supplier-first diagram corrected. | Allocation/rescheduling policy and concurrency tests. |
| TS-06 POS | Server recalculation, permitted override, common transaction and proposed number counter. Stale stock-first diagram corrected. | Payment/credit/numbering policy and concurrency tests. |
| TS-07 returns | Source cap, one stock/credit posting, same global order. Stale source-first diagram corrected. | Return/refund policy and concurrency tests. |
| TS-08 expenses | Paid/unpaid recognition separate from later settlement; TS-04 owns financial posting. | Accountant recognition/tax/mapping and runtime tests. |
| TS-09 notifications | Atomic source outbox, post-commit worker, lease/dedupe/revalidation. | Worker crash/replay/provider tests. |
| TS-10 fiscal | Applicable fiscal intent plus source outbox atomic; external submission outside DB and uncertainty reconciliation. | Current FBR obligations, qualified legal/integrator review, worker/provider tests. |

No material contradiction with accepted architecture found in this static pass. Document 05's lock hierarchy remains a proposal, not a tested guarantee. The status text in TS-01/02 and historical r1 notes was clarified without changing feature/requirement IDs. The old workflow consistency review is historical; its open-D06–D10 snapshot is not current status.

Git inspection: `docs/` and root `AGENTS.md`/`PLANS.md`/`code_review.md` are currently untracked; `.gitignore` ignores `/.local-only/pos-references/` and legacy archive ZIPs, but not `docs/`. Prior TS doc-r1 copies were placed under the ignored `/.local-only/pos-references/document-history/2026-11-29-before-d06-d10/`; this is local preservation, not a durable repository backup. Recommended later version-control action: review `git status` and exact file list, then explicitly stage only approved active Markdown documents and plan/index with literal paths; keep private references, local history and pre-existing unrelated changes unstaged. Commit/push require separate owner approval. Preserve a genuine owner-supplied Document 05 r1 copy as historical provenance if one becomes available; do not synthesize one.

Closeout verification, 2026-11-29: PowerShell relative-link scan of Document 05, TS-03–10, index and plan exited 0 (`checked_files=11 missing_links=0`); comparison of TS-03–10 active feature IDs with ignored pre-edit copies exited 0 (`checked_TS=8 lost_feature_IDs=0`); stale lock/outbox phrase search found `0`; trailing-whitespace scan found `0`; `git diff --check` exited 0 with only existing CRLF notices on unrelated tracked files. `git check-ignore -v` confirmed the local history under `.gitignore:8`. No runtime, migration, provider, fiscal, worker, browser, load, or legal verification was performed. This static consistency pass is separate from the edits, but does not replace the fresh-session/different-reviewer gate before merge in REV-01.

Status is REVIEW. Owner may accept the structural documentation for Document 06 preparation; runtime validation and affected owner/accountant/regulatory policy gates remain for implementation milestones. Do not mark COMPLETE by silence.
