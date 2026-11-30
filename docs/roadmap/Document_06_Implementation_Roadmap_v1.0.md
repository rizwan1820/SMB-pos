# Document 06 — Implementation Roadmap

**Version 1.0 / documentation revision r3 | Owner-accepted implementation planning baseline | Accepted 30 November 2026 | SMB-POS commercial ERP**

## 1. Authority and baseline

Owner decision, 30 November 2026: accept v1.0/doc-r3 as an **adaptable implementation planning baseline** and resolve D11 within that sequencing scope. Prioritize incremental working software, existing code reuse and AI-assisted development with independent verification. Resolve feature-level business decisions just before affected milestones, preserve every documented requirement, and revise estimates from actual M0 velocity. Proposed first-release deferrals remain provisional until individually approved. This acceptance is not blanket product-requirements approval, final first-release scope approval, implementation or merge authorization, runtime validation, or commercial release authorization. D12 remains open for approved M0 and later plans, implementation and verification evidence. Controlled implementation findings may change the roadmap with owner-reviewed affected decisions; accepted architecture and mandatory security, tenant, money, concurrency, migration, testing and regulatory gates remain in force.

This roadmap proposes delivery sequencing, not authorization to implement, migrate, install dependencies, deploy or commit. Accepted [Document 05 v1.0/doc-r2](../architecture/Document_05_System_Architecture_v1.0.md) and D06–D10 structural revisions govern architecture; [Master v2.3](../requirements/Document_03_Master_Product_Requirements_v2.3.md), [04A–04J v1.1](../functional-specifications/) and [TS-01–10 v1.0](../technical-specifications/) remain review contracts, not blanket approvals. Canonical repository sources, root AGENTS.md, PLANS.md, code_review.md, audit 01–09, D01–D10 correction records and architecture reconciliation plan were inspected for doc-r3. Where source wording differs, record the conflict and owner decision; do not silently alter requirements. Document 05 §§8/21 specify structural contracts, not completed runtime tests.

Provenance at review: Git HEAD `198a84635ce378bb89b25e4281ea0586732253a3`. The worktree is dirty: tracked `.gitignore`, root `README.md`, `frontend/AGENTS.md`, `frontend/README.md` and `requirements.txt` were already modified; root `AGENTS.md`, `PLANS.md`, `code_review.md`, `docs/`, AI/evaluation files and `test_llm.py` were untracked. Private reference material and local documentation history are ignored under `/.local-only/pos-references/`; ignored is not the same as committed or backed up. This roadmap is untracked; its review-draft status was superseded by the owner acceptance above. The pre-r2 roadmap bytes were copied to ignored local document history with SHA-256 `F372CE801D823E19479B68BE3472FD0D0BFD12C257ED6BB18D68355AB18C5F45`; that copy is not a durable repository backup. No runtime or production state was inspected.

Before doc-r3, exact doc-r2 roadmap and review-record bytes were copied to ignored `.local-only/pos-references/document-history/2026-11-30-document-06-before-doc-r3/`. Roadmap SHA-256: `66E79E9C46D2E2B05D720194BA6754DEFEA937FB2547EF468D4B9D5C7091E93A`; review-record SHA-256: `0CA02A011AB1F981A013A887A0476887673BDDBB7236B5FFD923A4EF14F148F7`. These local copies are historical limits, not committed backups. The accepted Document 05 v1.0/doc-r2 architecture remains unchanged.

Retain Next.js/React/TypeScript/Tailwind/shadcn/TanStack Query, FastAPI/Pydantic/synchronous SQLAlchemy/Alembic, PostgreSQL/Supabase Auth; modular monolith plus persistent worker. One operational branch per tenant, individual employees, shared stock and accounts, online-first. No wholesale rewrite. No production data in test fixtures.

### Existing versus target (audit 09, 26 November)

| Existing reported capability | Target / action | Delivery |
|---|---|---|
| Router/service split, profile tenant context, platform admin | Retain; verify actual role/RLS/FKs, cache and provisioning | M0–M1 |
| Product/category/customer/supplier CRUD and UI primitives | Preserve IDs and screens; extend masters, variants, pricing and imports | M3–M5 |
| Signed movement ledger, receipts, checkout, invoice and returns | Retain source links, Decimal and snapshots; consolidate locks, idempotency, numbering and posting | M2–M5 |
| Basic customer history and reports | Reconciled AR/AP/GL, stock valuation, cash and report cutoffs | M3–M6 |
| Alembic and UUIDs | Additive migrations, rehearsed backfill and restore | M0 onward |
| Missing or unverified test/CI/worker and operational guarantees | Establish and verify in isolation | M0/M2/M7 |

## 2. Dependency and release map

Full-scope engineering dependency graph: M0 → M1 → M2 → M3; M3 → M4 and M3 → M5; the completed M4 and M5 scopes → completed M6 → completed M7; M7 → applicable M8 fiscal work. The **first-release slice** uses accepted minimum deliverables within M3–M7 without marking those milestones complete: M3 core → M4 supplier/AP minimum and M5 sales/AR minimum → M6 operating/report minimum → M7 non-live readiness minimum. A completed full M4, M5 or M6 is not a predecessor of that first-release slice. The source IDs and proposed exclusions are in §5; the owner must approve every deferral. M4 and M5 may overlap after shared core acceptance, although one primary developer will normally sequence them. Fiscal policy discovery and non-posting UI preparation may start earlier without bypassing gates. A non-regulated live pilot requires the M7 first-release readiness gate and separate pilot approval. Where fiscal compliance applies, M8.1–M8.3 regulatory/sandbox/fiscal readiness must pass **before** live pilot authorization. Live pilot acceptance then precedes M8.4 cutover preparation and separate release approval. Both paths are acyclic. Module numbers are not milestone numbers.

| Graph node | Required predecessor(s) | Release meaning |
|---|---|---|
| M0 | None | Isolated engineering foundation. |
| M1 | M0 | Tenant and access controls. |
| M2 | M1 | Shared transaction/worker foundation. |
| M3 | M2 | Core catalog, inventory and finance. |
| M4 / M5 full | M3 | Complete supplier and customer scopes may be separately planned. |
| M6 / M7 full | Completed M4 and M5 / completed M6 | Complete ERP reporting/operations scopes; not first-release prerequisites. |
| First-release M4/M5 slices | Accepted M3 core | Supplier/AP and sales/AR minimum deliverables, with approved deferrals. |
| First-release M6/M7 slices | Accepted first-release M4/M5 slices / accepted M6 operating slice | Reconciled operations and non-live readiness; milestones remain PARTIAL. |
| M8.1–M8.3, if fiscal applies | M7 first-release readiness and applicable posting | Regulatory/sandbox/fiscal readiness before live pilot. |
| Live pilot gate | M7 first-release readiness, plus M8.1–M8.3 if fiscal applies | Separate owner authorization, then observed acceptance; no automatic deployment. |
| M8.4 | Accepted live pilot | Commercial cutover/contingency preparation. |
| Commercial release gate | M8.4 and separate approvals | No release from documentation alone. |

| Cumulative target | Included delivery and completion status | Gate |
|---|---|---|
| T1 Foundation and stabilization | Complete M0–M2 shared controls, hardened existing POS paths and isolated regression evidence; no commercial claim | Approved plans, non-owner RLS/permission/stock/money/rollback/concurrency evidence and independent review |
| T2 Earliest commercially usable and compliant POS | T1 plus approved minimum M3–M7 slices in §5 and common M8.4 post-pilot cutover preparation; M3–M7 remain PARTIAL until all retained IDs pass | Required accounting and business policies; original Phase 1 and MPR-19.02 acceptance; non-live readiness; applicable M8 fiscal readiness; authorized/accepted pilot; separate cutover/release approval |
| T3 Complete documented POS/ERP scope | T2 plus all remaining approved M3–M7 IDs and applicable M8.1–M8.3; separately proposed MPR-20 future scope excluded | Every retained ID disposed and verified under its approved plan; full milestone acceptance, independent review and owner approval |

| Milestone | Usable outcome | Engineering person-weeks (proposed) |
|---|---|---:|
| M0 | Reproducible isolated baseline | 4–7 |
| M1 | Secure tenant and employee administration | 6–10 |
| M2 | Shared transaction/worker infrastructure and regression harness | 7–12 |
| M3 | Catalog, stock and balanced financial core; basic cash flow accepted | 21–36 |
| M4 | Purchasing and supplier reconciliation | 17–29 |
| M5 | Expanded POS, AR, invoices and returns | 19–32 |
| M6 | Cash, expenses and reconciled reporting | 17–29 |
| M7 | Non-live operational and pilot readiness | 8–12 |
| M8.4 | Common post-pilot commercial preparation | 1–3, included in T2/T3 |
| M8.1–M8.3 | Applicable fiscal readiness | 8–16 additional if applicable |
| T2 | First release: minimum M0–M7 slices and M8.4 | 52–88; 60–104 with fiscal |
| T3 | Complete documented M0–M7 plus M8.4, excluding separately proposed future scope | 100–170; 108–186 with fiscal |

## 3. Milestone execution cards

Each card requires an approved task plan, explicit scope and source IDs, implementation evidence, independent fresh-session review and owner acceptance. FULL plans for schema/RLS/FK, posting, counters, outbox/worker, migrations and other high-risk changes. No milestone completion implies deployment authorization.

### M0 — Engineering foundation

- Prerequisites: None; approved isolated setup plan.
- Sub-milestones: 0.1 Inventory actual Git baseline, instructions, toolchain, schema and environment; 0.2 reproducible lockfiles, disposable PostgreSQL and synthetic two-tenant fixtures; 0.3 CI lint/type/build, unit/integration/concurrency/browser harness, secret/dependency scans; 0.4 migration and restore rehearsal.
- Reuse/boundary: Existing Alembic and app structure; do not reset or connect tests to production.
- Trace: MPR-18/19; D12; audit S14.
- Decision gates: P07/P09 for environment and recovery choices.
- Acceptance: Record commands, exits, baseline failures, clean setup and restore evidence; verify isolated credentials and runtime role. SQLite cannot substitute for PostgreSQL.
- Effort: 160–280 engineering hours (4–7 person-weeks), provisional; see §7.

### M1 — Tenant security and access

- Prerequisites: M0.
- Sub-milestones: 1.1 Verified identity, membership and tenant-scoped queries/cache; 1.2 tenant-consistent FKs, RLS and restricted runtime role; 1.3 onboarding, seats, roles, company settings and approvals; 1.4 audit and employee lifecycle.
- Reuse/boundary: Retain existing auth, profile, roles, platform boundary and UI.
- Trace: MPR-01/02/04/17; 04A/TS-01.
- Decision gates: P06/P09; role matrix, approval thresholds and provisioning recovery.
- Acceptance: Two tenants and all roles: cross-tenant IDs denied, cache cleared, revoked sessions denied, concurrent seats capped, last owner protected, approval replay denied; one branch/shared balances.
- Effort: 240–400 engineering hours (6–10 person-weeks), provisional; see §7.

### M2 — Shared transaction and worker foundation

- Prerequisites: M1.
- Sub-milestones: 2.1 Caller-owned unit of work, strict schemas and operation key; 2.2 lock dependency inventory and dedicated numbering counter; 2.3 immutable snapshots, audit and linked reversal conventions; 2.4 atomic source outbox, persistent worker lease/attempt/recovery skeleton; 2.5 regression adapters and tests around current checkout/receipt/return.
- Reuse/boundary: Retain existing movement and source IDs; do not create duplicate financial posting logic. Full financial integration is M3.
- Trace: MPR-06/10/11/17–19; TS-03–10; AT-D06/D07/D10.
- Decision gates: P01/P02/P04/P07; exact lock modes and numbering policy.
- Acceptance: Real PostgreSQL tests: same key replay, mismatched payload conflict, rollback, lost response, counter contention, FK parent contention, bounded full retry; crash/lease/duplicate/outage worker tests using fake provider. Existing flow regressions; no claim of final financial acceptance.
- Effort: 280–480 engineering hours (7–12 person-weeks), provisional; see §7.

### M3 — Catalog, inventory and financial core

- Prerequisites: M2.
- Sub-milestones: 3.1 Masters, variants, UOM, price/tax/discount resolution, import and barcode identifiers; 3.2 single movement ledger, opening/adjustment/count/disposition and valuation; 3.3 account mappings, periods, obligations, payments, allocations, credits, journal, cost and reversal services; 3.4 integrate basic cash checkout, invoice and linked return regression with shared services; 3.5 reconciliation and historical snapshots. Barcode label output and hardware validation follow in M5/M7.
- Reuse/boundary: Extend catalog and existing ledger; preserve legacy invoice numbers and monetary facts. Financial core implemented once here.
- Trace: MPR-05/06/10–13/18–19; 04B/C/D; TS-02/03/04/06/07/08.
- Decision gates: P01–P04; accountant mapping and recognition; P09 for exports.
- Acceptance: Decimal/UOM/rounding fixtures; no negative stock under approved policy; count zero distinct from uncounted; concurrent sale/adjustment/return; balanced journals, allocation caps, source uniqueness, stock and GL reconciliation; historical reprint unchanged. Basic cash checkout accepted in isolation only.
- Effort: 840–1440 engineering hours (21–36 person-weeks), provisional; see §7.

### M4 — Purchasing and supplier accounts

- Prerequisites: M3.
- Sub-milestones: 4.1 Supplier profiles/import/agreements; 4.2 direct purchase and receipt discrepancy; 4.3 AP, payment, allocation, statements; 4.4 installment schedules; 4.5 goods returns, purchase credit and refunds. Separate PO workflow phased.
- Reuse/boundary: Reuse supplier and receipt masters; call stock/financial services in one caller transaction.
- Trace: MPR-07/08/12/13; 04E/TS-05; AT-D08.
- Decision gates: P01–P05; freight, recognition, credit and installment rules.
- Acceptance: Receipt 100 expected/95 actual/3 damaged gives 92 saleable; 700k outstanding +500k at 1m limit requires 200k upfront if approved; one AP source; missed/partial/reversed installment and new purchase tests; no duplicate stock/credit; AP ties to GL.
- Effort: 680–1160 engineering hours (17–29 person-weeks), provisional; see §7.

### M5 — Expanded POS and customer accounts

- Prerequisites: M3; M4 not a technical prerequisite for independent sales.
- Sub-milestones: 5.1 Customer master, search, cart and keyboard/scanner; 5.2 partial/split/credit checkout, held drafts and verified payment evidence; 5.3 collections and statements; 5.4 multi-invoice returns, direct stock-only returns/matching, credits/refunds/reversal; 5.5 invoice search, barcode labels and printing. Quotations/orders phased.
- Reuse/boundary: Retain two-pane POS and existing invoice/return UI where suitable; one return service.
- Trace: MPR-03/09–12; 04F/G; TS-06/07.
- Decision gates: P02/P04/P10; credit, refund, fulfillment and payment evidence.
- Acceptance: Concurrent credit caps, stale price, tender/change, uncertain provider outcome, no hidden walk-in credit; multi-invoice original prices preserved; direct return no automatic refund; later match no second restock; refund and allocation cannot double consume credit.
- Effort: 760–1280 engineering hours (19–32 person-weeks), provisional; see §7.

### M6 — Cash, expenses and reporting

- Prerequisites: completed M4 and M5 for full M6; accepted first-release M4/M5 slices for the minimum operating/report slice. Neither partial predecessor is marked complete.
- Sub-milestones: 6.1 Account/voucher UI, cash/bank transfers and shifts; 6.2 expense categories and paid/unpaid recognition; 6.3 expense import drafts and separate approval; 6.4 reconciled dashboard, reports, drill-down and private exports; 6.5 phased accounting statements/reconciliation subject to policy.
- Reuse/boundary: Use TS-04 posting, no second accounting ledger; voucher is source view or new authorized command.
- Trace: MPR-12–15; 04H/I; TS-08/09; AT-D09.
- Decision gates: P03/P04/P09; account/period, cash and report definitions.
- Acceptance: Paid/unpaid expense, later partial settlement and reversal never duplicate recognition; transfer not income; cash excludes card; prior collections not sales; report and export same cutoff; AR/AP/stock/GL tie.
- Effort: 680–1160 engineering hours (17–29 person-weeks), provisional; see §7.

### M7 — Notifications and non-live operational readiness

- Prerequisites: completed M6 for full M7; accepted first-release M6 operating/report slice for the first-release non-live readiness dossier. This milestone contains no live regulated pilot or commercial cutover.
- Sub-milestones: 7.1 Alert rules, delivery intents, preferences and summaries; 7.2 worker recovery and monitoring, redacted logs and runbooks; 7.3 load and hardware tests; 7.4 migration/restore rehearsal, operator UAT with synthetic or otherwise authorized non-live data, and pilot-readiness dossier.
- Reuse/boundary: Extend M2 worker; no second queue or outbox.
- Trace: MPR-16–19; 04A/I; TS-01/09; AT-D10.
- Decision gates: P07/P09/P10; consent, retention, SLO and pilot criteria.
- Acceptance: Crash before/after provider call, lease expiry, duplicate event, recipient revocation and uncertain delivery; 3,000+ items and agreed concurrent cashier workload; measured latency, restore, printer/scanner and reconciled non-live data. This is a readiness gate, not live pilot acceptance.
- Effort: 320–480 engineering hours (8–12 person-weeks), provisional; see §7.

### M8 — Applicable fiscal readiness and commercial release preparation

- Prerequisites: M2 worker, accepted applicable M3–M6 posting slices and M7 first-release non-live evidence; regulatory discovery starts earlier. If fiscal integration is not applicable, record qualified evidence and route the live pilot through the M7 gate instead. Full M4–M7 enhancement completion is not required for fiscal readiness on the approved first-release scope.
- Sub-milestones: 8.1 Verify current regime with accountant/integrator; 8.2 mapping/config and sandbox; 8.3 atomic fiscal intent/outbox, submission/reconciliation, print, correction and sandbox/readiness evidence; 8.4 after separately authorized live pilot and its acceptance, prepare contingency and commercial cutover for separate approval. M8.4 does not itself authorize a live change.
- Reuse/boundary: Use existing invoice/return snapshots and M2 worker; separate internal, payment and fiscal statuses.
- Trace: MPR-17/20; 04J/TS-10; AT-D10.
- Decision gates: P08 plus P02/P07/P09; official rules, integrator evidence and sign-off.
- Acceptance: Before applicable live pilot, verify legal regime, sandbox certification, no fabricated official reference, timeout/duplicate recovery, correction mapping, outage and reconciliation evidence. After separately authorized live pilot acceptance, verify cutover/contingency plan and no duplicate old/new live submission. No live call or cutover until separately authorized.
- Effort: common M8.4 40–120 engineering hours (1–3 person-weeks), included in T2/T3; applicable fiscal M8.1–M8.3 adds 320–640 hours (8–16 person-weeks), provisional; see §7.

## 4. Cross-cutting implementation and migration gates

- Transaction ownership: caller begins/commits/rolls back; shared services flush only. Document 05 §8 ordered guards: idempotency → membership/entitlement/period/config → party/source → item/location → obligations/payments/allocations → account/shift → counter → children/audit/outbox. Account for implicit FK/unique locks, sort stable IDs, re-read under lock, retry whole transaction on 40001/40P01 with same key. Exact modes require real tests; no network under lock.
- Strict posting schemas reject server-owned fields; authorized manual price has permission, bounds, version, reason and audit. External payment evidence must be verified; uncertain is not confirmed. Worker calls outside transaction; at-least-once/uncertain external delivery, reconcile before duplicate-risk retry.
- Preserve IDs, invoice numbers and historical facts. Inventory legacy schema, duplicates, tenant relationships and ledger discrepancies before constraints. Add nullable columns/compatible readers first where appropriate, backfill with approved deterministic mapping, reconcile totals and source counts, then enforce constraints. Never invent historical identity, cost or tax values. Quarantine exceptions for owner/accountant review.
- Rehearse migrations and rollback/forward recovery on isolated representative data. Back up DB/object/config/identity mappings as supported; verify restore. Production cutover requires write coordination, old/new compatibility, opening balance and stock reconciliation, rollback criteria and owner authorization. Do not blindly reverse migrations after new postings or fiscal submissions; preserve records and use approved forward recovery.
- UI: preserve working primitives, approved reference navigation, loading/empty/error states, keyboard and accessible forms. Recheck private reference fidelity in repo; no screenshots reproduced here.

### 4.1 MPR-19.02 and audit acceptance inventory

All IDs below are **planned acceptance tests, NOT RUN**. M0 establishes the harness; the assigned milestone must pass the case before its affected release. Test data is synthetic in isolated environments. A source audit finding is evidence of debt, not an approved feature or permission to change production.

| Test ID | MPR-19.02 scenario / additional S16 control | Primary milestone | Required result |
|---|---|---|---|
| AT-19-01 | Phase 1 end-to-end business flow | M3, repeat M5/M7 | Catalog → receipt/stock → cash sale/invoice → return/refund → report reconciles; failures are recorded, not hidden. |
| AT-19-02 | Rollback and retry | M2, repeat M3–M6 | Inject failure after each local write; no partial posting; same operation key recovers one durable result. |
| AT-19-03 | Cross-tenant denial | M1, repeat M2–M8 | Wrong-tenant direct API IDs, joins, jobs, exports and storage denied; non-owner RLS and pooled-context tests pass. |
| AT-19-04 | Stock and money reconciliation | M3, repeat M4–M7 | Movement/projection/cost and obligation/payment/allocation/GL totals tie without manual hidden balance edits. |
| AT-19-05 | Two tenant currency settings | M3, repeat M5/M6 | Independent display, API Decimal serialization, posting snapshots, reports and PDF retain each tenant's approved currency; no cache bleed. |
| AT-19-06 | Multi-invoice return, different original prices and previous partial returns | M5 | Original-line price/tax/cost basis, cumulative quantity and refund caps survive concurrent repeat and reprint. |
| AT-19-07 | Concurrent seat activation | M1 | Entitlement guard permits only approved active seats; failed/uncertain provisioning reconciles. |
| AT-19-08 | Disabled module API denial | M1, repeat M4–M8 | Direct API and worker requests fail authorization despite hidden UI; no side effects. |
| AT-19-09 | Unauthorized role changes | M1 | Direct API self-grant, higher-role grant and approval replay denied and audited. |
| AT-19-10 | Downgrade history preservation | M1, repeat M7 | Changed entitlement blocks new actions per policy without deleting posted or audit history. |
| AT-S16-01 | Customer-controlled text in PDF/print rendering | M2 harness, M3 invoice regression, M5 return/print | Escape customer fields, block unauthorized file/network image resolution, render synthetic malicious markup safely; no customer text invokes a resource loader. |

Audit 06 S01–S16 and audit 07 W01–W12 map to planned gates below. The audit 08 CSV has 261 historical assessments; the module coverage table assigns every source row to a primary gate by its `module` value. A task-specific FULL/LITE plan must inspect each row's original ID/status/action and mark retained, corrected or explicitly deferred with approval. Group mapping does not convert 261 audit observations into approved scope.

| Audit findings | Primary milestone acceptance gate |
|---|---|
| S01/S02/S07/S08/S10 | M1 identity, permission, RLS, cache and onboarding; AT-19-03/07/08/09. |
| S03/S04/S06/S13 | M2 transaction, precision, source idempotency and counter concurrency; AT-19-02. |
| S05/S09/S11/S12 | M3 immutable invoice/ledger identity, local-day/currency, valuation and financial reconciliation; AT-19-04/05. |
| S14/S15 | M0 harness, M7 load/operations; exact command evidence and measured workload. |
| S16 | M2 PDF safety harness, M3/M5 print acceptance; AT-S16-01. |
| W01/W02/W03/W04 | M1 provisioning; M3 catalog/opening stock; M4 supplier receipt; M2/M3 adjustment concurrency. |
| W05/W06/W07/W08/W09 | M2/M3 checkout/payment/invoice regression; M5 split/credit, return and refund acceptance. |
| W10/W11/W12 | M5 customer history, M3 valuation, M6 reconciled dashboard/report acceptance. |

| Audit 08 `module` | Rows | Primary gate / disposition check |
|---|---:|---|
| platform | 4 | M1; preserve admin boundary. |
| tenant | 4 | M1; non-owner RLS and API/cache isolation. |
| users | 18 | M1; identity/role/seat and audit. |
| settings | 6 | M1/M7; policy-gated configuration and trial cleanup. |
| products | 17 | M3; master/UOM/price; approved deferrals explicit. |
| inventory | 21 | M2/M3; common posting then stock workflows. |
| receiving | 16 | M3/M4; preserve receipt provenance, add purchase recognition only after finance. |
| suppliers | 18 | M4; AP/credit policies gate posting. |
| pos | 23 | M2/M3/M5; preserve basic checkout, then expanded POS. |
| customers | 21 | M5; AR/customer permissions. |
| invoices | 6 | M2/M3/M5; numbering, snapshots and print safety. |
| returns | 17 | M2/M3/M5; source caps, disposition and refunds. |
| payments | 20 | M3/M4/M5/M6; shared source, allocation and evidence. |
| accounting | 13 | M3/M6; balanced core before accounting UI. |
| reports | 38 | M6/M7; reconcile semantics, bounded exports and operation metrics. |
| operations | 13 | M0/M7/M8; restore, pilot, applicable fiscal gates. |
| testing | 6 | M0 and every milestone release gate. |
| **Total** | **261** | Historical assessment coverage; implementation scope still requires approval. |

### 4.2 Historical audit assessment ID ledger

Each ID below is the exact `requirement_id` from audit 08. The module-to-gate table in §4.1 assigns its primary review gate. Historical status and `recommended_action` remain in the CSV; task plans must inspect them before implementation. This register does not approve all 261 items as scope.

| Audit module | Count | Source assessment IDs |
|---|---:|---|
| accounting | 13 | ERP-I-01, ERP-I-02, ERP-I-03, ERP-I-04, ERP-I-05, ERP-I-06, ERP-I-07, ERP-I-08, ERP-I-09, ERP-I-10, ERP-I-11, ERP-I-12, ERP-I-13 |
| customers | 21 | PH1-16.01, PH1-16.02, PH1-16.03, PH1-16.04, PH1-16.05, ERP-E-01, ERP-E-02, ERP-E-03, ERP-E-04, ERP-E-05, ERP-E-06, ERP-E-07, ERP-E-08, ERP-E-09, ERP-E-10, ERP-E-11, ERP-E-12, ERP-E-13, ERP-E-14, ERP-E-15, ERP-E-16 |
| inventory | 21 | PH1-09.01, PH1-09.02, PH1-09.03, PH1-09.04, PH1-09.05, PH1-09.06, PH1-09.07, PH1-09.08, PH1-10.09, PH1-10.10, ERP-B-01, ERP-B-02, ERP-B-03, ERP-B-04, ERP-B-05, ERP-B-06, ERP-B-07, ERP-B-08, ERP-B-09, ERP-B-10, ERP-B-11 |
| invoices | 6 | PH1-14.01, PH1-14.02, PH1-14.03, PH1-14.04, PH1-14.05, PH1-14.06 |
| operations | 13 | ERP-L-01, ERP-L-02, ERP-L-03, ERP-L-04, ERP-L-05, ERP-L-06, ERP-L-07, ERP-L-08, ERP-L-09, ERP-L-10, ERP-L-11, ERP-L-12, ERP-L-13 |
| payments | 20 | PH1-13.01, PH1-13.02, ERP-H-01, ERP-H-02, ERP-H-03, ERP-H-04, ERP-H-05, ERP-H-06, ERP-H-07, ERP-H-08, ERP-H-09, ERP-H-10, ERP-H-11, ERP-H-12, ERP-H-13, ERP-H-14, ERP-H-15, ERP-H-16, ERP-H-17, ERP-H-18 |
| platform | 4 | PH1-01.01, PH1-01.02, PH1-01.03, PH1-01.04 |
| pos | 23 | PH1-11.01, PH1-11.02, PH1-11.03, PH1-11.04, PH1-11.05, PH1-12.06, PH1-12.07, PH1-12.08, PH1-12.09, PH1-12.10, ERP-F-01, ERP-F-02, ERP-F-03, ERP-F-04, ERP-F-05, ERP-F-06, ERP-F-07, ERP-F-08, ERP-F-09, ERP-F-10, ERP-F-11, ERP-F-12, ERP-F-13 |
| products | 17 | PH1-05.01, PH1-06.02, PH1-05.03, PH1-05.04, ERP-A-01, ERP-A-02, ERP-A-03, ERP-A-04, ERP-A-05, ERP-A-06, ERP-A-07, ERP-A-08, ERP-A-09, ERP-A-10, ERP-A-11, ERP-A-12, SUP-EXTRA-01 |
| receiving | 16 | PH1-08.02, PH1-08.03, PH1-08.04, ERP-C-01, ERP-C-02, ERP-C-03, ERP-C-04, ERP-C-05, ERP-C-06, ERP-C-07, ERP-C-08, ERP-C-09, ERP-C-10, ERP-C-11, ERP-C-12, ERP-C-13 |
| reports | 38 | PH1-17.01, PH1-17.02, PH1-17.03, PH1-17.04, PH1-17.05, PH1-17.06, PH1-17.07, PH1-18.08, PH1-18.09, PH1-18.10, PH1-18.11, PH1-18.12, PH1-18.13, PH1-18.14, PH1-18.15, ERP-K-01, ERP-K-02, ERP-K-03, ERP-K-04, ERP-K-05, ERP-K-06, ERP-K-07, ERP-K-08, ERP-K-09, ERP-K-10, ERP-K-11, ERP-K-12, ERP-K-13, ERP-K-14, ERP-K-15, ERP-K-16, ERP-K-17, ERP-K-18, ERP-K-19, ERP-K-20, ERP-K-21, ERP-K-22, ERP-K-23 |
| returns | 17 | PH1-15.01, PH1-15.02, PH1-15.03, PH1-15.04, PH1-15.05, PH1-15.06, PH1-15.07, ERP-G-01, ERP-G-02, ERP-G-03, ERP-G-04, ERP-G-05, ERP-G-06, ERP-G-07, ERP-G-08, ERP-G-09, ERP-G-10 |
| settings | 6 | PH1-19.01, PH1-19.02, PH1-19.03, PH1-19.04, PH1-19.05, PH1-19.06 |
| suppliers | 18 | PH1-07.01, ERP-D-01, ERP-D-02, ERP-D-03, ERP-D-04, ERP-D-05, ERP-D-06, ERP-D-07, ERP-D-08, ERP-D-09, ERP-D-10, ERP-D-11, ERP-D-12, ERP-D-13, ERP-D-14, ERP-D-15, ERP-D-16, ERP-D-17 |
| tenant | 4 | PH1-02.01, PH1-02.02, PH1-02.03, PH1-02.04 |
| testing | 6 | PH1-20.01, PH1-20.02, PH1-20.03, PH1-20.04, PH1-20.05, PH1-20.06 |
| users | 18 | PH1-03.01, PH1-03.02, PH1-04.03, PH1-04.04, PH1-04.05, ERP-J-01, ERP-J-02, ERP-J-03, ERP-J-04, ERP-J-05, ERP-J-06, ERP-J-07, ERP-J-08, ERP-J-09, ERP-J-10, ERP-J-11, ERP-J-12, ERP-J-13 |
| **Total** | **261** | All unique source assessment IDs; none omitted. |

## 5. Feature-level traceability and D11/D12

D11 is **resolved for roadmap sequencing by the owner's doc-r3 acceptance**: initial candidate labels are not release commitments. Mandatory foundations precede dependent features even if their source label is phased; fiscal readiness precedes applicable live pilot and live pilot acceptance precedes cutover. Phased features remain conditional; no scope expansion. D12 remains an **execution/readiness gate** until M0 evidence, task-specific decisions, verification, independent review and owner acceptance. The matrix below transcribes source feature IDs and acceptance statements where available; TS-01/02 have workflow identifiers rather than functional feature IDs, so qualified WF IDs are used without inventing stable IDs. Every row is proposed and its test is **NOT RUN**. Milestone is delivery ownership, not permission to implement. Source acceptance is supplemented by milestone and technical tests, not replaced. Source contradictions are flagged below.

| Canonical ID class | Doc-r1 qualified rows | Doc-r3 source-ID inventory | Missing / duplicate source IDs in doc-r3 |
|---|---:|---:|---|
| Master MPR-01.01–MPR-20.03 | 0 detailed rows (20 group rows) | 60 / 60 | 0 / 0 |
| Functional M04–M10 and INV feature IDs | 100 / 100 | 100 / 100 | 0 / 0 |
| Qualified TS-01/WF and TS-02/WF IDs | 2 / 33 | 33 / 33 | 0 / 0 |
| Historical audit 08 assessment IDs | 0 explicit IDs (module count absent) | 261 / 261, via §4.2 | 0 / 0; individual disposition pending |

These counts establish source-ID inventory coverage only. They do **not** prove individual requirement disposition, source-contract-to-code mapping or verified acceptance. Master IDs are grouped three per row, audit IDs receive module-level gates, and detailed test mapping remains due in approved milestone plans. The Master .03 IDs remain pending decisions, and historical audit IDs remain evidence rather than scope. Every qualified TS-01/02 workflow row names its source contract, primary milestone, planned test ID and decision gate. The ten MPR-19.02 test IDs and AT-S16-01 are mapped in §4.1; none has execution evidence.

### 04A / TS-01 — MPR-01/02/04/17–19

Each row maps one canonical technical workflow. The listed denial/failure case is a minimum planned test; the source contract and normal path also require verification. No test has run.

| Qualified workflow ID | Feature | Source contract | Milestone | Planned acceptance test | Decision gate / status |
|---|---|---|---|---|---|
| TS-01/WF-01 | Platform onboarding | TS-01 §3: `POST /platform/businesses` | M1 | AT-01-01: Keep provisioning pending; reconcile identity before retry | P06; NOT RUN |
| TS-01/WF-02 | Subscription assignment | TS-01 §3: `POST /platform/businesses/{id}/subscription` | M1 | AT-01-02: Reject conflicting assignment; retain existing plan | P06; NOT RUN |
| TS-01/WF-03 | Company configuration | TS-01 §3: `PATCH /company/settings` | M1 | AT-01-03: Reject unsafe currency change or stale version | P02/P06; NOT RUN |
| TS-01/WF-04 | Branch setup | TS-01 §3: `PATCH /company/branch` | M1 | AT-01-04: Reject second operational branch | initial single-branch decision; NOT RUN |
| TS-01/WF-05 | Designations | TS-01 §3: `POST /company/designations` | M1 | AT-01-05: Reject duplicate or unsafe deletion | P06; NOT RUN |
| TS-01/WF-06 | Employee creation | TS-01 §3: `POST /company/users` | M1 | AT-01-06: Keep pending or release verified failed reservation; reconcile ambiguous result | P06; NOT RUN |
| TS-01/WF-07 | Login and password | TS-01 §3: `POST /auth/login` | M1 | AT-01-07: Deny access; rate limit; clear stale session | P06/P09; NOT RUN |
| TS-01/WF-08 | Roles and permissions | TS-01 §3: `POST /company/roles` | M1 | AT-01-08: Reject escalation or last-owner removal | P04/P06; NOT RUN |
| TS-01/WF-09 | Employee deactivation | TS-01 §3: `POST /company/users/{id}/deactivate` | M1 | AT-01-09: Reject last-owner removal; retry external revocation safely | P06; NOT RUN |
| TS-01/WF-10 | Subscription lifecycle | TS-01 §3: `POST /platform/subscriptions/{id}/transition` | M1 | AT-01-10: Block unresolved over-limit downgrade; escalate expiry policy | P06; NOT RUN |
| TS-01/WF-11 | Custom fields | TS-01 §3: `POST /company/custom-fields` | M1 | AT-01-11: Reject unsafe type changes; archive referenced definition | P09; NOT RUN |
| TS-01/WF-12 | Printing templates | TS-01 §3: `PUT /company/printing-templates/{id}` | M5 | AT-01-12: Reject unsafe markup; preserve previous template | P02/P10; NOT RUN |
| TS-01/WF-13 | Notification settings | TS-01 §3: `PUT /company/notifications` | M7 | AT-01-13: Disable unavailable events; reject unauthorized recipients | P09; NOT RUN |
| TS-01/WF-14 | Trial data purge | TS-01 §3: `POST /company/trial-purge` | M7 | AT-01-14: Deny real data, uncertain isolation or fiscal submission | P09/trial isolation; NOT RUN |
| TS-01/WF-15 | Activity and audit | TS-01 §3: `GET /company/audit` | M1 | AT-01-15: Reject unauthorized access; redact secrets | P09; NOT RUN |
| TS-01/WF-16 | Sensitive approvals | TS-01 §3: `POST /company/approvals/{id}/decision` | M1 | AT-01-16: Reject stale, changed, expired or replayed approval | P04; NOT RUN |
| TS-01/WF-17 | User profile | TS-01 §3: `PATCH /me` | M1 | AT-01-17: Reject role, company or branch self-edit | P06; NOT RUN |

### 04B / TS-02 — MPR-05/06/10/18–19

Each row maps one canonical technical workflow. The listed denial/failure case is a minimum planned test; the source contract and normal path also require verification. No test has run.

| Qualified workflow ID | Feature | Source contract | Milestone | Planned acceptance test | Decision gate / status |
|---|---|---|---|---|---|
| TS-02/WF-01 | Master data | TS-02 §3: `/catalog/categories, /brands, /units, /attributes` | M3 | AT-02-01: Reject duplicate or invalid parent; archive referenced records | P01; NOT RUN |
| TS-02/WF-02 | Product creation | TS-02 §3: `POST /catalog/products` | M3 | AT-02-02: Show field errors; no partial catalogue write | P01/P02; NOT RUN |
| TS-02/WF-03 | Variants | TS-02 §3: `POST /catalog/products/{id}/variants` | M3 | AT-02-03: Reject duplicate combination or incompatible mode | P01; NOT RUN |
| TS-02/WF-04 | Units and conversions | TS-02 §3: `PUT /catalog/items/{id}/units` | M3 | AT-02-04: Reject incompatible dimension or historical reinterpretation | P01; NOT RUN |
| TS-02/WF-05 | Tax and discount setup | TS-02 §3: `/catalog/tax-categories, /discount-categories` | M3 | AT-02-05: Reject unsupported stacking or unlawful tax order | P02; NOT RUN |
| TS-02/WF-06 | Product pricing | TS-02 §3: `PATCH /catalog/items/{id}/prices` | M3 | AT-02-06: Reject stale version or invalid price | P02; NOT RUN |
| TS-02/WF-07 | Bulk price preview | TS-02 §3: `POST /catalog/price-batches/preview` | M3 | AT-02-07: Show invalid rows; do not mutate | P02; NOT RUN |
| TS-02/WF-08 | Bulk price confirmation | TS-02 §3: `POST /catalog/price-batches/{id}/confirm` | M3 | AT-02-08: Rollback entire batch on conflict; request new preview | P02; NOT RUN |
| TS-02/WF-09 | Price reversal | TS-02 §3: `POST /catalog/price-batches/{id}/reverse` | M3 | AT-02-09: Reject subsequent changes; require new reviewed preview | P02; NOT RUN |
| TS-02/WF-10 | Catalogue import | TS-02 §3: `POST /catalog/imports; POST /catalog/imports/{id}/confirm` | M3 | AT-02-10: Return row errors; no ambiguous overwrite or stock posting | P01/P09; NOT RUN |
| TS-02/WF-11 | Catalogue list and export | TS-02 §3: `GET /catalog/products; GET /catalog/exports` | M3 | AT-02-11: Reject forbidden fields; escape spreadsheet formulas | P09; NOT RUN |
| TS-02/WF-12 | Barcode generation | TS-02 §3: `POST /catalog/barcode-labels` | M5 | AT-02-12: Reject invalid dimensions or missing barcode | P10; NOT RUN |
| TS-02/WF-13 | Quick stock and opening stock | TS-02 §3: `Inventory service contract (TS-03 v1.0 available review draft; contract approval pending)` | M3 | AT-02-13: Reject insufficient stock or duplicate request; no direct quantity edit | P01; NOT RUN |
| TS-02/WF-14 | Archive product | TS-02 §3: `POST /catalog/products/{id}/archive` | M3 | AT-02-14: Reject unsafe deletion; show remaining stock warning | P09; NOT RUN |
| TS-02/WF-15 | Image and custom fields | TS-02 §3: `POST /catalog/products/{id}/image; PATCH custom fields` | M3 | AT-02-15: Reject unsafe upload or invalid custom field | P09; NOT RUN |
| TS-02/WF-16 | Checkout price resolution | TS-02 §3: `Internal pricing service` | M3 | AT-02-16: Reject unauthorized override; revalidate at posting | P02; NOT RUN |

### 04C / TS-03 — MPR-06/07/11/17–19

| ID | Feature | Delivery / gate | Source acceptance or contract |
|---|---|---|---|
| INV-F01 | Stock of Goods: Code, Product, SKU/Barcode, UOM, Brand, Quantity, Resv Qty, Created At, Purchase Price, Sale Price; search and sortable headings; filter control | M3; Initial except reservations | See TS-03 acceptance cases |
| INV-F02 | Filter Export, Excel and PDF icons: export authorized filtered records, explicit scope and cost redaction | M3; Initial | See TS-03 acceptance cases |
| INV-F03 | Import Excel and Import History: validated opening or adjustment import with row results and posting references | M3; Initial | See TS-03 acceptance cases |
| INV-F04 | Stock Update: launch controlled adjustment workflow; never overwrite ledger balance | M3; Initial | See TS-03 acceptance cases |
| INV-F05 | Stock Transfer: Add Stock Transfer, search/filter, Code, From Branch, To Branch, Date, Created At, Status, Action; empty state and page size | Deferred; Future | See TS-03 acceptance cases |
| INV-F06 | Stock Audit: Add Stock Audit, search/filter, Code, Audit By, Audit Date, Status, Action; empty state and page size | M3; Initial | See TS-03 acceptance cases |
| INV-F07 | Stock History: ID, Product Name, SKU/Barcode, Brand, Unit, Quantity, Created At, Type, Narration; search/sort/filter, Excel/PDF icons, Stock Out label and POS order narration | M3; Initial | See TS-03 acceptance cases |
| INV-F08 | Opening stock and supplier receiving with discrepancy accountability | M3 (M4 receiving / M5 returns integration); Initial | See TS-03 acceptance cases |
| INV-F09 | Dispositions, linked and direct returns | M3 (M4 receiving / M5 returns integration); Initial | See TS-03 acceptance cases |
| INV-F10 | Low stock and valuation | M3; Initial subject to costing approval | See TS-03 acceptance cases |
| INV-F11 | Resv Qty: retain design readiness; hide or label not enabled, never imply active reservations | Deferred; Future | See TS-03 acceptance cases |

### 04D / TS-04 — MPR-12/13/18–19

| ID | Feature | Delivery / gate | Source acceptance or contract |
|---|---|---|---|
| M04-F01 | Calculate totals | M3; Initial candidate; approval required | Inclusive/exclusive and rounding fixtures; stale policy rejected |
| M04-F02 | Post obligation | M3; Phased / policy gated | 50,000 invoice with 20,000 payment leaves 30,000; retry no duplicate |
| M04-F03 | Record payment | M3; Initial candidate; approval required | Later 10,000 collection reduces AR not revenue |
| M04-F04 | Allocate settlement | M3; Initial candidate; approval required | One payment across two invoices; reject cross-party and over-allocation |
| M04-F05 | Apply credit or advance | M3; Initial candidate; approval required | Refund and allocation cannot consume same credit |
| M04-F06 | Post opening balance | M3; Phased / policy gated | Reject repeated opening marker |
| M04-F07 | Calculate inventory cost | M3; Phased / policy gated | 100 at 100 plus 50 at 130 = 110 average if approved |
| M04-F08 | Reverse posting | M3; Initial candidate; approval required | Replay rejected; closed period cannot edit |
| M04-F09 | Reconcile balances | M3; Initial candidate; approval required | AR/AP and inventory tie to control accounts |
| M04-F10 | Recover external payment | M3; Initial candidate; approval required | Timeout after remote acceptance does not double post |

### 04E / TS-05 — MPR-07/08/12/13

| ID | Feature | Delivery / gate | Source acceptance or contract |
|---|---|---|---|
| M05-F01 | Vendor category | M4; Initial candidate; approval required | Duplicate name rejected |
| M05-F02 | Vendor profile | M4; Initial candidate; approval required | Archive retains purchase history |
| M05-F03 | Vendor import | M4; Initial candidate; approval required | Retry no duplicate suppliers |
| M05-F04 | Credit agreement | M4; Initial candidate; approval required | Limit is outstanding not cumulative turnover |
| M05-F05 | Purchase draft | M4; Initial candidate; approval required | Duplicate invoice ref detected at post |
| M05-F06 | Post direct purchase | M4; Initial candidate; approval required | 700k outstanding +500k purchase at 1m limit requires 200k upfront |
| M05-F07 | Purchase order | Deferred / separately approved phase; Phased / policy gated | PO alone never adds stock |
| M05-F08 | Goods received note | M4; Initial candidate; approval required | 100 expected/95 received/3 damaged =92 saleable |
| M05-F09 | Installment schedule | M4; Initial candidate; approval required | 300k at 30k weekly =10 weeks absent changes |
| M05-F10 | Vendor payment | M4; Initial candidate; approval required | Pending payment does not restore credit |
| M05-F11 | Vendor settlement | M4; Initial candidate; approval required | Reject over-allocation |
| M05-F12 | Goods return note | M4; Initial candidate; approval required | No automatic AP credit |
| M05-F13 | Purchase return credit | M4; Initial candidate; approval required | GRTN plus credit does not remove stock twice |
| M05-F14 | Vendor refund | M4; Initial candidate; approval required | Reject duplicate credit consumption |
| M05-F15 | Supplier statement | M4; Initial candidate; approval required | Tie to AP control account |

### 04F / TS-06 — MPR-09/10/12

| ID | Feature | Delivery / gate | Source acceptance or contract |
|---|---|---|---|
| M06-F01 | Customer category | M5; Initial candidate; approval required | Referenced history preserved |
| M06-F02 | Customer profile and quick add | M5; Initial candidate; approval required | Cashier cannot self-grant credit |
| M06-F03 | Customer import | M5; Initial candidate; approval required | Ambiguous phone match not auto-merged |
| M06-F04 | Product search | M5; Initial candidate; approval required | Leading zeros retained; negative badge not permission to oversell |
| M06-F05 | Draft cart | M5; Initial candidate; approval required | Multiple tabs independent; no reservation initially |
| M06-F06 | Quotation | Deferred / separately approved phase; Phased / policy gated | Expired quote requires revalidation |
| M06-F07 | Sales order / clone | Deferred / separately approved phase; Phased / policy gated | Clone never duplicates payment or invoice |
| M06-F08 | Checkout preview | M3 basic / M5 expanded; Initial candidate; approval required | Stale price requires reconfirmation |
| M06-F09 | Cash checkout | M3 basic / M5 expanded; Phased / policy gated | 50 tendered 100 yields 50 change |
| M06-F10 | Credit / partial / split checkout | M5; Initial candidate; approval required | Concurrent credit checks cannot exceed limit |
| M06-F11 | Pay later / awaiting payment | M5; Initial candidate; approval required | No hidden walk-in credit; status distinct |
| M06-F12 | External card payment | M5; Initial candidate; approval required | Ambiguous response does not duplicate checkout |
| M06-F13 | Customer payment | M5; Initial candidate; approval required | Later collection not new sale |
| M06-F14 | Customer settlement | M5; Initial candidate; approval required | No duplicate cash |
| M06-F15 | POS summary and statements | M5; Initial candidate; approval required | Due amount reconciles AR |
| M06-F16 | Keyboard and print | M5; Initial candidate; approval required | F10 payment, F2 hold, F9 pay, F8 pay/print proposed; scanner no accidental checkout |

### 04G / TS-07 — MPR-10/11/12

| ID | Feature | Delivery / gate | Source acceptance or contract |
|---|---|---|---|
| M07-F01 | Invoice search | M3 basic / M5 expanded; Initial candidate; approval required | Cross-tenant invoice not returned |
| M07-F02 | Invoice print and export | M3 basic / M5 expanded; Initial candidate; approval required | Historical reprint unchanged |
| M07-F03 | Select source invoices | M3 basic / M5 expanded; Initial candidate; approval required | Different prices remain distinct |
| M07-F04 | Linked return draft | M3 basic / M5 expanded; Initial candidate; approval required | No stock or refund yet |
| M07-F05 | Multi-invoice return | M5; Initial candidate; approval required | Ali selects bills 2,4,5; no merged price |
| M07-F06 | Direct stock-only return | M5; Initial candidate; approval required | No automatic refund/AR/fiscal credit |
| M07-F07 | Match direct return later | M5; Initial candidate; approval required | Retry no duplicate movement |
| M07-F08 | Return disposition | M3 basic / M5 expanded; Initial candidate; approval required | Damaged item not saleable |
| M07-F09 | Apply customer credit | M5; Initial candidate; approval required | Unpaid return reduces AR only once |
| M07-F10 | Customer refund | M3 basic / M5 expanded; Initial candidate; approval required | No duplicate refund or credit allocation |
| M07-F11 | Reverse/correct return | M3 basic / M5 expanded; Initial candidate; approval required | No deletion of posted return |
| M07-F12 | Return lists and settlement detail | M5; Initial candidate; approval required | POS and sales do not double count |

### 04H / TS-08 — MPR-12–15

| ID | Feature | Delivery / gate | Source acceptance or contract |
|---|---|---|---|
| M08-F01 | Cash/bank accounts | M3 core / M6 UI; Initial candidate; approval required | Referenced account cannot delete |
| M08-F02 | Receive voucher | M6; Initial candidate; approval required | POS receipt reprint no new cash |
| M08-F03 | Payment voucher | M6; Initial candidate; approval required | Supplier payment not expense |
| M08-F04 | Voucher print and ledger modal | M6; Initial candidate; approval required | Debit equals credit |
| M08-F05 | Journal voucher | M6 conditional phase; Phased / policy gated | Reject unbalanced or direct AR bypass |
| M08-F06 | Opening account balance | M3 core / M6 UI; Initial candidate; approval required | Existing opening corrected via journal |
| M08-F07 | Financial year | M3 core / M6 UI; Initial candidate; approval required | Closed period posting rejected |
| M08-F08 | Expense category | M6; Initial candidate; approval required | Referenced expenses retained |
| M08-F09 | Expense draft/post | M6; Initial candidate; approval required | Pending expense no cash effect |
| M08-F10 | Expense import | M6; Initial candidate; approval required | No silent mass posting |
| M08-F11 | Cash/bank transfer | M6; Initial candidate; approval required | No income or expense |
| M08-F12 | Shift open/close | M6; Initial candidate; approval required | Prior collection included; card excluded from cash |
| M08-F13 | Bank reconciliation | M6 conditional phase; Phased / policy gated | Duplicate bank match rejected |
| M08-F14 | Financial statements | M6 conditional phase; Phased / policy gated | Trial balance ties to journal totals |

### 04I / TS-09 — MPR-15/16

| ID | Feature | Delivery / gate | Source acceptance or contract |
|---|---|---|---|
| M09-F01 | Dashboard metrics | M6; Initial candidate; approval required | 450k sales +90k prior collections not 540k sales |
| M09-F02 | Report catalogue/favourites | M6; Initial candidate; approval required | Revoked report hidden and API denied |
| M09-F03 | Sales reports | M6; Initial candidate; approval required | Returns and discounts reconcile |
| M09-F04 | Purchase reports | M6; Initial candidate; approval required | Receipt not duplicate purchase |
| M09-F05 | Inventory reports | M6; Initial candidate; approval required | Valuation ties to ledger |
| M09-F06 | Accounting reports | M6; Phased / policy gated | Balanced trial balance |
| M09-F07 | Export/drill-down | M6; Initial candidate; approval required | Export totals equal same cutoff report |
| M09-F08 | Preventive alert | M7; Initial candidate; approval required | Repeated event no duplicate alert |
| M09-F09 | Alert resolution | M7; Initial candidate; approval required | No financial mutation |
| M09-F10 | Customer notification | M7; Initial candidate; approval required | Rollback produces no notification |
| M09-F11 | Daily summary schedule | M7; Initial candidate; approval required | Timezone cutoff correct |
| M09-F12 | Delivery retry | M7; Initial candidate; approval required | Ambiguous delivery reconciled before retry |

### 04J / TS-10 — MPR-17/20

| ID | Feature | Delivery / gate | Source acceptance or contract |
|---|---|---|---|
| M10-F01 | Regime onboarding | M8; Initial candidate; approval required | No live activation without sign-off |
| M10-F02 | Tax mapping | M8; Initial candidate; approval required | Missing mandatory mapping blocks applicable issuance |
| M10-F03 | Sandbox certification | M8; Phased / policy gated | No live endpoint used |
| M10-F04 | Fiscal intent | M8; Phased / policy gated | One intent per required document |
| M10-F05 | Submit invoice | M8; Initial candidate; approval required | No assumed remote idempotency |
| M10-F06 | Reconcile uncertain outcome | M8; Initial candidate; approval required | Timeout after acceptance no duplicate issuance |
| M10-F07 | Fiscal print | M8; Phased / policy gated | No fabricated official number |
| M10-F08 | Fiscal correction | M8; Phased / policy gated | Multi-invoice return may require separate notes |
| M10-F09 | Fiscal reconciliation | M8; Phased / policy gated | Payment status separate |
| M10-F10 | Cutover and contingency | M8; Phased / policy gated | No duplicate live submission from old/new systems |

### Master requirement coverage

Each group lists its target (.01), mandatory control/acceptance (.02) and pending decision (.03) IDs explicitly. Delivery does not approve a .03 policy; the P01–P10 register assigns decisions to affected milestones.

| Canonical Master requirement IDs | Delivery and decision gate |
|---|---|
| MPR-01.01 / MPR-01.02 / MPR-01.03 | M1/M7/M8 |
| MPR-02.01 / MPR-02.02 / MPR-02.03 | M1 |
| MPR-03.01 / MPR-03.02 / MPR-03.03 | M3/M5/M7 |
| MPR-04.01 / MPR-04.02 / MPR-04.03 | M1 |
| MPR-05.01 / MPR-05.02 / MPR-05.03 | M3/M5 |
| MPR-06.01 / MPR-06.02 / MPR-06.03 | M2/M3 |
| MPR-07.01 / MPR-07.02 / MPR-07.03 | M4 |
| MPR-08.01 / MPR-08.02 / MPR-08.03 | M4 |
| MPR-09.01 / MPR-09.02 / MPR-09.03 | M5 |
| MPR-10.01 / MPR-10.02 / MPR-10.03 | M2/M3/M5 |
| MPR-11.01 / MPR-11.02 / MPR-11.03 | M2/M3/M5 |
| MPR-12.01 / MPR-12.02 / MPR-12.03 | M3–M6 |
| MPR-13.01 / MPR-13.02 / MPR-13.03 | M3/M6 |
| MPR-14.01 / MPR-14.02 / MPR-14.03 | M6 |
| MPR-15.01 / MPR-15.02 / MPR-15.03 | M6 |
| MPR-16.01 / MPR-16.02 / MPR-16.03 | M7 |
| MPR-17.01 / MPR-17.02 / MPR-17.03 | M0–M8 |
| MPR-18.01 / MPR-18.02 / MPR-18.03 | M0–M8 |
| MPR-19.01 / MPR-19.02 / MPR-19.03 | M0–M8 |
| MPR-20.01 / MPR-20.02 / MPR-20.03 | M8 conditional; other future scope deferred |

### First commercial release ID disposition (proposed for owner approval)

This overlay controls the **first-release boundary**, not the full delivery assignment above or the accepted source contracts. **Mandatory** means the stated feature must pass its approved requirement-to-implementation-to-test mapping for this release. **Conditional** means it must pass if the owner-approved operating model or verified law makes it applicable; a documented, qualified non-applicability decision is required otherwise. **Proposed deferred** means the ID remains in the complete documented scope and may move beyond first release only with an explicit owner decision, date, rationale and affected acceptance cases. No partial M3–M7 milestone is called complete on a first-release pass. A feature that combines minimum and later behavior needs an approved, testable slice; ambiguous combined behavior blocks its affected release decision.

| Source feature family | Mandatory first release | Conditional first release | Proposed deferred beyond first release |
|---|---|---|---|
| 04C/TS-03 | INV-F01, INV-F02, INV-F03, INV-F04, INV-F06, INV-F07, INV-F08, INV-F09, INV-F10 | None | INV-F05, INV-F11 (future branch transfer/reservations) |
| 04D/TS-04 | M04-F01, M04-F02, M04-F03, M04-F04, M04-F05, M04-F07, M04-F08, M04-F09 | M04-F06 (legacy opening balances), M04-F10 (external payment recovery if integrated) | None |
| 04E/TS-05 | M05-F02, M05-F04, M05-F05, M05-F06, M05-F08, M05-F10, M05-F11, M05-F15 | None | M05-F01, M05-F03, M05-F07, M05-F09, M05-F12, M05-F13, M05-F14 (category/import/PO/installments/purchase returns and refund; owner/accountant must approve business handling before deferral) |
| 04F/TS-06 | M06-F02, M06-F04, M06-F05, M06-F08, M06-F09, M06-F10, M06-F11, M06-F13, M06-F14, M06-F15, M06-F16 | M06-F12 (external card integration if offered) | M06-F01, M06-F03, M06-F06, M06-F07 (category/import/quotation/order/clone) |
| 04G/TS-07 | M07-F01, M07-F02, M07-F03, M07-F04, M07-F05, M07-F06, M07-F07, M07-F08, M07-F09, M07-F10, M07-F11, M07-F12 | None | None |
| 04H/TS-08 | M08-F01, M08-F06, M08-F07, M08-F08, M08-F09, M08-F12 | M08-F11 (cash/bank transfer when used) | M08-F02, M08-F03, M08-F04, M08-F05, M08-F10, M08-F13, M08-F14 (voucher UI/import/advanced statements; underlying balanced postings are mandatory) |
| 04I/TS-09 | M09-F01, M09-F03, M09-F04, M09-F05, M09-F06 | M09-F07 (export if approved; private, reconciled and safe) | M09-F02, M09-F08, M09-F09, M09-F10, M09-F11, M09-F12 (report favourites and notifications; M2 worker/operational recovery still mandatory where used) |
| 04J/TS-10 | None | M10-F01, M10-F02, M10-F03, M10-F04, M10-F05, M10-F06, M10-F07, M10-F08, M10-F09, M10-F10 (all applicable fiscal obligations before regulated pilot/cutover) | None; non-applicability is an evidence-backed regulatory decision, not deferral |

| Source workflow family | Mandatory first release | Conditional first release | Proposed deferred beyond first release |
|---|---|---|---|
| 04A/TS-01 | TS-01/WF-01, TS-01/WF-02, TS-01/WF-03, TS-01/WF-04, TS-01/WF-06, TS-01/WF-07, TS-01/WF-08, TS-01/WF-09, TS-01/WF-10, TS-01/WF-15, TS-01/WF-16, TS-01/WF-17 | None | TS-01/WF-05, TS-01/WF-11, TS-01/WF-12, TS-01/WF-13, TS-01/WF-14 (designations/custom fields/templates/notifications/trial purge; secure default invoice rendering and audit remain mandatory) |
| 04B/TS-02 | TS-02/WF-01, TS-02/WF-02, TS-02/WF-04, TS-02/WF-05, TS-02/WF-06, TS-02/WF-10, TS-02/WF-11, TS-02/WF-13, TS-02/WF-14, TS-02/WF-16 | TS-02/WF-12 (barcode label output if required by approved hardware workflow; barcode scanning itself is mandatory) | TS-02/WF-03, TS-02/WF-07, TS-02/WF-08, TS-02/WF-09, TS-02/WF-15 (variants/bulk price workflow/images/custom fields; approved catalog/UOM/pricing and import remain mandatory) |

Recorded cash/card/other payment methods required by the historical Phase 1 SOW remain first-release acceptance; conditional M06-F12 concerns external card-provider integration, not permission to collect card credentials or omit accurate recorded payment status. A provider-backed method is offered only after its signature, settlement, callback and uncertain-outcome controls pass. Cross-cutting MPR-17.02, MPR-18.02 and MPR-19.02 controls apply to every first-release slice. MPR-01–16 .03 decisions remain gates, not automatic approvals. The initial retail/wholesale use case requires owner/accountant sign-off on supplier and customer credit, installment and purchase-return handling; a proposed deferral cannot conceal a mandatory operational or accounting obligation. Original Phase 1 scanner, invoice, permission, tenant, return, report and 3,000+ item acceptance remain first-release gates. Exact source ID → approved slice/code path → normal/failure/concurrency/security test ID → execution result → owner disposition belongs in each approved FULL/LITE milestone plan; this inventory alone is not verified acceptance.

### Explicit deferrals and conflicts

Multi-branch/stock transfers, reservations, offline sync, ecommerce, loyalty, mobile, payroll, forecasting, AI/API expansion and automated subscription billing are not initial commitments (Master §20, 04A/04C). PO, quotations/sales orders and clone, advanced bank reconciliation, manual journals and financial statements retain phased/policy-gated status; mandatory accounting primitives and reconciliation are not deferred. Trial purge requires isolated disposable workspace policy; no production purge. Unsupported notification events remain disabled. FBR is conditional on verified applicability, not optional where mandatory. Source 04H expense import candidate is sequenced after single-expense posting and approval; 04D phased obligation/cost/opening and 04F phased cash checkout are prerequisites for relevant core flows, not permission to skip them. 04H expense acceptance says pending expense no cash effect; TS-08 r2 further distinguishes unpaid recognition and settlement. Preserve both; owner/accountant approve precise lifecycle. The matrix covers explicit IDs and WF headings, not every unnumbered screenshot/UI detail; repo reviewer must reconcile unnumbered requirements, audit feature matrix and exact technical acceptance IDs before approval.

## 6. Decision and readiness register

| Gate | Decision | Responsible reviewer | Blocks |
|---|---|---|---|
| P01 | Costing, negative stock, count/backdating, quantity precision | Owner + accountant | M2/M3/M4/M5 posting |
| P02 | Rounding, tax, currency, numbering period/gaps | Owner + accountant | M2/M3 and fiscal |
| P03 | Account mappings, recognition, expense tax/payee | Accountant + owner | M3/M4/M5/M6 |
| P04 | Payment evidence, refunds, credit and approvals | Owner + accountant/provider | M1 approvals, M2–M6 affected flows |
| P05 | Installment allocation, new purchases, rescheduling | Owner + accountant | M4 schedules |
| P06 | Entitlement seats, downgrade, recovery | Owner | M1 |
| P07 | Hosting/provider/region, budget, recovery and latency | Owner + engineering | M0 environment, M7 release |
| P08 | Current fiscal regime, correction, outage and contingency | Accountant + integrator + owner | Applicable live pilot/release |
| P09 | Retention, export/privacy, residency | Owner + qualified adviser | M0/M1/M3/M6/M7 affected scope |
| P10 | Printer/scanner, pilot workload and acceptance | Owner + operators | M5/M7 |

All pending; no assumed default approval. Proposed RPO 15 min/RTO 4 h and 3,000+ active items are architecture review targets, not measured SLA. Record owner decision, date, rationale, affected IDs and tests in repo before affected implementation. D06–D10 structural acceptance does not close AT-D06–10 runtime evidence.

### Definition of done (applies independently to every milestone)

| State | Evidence required |
|---|---|
| Documentation ready | Scope, IDs, dependencies, decisions, risks, acceptance tests and approved LITE/FULL plan |
| Implementation complete | Approved code changes, migrations and tests authored; no unresolved scope deviation; exact changed paths recorded |
| Verified acceptance | Required commands/exits, actual PostgreSQL/security/concurrency evidence where applicable, reconciliation, regression and fresh-session reviewer findings resolved; owner accepts |
| Production ready | Operational, migration, restore, security, performance, compliance and rollback gates for intended release passed; separate explicit deployment approval |

Internal synthetic testing and M7 non-live UAT are not a business pilot. Controlled live pilot requires M7 readiness plus applicable M8.1–M8.3 fiscal readiness, verified controls, reconciled opening data, trained operators, support and rollback plan, followed by separate owner authorization. Live pilot acceptance precedes M8.4 final cutover preparation. Commercial production additionally requires agreed service/operational obligations and explicit release authorization. No automatic deployment. Independent reviewer must inspect actual diff and evidence, not rely on implementer's summary. Owner alone marks COMPLETE. Preserve untracked work; explicit approved Git paths only, no staging/commit/push without permission.

## 7. Effort and uncertainty

These are provisional **planning envelopes**, not observed velocity, quotations or delivery dates. One primary full-stack developer uses Codex for bounded implementation, test drafting and repeated UI work, with human review and actual PostgreSQL/browser evidence. Assume 40 engineering hours per person-week. Existing checkout, receipt, return, invoice, CRUD and UI components are reused; M2 posting/worker and M0 test fixtures are built once and extended across modules. Package ranges allocate implementation, testing, debugging, migration/rehearsal and independent review fixes. A single integration/uncertainty allowance is distributed within the workstream totals; do not add 15–25% again to each row or add the first-release share to full effort. No empirical Codex speed multiplier or parallel staffing is assumed. Re-baseline after M0 from measured setup, test, migration and review throughput, then after each milestone. Major data remediation or scope change requires a new estimate.

The **first-release share** is the approved minimum slice proposed in §5 and is contained within the **full package** range. Zero means the package is proposed for later completion, subject to owner approval; it does not erase its source IDs. A partially delivered package/milestone remains PARTIAL. M8.4 common post-pilot cutover preparation is included in both non-fiscal T2 and T3 totals. M8.1–M8.3 add 8–16 weeks only where fiscal integration applies. Hours are exactly person-weeks × 40; first-release and full totals are cumulative, not additive.

| Sub-milestone | Engineering work | Full package hours | Full person-weeks | First-release share, person-weeks | Status |
|---|---|---:|---:|---:|---|
| M0/0.1 | Baseline and toolchain inventory | 20–40 | 0.5–1 | 0.5–1 | Planned; NOT RUN |
| M0/0.2 | Isolated PostgreSQL and fixtures | 40–80 | 1–2 | 1–2 | Planned; NOT RUN |
| M0/0.3 | CI, tests and scans | 80–120 | 2–3 | 2–3 | Planned; NOT RUN |
| M0/0.4 | Migration and restore rehearsal | 20–40 | 0.5–1 | 0.5–1 | Planned; NOT RUN |
| **M0 subtotal** | | **160–280** | **4–7** | **4–7** | |
| M1/1.1 | Identity, tenant queries and cache | 60–100 | 1.5–2.5 | 1.5–2.5 | Planned; NOT RUN |
| M1/1.2 | Tenant FKs, RLS and runtime role | 60–100 | 1.5–2.5 | 1.5–2.5 | Planned; NOT RUN |
| M1/1.3 | Onboarding, roles, seats and approvals | 80–140 | 2–3.5 | 2–3.5 | Planned; NOT RUN |
| M1/1.4 | Audit and employee lifecycle | 40–60 | 1–1.5 | 1–1.5 | Planned; NOT RUN |
| **M1 subtotal** | | **240–400** | **6–10** | **6–10** | |
| M2/2.1 | Unit of work, schemas and idempotency | 60–100 | 1.5–2.5 | 1.5–2.5 | Planned; NOT RUN |
| M2/2.2 | Locks and document counter | 60–100 | 1.5–2.5 | 1.5–2.5 | Planned; NOT RUN |
| M2/2.3 | Snapshots, audit and reversals | 40–80 | 1–2 | 1–2 | Planned; NOT RUN |
| M2/2.4 | Outbox and persistent worker | 60–120 | 1.5–3 | 1.5–3 | Planned; NOT RUN |
| M2/2.5 | Existing-flow adapters and regression | 60–80 | 1.5–2 | 1.5–2 | Planned; NOT RUN |
| **M2 subtotal** | | **280–480** | **7–12** | **7–12** | |
| M3/3.1 | Catalog, UOM, prices and imports | 200–360 | 5–9 | 2–3 | Planned; NOT RUN |
| M3/3.2 | Inventory, counts and valuation | 160–280 | 4–7 | 2–3 | Planned; NOT RUN |
| M3/3.3 | Financial posting and allocation | 240–400 | 6–10 | 5–8 | Planned; NOT RUN |
| M3/3.4 | Cash checkout and return integration | 120–200 | 3–5 | 2–4 | Planned; NOT RUN |
| M3/3.5 | Reconciliation and snapshots | 120–200 | 3–5 | 2–3 | Planned; NOT RUN |
| **M3 subtotal** | | **840–1440** | **21–36** | **13–21** | |
| M4/4.1 | Supplier profile and agreement | 80–120 | 2–3 | 1–1.5 | Planned; NOT RUN |
| M4/4.2 | Direct purchase and receipt | 160–280 | 4–7 | 2–3 | Planned; NOT RUN |
| M4/4.3 | AP, payment and statements | 200–320 | 5–8 | 2–3.5 | Planned; NOT RUN |
| M4/4.4 | Installment schedules | 120–200 | 3–5 | 0–0 | Planned; NOT RUN |
| M4/4.5 | Purchase returns and refunds | 120–240 | 3–6 | 0–0 | Planned; NOT RUN |
| **M4 subtotal** | | **680–1160** | **17–29** | **5–8** | |
| M5/5.1 | Customer, search and POS input | 120–200 | 3–5 | 1–2 | Planned; NOT RUN |
| M5/5.2 | Credit/split and payment evidence | 200–360 | 5–9 | 3–4 | Planned; NOT RUN |
| M5/5.3 | Collections and statements | 120–200 | 3–5 | 1–2 | Planned; NOT RUN |
| M5/5.4 | Advanced returns and credits | 200–360 | 5–9 | 2–3 | Planned; NOT RUN |
| M5/5.5 | Invoice search and print | 120–160 | 3–4 | 1–2 | Planned; NOT RUN |
| **M5 subtotal** | | **760–1280** | **19–32** | **8–13** | |
| M6/6.1 | Accounts, vouchers and shifts | 160–280 | 4–7 | 1–2 | Planned; NOT RUN |
| M6/6.2 | Paid and unpaid expenses | 160–280 | 4–7 | 2–3 | Planned; NOT RUN |
| M6/6.3 | Safe expense import | 80–160 | 2–4 | 0–0 | Planned; NOT RUN |
| M6/6.4 | Reconciled reports and exports | 160–280 | 4–7 | 2–3 | Planned; NOT RUN |
| M6/6.5 | Phased accounting views | 120–160 | 3–4 | 0–0 | Planned; NOT RUN |
| **M6 subtotal** | | **680–1160** | **17–29** | **5–8** | |
| M7/7.1 | Alerts and notification rules | 80–120 | 2–3 | 0–0 | Planned; NOT RUN |
| M7/7.2 | Worker operations and runbooks | 80–120 | 2–3 | 1–2 | Planned; NOT RUN |
| M7/7.3 | Load and hardware verification | 80–120 | 2–3 | 1–2 | Planned; NOT RUN |
| M7/7.4 | Non-live UAT and restore dossier | 80–120 | 2–3 | 1–2 | Planned; NOT RUN |
| **M7 subtotal** | | **320–480** | **8–12** | **3–6** | |
| M8/8.1 | Regime verification support | 40–80 | 1–2 | 0–0 | Planned; NOT RUN |
| M8/8.2 | Config, mapping and sandbox | 80–160 | 2–4 | 0–0 | Planned; NOT RUN |
| M8/8.3 | Fiscal adapter and recovery | 200–400 | 5–10 | 0–0 | Planned; NOT RUN |
| M8/8.4 | Post-pilot cutover preparation | 40–120 | 1–3 | 1–3 | Planned; NOT RUN |
| **M8 subtotal** | | **360–760** | **9–19** | **1–3** | |
| **T1 M0–M2 foundation** | Cumulative | **680–1160** | **17–29** | **17–29** | Planning only |
| **T2 first commercial release** | Cumulative M0–M7 minimum plus M8.4 common cutover; no fiscal | **2080–3520** | **52–88** | **52–88** | Planning only |
| **T3 complete documented scope** | Cumulative full M0–M7 plus M8.4; separately proposed MPR-20 future scope excluded | **4000–6800** | **100–170** | **52–88 contained** | Planning only |
| **Applicable fiscal increment M8.1–M8.3** | Regulatory mapping, sandbox and fiscal adapter/recovery | **320–640** | **8–16** | **Conditional** | Planning only |
| **T2 with applicable fiscal / T3 with applicable fiscal** | Cumulative | **2400–4160 / 4320–7440** | **60–104 / 108–186** | **Conditional** | Planning only |

The first-release M3–M7 allocations are 13–21, 5–8, 8–13, 5–8 and 3–6 person-weeks respectively, plus T1 17–29 and common M8.4 1–3 = T2 52–88. Completing all retained M3–M7 packages plus common M8.4 yields T3 100–170. Current fiscal applicability must be verified before the live pilot; applicable M8.1–M8.3 add 8–16 weeks to either cumulative target. M8.4 follows separately authorized and accepted live pilot and assumes bounded cutover preparation, not an assumed live pilot duration. Deferred installment, return, import, notification and expanded accounting work is included in T3, not charged to T2. If the owner rejects a deferral or a combined feature cannot be safely sliced, revise T2, its critical path and estimate before approval.

Specialist effort is **excluded** from engineering totals: provisional accountant review/decisions across M3–M6: 80–160 specialist hours; regulatory/integrator review, sandbox certification and fiscal cutover advice for applicable M8: 100–240 specialist hours. These are planning allowances, not provider quotes or approved scope. Owner/operator UAT and training need separate scheduling. Waiting for owner/accountant policy, supplier/provider response, legal verification, credentials, certification, pilot authorization and live observations is **external elapsed time**, not engineering person-weeks, and has no defensible numeric range yet. Record requested/received decision dates and re-estimate when dependencies resolve.
## 8. Owner review and immediate next action

The owner accepted doc-r3 as the implementation planning baseline on 30 November 2026; D11 is resolved for roadmap sequencing. Prepare and separately approve a focused M0 FULL plan before implementation. Proposed first-release feature dispositions and deferrals remain owner decisions for affected milestones, not approved launch scope. D12 remains open while M0 evidence, affected policy approvals, runtime tests, independent implementation review and release decisions are outstanding. No runtime tests, Git staging/commit/push, deployment or legal verification occurred in the roadmap status update.
