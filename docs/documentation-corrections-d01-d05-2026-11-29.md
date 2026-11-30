# Controlled documentation corrections D01-D05 - 2026-11-29

Status: REVIEW; owner acceptance pending. Authorization: owner accepted the prior workflow update and explicitly requested this D01-D05 documentation/reference housekeeping stage. No full Master/spec approval or implementation authorization. The [original findings](workflow-consistency-review-2026-11-29.md) remain byte-for-byte unchanged; line references there describe the pre-correction files. Historical Master links now reach a locator explaining the preserved original.

## Changes and version register

- Active Master: [v2.3](requirements/Document_03_Master_Product_Requirements_v2.3.md), draft for owner approval. Targeted source/register/version changes plus owner-confirmed initial single branch and multiple employees; future multi-branch readiness preserved. Markdown is canonical. All MPR IDs, other product requirements and audit appendix preserved.
- Former v2.2 Markdown: backed up byte-for-byte outside active docs at `.local-only/pos-references/documentation-baseline/docs/requirements/Document_03_Master_Product_Requirements_v2.2.md`. Old active path is now a historical locator, not a second baseline. v2.2 DOCX remains unchanged at its original path, explicitly historical; no parity or approval claim.
- Functional 04A-04J: all v1.1, documentation revision r1 dated 2026-11-29. Technical TS-01-TS-10: all v1.0, documentation revision r1 dated 2026-11-29. Existing filenames retained to preserve dependent/historical links. Every file records its source-only corrections; business behavior, technical contracts and pending policies unchanged.
- 04H now states subscription requirements were introduced in Master v2.2 and retained in v2.3. TS-02 now says TS-03 v1.0 is an available review draft with approval pending. Equivalent active Master citations updated across all twenty specs. Available drafts are explicitly distinct from approved contracts.
- Root AGENTS.md inventory only, docs/README.md, workflow changelog and current LITE plan updated. Root engineering definition lines, PLANS.md, code_review.md, frontend instructions, historical review/audits and prior task records unchanged.
- Added narrow ignore rules `/.local-only/pos-references/` and `/docs/reference/*.zip`; no unrelated ignore changes. Added legacy `docs/reference/README.md` explaining the move.

## Reference structure and preservation

```text
docs/references/
  README.md
  module-01/README.md ... module-10/README.md
  (no images or archives; sanitized textual inventory only)
.local-only/pos-references/                 [ignored, local-only]
  archives/                               [10 original ZIPs, moved intact]
  archive-preservation/                    [10 verified safety copies]
  screenshots/module-01/...module-10/      [canonical private PNGs where present]
  original-indexes/module-04/...module-10/ [7 original textual indexes]
  documentation-baseline/                 [pre-correction preservation copies]
  manifest.json                           [archive/member/canonical SHA256 mapping]
  maintenance/                            [local verification scripts and evidence]
```

All ten archives were checked before extraction for CRC integrity, path traversal/absolute/drive/UNC paths, backslashes, control characters, reserved names, symlinks, encrypted members, duplicate case-insensitive names, allowed structure/types, member/total size and expansion limits. PNG signatures were checked without decoding or displaying pixels. All candidate extraction destinations were resolved under the ignored local-only root; no extractall was used. Original archives were safety-copied and hashed, then moved with native PowerShell using verified workspace bounds and post-move SHA256 comparisons. No archive was deleted or rewritten.

| Module | Canonical private screenshots | Public sanitized screenshots | Index treatment |
|---|---|---|---|
| 01 | 11 | 0 | New index from 04A.12; full-page filenames inventoried without visual claims |
| 02 | 13 | 0 | New index from 04B.9 |
| 03 | 4 | 0 | New index from 04C.10 |
| 04 | 0 | 0 | Reconciled cross-references; original financial design required |
| 05 | 15 | 0 | Own module only; bundle overlap assigned to actual owner |
| 06 | 18 | 0 | Reconciled own and cross-module references |
| 07 | 11 | 0 | Reconciled own and cross-module references |
| 08 | 14 | 0 | Reconciled own and cross-module references |
| 09 | 1 | 0 | Reconciled report reference and cross-reference |
| 10 | 0 | 0 | Reconciled cross-references; original fiscal design required |
| Total | 87 | 0 | 131 archive image occurrences, 44 repeated image occurrences |

Six additional repeated index members bring duplicate file occurrences to 50. Repeated normalized member paths match SHA256; no conflicting file versions. One extracted canonical image per global SHA256; filenames retained. Original compressed archives and their safety copies intentionally preserve provenance and are not additional active screenshot copies. Public cross-module links point to module text indexes; image filenames/local suffixes are plain inventory text, not broken image links. Modules 01-03 source labels were taken from existing functional mappings; modules 04-10 archived descriptions were reduced to generic source mappings and filenames, without publishing business/customer/financial values.

## Resolution status

| Finding | Status | Evidence / remaining gate |
|---|---|---|
| D01 | RESOLVED within authorized documentation scope | Master v2.3 canonical-format/decision provenance, MPR-02/04 and functional/technical registers; historical locator and original backup. Entire Master remains draft. |
| D02 | RESOLVED | 04H.9 subscription sentence; TS-02 WF-13 availability; every spec documentation revision r1 and Master v2.3 source. |
| D03 | RESOLVED for index structure/links; image publication pending | All 14 formerly broken index links now resolve to public module README files. Modules 01-03 indexes created; no invented public screenshot links. Sanitization is not a condition for preserving text cross-references. |
| D04 | RESOLVED for local Git protection; sanitization pending owner review | Private files untracked/ignored, original archives moved safely, no public images. Ordinary Git add respects ignore rules; explicit force-add can bypass them, so this is not an absolute security boundary. No screenshot claimed sanitized. |
| D05 | RESOLVED | SHA256 manifest, 87 canonical images, 50 matching duplicate file occurrences; module-05 bundle split by owning module and cross-links retained. Original archives preserved. |

## Findings deliberately left open

D06 server-owned contract fields; D07 shared lock order/transaction boundaries; D08 installment allocation/recalculation coverage; D09 unpaid-expense/tax/payee contracts; D10 durable outbox/notification timing; D11 release dependency ordering; D12 approvals, architecture/roadmap and M0 prerequisites. No proposed remedy in these areas was implemented or approved. Current specs retain their pre-correction business/contract text apart from authorized citations/availability corrections. See historical review for full severity/evidence.

## Verification

Execution evidence follows. Commands ran from the repository root on 2026-11-29; local scripts remain in ignored maintenance storage for owner reproduction. The verification script is read-only apart from writing its local result summary; do not rerun preparation/mutation scripts against completed output. Runtime/business tests, DB/migrations, browser, external legal verification, screenshot visual inspection/sanitization and independent review are NOT RUN: outside this documentation-only scope. Git history is not rewritten; no staging, commit, push or deployment. Owner review is required before marking COMPLETE.


| Exact command / operation | Exit | Safe result and interpretation |
|---|---|---|
| `git status --short` | 0 | Baseline dirty worktree preserved; final additional tracked change is narrow .gitignore; existing untracked docs contain the authorized corrections. Private directory absent from ordinary status. |
| `git ls-files -- docs/reference docs/references .local-only/pos-references` (before extraction) | 0 | Empty; no sensitive reference files tracked. |
| `git check-ignore docs/reference/module-05.zip` (before protection) | 1 | No match: original archive was not ignored. This finding was corrected before extraction. |
| `git log --all --format=%H -- docs/requirements/Document_03_Master_Product_Requirements_v2.2.md` | 0 | Empty history; original v2.2 safely backed up outside active documentation instead of relying on Git. |
| `.\.venv\Scripts\python.exe .local-only/pos-references/maintenance/prepare.py` | 0 | PASS: ten archives validated before extraction; 131 image occurrences, 87 unique PNGs; safety copies and provenance created. No images displayed. |
| Native PowerShell `Move-Item -LiteralPath ... -Destination ...` loop | 0 | PASS: ten archives moved only after resolving both roots within workspace, checking no destination overwrite, and comparing pre/post `Get-FileHash -Algorithm SHA256`. Manifest records each exact archive and source member. |
| `.\.venv\Scripts\python.exe .local-only/pos-references/maintenance/verify.py` | 0 | PASS: 229 protected files unchanged; all 67 engineering rule definitions preserved; twenty spec bodies match baseline except authorized source/availability changes; Master IDs and audit appendix intact; product body differs only in three branch/employee paragraphs; one active Master; ten archive CRC/hash checks and safety copies; 87 unique canonical images; eleven public text-only indexes; all 14 former index targets resolve. 276 local Markdown targets across 53 files resolve; all 159 current local-only files ignored/untracked. |
| `git check-ignore -v -- .local-only/pos-references/archives/module-05.zip ".local-only/pos-references/screenshots/module-01/Screenshot (498).png" docs/reference/module-05.zip` | 0 | .gitignore line 8 protects local-only paths; line 10 protects reintroduced legacy ZIPs. Full private-file inventory independently checked with `git check-ignore -z --stdin` by verify.py. |
| `git ls-files --others --exclude-standard -- .local-only/pos-references` | 0 | Empty; no private file eligible for ordinary untracked staging. `git ls-files` also confirms none tracked. |
| `git add --dry-run -- .local-only/pos-references` | 1, expected rejection | Initial sandbox attempt could not create .git/index.lock (permission denied), causing initial verify.py assertion failure. Approved outside-sandbox rerun explicitly reports the directory is ignored and would require force-add. No staging occurred. This operational check is recorded separately from sandbox-safe verify.py. |
| `git diff --cached --stat` | 0 | Empty; no staged changes. |
| `git diff --check` | 0 | No whitespace errors; LF-to-CRLF warnings for .gitignore and existing README changes are normalization advisories. Untracked documentation whitespace is also checked by verify.py. |
| `git diff --stat` | 0 | Whole tracked worktree: 5 files, 31 insertions, 15 deletions, including pre-existing README/frontend/requirements changes. This task contributes .gitignore +5 lines among tracked files; most documentation was already untracked. |

The initial verification failure was a sandbox lock limitation, not a privacy-check PASS. It was resolved through the approved dry-run rerun; ignore/tracking checks remained enforced. No tests were weakened or application behavior tested. Git ignore prevents ordinary accidental staging, not deliberate `git add -f`; no absolute protection against force-add is claimed.

## Task-local file inventory and diff

Updated existing files (25): `.gitignore`, `AGENTS.md` (inventory line only), `docs/README.md`, `docs/workflow-changelog.md`, former active `docs/requirements/Document_03_Master_Product_Requirements_v2.2.md` (historical locator), and the following twenty source documents. All twenty retain their original filename and behavioral/technical version; each is documentation revision r1 dated 2026-11-29:

| Functional v1.1/doc-r1 | Technical v1.0/doc-r1 |
|---|---|
| `docs/functional-specifications/Document_04A_Business_Configuration_v1.1.md` | `docs/technical-specifications/TS-01_Business_Configuration_v1.0.md` |
| `docs/functional-specifications/Document_04B_Products_and_Pricing_v1.1.md` | `docs/technical-specifications/TS-02_Products_and_Pricing_v1.0.md` |
| `docs/functional-specifications/Document_04C_Inventory_and_Stock_Management_v1.1.md` | `docs/technical-specifications/TS-03_Inventory_and_Stock_Management_v1.0.md` |
| `docs/functional-specifications/Document_04D_Financial_Transaction_Foundation_v1.1.md` | `docs/technical-specifications/TS-04_Financial_Transaction_Foundation_v1.0.md` |
| `docs/functional-specifications/Document_04E_Purchasing_and_Supplier_Accounts_v1.1.md` | `docs/technical-specifications/TS-05_Purchasing_and_Supplier_Accounts_v1.0.md` |
| `docs/functional-specifications/Document_04F_POS_and_Customer_Accounts_v1.1.md` | `docs/technical-specifications/TS-06_POS_and_Customer_Accounts_v1.0.md` |
| `docs/functional-specifications/Document_04G_Invoices_Returns_and_Refunds_v1.1.md` | `docs/technical-specifications/TS-07_Invoices_Returns_and_Refunds_v1.0.md` |
| `docs/functional-specifications/Document_04H_Payments_Expenses_and_Accounting_v1.1.md` | `docs/technical-specifications/TS-08_Payments_Expenses_and_Accounting_v1.0.md` |
| `docs/functional-specifications/Document_04I_Reporting_and_Notifications_v1.1.md` | `docs/technical-specifications/TS-09_Reporting_and_Notifications_v1.0.md` |
| `docs/functional-specifications/Document_04J_FBR_Integration_and_Operations_v1.1.md` | `docs/technical-specifications/TS-10_FBR_Integration_and_Operations_v1.0.md` |

Created public files (15): Master v2.3; `docs/reference/README.md` legacy locator; `docs/references/README.md`; ten `docs/references/module-01/README.md` through `module-10/README.md`; this correction record; current `docs/plans/2026-11-29-d01-d05-documentation-corrections.md`.

Moved originals (10): `docs/reference/Module 1.zip`, `Module 2.zip`, `Module 3.zip`, and `module-04.zip` through `module-10.zip`, retaining names under `.local-only/pos-references/archives/`. Local-only creations include ten archive safety copies, 87 canonical images, seven original textual indexes, documentation baseline copies, manifest and maintenance evidence/scripts. No original archive bytes lost; DOCX stayed in place unchanged.

Master logical diff compares preserved v2.2 content directly with v2.3, rather than interpreting historical-locator replacement as deleted requirements: 43 added lines, 25 removed lines; targeted revisions only.

Remaining blockers: image sanitization and visual acceptance pending owner review; entire Master/spec approvals, Document 05/06 and D06-D12 decisions remain open. Independent review not performed. Review these corrections without expanding into financial/regulatory/implementation decisions; only owner may mark COMPLETE.
