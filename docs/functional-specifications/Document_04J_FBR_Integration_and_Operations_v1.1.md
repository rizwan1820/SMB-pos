# FBR integration & operations

DOCUMENT 04J / VERSION 1.1 / Draft for owner review

## 04J.1 — Scope and compliance gate

References: Master Product Requirements v2.3, MPR-17–20; 04A–04I. Establish one authoritative operational ledger with a separate fiscal integration adapter. Existing FBR-connected POS remains operational until approved cutover. Confirm registration, applicable POS or digital invoicing regime, outlets, current legal provisions and reporting obligations with the accountant and licensed integrator. Mandatory compliance cannot be disabled by subscription tier.

## 04J.2 — Onboarding and configuration

FBR guidance identifies licensed integrators and PRAL as an integration option \[1–3\]. Obtain tenant-specific authorization, confirm applicable registrations and outlet identifiers, select integrator, obtain sandbox credentials and complete required scenarios before production access. Keep sandbox and production credentials, endpoints and records separate; restrict secret access, rotation and revocation. Never share tokens with browsers, logs or other tenants.

## 04J.3 — Tax and fiscal data readiness

Configure effective-dated tax profiles, seller registration and address, buyer classification and identifiers where required, product HS codes, units, sale types, tax rates, exemptions and applicable schedule references. Preserve original tax, discount, price, currency and identity snapshots. Validate required fields against the approved regime and reference data; do not hardcode a universal rate or require unnecessary buyer identifiers. Confirm fiscal currency and rounding rules before activation.

## 04J.4 — Invoice submission and evidence

Create one internal invoice and one durable fiscal intent per required fiscal document. Perform local posting atomically; submit outside database transactions under the approved issuance policy. Retain payload version, source ID, timestamps, request fingerprint, response classification and official invoice reference. Print official identifiers and QR only where required and actually obtained. Internal invoice number is distinct from authority-issued reference. Never claim fiscal acceptance without verified response.

## 04J.5 — Failure handling and fiscal corrections

Track not applicable, pending, submitting, accepted, rejected and uncertain outcomes separately from payment status. Correct validation failures via authorized workflow; reconcile ambiguous timeouts with integrator before retrying. Use durable deduplication, bounded retry and escalation; never assume the remote API supports idempotency. Confirm legally permitted outage behavior, issuance timing and recovery before launch; a queue alone is not permission to continue noncompliant sales.

Preserve posted internal records. For returns, cancellations or corrections, use approved linked fiscal documents or authorized authority-side corrections. FBR FAQ discusses debit/credit notes; STGO 01 of 2026 describes a 72-hour window for bona fide invoice errors and approval beyond it \[1,4\]. Reconfirm applicability and current rules; preserve both original and corrected evidence. A consolidated multi-invoice return may need separate fiscal notes per original invoice. Direct stock-only returns must not fabricate fiscal references or automatically issue credits.

## 04J.6 — Operations, reconciliation and cutover

Provide authorized fiscal dashboard: pending, rejected, uncertain and accepted submissions; invoice references, safe error summaries, age, owner and resolution history. Reconcile internal eligible sales and notes with official accepted records by business day and outlet; investigate gaps and duplicates. Alert management on failures and unresolved differences. Restrict exports and protect buyer identifiers.

Inventory current POS and integrations; map products, tax profiles and historic references. Reconcile opening stock, receivables, payables and cash; preserve legacy invoice access. Use sandbox or non-submitting shadow tests, not duplicate live fiscal issuance. Agree cutover boundary, responsible staff, contingency and rollback with accountant and integrator. Disable old live submission only after sign-off and confirmed replacement readiness; retain a compliant contingency. No production changes in this specification.

## 04J.7 — Security and operational continuity

Enforce tenant membership, fiscal permissions, secure credential storage and audit of configuration, submissions and corrections. Restrict provider access and redact secrets/PII. Monitor availability, queue age, rejection rate and backup recovery. Define support ownership, incident escalation, retention, restore drills and recovery targets during technical design. No AI-generated tax decisions or autonomous fiscal posting.

## 04J.8 — Acceptance criteria

- Verify tenant-specific sandbox credentials and required scenarios; reject wrong tenant, invalid tax mappings and missing mandatory fields.

- Verify official reference and approved print format only after acceptance; historical reprints retain original identity and tax values.

- Simulate rejection, timeout after remote acceptance, duplicate submission and worker restart; prove reconciliation prevents double fiscal issuance or duplicate internal postings.

- Test partial and multi-invoice returns, tax allocation and authority-required source references; verify authorized corrections preserve history.

- Test outage policy, reconciliation, access revocation, audit trail, backup restore and cutover rehearsal with synthetic data. Obtain accountant and integrator sign-off before live use.

## 04J.9 — Decisions, dependencies and official references

Proposed: modular fiscal adapter, sandbox first, reconciliation dashboard and staged migration. Pending: applicable regime, legal timing, tax mappings, integrator, exact API version, required scenarios, outage rules, fiscal correction mapping, retention and cutover approval. API contract and live taxpayer status have not been verified. Dependencies: 04A configuration, 04B tax catalogue, 04D financial rules, 04F–04H invoices and accounting, 04I alerts; M0 and technical architecture. Draft only; no implementation authorization.

\[1\] FBR digital invoicing FAQs: https://fbr.gov.pk/faqs/173967/173969

\[2\] FBR technical assistance: https://fbr.gov.pk/di-technical-assistance/173967/173970

\[3\] PRAL user manual v1.4: https://download1.fbr.gov.pk/Docs/20256251162757102DIUserManualV1.4.pdf

\[4\] STGO 01 of 2026 (30 March 2026): https://download1.fbr.gov.pk/Docs/2026331133557466STGO01of2026.pdf

\[5\] POS technical assistance: https://www.fbr.gov.pk/pos-technical-assistance/163085/163087

\[6\] Legal provisions: https://fbr.gov.pk/di-legal-provisions/173967/173968

## 04J.10 — Reference reconciliation (28 November 2026)

No dedicated FBR screenshot. Tax registration fields and invoice print layout are indirect references only. All fiscal workflows are proposed from existing 04J, not inferred from Balansa. Current legal regime, endpoints, credentials, payload, QR rules, timing and outage behavior require current official verification and integrator sign-off; no live calls or legal verification performed in this revision.

See [reference index](../references/module-10/README.md). Screenshot observations are limited to visible controls and labels; underlying behavior is proposed.

| Reference | Visible capability | Ownership | Status |
|---|---|---|---|
| Screenshot (525).png | Customer form: account, category, name, mobile/phone, national ID, NTN, email, address/city/state/country/postal code, latitude/longitude, credit limit, status, tax registration, attachments, custom fields | Cross-reference | Target; not tested |
| gofullpage-app-balansaerp-purchase-vendors-addvendor-2026-11-28-15_48_10.png | Vendor form: account/category/name/mobile/email/national ID/NTN/address/city/state/country/postal code/coordinates/status/tax registration/attachments/custom fields | Cross-reference | Target; not tested |
| Screenshot (567).png | Sale invoice print: company identity, order details, invoice-to, line quantity/price/discount/tax/amount | Cross-reference | Target; not tested |

## 04J.11 — Target feature register

| ID | Feature | Release intent | Acceptance |
|---|---|---|---|
| M10-F01 | Regime onboarding | Initial candidate; approval required | No live activation without sign-off |
| M10-F02 | Tax mapping | Initial candidate; approval required | Missing mandatory mapping blocks applicable issuance |
| M10-F03 | Sandbox certification | Phased / policy gated | No live endpoint used |
| M10-F04 | Fiscal intent | Phased / policy gated | One intent per required document |
| M10-F05 | Submit invoice | Initial candidate; approval required | No assumed remote idempotency |
| M10-F06 | Reconcile uncertain outcome | Initial candidate; approval required | Timeout after acceptance no duplicate issuance |
| M10-F07 | Fiscal print | Phased / policy gated | No fabricated official number |
| M10-F08 | Fiscal correction | Phased / policy gated | Multi-invoice return may require separate notes |
| M10-F09 | Fiscal reconciliation | Phased / policy gated | Payment status separate |
| M10-F10 | Cutover and contingency | Phased / policy gated | No duplicate live submission from old/new systems |

All earlier requirements remain in force except explicit clarifications above. Initial candidates are not approved implementation scope. One operational branch, tenant isolation and package checks apply. No code changes.

## Documentation revision r1 - 2026-11-29

Owner-authorized D01-D05 correction: Updated active Master reference from v2.2 to v2.3 and reconciled module reference index availability. Behavioral version remains v1.1; requirements, feature IDs, policies and release candidates are unchanged. Available review drafts are not approved implementation contracts. This correction does not resolve D06-D12.

Current sources: [canonical Master v2.3](../requirements/Document_03_Master_Product_Requirements_v2.3.md); [module-10 reference index](../references/module-10/README.md). Public indexes contain textual mappings only; private unsanitized screenshot locations are inventory labels, not published image links. No visual verification or screenshot sanitization claimed.
