# Executive summary - SMB POS codebase and architecture audit

Audit date: **2026-11-26 (Asia/Karachi)**. Audit-only; no implementation performed.

## Decision for the next architect

**Retain and improve the existing codebase.** It contains a substantial lean multi-tenant POS implementation with product/customer/supplier masters, a signed inventory ledger, supplier receipts, atomic checkout, invoices/PDF, linked returns/refunds and operational reports. It is not yet demonstrated to meet Phase 1 acceptance, and it is not an ERP/accounting platform.

The three original non-negotiables need further work: tenant isolation has a potential shared-browser cache leak and lacks deployed-policy proof; inventory traceability has inconsistent decrement locking and weak sale/return references; historical financial documents preserve amounts but not immutable identities/currency. Business operation permissions are broadly unenforced. Address these before layering credit/accounts and more financial workflows.

## Repository baseline

| Item | Observed baseline |
|---|---|
| Root | C:/Users/rizwan/Desktop/SMB-POS |
| Branch | main |
| Commit | 198a84635ce378bb89b25e4281ea0586732253a3 |
| Pre-existing tracked change | requirements.txt modified; Git reports binary 938 -> 2218 bytes due to encoding |
| Pre-existing untracked work | app/services/ai/, evals/, test_llm.py |
| Original scope | POS_Inventory_MVP_Requirements_Scope_of_Work.pdf, seven pages; milestones M1-M9 on page 6 |
| Instructions | frontend/AGENTS.md read; no application code written |
| New output | Only nine requested files in docs/audit/; no prior audit files existed |

The requirements change adds httpcore2, httpx2, jiter, openai, pypdf, sniffio and truststore pins; existing lines were not removed. Untracked AI work contains Pydantic insight schemas, four declarative eval examples and an external API smoke script. These were inspected as local work and preserved. No GitHub version was substituted for workspace evidence.

## Inspected layout and actual stack

- app/routes: 12 business router modules; app/services: 13 operational service modules plus untracked AI schema package; app/auth: identity/admin/unused permission checker; app/models: 20 tables; app/schemas: request/selected response definitions; app/database: SQLAlchemy connection/base.
- migrations: environment and 20 revisions, one static head 8f1e2d3c4b5a; no revision executed.
- frontend/app: 18 page routes; domain _components and _lib helpers; frontend/components: shared UI and query provider; frontend/proxy.ts and configuration.
- evals and test_llm.py: experimental AI work, not business workflow tests. database/ contains only generated cache, not an additional source/database schema.
- Root/frontend documentation, dependency manifests/lockfile, ignore rules and original PDF. Generated build/caches/node_modules/virtual environments excluded from application inventory; only narrowly relevant installed ReportLab parser source was read to verify S16 behavior.

| Technology | Repository evidence / version |
|---|---|
| Python runtime | Python project; no declared Python support range/runtime pin found. Cache filename is not treated as authoritative runtime evidence. |
| FastAPI | requirements.txt: fastapi==0.141.1 |
| SQLAlchemy / Alembic | SQLAlchemy==2.0.51; alembic==1.19.1 |
| Pydantic / Starlette / Uvicorn | 2.13.4 / 1.6.0 / 0.52.1 |
| PostgreSQL driver | psycopg==3.3.4 plus psycopg-binary==3.3.4; actual database server version UNVERIFIED |
| Supabase Python client | supabase==2.31.0 and related packages; identity handled server-side |
| PDF | reportlab==4.4.6; pypdf==6.16.2 in local dependency additions |
| Next.js / React | package.json and package-lock.json: 16.3.1 / 19.2.8 |
| TypeScript / Tailwind CSS | manifest major ranges ^5 / ^4; lockfile 5.9.3 / 4.3.3 |
| React Query / ESLint | lockfile 5.102.2 / 9.39.5 |
| UI | Base UI, shadcn, Lucide, Tailwind utility components |
| Experimental AI | openai==3.7.0; not integrated into operational app |

Versions above are repository declarations/lock resolutions, not a compatibility/security certification or proof of deployed versions. No dependency installation, upgrade or vulnerability-network scan occurred.

Architecture is a modular monolith: client-rendered Next.js screens -> cookie-authenticated FastAPI routers -> synchronous SQLAlchemy service queries -> PostgreSQL; Supabase external identity is separate. No independent repository layer, background job system, double-entry ledger or payment gateway was found.

## Phase 1 and feature classification

Document 02 assesses all PH1-01 through PH1-20 and M1-M9. M2/M4/M7 have complete narrow source functionality; other milestones remain partial. No workflow was certified in production. Scanner workflow, granular authorization, immutable invoice presentation, robust posting retries and required acceptance tests remain material Phase 1 gaps.

The matrix uses **261 assessments**: 88 original Phase 1 bullets; 165 expansion bullets after excluding numerical scenario-example lines; seven payment/voucher capabilities expressed in prose; one additional backend-only product-supplier association. Combined source bullets remain combined assessments, marked PARTIAL when a material constituent is absent. Overlapping Phase 1/expansion requirements are intentionally separate traceability rows; these are not 261 independent product modules. Supplier scenarios are analyzed narratively, not counted twice. No completion percentage is calculated.

| Implementation status | All rows | Phase 1 | Expansion/additional |
|---|---:|---:|---:|
| IMPLEMENTED | 75 | 68 | 7 |
| PARTIAL | 58 | 16 | 42 |
| BACKEND_ONLY | 1 | 0 | 1 |
| FRONTEND_ONLY | 0 | 0 | 0 |
| NOT_FOUND | 125 | 3 | 122 |
| UNVERIFIED | 2 | 1 | 1 |
| Total | 261 | 88 | 173 |

Verification is recorded separately: most feature evidence is STATIC_REVIEW; two rows explicitly require runtime evidence. Safe syntax/lint/type checks have their own TEST_PASSED results in document 07 and do not promote functional feature rows to tested status.

## Highest-priority findings

| ID | Severity | Observed evidence and plausible impact |
|---|---|---|
| S01 | CRITICAL, potential | Root QueryClient survives soft logout/login, keys omit tenant/user and logout does not clear it; another tenant may see cached data on a shared terminal. frontend/components/query-provider.tsx:6; frontend/components/ui/app-header.tsx:17. Runtime reproduction required. |
| S02 | HIGH | require_permission exists but no business route invokes it; authenticated users can call stock, price, refund, settings and user-creation operations. app/auth/permissions.py:10; app/routes/users.py:16. |
| S03 | HIGH | Stock adjustment checks balance without product lock; can race with adjustments/checkout and create negative stock. app/services/inventory_service.py:209. |
| S04 | HIGH | No durable posting idempotency; response loss after commit can duplicate sales/payments/receipts/partial returns. app/services/order_service.py:476; app/services/stock_receipt_service.py:147. |
| S05 | HIGH | Historical invoice output uses mutable party/product identity and business currency. app/services/invoice_service.py:133. |
| S06 | HIGH | Decimal input scale is unconstrained while quantities persist to three decimals; amount/quantity reconciliation can diverge. app/schemas/order.py:16; app/models/order_item.py:36. |
| S07/S08 | HIGH | Session refresh/revocation incomplete; deployed cookie/CSRF/RLS/DB-role security unverified and tenant composite FKs absent. app/routes/users.py:32; app/database/connection.py:21. |
| S10 | HIGH | Business setup lacks default roles/owner; Supabase user provisioning and profile commit are not atomic. app/services/business_service.py:26; app/services/user_service.py:67. |
| S12/S14 | HIGH | Valuation excludes archived stock and does not follow receipt costs; workflow tests and operational recovery evidence absent. app/services/report_service.py:541; frontend/package.json:5. |
| S16 | HIGH, potential | Unescaped customer fields enter ReportLab Paragraph; image markup can resolve resources, depending on deployed restrictions. app/services/invoice_service.py:369. No exploit attempted. |

Other findings cover free-text movement links/hidden actors, UTC vs Pakistan business days, hardcoded USD, sequence rollover, unpaginated lists, generic receive/opening accepting archived products and PDF/browser branding differences. Document 06 separates facts, inferences, missing controls and safe verification requirements.

## Reusable strengths

Retain profile-derived tenant predicates and explicit platform admin guard; master CRUD/archive screens; UUID/NUMERIC schemas; movement-derived stock; sorted product locking and server-priced atomic checkout; invoice uniqueness and monetary snapshots; locked partial returns with cumulative caps and final rounding reconciliation; supplier receipt source FKs; transaction-derived CRM/reporting; UI primitives and Alembic lineage. These are stronger foundations than replacing the product from scratch.

## Major expansion gaps

Supplier/customer credit requires new AP/AR subledgers, invoices/obligations, allocations, advances, due dates, agreements/schedules, limits, statements and aging. Existing receipt/payment rows cannot provide those semantics. Both supplied supplier scenarios are unsupported; document 03 includes acceptance arithmetic and design dependencies.

Purchasing lifecycle, UOM/variants/wholesale pricing, stock counts/quarantine/warehouses, cost layers/COGS, cash shifts/expenses/vouchers, chart of accounts/balanced journals/period locks, approvals/change history, notifications and commercial recovery/monitoring remain largely absent. These are expansion gaps, not automatically Phase 1 failures. FBR is explicitly deferred.

## Safe verification performed

- Python AST parse: **89 files passed**, without imports or bytecode writes.
- Existing ESLint: **exit 0; 0 errors, 17 warnings**, no fixes.
- TypeScript --noEmit --incremental false: **exit 0**, no emitted artifacts.
- Audit CSV: 261 unique IDs, 14 required columns, valid allowed classifications and UTF-8 round-trip checked.
- Source citation path/line bounds and inventory coverage checked during document review.

No business unit/integration/E2E test suite or isolated DB fixture was found. test_llm.py was not run because it calls an external service at import/top level. No migrations, application runtime, production requests, build/deployment, commits or pushes were performed.

## Recommended next steps

1. Review S01/S02/S16 and establish isolated regression cases; enforce tenant session and operation boundaries.
2. Prove stock/posting precision, locks, atomicity and idempotency; freeze invoice identity/currency.
3. Close original Phase 1 scanner/onboarding/reporting/acceptance gaps with realistic 3,000+ product fixtures.
4. Obtain owner decisions on credit, UOM, costing, approvals, cash operations and Balansa workflows.
5. Prepare additive purchase/AP/AR/payment-allocation architecture, then accounting/reporting/notifications.
6. Rehearse migrations and restoration and establish CI/monitoring before commercial rollout.

Document 09 supplies advisory dependencies and preservation considerations, not an approved implementation plan.

## Limitations

No production database/service/deployment or customer data inspected. Deployed RLS/grants/backups/configuration, provider account settings, runtime compatibility and concurrency behavior remain unverified. No Balansa screenshots found, so direct visual comparison was not performed. No browser/scanner/print/PDF rendering performed. Original PDF scope was text-extracted only; visual layout is irrelevant to the requirements mapping and was not certified. No external security scan or legal/tax/FBR compliance determination.

The audit documents source evidence and plausible failure modes. It does not assert actual data leakage, successful exploitation or production correctness.

## Deliverables

1. [Executive summary](01_EXECUTIVE_SUMMARY.md)
2. [Phase 1 requirements and milestones](02_PHASE1_REQUIREMENTS_AUDIT.md)
3. [ERP expansion gaps and supplier scenarios](03_ERP_EXPANSION_GAP_ANALYSIS.md)
4. [Database, entity, ER and migration inventory](04_DATABASE_AND_ARCHITECTURE_AUDIT.md)
5. [API, request schema, route and component inventory](05_API_AND_FRONTEND_INVENTORY.md)
6. [Security and integrity findings](06_SECURITY_AND_DATA_INTEGRITY_AUDIT.md)
7. [Workflow traces, checks and runtime verification](07_WORKFLOW_AND_TESTING_AUDIT.md)
8. [Machine-readable feature matrix](08_FEATURE_MATRIX.csv)
9. [Implementation readiness advisory](09_IMPLEMENTATION_READINESS.md)

## Final Git status

Audit-created files are under docs/audit; all other listed changes pre-date the audit. No application source, dependencies, database records/schema or deployment was modified by this work. Existing requirements/AI/eval changes were preserved.

```text
 M requirements.txt
?? app/services/ai/__init__.py
?? app/services/ai/schemas.py
?? docs/audit/01_EXECUTIVE_SUMMARY.md
?? docs/audit/02_PHASE1_REQUIREMENTS_AUDIT.md
?? docs/audit/03_ERP_EXPANSION_GAP_ANALYSIS.md
?? docs/audit/04_DATABASE_AND_ARCHITECTURE_AUDIT.md
?? docs/audit/05_API_AND_FRONTEND_INVENTORY.md
?? docs/audit/06_SECURITY_AND_DATA_INTEGRITY_AUDIT.md
?? docs/audit/07_WORKFLOW_AND_TESTING_AUDIT.md
?? docs/audit/08_FEATURE_MATRIX.csv
?? docs/audit/09_IMPLEMENTATION_READINESS.md
?? evals/business_insights/cases.json
?? test_llm.py
```
