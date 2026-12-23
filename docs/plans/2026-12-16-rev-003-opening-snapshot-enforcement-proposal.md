# REV-003 opening snapshot enforcement proposal

16 December 2026 — DRAFT; owner approval required. No migration implemented.

The existing check accepts null cost/date to preserve historical openings. It
also permits new direct SQL inserts without snapshots. C2 enforces the API
contract, but database enforcement remains an approval gap.

Propose an additive Alembic revision after `0a1b2c3d4e5f`: a BEFORE INSERT
trigger rejects new opening movements with null opening_unit_cost or
effective_date. Retain existing positive quantity, nonnegative cost, paired
snapshots, opening uniqueness, append-only protections and RLS. Use an ordinary
invoker function, schema-qualified objects and no privilege elevation.

No backfill or historical updates; other movement types remain unchanged.
Business-local current-date validation stays in the posting service.

Before application: owner approval, SQL review, verified guarded local target
and backup; fresh/upgrade tests preserving legacy null/null rows, accepting new
explicit zero cost/date, rejecting missing snapshots, and verifying restricted
runtime permissions. No production operation is authorized.
