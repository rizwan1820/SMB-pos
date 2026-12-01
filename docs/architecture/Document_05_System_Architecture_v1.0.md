# Document 05 — System Architecture

**Version 1.0 / documentation revision r2 | Controlled D06–D10 review draft | 29 November 2026**

## 1. Authority, objectives and evidence

Commercial configurable multi-tenant POS/ERP for retail, wholesale and distribution; one operational branch per business initially, multiple individual employees, future branch readiness. Extend the existing application incrementally. No implementation authorization. Approved requirements govern behavior; architecture governs shared technical contracts; conflicts require controlled revisions under AGENTS.md, PLANS.md and code_review.md. Never treat reference screenshots as hidden business policy.

Evidence: repository Master v2.3, functional 04A–J v1.1/doc-r1, TS-01–10 v1.0/doc-r1, extracted POS audit (26 Nov, baseline 198a84635ce378bb89b25e4281ea0586732253a3), workflow consistency review and D01–D05 correction record (29 Nov). The revised repository files were inspected for this documentation revision. Audit and code inspection are static, not live-schema or runtime evidence. External research in section 19 is focused on official production guidance; alternative assessments are engineering judgments, not benchmarks.

## 2. Architecture decision register

| ADR | Decision proposed for approval | Benefit | Trade-off / exit path |
|---|---|---|---|
| A01 | Retain Next.js/React/TypeScript, Tailwind, existing shadcn components and TanStack Query | Reuse, consistent UI, broad ecosystem | Cache/security complexity; isolate API client and design components |
| A02 | Retain Python/FastAPI/Pydantic, synchronous SQLAlchemy and psycopg, Alembic | Typed contracts, explicit transactions, reuse | CPU and blocking I/O limits; bounded threads, worker isolation; migrate hot paths only with measurements |
| A03 | PostgreSQL shared schema, managed initially via Supabase | ACID, constraints, SQL reporting, RLS | Connection limits, noisy tenants, provider dependency; standard SQL and tenant routing seam |
| A04 | Modular monolith with separate API and job-worker processes | Strong local consistency, lower operations burden | Requires enforced module boundaries; extract nontransactional workloads first if justified |
| A05 | Server-authoritative stock, pricing, obligations, payments and journals | No duplicated financial engines | More explicit contracts and integration tests |
| A06 | Transactional outbox, PostgreSQL durable jobs | Atomic event recording, no initial broker | Polling/retention load; broker adapter when proven necessary |
| A07 | Online-first POS; no offline financial posting | Avoid conflict and duplicate sales | Internet dependency; documented outage operation and future sync design |
| A08 | Same-origin HTTPS UI/API gateway, persistent container API/worker | Cookie safety, predictable pooling, durable jobs | More hosting responsibility; managed container platform preferred |
| A09 | Docker/Compose, pytest, Playwright, GitHub Actions | Repeatable tests and releases | CI maintenance; pin versions and budgets |
| A10 | Provider adapters for identity, storage, fiscal, payment and notifications | Portability and testability | Cannot erase provider-specific migration effort |
| A11 | Decimal/NUMERIC, immutable posted documents, append-only ledgers with linked reversals | Accurate history and reconciliation | Storage growth; explicit retention, indexing and policies |
| A12 | No AI or external network calls in local critical posting transactions | Predictability | Asynchronous assistance only; fiscal issuance gates remain applicable |

Alternatives: Django provides built-in administration but switching would discard FastAPI investment; NestJS, ASP.NET, Go and Laravel are viable but no measured need for rewrite. React/Vite, Angular and Vue can support ERP but no compelling replacement benefit. MySQL is viable but replacing PostgreSQL loses existing RLS design; document databases complicate relational reporting and invariants. Microservices add distributed consistency and operations overhead. Redis, Celery, Kafka, OpenSearch and Kubernetes are optional future tools, not initial dependencies. No claim that existing dependency versions are secure or supported: M0 inventories, selects supported Python/Node/PostgreSQL versions, pins resolved dependencies, verifies compatibility and documents upgrades. No automatic major upgrades.

## 3. System context and deployment boundaries

```mermaid
flowchart TD
 UI[Next.js ERP and platform admin] --> GW[HTTPS same origin gateway]
 MOBILE[Future mobile client] --> GW
 GW --> API[FastAPI modular monolith]
 API --> AUTH[Supabase Auth adapter]
 API --> DB[(PostgreSQL)]
 API --> STORE[Private object storage]
 WORKER[Durable worker and scheduler] --> DB
 WORKER --> EXT[Payment fiscal and notification adapters]
 WORKER --> STORE
```

UI never directly posts to tables. Gateway preserves safe headers, limits request body and timeouts; API verifies identities, permissions and tenant. Separate process types use same versioned domain code, controlled DB roles and total connection budget. Use a persistent managed container host for API/worker near DB; frontend Vercel or container host selected after latency/cost/security validation. Existing Vercel deployment is migration input, not approved production topology. Separate development, staging and production projects, identities, credentials and storage. No production credentials in CI or local testing.

## 4. Module ownership and import boundaries

| Module | Owns | Calls |
|---|---|---|
| 01 Business configuration | tenant, memberships, role/permission, entitlement, branch, settings, approval, audit | identity adapter, shared security |
| 02 Products/pricing | item variants, units, conversion and effective price/tax/discount configuration | shared pricing, inventory for stock requests |
| 03 Inventory | stock documents, movement legs, balance projection, counts and dispositions | costing/finance within caller transaction |
| 04 Financial foundation | obligations, credits, payments, allocations, journals, costing | approved account policies, stock source contracts |
| 05 Purchasing | supplier profile, agreement, PO, receipt orchestration, installment terms | inventory and finance |
| 06 POS/customer | customer, quotation, cart, sales order, checkout orchestration | pricing, inventory, finance, invoice issuance |
| 07 Invoices/returns | invoice snapshots, return eligibility, settlement orchestration | inventory, finance, fiscal intent |
| 08 Accounts/expenses | chart of accounts and period policy management, expense and shift workflow, voucher views | finance for posting; never separate ledger |
| 09 Reporting/notifications | read projections, report catalogue, alerts, delivery jobs | read contracts and durable events |
| 10 Fiscal | regime configuration, fiscal intents, attempts and reconciliation | invoice snapshots and provider adapter |

Use typed service interfaces and handler composition, not routers calling other routers. Finance owns posting even if invoked by Accounts. Domain services cannot open independent sessions or commit during orchestration. Cross-module dependencies resolved in application use cases; no circular imports. Read models cannot mutate source transactions. Shared utilities limited to genuine cross-cutting concerns; no generic service dumping ground.

## 5. Repository evolution (logical target, not a mass move)

```text
app/
  api/                 # versioned routers, dependencies, error mapping
  core/                # config, security, tenant context, unit of work
  modules/             # module packages introduced incrementally
    inventory/         # contracts, services, queries, persistence as needed
    financial/
    ...
  integrations/        # identity, storage, fiscal, payment, notification
  workers/             # outbox, job handlers, scheduler
  models/              # retain existing mappings during migration
  services/            # retain existing working services until migrated
migrations/            # existing Alembic chain
frontend/
  app/                 # existing Next routes and layouts
  components/          # shared UI primitives and business widgets
  features/            # module screens, hooks, forms and query keys
  lib/                 # typed API client, formatting, session/cache control
 tests/                # target backend test structure (root tests/)
 docs/                 # versioned requirements, specs, architecture, plans
```

The leading spaces on tests/docs above are illustrative root paths. Discover actual repository layout before creating packages. Existing route and model names remain until a scoped migration demonstrates benefit. Do not introduce a repository class per table mechanically; use explicit query functions and unit-of-work boundaries. Enforce architectural imports with tests/lint as modules migrate. Generate or verify TypeScript API types from OpenAPI; keep contract evolution backward-compatible during rolling deployments.

## 6. Identity, tenancy and security

Tenant-scoped records carry business_id and stable UUID. One default operational branch/location created on provisioning, unique tenant branch mapping; future locations do not imply active transfers or warehouse UI. Shared-schema design minimizes cost; enterprise isolation may later use tenant-to-database routing and controlled migration. Never shard by employee. Platform-level global records explicitly classified and restricted.

Every operation derives actor and business from verified identity and current active local membership, not request-supplied actor or business IDs. Apply named permissions, feature entitlement and approval independently. Tenant-filter all queries and joins; composite FK (business_id, parent_id) references unique parent tenant/id; include tenant in uniqueness and cache keys. RLS policies USING and WITH CHECK in same migration; restricted nonowner runtime role without BYPASSRLS, consider FORCE RLS for tenant tables and verify owner boundaries. Separate migration/admin roles. Disable unneeded Data API exposure/grants; secure storage policies and signed URLs. PostgreSQL runtime context set transaction-locally from verified identity and tenant, never user SQL; fail closed missing context, test pooled connection reuse and rollback. Supabase auth.uid is not automatically populated by direct SQLAlchemy connections. No service-role key in client. Controlled platform-admin operations, explicit audited support access, no implicit tenant impersonation.

Supabase Auth adapter verifies token issuer, audience, signature, expiry and membership; session refresh/revocation architecture must be tested under concurrency, including global client state. HTTPS-only HttpOnly cookies in production, suitable SameSite, narrow path/domain, CSRF origin/token defense for unsafe operations, exact CORS allowlist if cross-origin unavoidable. MFA for privileged accounts, rate limits, recovery workflows and unique employee accounts. Provisioning external identity plus local membership via resumable saga with durable status and compensations; no orphan active access. Quota checks serialized under tenant entitlement guard; invitations/seat counting and downgrade rules pending owner policy. Session changes cancel in-flight requests, clear tenant-sensitive query cache and state, reject late responses from prior identity generation; no persisted sensitive browser cache. Review S01/S02/S07/S08/S10 from audit before pilot.

## 7. Logical master ERD and persistence invariants

```mermaid
erDiagram
 BUSINESS ||--o{ MEMBERSHIP : authorizes
 BUSINESS ||--o{ LOCATION : owns
 BUSINESS ||--o{ SELLABLE_ITEM : owns
 BUSINESS ||--o{ PARTY : owns
 SELLABLE_ITEM ||--o{ STOCK_MOVEMENT : tracks
 SELLABLE_ITEM ||--o{ STOCK_BALANCE : projects
 LOCATION ||--o{ STOCK_MOVEMENT : locates
 PARTY ||--o{ DOCUMENT : transacts
 DOCUMENT ||--|{ DOCUMENT_LINE : contains
 DOCUMENT_LINE ||--o{ STOCK_MOVEMENT : sources
 DOCUMENT ||--o{ OBLIGATION : creates
 DOCUMENT ||--o{ JOURNAL : sources
 PAYMENT ||--o{ ALLOCATION : funds
 OBLIGATION ||--o{ ALLOCATION : settles
 JOURNAL ||--|{ JOURNAL_LINE : contains
 ACCOUNT ||--o{ JOURNAL_LINE : records
 DOCUMENT ||--o{ OUTBOX_EVENT : emits
 DOCUMENT ||--o{ FISCAL_INTENT : requires
```

Conceptual super-types PARTY and DOCUMENT do not mandate a universal table. Prefer typed existing customer/supplier/order/receipt/invoice references and explicit link tables; any shared identity registry requires a migration decision. Every posting leg has typed source identity, tenant, unique posting kind, reversal reference and audit context. Return source-line links preserve many-to-many invoice associations with quantities and monetary snapshots. Journal balance across rows enforced by controlled posting and database commit-time validation or equivalent tested invariant; CHECK alone cannot enforce aggregate equality. Required uniqueness, checks, FKs, NOT NULL and immutable-state enforcement accompany schema changes. Append-only means runtime mutation restricted, not cryptographic immutability against administrators. Audit privileged changes separately. UTC recorded timestamps plus tenant business effective date/timezone; currency and policy snapshots. Preserve existing IDs and historical facts; never fabricate missing identity or costs.

## 8. Transaction protocol and D07 lock hierarchy

Proposed dependency-aware protocol, **unverified until PostgreSQL tests pass**: (0) tenant/operation idempotency claim; (1) required membership, entitlement, period and configuration guards, using compatible shared locks where safe; (2) existing parent party/exposure and source-document/source-line guards needed for eligibility; (3) item/location stock and cost guards; (4) obligation, payment and allocation guards; (5) financial account/shift guards where required; (6) dedicated document-number counter guard; (7) append children, audit and outbox. Within each class sort by stable tenant, resource type and ID; source lines and item/location keys must be sorted consistently across operations. Parent existence, FK key-share locks, uniqueness probes, guard-row creation and inserts can acquire locks implicitly: obtain or account for them before lower-ranked writes, or revise the order after actual dependency analysis. A class may be omitted when irrelevant. No business-wide exclusive lock for ordinary checkout. Register exact lock modes and ranks for each use case in its implementation plan. Acquire needed guards before writing dependent rows; if a lower-rank guard becomes necessary, roll back and recompute. Pre-create or deterministically create missing guard rows. Membership revocation and period closure must synchronize compatibly. Default READ COMMITTED with re-read under lock for known invariants; SERIALIZABLE only for justified predicate invariants. Retry complete transaction on 40001/40P01 with bounded attempts/backoff and same operation key; no remote effect inside retry. One caller owns begin/commit/rollback; shared services may flush but never commit or call external networks.

```mermaid
sequenceDiagram
 participant C as Client
 participant A as API use case
 participant D as PostgreSQL
 participant W as Worker
 C->>A: Post with idempotency key and version
 A->>D: Begin and claim operation key
 A->>D: Acquire ordered guards and revalidate
 A->>D: Write document stock finance audit outbox
 A->>D: Commit atomically
 A-->>C: Durable result
 W->>D: Claim committed event with lease
 W->>W: Process external effect outside transaction
 W->>D: Persist attempt and reconciliation state
```

Idempotency scope tenant/operation/key, canonical request hash and result; reauthorize retrieval, same payload returns prior result, mismatch 409. Uncommitted claim rolls back; committed result recoverable after network loss. Unique source posting keys prevent duplicates even across different request keys. No remote side effect inside retry loop. Test opposing checkout/return, purchase/payment, count/sale, approval replay, zero-stock races, close-period/post and simultaneous seat activation. D07 structural specification reconciliation is complete in doc-r2; the lock hierarchy is not runtime-validated until authorized PostgreSQL concurrency tests pass.

## 9. Inventory and costing

One movement ledger; projection updated in same transaction, rebuildable and reconciled, never edited independently. Base units plus original transaction quantity/conversion snapshot. Dispositions saleable/damaged/quarantine/in-transit as applicable; transfers between dispositions preserve physical quantity; disposal reduces total. Receipt and stock-only return never duplicate stock on later invoice match. Stock count freezes or reconciles intervening movements per approved policy; stale count rejected pending resolution. Proposed negative-saleable rejection. Archived items with residual stock included in valuation. Actual receipt/opening cost, not editable purchase reference price. Cost events immutable linked to movement; proposed moving weighted average for simplicity, accountant approval required. Define landed cost, backdating, return cost, write-down and residual allocation before financial implementation. Store Decimal throughout Python, NUMERIC in PostgreSQL, decimal strings on API and decimal library for UI previews. Exact scale/rounding/currency/tax policy pending; reject excess precision, no silent database rounding. Historical snapshots cannot be relabeled on currency change.

## 10. Finance, pricing and payments (D06)

Shared double-entry foundation, AR/AP subledgers and allocation engine before dependent credit features. Source document, financial recognition, payment, allocation and settlement are distinct. Net sales excludes tax and returns; prior collections do not create revenue; supplier settlement not automatically expense. Vouchers are views of posted financial events or commands to create a new authorized event, never duplicate posting. Account mappings versioned and validated; balanced journals per currency, period locks, reversals and reconciliations. Internal account contracts and chart of accounts require accountant acceptance.

Client may submit product ID, quantity, selected unit, permitted discount request, tender detail, source ID, expected version and explicit authorized manual price where workflow permits. Server derives conversions, applicable price, tax, credit eligibility, account mapping, totals and settlement state. Preview not authoritative; checkout recalculates and requires acceptance if material change. Purchase negotiated cost may be authorized input, not a client-controlled final total. Reject client `status`, `outstanding`, arbitrary actor and computed totals on posting endpoints; server reads outstanding under locks. Cash confirmation is recorded by an authorized employee with amount, account, actor and timestamp; not verified bank funds. External payments require signed provider event or verified provider query with amount/currency/merchant match and dedupe; manual bank confirmation evidence and permissions per policy. No PAN/CVV storage. Distinguish pending, confirmed, failed, uncertain and reversed states. External capture and local posting cannot be atomic; durable intent before call, reconcile ambiguous outcomes, compensation/manual exception queue, no blind double-charge. Fulfillment policy must govern pending card transactions. D06 structural corrections to TS-04/05/06 are recorded in doc-r2; payment-evidence policy and runtime tests remain pending.

## 11. Supplier credit and installments (D08)

One supplier obligation ledger. Revolving available credit = approved limit minus eligible outstanding exposure (floor for display only; retain breach amount), checked atomically; approved exposure definition, pending commitments and advances remain policy gates. Example: 1,000,000 limit, 700,000 outstanding, purchase 500,000 requires 200,000 confirmed upfront under stated agreement. Payments reduce balance only once via confirmed posting/allocation.

Installment agreement carries version, supplier, covered obligation links, effective dates, frequency and scheduled amounts. Schedule occurrences are planned dues, not new AP liabilities. Derive actual balance from outstanding covered obligations and actual allocations; link confirmed payments to obligations, and link schedule satisfaction to allocation evidence without duplicating money. Late/partial payments leave unpaid schedule residual; reversals restore residual and trigger recomputation. New purchases create new obligations and can join covered scope only under approved agreement rule. Preserve previous schedule versions; forecasts label assumptions and exclude invented interest/fees. Example 500,000 purchase less 200,000 cash = 300,000 outstanding; 30,000 weekly implies ten weeks only without subsequent changes. Owner must approve oldest-due allocation vs designated invoice, treatment of new purchases and missed installments, schedule changes and agreement expiry. TS-05 revision and tests for new purchase, partial, overdue, reversed payment and concurrent allocation required.

## 12. Sales, invoices, returns and expenses (D09)

Draft/quotation/order are not posted sales; explicit release-of-goods/credit authorization distinguishes awaiting payment from posted credit sale. Checkout atomically posts sale/invoice snapshot, stock, COGS, obligation/payment and audit/outbox. Single invoice engine with immutable business/customer/item/unit/price/discount/tax/currency/cost snapshots; historical printing uses snapshots, not mutable master data. Number generation database-controlled, tenant/document series scoped; legal gap policy pending. Multi-invoice returns require same tenant/customer and compatible currency, cumulative original-line caps under lock and original price/tax/cost basis; preserve line links and disposition. Stock-only return does not automatically refund; later match cannot restock twice. Financial credit/refund/advance handled by shared posting, refund intent separately reconciled. No hard delete of posted documents.

Expense record includes payee reference or approved snapshot, category/account mapping, net/tax/gross, effective date and evidence. Paid path records expense recognition plus confirmed payment; unpaid path records payable obligation without reducing cash. Partial settlement uses common allocation. Tax recoverability, payee requirements and recognition method accountant-approved, never inferred from screenshots. Reversals preserve source and correct linked postings. Shift cash reconciliation distinguishes cash sales, collections, refunds, expenses and deposits. TS-08 doc-r2 records paid/unpaid/tax/payee contracts and acceptance cases, including later payment without duplicate expense. Accountant policy and runtime acceptance remain pending.

## 13. API, UI and hardware

Version new contracts under /api/v1 (proposed), preserve existing endpoints with adapters until migration. One command per authoritative action; duplicate receipt/direct-return endpoints call same handler and source uniqueness. Pydantic strict request schemas; paginated/filterable queries with stable cursor and tenant-scoped indices. Standard errors 401/403/404/409/422, safe correlation IDs, no data leakage. POST posting uses idempotency; draft edit optimistic version; no GET side effects. Webhooks separate authenticated adapters. Generate OpenAPI contract tests; no unapproved public external API access.

Balansa is primary interaction reference, qualitative ~90% familiarity in applicable layouts, not pixel metric. Use shared navigation, table/filter/search, form/input, currency/quantity formatting, confirmation, print and status primitives. Original designs for revolving credit, installments, multi-invoice returns, audit, subscriptions, notifications and FBR follow same patterns; approve workflow/layout/state descriptions before UI implementation. Private reference screenshots remain ignored, local and unpublished; no sensitive data in fixtures. Accessibility, keyboard navigation, scanner-as-keyboard support, POS shortcuts with focus safety, responsive desktop/tablet layouts. Browser print/thermal/PDF adapters; test actual printer sizes, barcode formats, and drivers; native device bridge only if needed. No assumption that browser can silently print or control every drawer. Keep cart drafts server-side and scoped; transient local UI state only. Disable shared caching for authenticated data; query keys include business and identity generation, cancel/clear on logout. No duplicate domain logic in Next.js server actions. Public assets only may use CDN cache.

## 14. Durable events, jobs and D10

Write outbox event in same transaction as source posting. Separate worker claims committed jobs using short transactions, SKIP LOCKED or equivalent lease protocol, lease expiration, bounded concurrency and retry. External calls happen outside transaction; persist attempts, idempotency identifiers and result. At-least-once delivery, not exactly-once external effect; unique consumer/event/recipient/template keys, provider idempotency when available, reconcile uncertainty otherwise. Dead-letter/manual review, replay permission and audit. Check tenant/recipient active status, consent, entitlements and authorization at execution; never expose secrets or PII in logs. Daily schedule uses tenant timezone and unique scheduled occurrence, prevent duplicate scheduler execution. Job backlog metrics, retention, bounded exports and rate limits; queue load isolated with limited connections. Long-running report/export jobs read consistent as-of snapshots and publish protected object URLs. Migrate to separate broker only on measured load; database outbox remains durable source. TS-09/10 doc-r2 distinguish atomic source event from post-commit worker processing; worker crash/recovery and provider-uncertainty tests remain pending.

## 15. FBR, external integrations and AI

Fiscal adapter separate from internal ledger. Effective-dated regime and tax mapping, tenant credential secret management, durable fiscal intent and authenticated external response evidence. States not applicable/pending/submitting/accepted/rejected/uncertain; official reference and QR only if genuine. Reconcile uncertain outcomes before retry; no assumed remote duplicate protection. Issuance timing, pending-sale behavior, outage rules, corrections/credit notes, current FBR regime and integrator certification require official validation and qualified local review before rollout. Internal consolidated return may require multiple fiscal notes. Do not disable legally mandatory obligations via subscription. Sandbox/shadow non-submitting validation and cutover with legacy reconciliation; no dual live submission. This document does not certify compliance.

Payment, identity, storage and communications adapters use typed contracts, timeouts, least-privilege credentials, retries appropriate to effect and test doubles. AI future service read-only over permission-scoped data by default; no autonomous stock/finance posting, no raw cross-tenant data, prompt injection defenses, approval for authorized changes through normal APIs. No LLM dependency on checkout.

## 16. Migration and operational continuity

Audit observed existing movements, checkout, linked returns and invoice foundation; preserve and reconcile rather than replace. Known gaps: tenant-aware composite FKs/RLS not established, permission calls missing, cache isolation risk, stock adjustment locking mismatch, missing idempotency, historical identity mutable, precision mismatch, current-cost valuation. Treat as M0/early foundation blockers, not proved incidents. Inventory actual schema and data quality in authorized isolated copy; map legacy IDs, document/stock source links, currency and historic snapshots. Expand/backfill/validate/switch/contract in separate releases; validate every migration on disposable PostgreSQL and restored staging backup. Never fabricate missing snapshot or restatement; mark historical uncertainty, preserve provenance, reconcile opening balances and stock counts with owner/accountant. No destructive contract until old clients retired and backup verified. Migration job single runner; compatible rolling deploy and rollback application on compatible schema; destructive changes require restore/forward-fix strategy. Pilot cutover after stock/AR/AP/cash reconciliation and legal signoff; no replacement of functioning systems before acceptance.

Online-first: connection failure clearly shown; uncertain posting recovered by key/status query, no retry with new ID; never display successful sale before durable confirmation. Preserve nonfinancial drafts safely. Document owner-approved downtime procedure, paper/manual source capture as legally allowed and controlled later import with unique reference; never promise offline POS now. Future offline requires device identity, local encrypted store, per-device sequences, conflict/oversell policy, sync receipts and fiscal validation — a separate product project.

## 17. Operations, availability and scalability

Proposed initial production topology: paid managed PostgreSQL with appropriate backups/PITR, persistent API and worker, HTTPS frontend, private object storage. Choose region/provider based on Pakistan latency measurements, data obligations, availability, cost and support. No exact vendor plan or budget approved. Limit per-process pool size and overflow so replicas × pools plus jobs/migrations/provider connections remain below DB budget with headroom; direct/session/transaction pooler compatibility explicitly test, no session tenant state leakage. Synchronous SQLAlchemy operations in synchronous handlers or bounded threadpool; never block async event loop. CPU-heavy PDF/import/export outside checkout. Tenant-aware composite indexes, query plans, bounded pagination, batch imports, avoid N+1. Read replicas/report projections only where measured need; never use stale replica for checkout, credit or permissions. Partition archives/large ledgers when justified, keep reconciliation and retention. Per-tenant rate/queue quotas and fairness; monitor noisy neighbors. Scale API and workers horizontally independently; database primary remains consistency boundary, later dedicated tenant placement with migration plan. No untested capacity promise.

Structured redacted logs, correlation/operation IDs, metrics and traces; alerts for API error/latency, DB saturation/lock waits/deadlocks, oldest job age, fiscal uncertainty, reconciliation discrepancies and backup age. Separate liveness and readiness endpoints (actual implementation pending). Graceful shutdown/drain workers, leases recover interrupted work. Secrets outside repo, rotate credentials, TLS and restricted networks, dependency scanning and secure release artifacts. Independent encrypted backups for database and object files plus identity/config export where supported; verify restoration of consistent source/ledger and provider mappings. RPO/RTO proposed targets 15 min / 4 h for review, not achieved SLA; select PITR and redundancy based on accepted target. Test restore in isolated environment before pilot and periodically. Runbooks for outages, security incidents, uncertain payments, migrations and fiscal failures. Provider outage and local power/internet failure remain real risks.

## 18. Testing, release gates and open decisions

M0: reproducible supported toolchain, lockfiles, disposable real PostgreSQL (SQLite not sufficient), migrations, synthetic fixtures, CI lint/type/build, unit/integration/concurrency/browser tests, dependency/secret scans, restore drill. Unit tests for decimal, UOM, allocation, credit, tax and permissions; integration for RLS using actual runtime role, tenant FK rejection, pool reuse, rollback, idempotency, immutable snapshots and balanced journals; concurrency cases in section 8; browser two-tenant switch/cache, POS keyboard and return flows; worker crash/retry, timeout and webhook reorder; fiscal sandbox certification. Track exact command/exit; independent review per workflow, owner acceptance only. Proposed benchmark dataset 3,000+ active items per tenant, multiple concurrent cashiers and realistic transaction history; pilot load mix and SLOs agreed before testing. No measured throughput claimed. Define latency/error/capacity budgets after baseline, load test before pilot and growth steps. Record release gate tests and reconciliation; no automatic production deployment without approval.

| Finding | Architecture response | Remaining gate |
|---|---|---|
| D06 | Section 10 server-owned fields and payment evidence | revise TS-04/05/06, approve evidence policy |
| D07 | Section 8 shared ordered lock protocol | reconcile TS-03–08 and actual FK/lock paths, concurrency tests |
| D08 | Section 11 one AP ledger, versioned schedule | owner allocation/new-purchase/missed-payment policy, TS-05 tests |
| D09 | Section 12 paid/unpaid expense posting | accountant mapping/tax, TS-08 tests |
| D10 | Section 14 atomic outbox | TS-09 revision and crash/replay tests |
| D11 | Dependency principles below | Document 06 release sequencing |
| D12 | Explicit readiness and approval gates | M0, owner approvals, independent review |

Dependency principles: security, migration safety and test foundation first; tenant and catalog before stock; shared transaction/finance foundation before credit sales/purchases and settlements; invoice/return snapshots before advanced returns; reports derive from authoritative sources; durable jobs before notifications/fiscal processing; legally required fiscal readiness gates pilot. Document 06 sets exact milestone order and reconciles expense import/release labels. This is not a roadmap approval.

Pending decisions register: P01 costing/negative stock/count/backdating and precision; P02 rounding/tax/currency/numbering; P03 account mapping/recognition and expense tax; P04 payment confirmation/refund/credit/approval thresholds; P05 installment allocation and new purchases; P06 entitlement seats, downgrade and recovery; P07 provider/region/hosting budget, recovery objectives, latency targets; P08 current fiscal requirements and contingency; P09 retention/export/privacy and data residency; P10 hardware/printer and pilot acceptance. Approve responsible owner/accountant decisions before affected implementation; do not use technical defaults as business policies.

## 19. Research sources and limitations

Official sources reviewed on 29 Nov 2026:
- PostgreSQL explicit locking: https://www.postgresql.org/docs/current/explicit-locking.html — row locks, transaction lifetimes and shared concurrency design.
- PostgreSQL transaction isolation: https://www.postgresql.org/docs/current/transaction-iso.html — isolation guarantees and whole-transaction retries.
- Supabase production security: https://supabase.com/docs/guides/security/production-checklist — RLS, access and auth hardening.
- Supabase production checklist: https://supabase.com/docs/guides/deployment/going-into-prod — load tests, backups, plan limitations.
- Supabase connection pooling: https://supabase.com/docs/guides/database/connecting-to-postgres/pooling-and-limits — pool modes and connection budgets.
- Next.js self-hosting: https://nextjs.org/docs/app/guides/self-hosting — caching and multi-instance deployment.
- FastAPI worker deployment: https://github.com/fastapi/fastapi/blob/master/docs/en/docs/deployment/server-workers.md — workers, processes and container tradeoffs.

Research is targeted, not exhaustive vendor benchmarking, security certification, legal research or proof of future capacity. No runtime, production inspection, dependency advisory scan, Mermaid rendering, cost quote, restore or load test performed. Owner accepted the stack, modular monolith and shared transaction direction; detailed lock ranks, deployment measurements and recovery targets remain proposals or validation gates. D06–D10 structural documentation revisions are complete in doc-r2, while runtime tests and affected owner/accountant/regulatory policies remain pending. D11/D12 remain for roadmap and foundation. No application code or database modified. Maintain ADR and revision history for material changes; avoid repeating stack selection research unless requirements, measured limitations or lifecycle/security changes justify it.

## 20. Approval and placement

This file is active at `docs/architecture/Document_05_System_Architecture_v1.0.md`. Repository Master v2.3, doc-r1 specifications and workflow were compared for documentation revision r2; the owner authorized D06–D10 structural corrections on 2026-11-29. The documentation index was updated under that authorization. Owner review of these final revisions, runtime validation and outstanding policy gates remain; architecture acceptance does not authorize application implementation. Next document: Document 06 — Implementation Roadmap, after the structural alignment, with policy gates assigned to affected implementation stages.

## 21. Controlled D06–D10 reconciliation — documentation revision r2

Owner review dated 2026-11-29 accepted the stack, modular monolith and shared transaction direction and authorized these documentation corrections only. The initial release has **one operational branch per business, multiple employees, and shared business inventory and financial accounts**; future multi-branch readiness remains a design constraint. Detailed branch implementation and later multi-branch behavior are pending. This section refines §§4, 8, 10–14; it does not claim implemented controls or approve unresolved policy.

### 21.1 Existing evidence, numbering and lock limits

The current `app/services/order_service.py:28-54` locks a `Business` row and finds the latest invoice number lexically; `:241-259` locks products, `:388-415` inserts an order and then requests the business lock for numbering, and `:476` commits. `migrations/versions/083cd56b0791_create_orders_order_items_and_payments.py:35-63` and `29373674663a_create_invoices_table.py:28-34` establish business/order FKs and tenant/invoice-number uniqueness, but no dedicated counter. `return_service.py:277-327` locks order and lines; `stock_receipt_service.py:37-147` and `inventory_service.py:209-265` have distinct posting/locking paths. These are existing behavior and debt, not the target protocol. FK parent checks and unique-index insertion can acquire locks even where no `FOR UPDATE` appears. Rank 6 numbering after child insertion therefore cannot be assumed safe. The §8 rank order is a hypothesis to validate per operation with actual PostgreSQL, including parent guards and implicit locks; D07 is **structurally specified, runtime unverified**.

Evaluate a dedicated `DOCUMENT_NUMBER_COUNTER` keyed by `(business_id, document_type, applicable_numbering_period[, approved_series])`, with tenant-consistent parent reference, unique key, row-level atomic allocation inside the caller's posting transaction, and unique `(business_id, document_type, applicable_period, number)` on issued documents. Allocate only after required parent guards and before child inserts that reference the issued document, subject to tested FK paths. Preserve all existing invoice numbers and their source links; migration must seed the counter from validated historical maxima without rewriting history or silently filling gaps. Define period/series, legal gap, void/cancel and fiscal numbering policy with owner/accountant/regulatory review before implementation. A transactional counter can roll back unused allocations; it cannot by itself promise legally gapless issued numbers. Counter contention should be measured. This is a proposed target, not a migration authorization.

### 21.2 Authority and ownership matrix

| Operation | Transaction owner | Shared services / authoritative records | External effect |
|---|---|---|---|
| Checkout and invoice | Sales use case (TS-06/07) | TS-03 stock, TS-02 pricing, TS-04 obligation/payment/journal, numbering, audit/outbox | Payment/fiscal/print through post-commit or approved pending-intent flow |
| Purchase/receiving | Purchasing use case (TS-05) | TS-03 receipt/stock/cost, TS-04 supplier obligation/payment/journal, audit/outbox | Supplier notices after commit |
| Return/refund | Return use case (TS-07) | TS-03 disposition/stock, TS-04 credit/refund/journal, audit/outbox | Provider refund via durable intent/reconciliation |
| Expense/post or settlement | Expense use case (TS-08) or settlement use case (TS-04) | TS-04 recognition, obligation, payment, allocation, journal, audit/outbox | Bank/provider effects via durable intent |
| Notification/fiscal delivery | Worker (TS-09/10), separate short claim/result transactions | Committed source outbox and durable attempt state; no mutation of source posting | Provider call outside transaction |

Shared services operate in the caller's unit of work and cannot independently commit. Distinct document, stock, financial recognition, obligation, payment, allocation, schedule and audit records have unique source/posting keys and linked reversals. A voucher is a view of an existing posting or a command for a new authorized event, never a second posting for the same source. Separate document, payment, allocation and fiscal statuses. Server-derived balances/projections are reconciled to source ledgers; they are never independent authority.

### 21.3 Input and external evidence contract (D06)

Legitimate request input includes selected product/unit/quantity, tender amount/method, customer/supplier/source, account selection where permitted, negotiated purchase cost, and a requested discount. An explicit manual checkout price is accepted only through named permission, bounds/version validation, reason and audit; stale catalog price requires re-price and user acceptance. The server derives UOM factor, stock, applicable price/tax, credit exposure, outstanding, final totals and status under the transaction protocol. Strict posting schemas reject supplied `status`, `outstanding`, `credit_available`, calculated totals, conversion factor, tenant/actor and other server-owned fields; they are not silently ignored. A UI preview is advisory. Cash received is an authorized operator record, not bank proof. External settlement requires verified provider signature/query, amount, currency, merchant and event identity; manual bank evidence/approval remains policy-gated. Unconfirmed/uncertain payment cannot be represented as confirmed. On timeout or outage, persist intent/attempt, reconcile provider state before any retry capable of duplicate effects, and never infer success from a sent request. Fiscal submission follows the same uncertainty rule, subject to verified local regulation.

### 21.4 Structural financial, installment and expense contracts (D08–D09)

One authoritative supplier AP obligation per unique purchase recognition source, with payment allocations against that obligation; outstanding is posted obligation less valid allocations/credits, computed under lock. A versioned installment agreement links covered obligations and due occurrences; schedules are plans and create no AP. Record actual payment, allocation and schedule-satisfaction evidence separately. Partial/missed occurrences retain residual; reversal restores allocation/outstanding and recomputes forecast. New purchase creates a new obligation and joins a schedule only by approved agreement rule. Forecasts state assumptions, do not change actual balance. Oldest-due versus designated allocation, rescheduling, expiry, fees/penalties/interest remain owner/accountant policies.

An expense source records payee or approved payee snapshot, category, effective date, net/tax/gross evidence and versioned account mapping. Recognition posts expense and either confirmed payment (paid path) or payable obligation (unpaid path). Subsequent settlement allocates payment to the existing obligation without recognizing the expense again. Partial settlement and reversal preserve source links and audit. Tax recoverability, recognition timing, payee rules and account mapping await accountant approval. Double-entry foundations precede dependent purchasing, credit POS and expenses; a full accounting interface may arrive progressively.

### 21.5 Worker contract and verification inventory (D10)

Business posting and source outbox event commit atomically. A persistent worker claims committed events in short transactions with lease expiry and abandoned-job recovery; durable `(consumer,event,recipient,template)` identity prevents duplicate internal effects. Calls to providers occur after claim commit, outside DB transactions. Persist attempts, response classification and safe evidence; use bounded retry/backoff, failed-job inspection, permission-controlled replay, tenant/recipient/consent revalidation, redacted audit and backlog/lease monitoring. Internally, committed events are recoverable and consumers idempotent; external delivery is **at least once/uncertain**, never promised exactly once. Crashes before and after submission, duplicate events, expired leases, ambiguous responses and outages require tests. Payment/FBR outcomes must be reconciled before retry where duplicates are possible.

| Test ID | Requirement → contract | Required evidence in later authorized foundation task |
|---|---|---|
| AT-D06 | MON-02/PAY-02 → §21.3, TS-04/05/06 | Manipulated server-owned fields rejected; unauthorized override, stale price, invalid conversion, unconfirmed payment. |
| AT-D07 | TXN-01–04/INV-02 → §8/§21.1, TS-03–08 | Concurrent checkout; checkout/adjustment; purchase/sale; return/sale; concurrent customer/supplier payments; FK parent contention; counter allocation; 40001/40P01 complete retry; duplicate submit; partial failure rollback and network-loss recovery. |
| AT-D08 | MON-04 → §21.4, TS-05 | One AP source, partial/missed/reversed installment, new purchase, schedule version, allocation caps, forecast assumptions. |
| AT-D09 | MON-04–05/AUD-01 → §21.4, TS-08 | Paid/unpaid expense, later/partial payment without duplicate recognition, reversal and attribution. |
| AT-D10 | TXN-03/OFF-02 → §21.5, TS-09/10 | Commit/crash windows, replay, lease expiry, provider outage/uncertainty, isolation and recipient revalidation. |

### 21.6 Decision and reference register

| Class | Decision or pattern; source and product use | Limit and affected TS / gate |
|---|---|---|
| Accepted direction | Existing stack, modular monolith, one initial branch/multiple employees/shared accounts, common services, PostgreSQL outbox/worker, online-first; owner's 2026-11-29 review. | Detailed implementation separate; TS-01–10. |
| Approved structural | Separate source/stock/journal/payment/obligation/allocation/schedule records; linked reversals; double-entry before dependent credit/purchases/expenses; distinct statuses and reconciled projections. Owner review; [ERPNext Payment Entry](https://docs.frappe.io/erpnext/payment-entry), [Payment Reconciliation](https://docs.frappe.io/erpnext/payment-reconciliation), [Immutable Ledger](https://docs.frappe.io/erpnext/immutable-ledger-in-erpnext), [SAP B1 reconciliation](https://help.sap.com/docs/SAP_BUSINESS_ONE/68a2e87fb29941b5bf959a184d9c6727/44f3e89dc4b80486e10000000a155369.html), [Odoo payment terms](https://www.odoo.com/documentation/18.0/applications/finance/accounting/customer_invoices/payment_terms.html). | These sources illustrate workflows, not an imported schema or policy. SAP/Odoo source pages were not fully machine-readable in this review. TS-04–08. |
| Proposed runtime detail | §8 dependency-aware locks and dedicated counter; [PostgreSQL explicit locking](https://www.postgresql.org/docs/18/explicit-locking.html). | FK/unique paths and real concurrent behavior unverified; TS-03–08, numbering/foundation gate. |
| Approved structural | Atomic source outbox, persistent worker and idempotent consumer; [AWS outbox guidance](https://docs.aws.amazon.com/prescriptive-guidance/latest/cloud-design-patterns/transactional-outbox.html). | Provider delivery may duplicate/timeout; TS-09/10, worker foundation gate. |
| Pending owner business | Allocation priority, installment new-purchase/rescheduling/expiry, manual overrides/payment evidence, numbering period/gaps, negative stock, credit and fulfillment thresholds. | TS-02–08; affected implementation only, not preparation of Document 06. |
| Pending accountant | Costing, recognition, tax, account mapping, expense treatment, installment fees/interest. | TS-03–08; affected financial implementation. |
| Pending infrastructure measurement | Counter contention, pool/worker limits, latency/capacity, RPO/RTO, region/provider. | TS-09/operations; foundation/pilot gates. |
| Pending regulatory verification | Current FBR/fiscal numbering, issuance, correction and outage obligations. | TS-10; regulated launch gate. |

Private local screenshots 529, 531, 537, 541, 548, 549, 552, 556, 557, 564, 565, 568 and the vendor settlement form were inspected. They show payment forms with balances and allocation choice, settlement tables, pending POS payments, vouchers/ledger drill-down and expense status/form fields. They do not reveal backend schema, locking or calculations and are not reproduced here. D06–D10 have documentation contracts, but runtime validation and pending policies remain open. D11/D12 remain for Document 06 and engineering foundation.
