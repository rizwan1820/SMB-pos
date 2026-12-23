# REV-001 - Global UI and design system - FULL r1

Date: 14 December 2026. Status: IN_PROGRESS. Owner explicitly approved FULL r1 and its design decisions on 14 December 2026.
Baseline: `1acd164`, branch `codex/m1-2-rls-tenant-context` (verified). Only pre-existing tracked change: `requirements.txt`; preserve it and all AI/local-only work.

## Authority and boundaries

Owner subsequently approved this implementation plan and requested one coordinated pass. FULL because shared components affect multiple modules and submission interaction. Follow AGENTS.md DOC-04-08, TEN-06, AUTH-01, MON/TXN safeguards, DEP-01, WF-01-05, TST-01-05 and REV-01-03; PLANS.md and frontend/AGENTS.md.

Reuse accepted Document 05 v1.0/doc-r2, A01 and sections 3/13 (existing stack, shared UI, accessible keyboard workflows, scoped caches), and Document 06 v1.0/doc-r3 as the adaptable sequencing baseline. This owner-authorized revision does not approve pending functional policies or later revisions. UI traceability below uses REV-001 acceptance IDs; no new business requirement IDs invented.

Read reference register and module-01/02/06 textual indexes. Balansa remains the qualitative interaction reference; preserve existing navigation, fields, filters, actions and workflows. No sanitized screenshots are published; private images were not visually inspected or copied. This plan proposes shared styling from current implementation, not a new module layout or claimed screenshot parity. Review the relevant remaining module index before its adoption; visual acceptance stays pending with synthetic data.

Excluded: backend/API/schema changes; query/cache/session logic; financial calculations, idempotency or retry/recovery engines; new pagination, variants or other revisions; new dependencies, font downloads/upgrades or infrastructure. No databases, staging, commits, pushes or deployment. Do not turn UI validation into new business rules or expose raw server details. Uncertain posting retains its current recovery path, never a generic retry or success message.

## Targeted audit

| Existing asset / evidence | Reuse and minimum correction |
|---|---|
| `frontend/app/globals.css:12`, root layout | Geist already loaded, but sans token is self-referential. Bind to `--font-geist-sans`; preserve existing fonts and theme. |
| Green tokens and `components/ui/button.tsx` | Existing variants, sizes, ButtonLink and focus/disabled styling. Add consistent busy state and explicit duration; keep anchor/button semantics. White on #16a34a computes to 3.30:1; existing #15803d gives 5.02:1. |
| `input.tsx`, `field.tsx`, `label.tsx`, `card.tsx` | Reuse field error/description, labels and card slots; remove divergent control styling. Required inputs currently often lack visible required markers and linked inline errors. |
| `alert-dialog.tsx`; product/customer/supplier form and archive components | Product archive uses Base UI; customer archive and catalog forms use div/Card overlays. Reuse Base UI for focus containment, Escape and return focus; consistent footer and pending dismissal behavior. |
| Product/customer/supplier/order/report/history tables | Repeated table markup; product initial load uses spinner row, roles use plain loading text. No shared table/skeleton/feedback primitive. Preserve columns, values, formatting functions and ordering. |
| Customer submit and role-save handlers | Existing saving guards and failure retention are useful precedents. Verify rapid repeat/Enter submission; disabled visuals alone are insufficient. Do not reset fields on failure. |
| `app-sidebar.tsx`, protected layout | Fixed 256px sidebar needs a shared narrow-screen treatment; retain route groups and permission/platform selection. |

Audit was static, targeted at shared assets and representative callers; it is not exhaustive runtime accessibility certification. Installed API/lockfile check: Base UI 1.7.0 includes Dialog, React 19.2.8, Next 16.3.1, Lucide 1.32.0, Vitest 5.1.2. No packages installed or changed. Contrast calculation was offline arithmetic, not browser rendering evidence.

## Proposed implementation sequence and files

All paths below are under `frontend/`. Adopt only presentation/state wiring necessary for the shared contract; do not rewrite entire pages.

1. **Foundations:** `app/globals.css`; `components/ui/{button,input,field,label,card,alert-dialog}.tsx`. Keep green identity; use existing darker green for normal filled actions with a darker hover, preserve brand accents. Propose 14px desktop body/table text, 16px narrow-screen inputs, 24px page titles, 16px section titles; spacing steps 4/8/12/16/24px; 8px common radius; 16px action and 18px navigation icons. Standard 36px controls, explicit compact variants for dense tables, adequate touch targets on narrow/coarse-pointer devices. Colors/opacity transitions 150ms, dialog transitions 200ms, reduced-motion support; no blanket transition-all. Verify contrast of all states.
2. **Small shared additions:** `components/ui/{native-select,textarea,dialog,table,skeleton,feedback}.tsx`. Native controls keep existing keyboard behavior; Dialog wraps installed Base UI. Table primitives expose semantic header/cell, right-aligned tabular-number cells, scroll container and spanning empty/loading rows, not a new data-grid engine. Skeletons are bounded to the current visible page shape with one accessible loading status. Feedback is local inline success/error/status, not a global toast store. Extend FieldLabel/Error association for required/invalid/help text. Keep current domain formatting and validation.
3. **Pilot adoption:** products/customers/suppliers `page.tsx`, their `_components/*-form-dialog.tsx` and `*-table.tsx`; customer/supplier `archive-*-dialog.tsx`, products `_components/{category-manager,product-filters}.tsx`. Preserve parent-owned values; show existing errors inline where mapped, otherwise a form summary; focus the first invalid field. Retain values/dialog on failure and close/reset only after confirmed success. Keep mutation guards synchronous before awaiting; reuse existing locks where present, add local in-flight guard only where a focused test proves a gap. No shared network/mutation wrapper.
4. **Remaining adoption:** presentation only in existing `(app)` dashboard, orders, invoices, inventory/receipts, returns, reports, POS and settings/users/roles/invite/settings/admin pages and their visible `_components` forms/tables/details. Apply the shared skeleton/feedback/control/table patterns only where divergent. Reuse `reports/_components/report-table.tsx`; do not move report calculations. Shared `components/ui/party-picker.tsx` gets control styling only; leave `catalog-pager.tsx` behavior untouched. These are candidate callers, not permission for module redesign; record exact edited paths in the handover. Keep posting callbacks, payloads, intent IDs, status recovery and permission checks unchanged.
5. **Responsive shell:** `components/ui/{app-sidebar,app-header}.tsx`, `app/(app)/layout.tsx` presentation only. Desktop sidebar remains; propose a labelled menu button and Base UI dialog navigation below the desktop breakpoint, with focus restoration and the identical routes. Use min-width:0 on content; contain wide tables within their scroll region. Do not alter authentication effects/providers or logout boundary. Login/invitation screens inherit primitives; edit their markup only for field/feedback consistency, not authentication logic.

Minimum core set: 7 existing foundation files, 6 small shared additions and 3 shell files; actual adoption needs the identified caller edits because global CSS cannot supply loading state, field associations or focus traps. Avoid adding wrappers where existing Field/Card/AlertDialog already suffice. No utility/helper package or global state store. New tests: `tests/ui-consistency.test.tsx`, `tests/form-feedback.test.tsx`; extend `tests/button-composition.test.tsx` as needed. Existing security/session/checkout tests remain intact. Any additional business behavior or architectural need stops that slice for approval.

## Acceptance and regression evidence

| ID | Required outcome / verification |
|---|---|
| UI-01 foundations | Green retained; typography/spacing/borders/icons consistent; contrast checked; 150-200ms transitions and reduced motion. Synthetic visual review at 1440, 1024, 768 and 390px; no whole-page horizontal overflow. |
| UI-02 interaction | Keyboard-visible focus, correct button/link semantics, accessible names, required markers and linked errors; dialog focus containment/return and Escape; pending action cannot accidentally dismiss/reset a draft. Existing scanner/Enter behavior preserved. |
| UI-03 mutations | Rapid click/Enter produces one in-flight submission; existing posting idempotency remains authoritative. Delayed failure preserves all values and displays error; confirmed success alone emits success/reset. Exercise representative master-data form plus existing checkout/return intent cases with mocked network only. |
| UI-04 data states | Initial skeleton, loaded, empty, validation, permission-denied, server-error and success states distinct. Background fetch keeps existing rows visible. Numeric cells right-aligned/tabular without altering precision/currency. Row actions remain discoverable without hover. |
| UI-05 security/performance | Zero additional API/provider requests, SQL statements or checkouts for unchanged flows; no mutation retries introduced. No new dependencies, query invalidations, timers or persistent UI cache. Existing tenant/logout/checkout regression tests pass. |

Run after approval: from frontend `node node_modules/vitest/vitest.mjs run`, `node --experimental-strip-types --test tests/session-cache.test.mjs`, `node node_modules/typescript/bin/tsc --noEmit --incremental false`, changed-file ESLint and `npm.cmd run build`; root `git diff --check`. Use existing Vitest/JSDOM with synthetic fixtures, not a new runner. Add focused failure/duplicate-submit/accessibility behavior tests before corresponding changes; do not write tests merely mirroring CSS classes. Manual browser checks are required for real focus, contrast, responsive layout and scanner usability; mocked tests cannot certify these.

Performance acceptance: compare same synthetic fixture/hardware/build, cold first render plus warm p50/p95 over 30 interactions for forms/dialogs and representative list/dashboard; record initial layout shift and request counts before/after. Target no material regression (>10% or 50ms, whichever is larger), no interaction long task introduced by shared components; treat this as a proposed REV-001 comparison budget, retain stabilization targets for eventual live acceptance. Skeleton row count bounded to visible rows; no extra fetching for loaders. SQL budgets are unchanged by design, not claimed newly measured; live DB/production latency and contention tests are NOT RUN under this task restriction. Posting benchmarks N/A to presentation-only changes; any posting behavior change stops scope.

Recovery: revert only this revision's presentation slices, preserving unrelated work; no migration/DB rollback. Review exact diff and synthetic evidence independently before merge; only owner marks COMPLETE. Missing live evidence remains explicit.

## Approval requested

Approve FULL r1 including darker filled-action green within the existing palette, the typography/control scale, local inline feedback, accessible form dialogs and narrow-screen menu treatment. No application edits or tests/builds run in this planning turn. Only this draft plan was created; source implementation awaits explicit owner approval.

### Owner verification - 14 December 2026

- Frontend regression: 49/49 tests passed.
- Session cache regression: 5/5 tests passed.
- TypeScript verification: passed.
- ESLint: 0 errors, 11 existing warnings before final styling changes.
- Final production build: 22/22 pages generated.
- Dashboard and POS visual appearance reviewed.
- Products and Customers typography reviewed.
- Global text contrast and font weight improved.
- Light green hover styling and smooth transitions implemented.
- Customer table row hover visually verified and owner-approved.
- Global HTML table hover rule implemented.
- Git whitespace verification: passed.

Status: Owner-approved visual development checkpoint.

Outstanding: full module browser coverage, responsive navigation,
keyboard and dialog focus acceptance, comparative performance
measurements, independent review and CI verification.

Production deployment and merge remain unauthorized.
