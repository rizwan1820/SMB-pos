# REV-010 - Business Currency Consistency

Status: Owner-approved implementation plan r1
Date: 2026-12-14

## Scope

- Reuse businesses.currency as the authoritative currency.
- Include currency in the existing authenticated actor response.
- Preserve existing authentication query budgets.
- Expose currency through WorkspaceIdentity.
- Centralize frontend monetary formatting.
- Remove hardcoded USD from monetary displays.
- Establish PKR defaults for future business provisioning.
- Preserve existing financial denominations and amounts.

## Security boundaries

- Preserve tenant isolation and session revocation.
- Keep business settings updates disabled.
- Keep platform business provisioning disabled.
- No automatic currency conversion or historical relabeling.
- No additional authentication queries.
- No production deployment or merge.

## Acceptance criteria

- Both /me and /workspace/bootstrap expose verified currency.
- Tenant switching never retains the previous tenant currency.
- Currency changes in verified responses refresh workspace state.
- All monetary displays use the appropriate business currency.
- Invoice PDFs remain consistent with stored denomination.
- Existing authentication and financial regressions pass.
- Existing business currency values remain unchanged.

## Implementation verification - 2026-12-14

Status: Development checkpoint candidate.

### Completed
- Business currency integrated into authenticated workspace.
- Shared frontend monetary formatter adopted across modules.
- PKR invoice PDF formatting implemented.
- Redundant business settings requests removed where unnecessary.
- PKR default migration applied to isolated local PostgreSQL.
- All four existing business currencies preserved.
- Backup checksum verified.
- Backend foundation tests: 4/4 passed.
- Backend M1 regression suite: 80/80 passed.
- Extended actor tests: 10/10 passed.
- Final frontend regression suite: 61/61 passed.
- Same-actor currency refresh and tenant switching tests passed.
- TypeScript and whitespace checks passed.
- ESLint: zero errors, 11 existing warnings.
- Final production build: 22/22 pages generated.

### Outstanding
- Complete browser acceptance and downloaded invoice PDF verification.
- Live mixed-currency PostgreSQL isolation verification.
- Independent implementation review and CI verification.
- Historical invoice currency policy before enabling currency editing.

Business settings write restrictions remain unchanged.
No cloud migration, production deployment or merge authorized.
