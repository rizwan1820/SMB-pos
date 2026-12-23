# REV-005 independent review corrections

FULL bounded task, 23 December 2026, IN_PROGRESS. Owner authorization: attached
request in this session explicitly directs implementation of batches A-D from
REV-005-stage-b-independent-final-review.txt. This records that authorized scope;
it does not authorize database access, dependencies, Git publication or Stage C.

Baseline: fa735ad65980e167b1a8ccdc686d038058a767dc plus baseline-v3 working tree.
Preserve existing changes and historical evidence. Root/frontend AGENTS.md,
code_review.md and existing REV-005 plans apply. Architecture Document 05 and
existing backend contracts remain unchanged; no new product/financial policy.

Scope A: supplier-api, category mutation hook/recovery store and management page,
equivalent registration/archive confirmation paths and targeted frontend tests.
Exact HTTP statuses and validated snapshots; changed/no-op versions follow server
contracts. Keep uncertain drafts, block writes, GET-only verification and explicit
operator review; never automatically resend. Preserve tenant/session/permission
guards and supplier-edit contract. Existing components/layouts; no visual redesign.

Scope B: REV-005 verification runners and import-safe helper/test files. Main guards,
secure terminal-only credentials, exclusive evidence creation, safe errors; preserve
SQL, transaction/rollback, role/target/fixture checks. Record pre/post source hashes.
No historical runner execution. Offline import tests prohibit external side effects.

Scope C: filename/archive-index search in repository/local evidence and Desktop
review packages; recover original terminal artifacts without overwriting originals.
No credential files or unrelated personal contents. Missing evidence stays missing.

Scope D: targeted frontend/backend/import tests, types, affected lint, syntax and
tracked/new-file whitespace. No full regression rerun. Report exact exits/counts,
changed files/hashes, recovered artifacts, limitations and independent-review gates.

Performance: successful mutation remains one request plus existing invalidation;
uncertain recovery uses one GET per explicit verification, no background mutation
retry. Verify request counts offline. Live cold/warm timings, browser/build/CI and
final regression remain separate gates, not claimed by this task.

Rules: TEN-06, AUTH-01/03, TXN-04, AUD-01/02, SEC-04/05, TST-01/03/04,
WF-01/04/05, REV-01/03. Recovery: bounded source rollback only; no schema changes.
Only owner marks COMPLETE. Final report is implementation evidence, not independent
acceptance review.
