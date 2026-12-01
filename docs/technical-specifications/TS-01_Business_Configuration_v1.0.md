# TS-01 — Business configuration, company setup & employees

Version 1.0 | Review draft | 28 November 2026

## 1. Scope and architecture

Sources: 04A v1.1, Master v2.3, Module 1 screenshots 498–506, AGENTS.md v2.0 and owner decisions. Retain existing FastAPI/SQLAlchemy/PostgreSQL/Supabase Auth and Next.js modular monolith. Proposed contracts below are design targets, not verified existing endpoints. One business_id and one operational head office; no separate stock or financial ledger per employee. Future branch expansion must have its own migration and acceptance plan.

Backend routes authenticate and validate input; services enforce policy and transaction boundaries; models and migrations enforce tenant-consistent constraints. Frontend uses shared forms, searchable paginated tables, status badges and tenant/user-scoped query keys. On identity change cancel requests and clear sensitive cache. Never trust client business_id or role.

## 2. Logical data model (proposed)

Reuse existing business, profile and role tables where compatible; names below are logical, not migration instructions. UUID identifiers, UTC timestamps, version fields for mutable settings. Every tenant child has business_id and tenant-consistent foreign keys.

| Entity | Key fields and constraints |
|---|---|
| Business | id, status, identity, currency, timezone, settings_version |
| Branch | id, business_id, code, contact, head_office; one operational branch per tenant |
| Membership | id, business_id, auth_user_id, role_id, designation_id, branch_id, status; unique tenant/user |
| Designation | id, business_id, name, archived_at; unique active name |
| Role / role permission | tenant role, named permission key; unique role/key; protected owner |
| Package / version | global plan ID, version, seat limit, module/feature limits |
| Subscription / override | business_id, plan version, dates, status, effective overrides; one current assignment |
| Provisioning intent | business_id, operation key, reserved seat, identity reference, state, error; unique operation key |
| Custom field / value | tenant, supported entity, key, type, definition version, typed value; tenant-safe entity reference |
| Template / preference | tenant, document/event type, version, allowed configuration; unique selected default per type |
| Audit / approval | tenant, actor, action, entity, UTC time, safe changes; approval fingerprint, expiry, consumed_at |

```mermaid
erDiagram
 BUSINESS ||--|| BRANCH : operates
 BUSINESS ||--o{ MEMBERSHIP : employs
 ROLE ||--o{ MEMBERSHIP : authorizes
 DESIGNATION o|--o{ MEMBERSHIP : describes
 PACKAGE_VERSION ||--o{ SUBSCRIPTION : defines
 BUSINESS ||--o{ SUBSCRIPTION : subscribes
 BUSINESS ||--o{ AUDIT : records
 BUSINESS ||--o{ APPROVAL : controls
 BUSINESS ||--o{ CUSTOM_FIELD : configures
 BUSINESS ||--o{ TEMPLATE : configures
```

## 3. Feature workflows and API contracts

All paths are proposed relative to the existing API prefix. Mutation requests require validated schemas, permission, entitlement, tenant scope, version or idempotency where applicable. Return 201 for creation, 200 for successful reads/updates, 202 for pending external provisioning, 401 unauthenticated, 403 forbidden, 404 tenant-scoped missing resource, 409 conflict/quota/version, 422 invalid input. Do not expose provider secrets or cross-tenant existence. List endpoints accept bounded page size, search, status and allowlisted sort/filter fields.

### WF-01 — Platform onboarding

**API:** `POST /platform/businesses`.

Platform admin submits business, plan and owner details. Validate plan and unique onboarding key. Reserve business and owner provisioning intent. Provision identity outside transaction; activate membership after verification. Failure: Keep provisioning pending; reconcile identity before retry.

```mermaid
flowchart TD
 A["Platform admin submits business, plan and owner details"] --> B{"Validate plan and unique onboarding key?"}
 B -->|Yes| C["Reserve business and owner provisioning intent"]
 C --> D["Provision identity outside transaction; activate membership after verification"]
 B -->|No| E["Keep provisioning pending; reconcile identity before retry"]
```

### WF-02 — Subscription assignment

**API:** `POST /platform/businesses/{id}/subscription`.

Platform admin selects package and dates. Check plan version and effective dates. Record assignment and effective entitlements. Show package details and seat capacity. Failure: Reject conflicting assignment; retain existing plan.

```mermaid
flowchart TD
 A["Platform admin selects package and dates"] --> B{"Check plan version and effective dates?"}
 B -->|Yes| C["Record assignment and effective entitlements"]
 C --> D["Show package details and seat capacity"]
 B -->|No| E["Reject conflicting assignment; retain existing plan"]
```

### WF-03 — Company configuration

**API:** `PATCH /company/settings`.

Admin edits general settings. Check permission, version and historical currency restrictions. Save versioned settings and audit. Refresh settings; preserve posted snapshots. Failure: Reject unsafe currency change or stale version.

```mermaid
flowchart TD
 A["Admin edits general settings"] --> B{"Check permission, version and historical currency restrictions?"}
 B -->|Yes| C["Save versioned settings and audit"]
 C --> D["Refresh settings; preserve posted snapshots"]
 B -->|No| E["Reject unsafe currency change or stale version"]
```

### WF-04 — Branch setup

**API:** `PATCH /company/branch`.

Admin edits head office details. Check tenant and single operational branch invariant. Update head office contact and code. Show branch table; assign users automatically. Failure: Reject second operational branch.

```mermaid
flowchart TD
 A["Admin edits head office details"] --> B{"Check tenant and single operational branch invariant?"}
 B -->|Yes| C["Update head office contact and code"]
 C --> D["Show branch table; assign users automatically"]
 B -->|No| E["Reject second operational branch"]
```

### WF-05 — Designations

**API:** `POST /company/designations`.

Admin adds or edits designation. Validate unique name and tenant. Save or archive designation. Refresh searchable list. Failure: Reject duplicate or unsafe deletion.

```mermaid
flowchart TD
 A["Admin adds or edits designation"] --> B{"Validate unique name and tenant?"}
 B -->|Yes| C["Save or archive designation"]
 C --> D["Refresh searchable list"]
 B -->|No| E["Reject duplicate or unsafe deletion"]
```

### WF-06 — Employee creation

**API:** `POST /company/users`.

Admin submits simple form and role. Check permission, role grant ceiling and seat availability. Reserve seat and provisioning intent under lock. Create identity; activate membership; show result. Failure: Keep pending or release verified failed reservation; reconcile ambiguous result.

```mermaid
flowchart TD
 A["Admin submits simple form and role"] --> B{"Check permission, role grant ceiling and seat availability?"}
 B -->|Yes| C["Reserve seat and provisioning intent under lock"]
 C --> D["Create identity; activate membership; show result"]
 B -->|No| E["Keep pending or release verified failed reservation; reconcile ambiguous result"]
```

### WF-07 — Login and password

**API:** `POST /auth/login`.

Employee submits credentials. Verify identity, membership and subscription access. Issue secure session; require password change if applicable. Load authorized navigation and tenant-scoped cache. Failure: Deny access; rate limit; clear stale session.

```mermaid
flowchart TD
 A["Employee submits credentials"] --> B{"Verify identity, membership and subscription access?"}
 B -->|Yes| C["Issue secure session; require password change if applicable"]
 C --> D["Load authorized navigation and tenant-scoped cache"]
 B -->|No| E["Deny access; rate limit; clear stale session"]
```

### WF-08 — Roles and permissions

**API:** `POST /company/roles`.

Admin selects named permissions. Check custom-role entitlement and grant ceiling. Save role version and audit. Invalidate stale authorization and refresh access. Failure: Reject escalation or last-owner removal.

```mermaid
flowchart TD
 A["Admin selects named permissions"] --> B{"Check custom-role entitlement and grant ceiling?"}
 B -->|Yes| C["Save role version and audit"]
 C --> D["Invalidate stale authorization and refresh access"]
 B -->|No| E["Reject escalation or last-owner removal"]
```

### WF-09 — Employee deactivation

**API:** `POST /company/users/{id}/deactivate`.

Admin selects employee. Check tenant, permission and last-owner rule. Disable membership and release seat atomically. Revoke sessions; preserve historical attribution. Failure: Reject last-owner removal; retry external revocation safely.

```mermaid
flowchart TD
 A["Admin selects employee"] --> B{"Check tenant, permission and last-owner rule?"}
 B -->|Yes| C["Disable membership and release seat atomically"]
 C --> D["Revoke sessions; preserve historical attribution"]
 B -->|No| E["Reject last-owner removal; retry external revocation safely"]
```

### WF-10 — Subscription lifecycle

**API:** `POST /platform/subscriptions/{id}/transition`.

Admin requests renewal, upgrade or downgrade. Validate transition, dates and capacity. Record new entitlement version and audit. Apply approved access policy; preserve records. Failure: Block unresolved over-limit downgrade; escalate expiry policy.

```mermaid
flowchart TD
 A["Admin requests renewal, upgrade or downgrade"] --> B{"Validate transition, dates and capacity?"}
 B -->|Yes| C["Record new entitlement version and audit"]
 C --> D["Apply approved access policy; preserve records"]
 B -->|No| E["Block unresolved over-limit downgrade; escalate expiry policy"]
```

### WF-11 — Custom fields

**API:** `POST /company/custom-fields`.

Admin defines field name, type and target. Check supported entity, type and entitlement. Save versioned definition. Render validated fields on supported forms. Failure: Reject unsafe type changes; archive referenced definition.

```mermaid
flowchart TD
 A["Admin defines field name, type and target"] --> B{"Check supported entity, type and entitlement?"}
 B -->|Yes| C["Save versioned definition"]
 C --> D["Render validated fields on supported forms"]
 B -->|No| E["Reject unsafe type changes; archive referenced definition"]
```

### WF-12 — Printing templates

**API:** `PUT /company/printing-templates/{id}`.

Admin previews and selects template. Check permitted fields, format and template version. Save configuration and selected default. Render preview; reprint historical invoice data. Failure: Reject unsafe markup; preserve previous template.

```mermaid
flowchart TD
 A["Admin previews and selects template"] --> B{"Check permitted fields, format and template version?"}
 B -->|Yes| C["Save configuration and selected default"]
 C --> D["Render preview; reprint historical invoice data"]
 B -->|No| E["Reject unsafe markup; preserve previous template"]
```

### WF-13 — Notification settings

**API:** `PUT /company/notifications`.

Admin toggles event preferences. Check entitlement, event availability and recipient policy. Save preference and audit. Apply to future committed events. Failure: Disable unavailable events; reject unauthorized recipients.

```mermaid
flowchart TD
 A["Admin toggles event preferences"] --> B{"Check entitlement, event availability and recipient policy?"}
 B -->|Yes| C["Save preference and audit"]
 C --> D["Apply to future committed events"]
 B -->|No| E["Disable unavailable events; reject unauthorized recipients"]
```

### WF-14 — Trial data purge

**API:** `POST /company/trial-purge`.

Admin requests trial cleanup. Verify isolated trial workspace and approved confirmation. Record durable purge request; freeze trial writes. Remove only disposable trial dataset; retain external audit. Failure: Deny real data, uncertain isolation or fiscal submission.

```mermaid
flowchart TD
 A["Admin requests trial cleanup"] --> B{"Verify isolated trial workspace and approved confirmation?"}
 B -->|Yes| C["Record durable purge request; freeze trial writes"]
 C --> D["Remove only disposable trial dataset; retain external audit"]
 B -->|No| E["Deny real data, uncertain isolation or fiscal submission"]
```

### WF-15 — Activity and audit

**API:** `GET /company/audit`.

Admin filters activity history. Check audit permission and tenant scope. Query paginated append-only audit records. Display safe actor/action/time and changes. Failure: Reject unauthorized access; redact secrets.

```mermaid
flowchart TD
 A["Admin filters activity history"] --> B{"Check audit permission and tenant scope?"}
 B -->|Yes| C["Query paginated append-only audit records"]
 C --> D["Display safe actor/action/time and changes"]
 B -->|No| E["Reject unauthorized access; redact secrets"]
```

### WF-16 — Sensitive approvals

**API:** `POST /company/approvals/{id}/decision`.

Approver reviews exact requested action. Check permission, policy, fingerprint and separation of duties. Record decision and expiry; consume once during posting. Return approval status; audit decision. Failure: Reject stale, changed, expired or replayed approval.

```mermaid
flowchart TD
 A["Approver reviews exact requested action"] --> B{"Check permission, policy, fingerprint and separation of duties?"}
 B -->|Yes| C["Record decision and expiry; consume once during posting"]
 C --> D["Return approval status; audit decision"]
 B -->|No| E["Reject stale, changed, expired or replayed approval"]
```

### WF-17 — User profile

**API:** `PATCH /me`.

Employee edits personal details. Verify session and allowed fields. Save permitted profile fields and audit. Refresh own profile; password via separate auth flow. Failure: Reject role, company or branch self-edit.

```mermaid
flowchart TD
 A["Employee edits personal details"] --> B{"Verify session and allowed fields?"}
 B -->|Yes| C["Save permitted profile fields and audit"]
 C --> D["Refresh own profile; password via separate auth flow"]
 B -->|No| E["Reject role, company or branch self-edit"]
```

## 4. Cross-cutting transaction and security design

Seat allocation: lock tenant subscription/quota row, count active memberships plus reserved pending intents (owner included, proposed), validate capacity, insert durable reservation and commit. Call Supabase identity API outside the transaction. Finalize membership in a new transaction after confirming identity ownership; never attach an existing unrelated identity automatically. Reconcile uncertain responses before retrying. Do not store temporary passwords or log them. Proposed simple admin-issued temporary credential with mandatory change; verify provider capability before implementation, otherwise use secure invitation/recovery.

```mermaid
sequenceDiagram
 participant U as Admin
 participant A as FastAPI
 participant D as PostgreSQL
 participant S as Supabase Auth
 U->>A: Create employee + operation key
 A->>D: Lock quota, reserve seat, commit intent
 D-->>A: Reservation committed
 A->>S: Provision identity outside DB transaction
 S-->>A: Confirmed identity or uncertain result
 alt Confirmed
 A->>D: Activate membership and audit
 A-->>U: Created
 else Uncertain
 A->>D: Mark pending reconciliation
 A-->>U: Pending; do not duplicate
 end
```

```mermaid
stateDiagram-v2
 [*] --> Reserved
 Reserved --> Provisioning
 Provisioning --> Active: verified identity
 Provisioning --> Uncertain: timeout
 Uncertain --> Active: reconciled
 Uncertain --> Failed: confirmed absent
 Provisioning --> Failed: confirmed failure
 Active --> Inactive: authorized deactivation
 Inactive --> Active: quota and access revalidated
```

Enforce RLS USING/WITH CHECK with non-owner runtime role and transaction-local trusted tenant context; prove pool isolation. Platform endpoints use separately authorized platform scope; no implicit tenant transaction access. Check current active membership and permission on every protected operation, including background jobs. Session revocation and permission changes must not depend solely on token expiry. Audit secrets redacted. Approval consumption and actual protected posting share a transaction. Trial purge is blocked until isolation and recovery are proven; no production ledger deletion.

## 5. UI and traceability

| Reference | Target screen / workflow | Release disposition |
|---|---|---|
| 498 | Branch list, contact/code/status, search/filter/edit; WF-04 | Single head office; extra operational branches deferred |
| 499 | Designation list/add/edit/archive; WF-05 | Included |
| 500–501 | User list and simple form, role and auto branch; WF-06/08/09 | Included; wizard simplified by owner |
| 502 | Custom fields; WF-11 | Included target; supported types/entities pending |
| 503 | Package details, dates and capacity; WF-02/10 | Included |
| 504 | Event switches listed in 04A.12; WF-13 | Included catalog; dependent events deferred until source modules |
| 505 | All template tabs, previews, select/customize, Urdu; WF-12 | Included target; document-specific rendering follows source modules |
| 506 | Profile and password; WF-07/17 | Included |
| Settings navigation | General and trial purge; WF-03/14 | Purge gated by isolation |
| MPR-02/04/17 | Onboarding, permissions, accountability and approvals; WF-01/08/15/16 | Included |

## 6. Acceptance and implementation gates

- One-seat tenant cannot create or activate a second user, including concurrent requests; pending reservations cannot leak or be duplicated.
- Two users share one inventory and financial dataset; cross-tenant IDs, joins, exports and cached responses are rejected.
- Deactivation blocks protected requests immediately and preserves actor attribution; last owner cannot be removed.
- Role escalation and direct API bypass fail; entitlement changes affect backend, not only navigation.
- Identity provider timeout yields pending reconciliation, not duplicate identity or false success.
- Historical currency and identity snapshots remain unchanged; template inputs cannot load arbitrary remote resources or inject markup.
- Custom fields enforce typed validation; referenced fields/designations are archived, not destructively deleted.
- Trial purge refuses live records, uncertain isolation and fiscal data; approval replay and changed fingerprints fail.
- Every screenshot row is tested for visible fields/actions and authorized access; deferred dependencies are explicitly disabled.

Before coding: approve shared architecture and FULL plan; inspect current schema, auth and routes; establish disposable PostgreSQL, RLS tests, concurrency tests and browser tests. Resolve role matrix, seat reservation expiry, recovery, expiry/grace/downgrade access, custom field types, template/Urdu rules, notification recipients, audit retention and trial isolation. No implementation, migration or deployment authorized by this draft.

## Documentation revision r1 - 2026-11-29

Owner-authorized D01-D05 correction: Updated active Master source from v2.2 to v2.3 and reconciled reference index availability. Technical version remains v1.0; proposed schemas, contracts, workflows, policy decisions and feature IDs are unchanged. Availability does not imply an approved implementation contract. At this r1 snapshot D06–D12 remained open. Current D06–D10 structural status is recorded in Document 05 doc-r2 and TS-03–10; D11/D12 remain open.

Current sources: [canonical Master v2.3](../requirements/Document_03_Master_Product_Requirements_v2.3.md); [module-01 reference index](../references/module-01/README.md). Textual reference indexes are published; all source images remain private and unsanitized pending owner review. No visual verification or runtime acceptance claimed.
