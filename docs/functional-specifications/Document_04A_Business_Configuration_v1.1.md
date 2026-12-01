# Business configuration, company setup & employees

DOCUMENT 04A / VERSION 1.1 / Review draft; owner decisions incorporated

## 04A.1 — Scope and authority

References: Master Product Requirements v2.3, MPR-01, 02, 04, 17–19; owner discussion on subscription entitlements. This specification extends the master baseline; it does not authorize implementation. Retain existing business_id-based application. No tenant-specific hardcoding.

## 04A.2 — Business configuration

Authorized administrators configure business identity, logo, contact and registration details, country, base currency, timezone, date/number formats, tax rules, financial year, rounding, invoice numbering, print templates, payment methods, return and credit policies, notification settings and enabled modules.

Apply currency and regional settings consistently across all screens, financial records, documents and exports. Preserve historical currency, tax and identity snapshots; currency migration after posting requires a separately approved policy.

## 04A.3 — Company setup

Navigation: Company Profile, Branches, Designations, Employees & Users, Roles & Permissions, Company Settings, Printing Templates, Activity & Audit Logs. One operational head office per business in the initial release; all users share business stock and finances. Branch listing and head office editing are included; additional operational branches, transfers and branch-specific ledgers are deferred.

Business onboarding: platform administrator creates business, assigns package and provisions owner. Owner completes configuration and creates employees using a simple administrator-managed form within entitlement limits. Provisioning failures must be recoverable without orphaned access.

## 04A.4 — Employees and access

Each employee has individual login, name, contact, designation, role, active status, permitted branch access where enabled and activity history. Authorized users can invite, edit and deactivate employees. Deactivation revokes access while preserving historical attribution. No shared cashier accounts.

Custom roles and configurable named permissions are agreed in principle for the first operational release, subject to subscription entitlements. Default templates: Owner, Manager, Cashier, Inventory Manager. Designation is descriptive; permissions determine authority.

Backend checks verified identity, active tenant membership, entitlement and named permission on every protected operation. No privilege escalation, cross-tenant access or removal of the last authorized owner. Role changes must invalidate stale access and cached data.

## 04A.5 — Accountability

Record actor, time, tenant, action, affected record and appropriate before/after values. Sales identify cashier; receiving identifies receiver, recorder and verifier; adjustments record reason and approval; price changes retain old/new prices; payments identify payer, recipient and recorder; returns retain invoice references and approver. Filter logs by employee, module, date and action.

## 04A.6 — Sensitive approvals

Configurable approval policies for excessive discounts, large refunds, stock discrepancies, credit-limit overrides, bulk price changes and financial corrections. Approval binds to the exact operation, requester, approver, reason and timestamp; material changes invalidate approval. Prevent replay. Separation-of-duty thresholds and exceptions remain pending.

## 04A.7 — Subscription entitlements

Platform administrator manages configurable packages, subscription assignments, status and individual business exceptions. Entitlements may include active user seats, custom roles, branches, modules, reports, notification quotas, API and AI access. Fiscal compliance cannot be bypassed by a package restriction.

Illustrative only: Starter = one owner login; Professional = five accounts and custom roles; Business = twenty accounts and additional modules. Actual names, pricing, limits and feature distribution are pending. User seats and roles are separate concepts.

## 04A.8 — Administration boundaries

Platform administration manages packages, businesses, subscriptions and limits; business administration manages its own employees, roles and settings. Platform administration does not imply unrestricted access to tenant transactions. Audit package changes and exceptions.

Business users see current plan, usage and available capacity. Restricted features show a clear explanation or upgrade path; do not expose inaccessible data.

## 04A.9 — Enforcement and lifecycle

Check tenant, active membership, permission, entitlement and quota on the server. Enforce account creation and activation atomically, including concurrent requests. Proposed seat policy: owner counts; active accounts and pending reserved invitations count; inactive accounts retain history. Confirm reservation expiry and seat counting before implementation.

Support upgrade, downgrade, renewal, trial, expiration, suspension and grace period. Never delete historical data automatically. Proposed downgrade behavior: block additional seats and require authorized resolution of excess access; preserve legally required records and safe access/export policy. Exact expiry and over-limit behavior pending.

## 04A.10 — Acceptance criteria

A one-seat business cannot activate a second user, even through direct API calls; concurrent invitations cannot exceed quota. A five-seat business can assign distinct logins to employees sharing one role. Disabled modules cannot be accessed through URLs or APIs. Cross-tenant identifiers and unauthorized role edits are rejected.

Deactivated employees cannot continue protected actions; their transactions remain attributable. A PKR business and another-currency business see consistent independent currency formatting. Historical invoices do not change after configuration edits. Approval cannot be reused or applied to a changed transaction. Downgrade preserves records.

## 04A.11 — Delivery and pending decisions

Foundation: configurable package management, manual subscription assignment, seat limits, module restrictions and backend enforcement. Commercialization: automated billing, renewals, upgrade checkout and subscription invoices. This staging is proposed, not a release commitment.

Pending: final role matrix, approval thresholds, future multi-branch rollout, package catalog/pricing, quota semantics, invitation lifecycle, expiry/grace and downgrade policy, owner recovery, currency migration, platform support access and audit retention.

Dependencies: tenant isolation, RLS, authentication, permission enforcement, test infrastructure and technical architecture. Master v2.3 includes subscription entitlements. Reconcile this revision and future branch rollout in the next controlled master revision.

## 04A.12 — Reference reconciliation and revision record

Owner confirmed single operational branch and simple employee creation on 28 November 2026. Preserve the reference feature set; do not require the four-step wizard. The exact credential mechanism remains proposed.

- 498: Branch table code, branch name, contact name, phone, email, created date, head office/status, search, filter, pagination and edit. Additional branch operations deferred.
- 499: Designations list ID, name, created date, search/filter, add/edit/remove; archive referenced designations.
- 500–501: Users list code, name, email, designation, created date, status, actions, search/filter/pagination. Simple form retains first/last name, email, phone, company, address, status, role and branch assignment (automatic).
- 502: Custom fields list code, name, description, type, search/filter, add/edit/archive; supported entities and types pending.
- 503: Package information name, type, start/end date; add seat usage and limits.
- 504: Event switches for purchase return, journal voucher, sale, purchase, order approval email, GRN, stock audit, vendor payment, assemble/disassemble order, sale order update, low stock, direct stock out, customer payment, payment received email and sale return. Retain event catalog; unavailable source modules remain disabled until implemented.
- 505: POS, POS single print, sales, purchase, cash payment voucher, cash receive voucher and journal voucher templates; previews, select, customize, enabled switches; default/custom/A4 and Urdu variants. Exact layout and Urdu rendering acceptance pending.
- 506: Profile company, branch, role, email, phone, edit personal details and change password. Company/role/branch not self-editable.
- Settings navigation includes General, Custom Fields, Package Information, Notification Settings and Trial Data Purge. Purge only isolated disposable trial workspace, never real posted history; exact isolation and approval pending.

Acceptance additions: two authorized employees see the same stock and financial balances; no second operational branch can be activated; simple account creation enforces seat limits and role restrictions; every reference feature is traceable to a workflow or explicitly deferred.

## Documentation revision r1 - 2026-11-29

Owner-authorized D01-D05 correction: Updated active Master reference from v2.2 to v2.3 and reconciled module reference index availability. Behavioral version remains v1.1; requirements, feature IDs, policies and release candidates are unchanged. Available review drafts are not approved implementation contracts. This correction does not resolve D06-D12.

Current sources: [canonical Master v2.3](../requirements/Document_03_Master_Product_Requirements_v2.3.md); [module-01 reference index](../references/module-01/README.md). Public indexes contain textual mappings only; private unsanitized screenshot locations are inventory labels, not published image links. No visual verification or screenshot sanitization claimed.
