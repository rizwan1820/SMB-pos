# code_review.md — Independent POS review v2.0

AGENTS.md owns rules. Review actual diff and approved plan, not just agent summary. Use fresh session/different reviewer before merge; human spot-check and re-run/witness critical checks. Record reviewer, task, branch, baseline/diff, plan revision and optional requirement/audit IDs.

## Applicability and evidence
Always review scope, fast gate and release evidence. LITE: fast gate and applicable sections; FULL/release: all applicable detailed sections. Mark N/A with reason; pending spec or missing runtime evidence is BLOCKED/NOT RUN, never PASS.
S1 stop-ship → REQUEST CHANGES, no merge/release. S2 fix before release; S3 owner-approved follow-up. Unverified critical guarantees → BLOCKED. CI tags identify intended automation, not proof CI exists. PASS for runtime checks requires exact command, exit status, safe excerpt/test result; static review only for static properties. Section PASS requires all items PASS or justified N/A.

## Fast gate (all applicable items S1)
- [ ] TEN-01–05: verified tenant identity, scoped queries/joins/jobs, RLS under non-owner runtime role, no pooled context leakage; ID-swap test. [CI]
- [ ] TEN-06: cache isolation on logout/switch, stale responses rejected. [CI]
- [ ] AUTH-01–03: server permission, active membership, action-bound approval and audit. [CI]
- [ ] MON-01–06: precise server totals, immutable history, DB numbering. [CI]
- [ ] INV-01–05: ledger, common locking, precision, return caps, reconciliation. [CI]
- [ ] TXN-01–04: atomic posting/rollback, fingerprint-bound idempotency, retry recovery. [CI]
- [ ] PAY-01–03: no card credentials; verified/deduplicated settlement callbacks. [CI/MANUAL]
- [ ] AUD-01–02: immutable audit/posted records and linked corrections. [CI]
- [ ] AI-01–02/FISC-01: no AI posting or fabricated fiscal acceptance. [MANUAL]
- [ ] SEC-02/04: no unsafe SQL/PDF resources, secrets or PII leakage. [CI/MANUAL]
- [ ] DEP-01–02/DB-01: approved verified dependencies; new migration, isolated upgrade tests. [CI/MANUAL]
- [ ] WF-02/TST-01–02/REV-01: approved scope, no weakened tests, evidence and independent review. [MANUAL]

## 1. Scope and agent behavior (always)
- [ ] WF-01–04/DOC-01–03 (S2): approved plan/files, no unrelated changes, reusable modules, backend business logic, compatible contracts/docs, user changes preserved. [MANUAL]
- [ ] WF-03–05 (S1): report existing violations, no unauthorized destructive operations or deploy. [MANUAL]
- [ ] WF-04/DEP-01 (S2): verify installed APIs, no invented commands, placeholder implementations or critical TODOs; no reformatting noise. [MANUAL]

## 2. Tenancy (data, storage, reports, jobs, cache)
- [ ] TEN-01–02 (S1): ID swaps, indirect children, aggregates, exports, branch access, signed URLs and tenant-consistent FKs tested. [CI]
- [ ] TEN-03–05 (S1): new tables have RLS in same migration, USING/WITH CHECK, views/SECURITY DEFINER reviewed, runtime role and pooled context tested. [CI/MANUAL]
- [ ] TEN-06–07 (S1): shared-terminal switch tests, platform admin isolation/audit. [CI]

## 3. Auth and approvals (auth, endpoints, sensitive actions)
- [ ] AUTH-01 (S1): direct API denial, disabled user/business, named permissions, public exceptions documented. [CI]
- [ ] AUTH-02 (S1): requester/approver attribution, single-use action-bound approval, required separation of duties. [CI]
- [ ] AUTH-03 (S1): token validation, expiry/revocation/logout, login/PIN brute-force limits. [CI]

## 4. Money (pricing, tax, credit, payments, refunds)
- [ ] MON-01–03 (S1): precision through DB/API, rounding/tax/discount rules and immutable snapshots tested against approved examples. [CI]
- [ ] MON-04–05 (S1): allocations capped, AR/AP reconcile, atomic credit limits, cash vs credit distinct, reversals preserve history, conservation tests. [CI]
- [ ] MON-06 (S1): concurrent unique DB numbering; fiscal gaps policy verified. [CI/MANUAL]

## 5. Inventory (products, stock, receiving, returns)
- [ ] INV-01–03 (S1): movement signs/source/actor, shared locking, negative policy, UOM/precision and approved valuation including archived stock. [CI]
- [ ] INV-04–05 (S1): return caps, damaged disposition, no unintended refund, ledger reconciliation. [CI]

## 6. Posting (checkout, orders, adjustments, payments)
- [ ] TXN-01–02 (S1): failure rollback, concurrent writes, replay original result, conflicting fingerprint rejected. [CI]
- [ ] TXN-03–04 (S1): no network inside transaction, durable external reconciliation, lost-response recovery. [CI]
- [ ] OFF-02/AI-01 (S1): print/notification/AI failure cannot duplicate or block sale. [CI]

## 7. Invoices, payments and fiscal (sales, refunds, integrations)
- [ ] MON-03/05/06 (S1): reprint unchanged identities/currency/totals; partial refund rounding residue; linked corrections. [CI]
- [ ] PAY-01–03/INV-04 (S1): no card data, amount/currency/signature verified, callback replay/order tests, recorded vs settled status, stock-only return distinct. [CI/MANUAL]
- [ ] FISC-01 (S1): actual fiscal status, approved compliance evidence before regulated release. [MANUAL]

## 8. Audit (sensitive operations)
- [ ] AUD-01–03 (S1): append-only safe before/after, reason/actor/approval, protected history, UTC and local business-day tests, traceable references. [CI]

## 9. Security/privacy (endpoints, uploads, PDFs, logs, external calls)
- [ ] SEC-01 (S1): strict write schemas, authority fields protected, validation/ownership. [CI]
- [ ] SEC-01/03 (S2): bounded pagination, timeouts, retries, rate limits per approved spec. [CI/MANUAL]
- [ ] SEC-02–05 (S1): parameterized SQL, escaped text/PDF, resource restrictions, cookies/CORS/CSRF, secrets/PII redaction, safe uploads, retention and prompt-injection boundaries. [CI/MANUAL]

## 10. UI and operations (UI, checkout, availability)

- [ ] TST-04/OFF-03 (S2): applicable feature performance targets, before/after measurements and request/query counts are recorded with environment and remaining bottlenecks; security/correctness are preserved and unmeasured targets are not marked PASS. [MANUAL]
- [ ] DOC-01/OFF-02 (S2): approved Balansa patterns, shared components, keyboard/scanner, loading/error/empty states, currency/time/precision, large catalog pagination. [MANUAL]
- [ ] TEN-06/TXN-04/OFF-01 (S1): no stale tenant data or false posting success, offline status visible. [CI]
- [ ] OFF-03 (S2): latency impact, safe monitoring/alerts, rollback and recovery targets/evidence. [CI/MANUAL]

## 11. Dependencies and AI (dependency/AI changes)
- [ ] DEP-01–03 (S1): approval, registry/publisher/license/maintenance, scripts/transitives, pins/lockfile, applicable scans and no suppressed findings. [CI/MANUAL]
- [ ] AI-01–02/SEC-04–05 (S1): no privileged AI actions, secrets/customer data or prompt-injection execution. [CI/MANUAL]

## 12. Migrations (schema changes)
- [ ] DB-01/TEN-03–05 (S1): new revision, valid graph, constraints/indexes, data-preserving backfill, fresh/upgrade tests, actual RLS runtime access, backup/recovery and no unauthorized production migration. [CI/MANUAL]

## 13. Verification and release (always)
- [ ] TST-01–03 (S1): synthetic isolated fixtures, applicable regression/failure/abuse/concurrency tests, no weakened/skipped assertions, evidence matches diff. [CI/MANUAL]
- [ ] REV-02 (S2): applicable lint/types/build/scans and docs pass; absent CI recorded, not assumed. [CI]
- [ ] REV-01/03 (S1): independent reviewer checks claims, re-runs at least one claimed PASS and critical checks as applicable; human approval, unresolved risks and release prerequisites recorded. [MANUAL]

## 14. Requirement, reference and cross-module consistency
- [ ] DOC-04/08 (S2): every implemented feature maps to approved Master/functional/technical sources and task scope with versions and acceptance evidence; no approved in-scope feature silently omitted. Drafts and pending policies have not become implementation decisions. Conflicts stop affected work for controlled revision. [MANUAL]
- [ ] DOC-05/06 (S2): applicable module indexes/screenshots inspected; navigation, layouts and interactions follow references and existing design patterns; screenshot-free features follow owner-approved original designs. Qualitative familiarity is not a measured PASS. [MANUAL]
- [ ] DOC-05/07 (S2): shared tokens, components and services reused; cross-module dependencies and ownership explicit; functional specs, technical contracts and implementation consistent. [MANUAL]
- [ ] DOC-07/MON-02/TXN-01-02 (S1): business logic remains server-authoritative; module integrations and alternate navigation do not duplicate inventory, payments, returns or financial postings. [CI/MANUAL]
- [ ] DOC-05/06/TST-03 (S2): loading, empty, validation, error, success and permission-denied states covered; relevant acceptance tests include normal and failure paths, keyboard/scanner, responsive and accessible interactions. [CI/MANUAL]
- [ ] DOC-08/SEC-04 (S1): sensitive reference images, customer information, financial records and credentials are absent from commits and review output; use sanitized reference evidence. [MANUAL]

## Findings and outcome
`Section/item | Rule ID | Severity | Status | file:line | evidence | required fix`
Record PASS/FAIL/BLOCKED/NOT RUN/N/A with reasons and commands/results. Decision APPROVE / REQUEST CHANGES / BLOCKED; list critical/high findings, remaining issues, tests performed, checks not performed and why, recovery/release prerequisites, reviewer and owner approval. No production readiness claim from static checks alone.
