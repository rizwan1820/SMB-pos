# REV-005 Step 19.23 — Supplier profile request consolidation

FULL r1; 20 December 2026; REVIEW. Owner explicitly authorized this implementation and offline verification in the Step 19.23 request. Existing uncommitted work is preserved.

Scope: dedicated GET profile schema, one supplier/category outer join with both tenant and category keys, dedicated frontend profile type and removal of the viewing category request. No mutation, permission, RLS, migration, dependency or authentication changes. Existing supplier management plan and shared UI remain authoritative; no visual redesign.

Acceptance: active/archived/unassigned/unavailable category presentation; masked identifiers; supplier and category tenant isolation; unchanged 403/404 and mutation contracts; one domain SELECT and no added authenticated HTTP checkouts. Preserve edit picker, session retirement, permission guards and conflict recovery.

Verification: focused category/join/contract and frontend request tests; full offline M1, foundation, Vitest, TypeScript, changed-file ESLint and whitespace checks. SQLite tests establish application query budgets, not PostgreSQL RLS or live latency. Owner baseline 2.76s profile plus 3.27s category is historical; after-change live p50/p95 remain unmeasured. Domain viewing request budget falls from two to one; permission/bootstrap requests remain intact.

Safeguards: TEN-01/02/06, AUTH-01/03, SEC-04, WF-01/05 and TST-01/02/04. Financial/posting behavior is unchanged. No database or deployment work. Recovery is a coordinated source rollback; no persisted data changes. Independent review and owner browser acceptance remain pending; only owner accepts REV-005/Stage B.

Verification: M1 412 passed (16.666s), foundation 4 passed (0.039s), Vitest 478 passed in 36 files (28.39s); TypeScript, changed-file ESLint and git diff --check passed, all final exits 0. Six backend and three frontend tests added. Authenticated profile budget: two checkouts/checkins and six SQL statements, including one joined domain SELECT. Initial new tests had an incorrect POST route expectation and seven-statement budget; corrected to existing PATCH contracts and the tighter observed six-statement budget. TypeScript caught a removed fixture type import, restored without changing assertions. Full commands and limitations are in Desktop/REV-005/REV-005-profile-optimization-completion.txt. Browser/live latency and independent review remain pending; no Stage B acceptance.
