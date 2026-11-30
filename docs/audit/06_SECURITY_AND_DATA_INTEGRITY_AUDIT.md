# Security and data integrity audit

Audit date: 2026-11-26. Evidence is local source only. No exploitation, production requests, database connection or live-policy inspection occurred. STATIC_REVIEW describes observed code; each proposed failure scenario remains RUNTIME_VERIFICATION_REQUIRED unless otherwise stated. Severity reflects plausible business impact, not proof of compromise.

## Overall assessment

Server-side tenant filtering is consistently present in inspected master/document service paths. Parent documents are tenant-checked before reading child records. User-supplied business_id is not trusted for ordinary user creation; platform admin targeting validates business/role. However, this is not sufficient to certify the system: frontend cache identity is unsafe, operation permissions are disconnected, and DB constraints do not independently enforce tenant relationships.

## S01 - Potential cross-tenant cached data on shared terminals

**CRITICAL | PH1-02; ERP-L-01 | Module: frontend/session isolation | PARTIAL / STATIC_REVIEW | Action: IMPROVE**

Observed: frontend/app/layout.tsx:31 wraps all routes in QueryProvider. frontend/components/query-provider.tsx:6 creates a persistent QueryClient, with staleTime 60 seconds and gcTime five minutes. Domain query keys omit business/user identity, for example frontend/app/(app)/products/page.tsx:62, frontend/app/(app)/customers/page.tsx:55 and frontend/app/(app)/orders/page.tsx:26. frontend/components/ui/app-header.tsx:17 only calls logout and router.push; frontend/app/login/page.tsx:57 navigates back after login without clearing cached data. No queryClient.clear/removeQueries session transition was found.

Inference/impact: in the same SPA/browser, tenant A can view data, logout, and tenant B can login before those query entries expire. B may see A's cached records without a new API request, or stale data while a request runs. Backend tenant filters do not protect already-downloaded client data. Critical is assigned for plausible cross-tenant disclosure, not a demonstrated API ID bypass.

Missing: tenant-scoped keys, cache disposal on identity change/logout, cancellation of in-flight old-session requests. Database evidence: app/models/profile.py:31 establishes distinct business ownership; no database change alone fixes this client issue.

Verify in a local isolated browser with synthetic tenants: view A products/orders/customers, soft-navigate logout/login as B, inspect display and pending-request completion within 60 seconds and five minutes. Assert no A data appears at any time. Dependencies: explicit session identity lifecycle, shared transport/provider behavior.

## S02 - Business operation permissions not enforced

**HIGH | PH1-03/04; ERP-J-02 | Module: authorization | PARTIAL / STATIC_REVIEW | Action: IMPROVE**

Observed: app/auth/permissions.py:10 defines require_permission, but all route-file searches found no usage. app/routes/products.py:29, app/routes/inventory.py:21, app/routes/orders.py:13, app/routes/returns.py:13, app/routes/users.py:16 and app/routes/businesses.py:70 rely on get_current_user. Business settings, stock changes, pricing, checkout, refunds and user creation consequently have no operation-specific permission check. app/services/user_service.py:27 permits ordinary authenticated users to create users in their own business with a supplied existing same-tenant role. app/models/role.py:11, permission.py:11 and role_permission.py:10 are reusable schema, not enforced access control. No predefined role/permission seed was found.

Impact: a cashier can reach high-impact endpoints directly, irrespective of UI intention. They can select more privileged existing roles when creating coworkers; no is_platform_admin input is accepted, so this is not evidence of platform-admin escalation. Platform business endpoints do have require_platform_admin (app/routes/businesses.py:16).

Missing: owner/manager/cashier/inventory-manager provisioning, permission mapping, administrative restrictions and negative authorization tests. Frontend evidence: settings/users/page.tsx:92 and settings/page.tsx:203 expose functionality without granular gates. Verify every operation across four synthetic roles, including direct requests. Dependencies: owner-approved permission matrix and bootstrap flow.

## S03 - Stock adjustment concurrency can oversell stock

**HIGH | PH1-09; ERP-B-07 | Module: inventory | PARTIAL / STATIC_REVIEW | Action: IMPROVE**

Observed: app/services/inventory_service.py:213 reads Product without with_for_update; :234 sums ledger, :244 checks nonnegative stock, :254 inserts movement and :265 commits. Checkout locks Product rows in sorted order (app/services/order_service.py:241 and :257), but adjustments do not participate in that lock protocol. app/models/inventory_movement.py:53 stores signed movements; no DB aggregate balance constraint exists.

Inference: two adjustments, or an adjustment and checkout, can both approve based on old quantity. For stock 10, two decrements of 7 could leave -4. Positive receipts need not cause oversell, but a unified posting/locking protocol would prevent future writers bypassing safety.

Frontend: frontend/app/(app)/inventory/page.tsx:47 and inventory-action-form.tsx:50. Verify with synchronized isolated PostgreSQL sessions, not SQLite; prove final balance nonnegative for every decrement writer. Missing: common lock/check/post boundary. Dependencies: idempotency, precision and lock ordering.

## S04 - Retried posting requests can duplicate business events

**HIGH | PH1-08/12/15; ERP-G-07/H | Module: posting integrity | PARTIAL / STATIC_REVIEW | Action: IMPROVE**

Observed: request schemas have no idempotency key (app/schemas/order.py:19, stock_receipt.py:16, return_schema.py:19). New UUID records are created per request. Checkout commits then refreshes/responds (app/services/order_service.py:476); receipts commit then open another read via get_stock_receipt (app/services/stock_receipt_service.py:147); returns commit then refresh (app/services/return_service.py:273). A subsequent exception cannot undo that commit. UI disables duplicate clicks but does not identify a durable request (frontend/app/(app)/pos/page.tsx:143; inventory/receipts/page.tsx:48; returns/page.tsx:227).

Impact: lost response/retry can create a second sale/payment, receipt/stock addition, or partial return/refund when remaining quantity permits. Return order locking/cumulative caps protect over-return but do not deduplicate the same valid partial return. Invoice-number uniqueness only ensures different invoice numbers; it is not request idempotency.

Database: app/models/invoice.py:13, stock_receipt.py:27 and return.py:32. Verify response-drop/retry and concurrent same-key cases on synthetic data, including zero-price orders and partially returned quantities. Missing: tenant/request uniqueness, stored result and payload-conflict policy. Dependencies: shared posting transaction and API retry contract.

## S05 - Historical invoice identity and currency are mutable

**HIGH | PH1-14; ERP-A-11/F-13 | Module: invoices | PARTIAL / STATIC_REVIEW | Action: IMPROVE**

Observed: app/services/invoice_service.py:166 loads current Business, :183 current Customer, :205 current Product; :236 constructs output with current names/contact/logo/currency/tax label. Invoice model app/models/invoice.py:12 contains number/order/time, not a frozen presentation snapshot. Order-item monetary values are stored (app/models/order_item.py:41), and no sale/invoice edit API was identified.

Impact: changing business currency, address, customer name or product name changes a previously issued invoice's rendered identity; currency changes can relabel unchanged numeric amounts. This violates historical document integrity even though sale monetary values remain unchanged. Frontend: frontend/app/(app)/invoices/[invoice_id]/page.tsx:180; settings/page.tsx:203.

Verify in isolation: issue invoice, save output, change permitted masters/settings, render again. Missing: immutable document snapshots/version, currency per document and correction policy. Dependencies: additive migration and truthful historical-data backfill; preserve legacy uncertainty.

## S06 - Request precision differs from stored quantity precision

**HIGH | PH1-20; ERP-B/H | Module: validation | PARTIAL / STATIC_REVIEW | Action: IMPROVE**

Observed: CheckoutItem.quantity (app/schemas/order.py:16), inventory quantities (app/schemas/inventory.py:10), return quantities (app/schemas/return_schema.py:16), receipt quantity/cost (app/schemas/stock_receipt.py:11) validate sign but not database scale/max digits. Quantity columns are NUMERIC(14,3), while service calculations use full request Decimal. Product tax_rate lacks the settings schema's 100 maximum (app/schemas/product.py:15 versus app/schemas/business.py:44). Optional updates permit explicit None for DB-required fields and statuses accept arbitrary strings in several master update schemas.

Inference: 0.0004 units can pass request positivity yet persist as zero quantity while price-based totals use the pre-rounded quantity; repeated discrepancies can break stock/financial reconciliation. Very large decimals can overflow at commit. UI step attributes do not constrain direct requests.

Frontend: POS +/- currently limits normal entry to integers; inventory/receipt/return numeric forms still need backend-aligned scale. Missing: explicit quantity/UOM precision and money bounds; canonical rounding before validation/calculation; DB invariant checks. Verify boundary/fractional requests using existing isolated test harness when one is built. No payload was submitted during this audit.

## S07 - Session lifecycle and deployed cookie security incomplete

**HIGH | PH1-01/03; ERP-L | Module: authentication | PARTIAL / STATIC_REVIEW | Action: IMPROVE**

Observed: app/routes/users.py:32 sets HttpOnly access/refresh cookies. Secure is conditional on ENVIRONMENT exactly production; SameSite becomes none in production. app/auth/dependencies.py:17 chooses bearer over cookie and validates with Supabase get_user. No refresh endpoint or refresh-cookie consumer was found. Logout (users.py:58) deletes cookies without Supabase sign_out/revocation. app/main.py:12 allows credentials for localhost and FRONTEND_URL. No app CSRF token/origin-validation middleware or explicit login throttling was found.

Impact: access-token expiry can interrupt operations despite a refresh cookie; stolen tokens can remain valid until provider expiry/revocation. Cookie security depends on deployed ENVIRONMENT/TLS. SameSite=None broadens cross-site cookie behavior; actual CSRF exploitability depends on accepted content types, CORS/preflight, browser behavior and topology. CORS is not proof of CSRF safety. This is not a proven CSRF exploit.

Frontend: login/page.tsx:32 and app-header.tsx:20. Database: profiles active/business checks are present (app/auth/dependencies.py:53). Verify isolated deployment origins/cookies, expiry/refresh, logout semantics, provider limits and account status. Check global Supabase client behavior under concurrent users before changing session handling. Missing: documented session contract and deployed configuration evidence.

## S08 - Database isolation defense and tenant consistency unverified

**HIGH | PH1-02; ERP-L | Module: database security | PARTIAL / STATIC_REVIEW | Action: IMPROVE**

Observed: models have individual FKs, not business-aware composite FKs (app/models/product.py:21, order.py:36, order_item.py:24, profile.py:31). No RLS/policy SQL appears in 20 migration files. SQLAlchemy uses a direct DATABASE_URL engine (app/database/connection.py:21), without a request-scoped RLS identity statement in repository code. The role/privileges behind that URL were not inspected.

Risk: direct SQL/admin imports or future incomplete code can create cross-tenant links; if Supabase public schema exposure/grants/RLS are unsafe, direct API access could bypass Python filters. Neither deployed exposure nor actual leakage was verified. Child reads using a verified parent are reasonable under valid FK/tenant data; missing child business_id alone is not proof of an API leak.

Frontend/API: source ID filters are consistently present; see inventory document 05. Missing: explicit security migration/role policy, composite tenant constraints where appropriate, permissioned import paths and two-tenant tests. Verification: isolated migration/grant/RLS review with the actual intended DB roles, plus every parent/child ID swap. Do not assume service-role RLS bypass is safe merely because app filters exist.

## S09 - Ledger references and actor presentation are incomplete

**MEDIUM | PH1-10; ERP-B-11/J | Module: inventory traceability | PARTIAL / STATIC_REVIEW | Action: IMPROVE**

Observed: receipt FK columns exist (app/models/inventory_movement.py:68), but checkout reference=str(order.id) (order_service.py:466) and return references are strings (return_service.py:273). created_by is stored (:80 model), yet get_product_movements output (inventory_service.py:314) and report history (report_service.py:615) omit actor. UI movement-history-table.tsx:43 has type/quantity/reference/notes/time, no employee. No unique source posting constraint.

Impact: audit trace is weaker and manual reconciliation harder; a receipt's physical receiver and system operator are not separable. Missing typed source links and actor display. Verify ledger/document matching on isolated fixtures; preserve old text references during migration.

## S10 - Onboarding and auth provisioning can leave incomplete state

**HIGH | PH1-01/03/04 | Module: provisioning | PARTIAL / STATIC_REVIEW | Action: IMPROVE**

Observed: create_business only inserts Business (app/services/business_service.py:26). No owner/default role/permission bootstrap found. User UI disables creation if roles are empty (frontend/app/(app)/settings/users/page.tsx:282); POST /roles has no frontend consumer and requires business_id that service ignores in favor of current tenant (app/schemas/role.py:5; app/routes/roles.py:11). User creation calls Supabase admin.create_user before SQL profile commit (app/services/user_service.py:67 and :88); failed DB write has no compensating auth-user deletion/reconciliation.

Impact: a new tenant cannot reliably complete setup through existing screens; an orphan auth user/email can remain after a failed local profile write. Auth rollback cannot be achieved by db.rollback. Profile/business/role FKs provide local integrity but not cross-system atomicity. Verify isolated provider stub + DB fault injection. Missing: provisioning state machine/recovery, initial administrator procedure and explicit bootstrap permissions.

## S11 - Pakistan operating-day and currency inconsistencies

**MEDIUM | PH1-17/18/19; ERP-K/L | Module: reporting/configuration | PARTIAL / STATIC_REVIEW | Action: IMPROVE**

Observed: report_service.py:26 and :35 construct UTC days; :88 groups UTC dates. Invoice filters also use UTC day start (invoice_service.py:38). Several frontend helpers fix currency to USD: pos/_lib/pos-api.ts:45, products/_lib/product-api.ts:72, reports/_lib/report-api.ts:87, orders/_lib/order-api.ts:45, returns/_lib/return-api.ts:55. Business currency is editable (app/models/business.py:46).

Impact: local transactions between midnight and 05:00 Pakistan time can fall in a different reporting day; PKR numeric values can be displayed as USD. Missing: business timezone and document currency policy with consistent UI formatters. Verify date boundary fixtures, month/year transitions and PKR end-to-end. This audit makes no tax-law compliance claims.

## S12 - Basic valuation and financial queries cannot be extended blindly

**HIGH | PH1-18; ERP-B-08/H/I | Module: reporting/financial integrity | PARTIAL / STATIC_REVIEW | Action: IMPROVE**

Observed: report_service.py:555 multiplies current stock by product.cost_price; :572 excludes archived products. Product archiving does not require zero stock (product_service.py:150). Receipt posting never updates product cost (stock_receipt_service.py:36). Payment.order_id is not unique (app/models/payment.py:29), but invoice/order detail uses first payment (invoice_service.py:221; order_service.py:174); customer purchase history joins payments and can duplicate rows if multiple payments are introduced (customer_service.py:132).

Impact: archived stock disappears from basic valuation; valuation differs from receipt-cost history. Simply adding split payments can duplicate listing rows and make single-payment displays incomplete. Existing checkout creates exactly one payment, so multiple-payment report corruption is a future extension risk, not observed current data corruption.

Frontend: reports/_components/inventory-section.tsx:35, orders/_components/order-detail-panel.tsx:135. Missing: clear valuation inclusion/costing policy and aggregate allocation-aware reads. Verify archived-positive-stock case, receipt costs differing from master cost and multi-payment fixtures before expanding payments.

## S13 - Lexicographic invoice sequence rollover

**MEDIUM | PH1-14; ERP-L-05 | Module: numbering | PARTIAL / STATIC_REVIEW | Action: IMPROVE**

Observed: app/services/order_service.py:28 locks business row, selects latest invoice ordered by invoice_number string (:42), parses suffix and formats at minimum six digits (:58). app/models/invoice.py:13 enforces tenant-number uniqueness.

Inference: after a prefix crosses 999999, string sorting can keep 999999 above 1000000; the next generator can propose 1000000 again and fail uniqueness. Business lock is a useful concurrency control, but not numeric sequence storage. This is a future high-volume boundary, not an immediate outage claim. Verify isolated suffix transition; introduce durable per-document counters preserving existing numbers. Prefix validation and locks should be retained.

## S14 - Operational assurance and test coverage missing

**HIGH | PH1-20; ERP-L | Module: quality/operations | NOT_FOUND for business test suite / STATIC_REVIEW | Action: BUILD**

No unit/integration/E2E permission, tenant, checkout, inventory, payment, return or migration suite found. frontend/package.json:5 has dev/build/start/lint only. test_llm.py:10 calls an external AI service and is not a safe business test. No CI workflow, deploy manifest, restore drill, backup runbook or incident monitoring configuration was identified. README.md:21 names a nonexistent /health endpoint.

Impact: concurrency/security/financial regressions lack reproducible assurance. Deployed provider backups may exist; their actual configuration is UNVERIFIED, not proven absent. Frontend lint/syntax/type checks do not validate workflows. Build isolated PostgreSQL fixtures and staging operational procedures before commercial acceptance; see document 07.

## S15 - Scale and UI error handling weaknesses

**MEDIUM | PH1-20; ERP-F/K | Module: performance/usability | PARTIAL / STATIC_REVIEW | Action: IMPROVE**

Product list returns query.all() (app/services/product_service.py:38); POS loads/filter/renders full product set (frontend/app/(app)/pos/page.tsx:50; product-picker.tsx:25). Most histories are unpaginated; inventory report history silently caps at 100 (report_service.py:594). Generic API helpers render response.text() errors (products/_lib/product-api.ts:25). No request size/rate limits or load-test evidence found in app configuration.

Impact: 3,000+ products and growing histories can degrade cashier efficiency, and truncated reports can be mistaken for complete history. Missing: explicit paging/limits, appropriate indexing, searchable scanner path, useful error contracts and performance budgets. Verify with synthetic realistic workloads. No current production latency was measured.

## Tenant isolation assessment by access path

| Access path | Observed control | Residual verification |
|---|---|---|
| Products/category/supplier/customer CRUD | Current business filter; referenced category/supplier checks | Cross-tenant ID matrix and composite constraints |
| Stock adjustments/receipts | Product/supplier tenant checks; receipt parent-scoped details | Concurrent changes, actor consistency, role checks |
| Checkout | Customer/product tenant checks; server-selected price | Permissions, cache contamination, replay |
| Order/invoice/return reads | Tenant parent selection; children scoped to parent | Invalid legacy cross-tenant links, all ID permutations |
| Returns | Locked tenant order; item belongs to order | Precision and replay limits |
| Reports/customer profile | Tenant predicates in aggregate/join queries | Multi-payment expansion, local date semantics |
| Platform businesses | Explicit platform-admin guard | Bootstrap and deployed admin provisioning |
| Supabase direct endpoints / SQL | No repository RLS policy evidence | Actual role/grant/public-schema configuration |
| Frontend cache | No business identity in shared keys | S01 shared-terminal scenario |

## Existing strengths to preserve

Server-derived business context; active user/business checks; explicit platform admin gate; safe parameterized ORM predicates; same-tenant related-master checks; UUID IDs; no raw interpolation SQL in ordinary service queries; server-selected prices; Decimal money; sorted checkout product locks; return order lock and cumulative quantity limits; single-commit sale/receipt/return posting; invoice uniqueness; soft archive APIs.

## Secrets and data exposure scope

.env values were not read or copied. git ls-files for root/frontend env files returned none; ignore rules include .env and frontend .env*. Source uses DATABASE_URL, SUPABASE_URL, SUPABASE_KEY, ENVIRONMENT, FRONTEND_URL and NEXT_PUBLIC_API_URL; AI experiment additionally reads OPENAI_API_KEY. Variable names are not credentials. Supabase administrative user creation needs an appropriately privileged backend credential, never a NEXT_PUBLIC value. No historical secret scan or deployed key-scope audit was performed. Do not infer that untracked/ignored configuration proves absence of prior leakage.

No application-side password database or card PAN/CVV fields were found. Payment card method is an operational classification, not a gateway integration. Error handlers mostly replace IntegrityError messages, while generic exceptions use framework behavior; deployed debug/log redaction still requires inspection. No XSS execution or external URL fetch testing was performed.

## Prioritized verification

Resolve S01/S02 and test them first. Then prove S03/S04/S06 stock/posting invariants, S05 historical output, S07 session lifecycle and S08 actual isolation policies. Complete onboarding fault recovery and archived-stock valuation tests. All recommendations are advisory; no fixes were made.

## S16 - Unescaped customer markup reaches PDF parser

**HIGH | PH1-14/20; ERP-F-12 | Module: PDF rendering | PARTIAL / STATIC_REVIEW | Action: IMPROVE**

Observed: app/services/invoice_service.py:369 builds customer_lines directly from customer name/contact/address; :380 joins them into a ReportLab Paragraph without escape. Business identity text is escaped earlier (:327), so sanitization is inconsistent. Customer schemas allow plain strings after trimming (app/schemas/customer.py:9 and :25); editing a customer can therefore alter content later parsed as PDF markup. Frontend: frontend/app/(app)/customers/_components/customer-form-dialog.tsx:70 and invoices/[invoice_id]/page.tsx:192. Database: app/models/customer.py:26 and :41.

Supporting dependency inspection, limited to local installed ReportLab 4.4.6: .venv/Lib/site-packages/reportlab/platypus/paraparser.py:2705 handles img markup and :2719 invokes ImageReader; .venv/Lib/site-packages/reportlab/lib/utils.py:519 attempts local files then URL reads subject to configured trusted-host/scheme policy. This supplementary read verified parser behavior; the dependency tree was not treated as application source inventory.

Inference/impact: a stored customer value could inject PDF formatting, break rendering, or cause server-side image-resource loading. Network reachability, accepted image resources and deployed ReportLab restrictions determine SSRF/local-image disclosure risk. Arbitrary-file disclosure or code execution was not established. No payload was generated or rendered, no file/network resource was fetched, and no exploitation occurred.

Missing: consistent escaping of all customer-derived Paragraph text and explicit external-resource policy. Verify only with synthetic text and a controlled isolated image stub; ensure no file or network resolver is called for customer content. Dependencies: shared PDF text sanitization, permissions and rendering regression coverage.

## Additional source consistency observations

Opening-stock and generic receive paths (app/services/inventory_service.py:13 and :66) do not reject archived products, unlike adjustments and supplier receipts. This can add stock to archived products that current inventory valuation excludes (S12). Unify the approved archive policy and add isolated regression cases; severity MEDIUM. The browser invoice renders logo_url, while ReportLab generation has no logo rendering branch; branding parity is PARTIAL. Do not mistake configured logo storage for complete PDF branding support.
