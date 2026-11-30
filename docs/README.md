# Documentation index

Inventory corrected 2026-11-29 under owner-authorized D01–D05 and D06–D10 documentation scopes, including the final TS-10 closeout. See [correction status and verification](documentation-corrections-d01-d05-2026-11-29.md) and the [architecture reconciliation plan](plans/2026-11-29-system-architecture-reconciliation.md). The original [consistency review](workflow-consistency-review-2026-11-29.md) remains historical evidence; its D06–D10 status predates the structural revisions. This index records documentation status, not runtime or implementation approval.

## Authority and conflicts

Approved Master Requirements define product scope; approved functional specs define business behavior; approved technical specs define implementation contracts; approved Document 05 defines shared architecture; approved Document 06 defines implementation sequence; approved task plans bound authorized implementation. Reference screenshots/indexes are visual and functional evidence only; the audit is historical baseline evidence. Neither authorizes scope. Drafts and pending policies authorize no implementation.

Record approval by owner, date and exact revision. If sources conflict, stop affected work, report paths/sections, options and impact, and obtain an explicit owner decision and controlled revision. Do not silently choose a source, rewrite requirements to fit code, or interpret an example as policy. Root engineering invariants and FULL approval gates remain mandatory.

## Product requirements

| Document | Purpose / version | Known approval status |
|---|---|---|
| [Document_03_Master_Product_Requirements_v2.2.docx](requirements/Document_03_Master_Product_Requirements_v2.2.docx) | Historical Master v2.2 Word artifact; unchanged | Not an active baseline; parity not verified |
| [Document_03_Master_Product_Requirements_v2.3.md](requirements/Document_03_Master_Product_Requirements_v2.3.md) | Canonical editable Master; v2.3 | Draft for owner approval; selected decisions recorded, no blanket approval |

Markdown is canonical by explicit owner decision. Only v2.3 is active. The [old v2.2 path](requirements/Document_03_Master_Product_Requirements_v2.2.md) is a historical locator; original bytes are safely backed up outside active docs in ignored local-only storage. The existing DOCX remains historical, not synchronized or approved as an active source.

## Functional and technical specifications

All ten functional specs are v1.1/doc-r1 review drafts (04A records owner decisions/agreement in principle). Technical specs TS-03–TS-10 are v1.0/doc-r2 controlled structural review drafts; TS-01 and TS-02 retain v1.0/doc-r1 contracts with status clarifications. One active copy of each retains its filename and stable feature IDs; prior TS-03–10 doc-r1 bytes are in ignored local document history. No full-document implementation approval evidence found. "Initial", "included" and "candidate" labels are proposed dispositions, not authorized tasks.

| Module | Functional behavior | Technical contracts | Purpose |
|---|---|---|---|
| 01 | [04A v1.1](functional-specifications/Document_04A_Business_Configuration_v1.1.md) | [TS-01 v1.0](technical-specifications/TS-01_Business_Configuration_v1.0.md) | Business Configuration |
| 02 | [04B v1.1](functional-specifications/Document_04B_Products_and_Pricing_v1.1.md) | [TS-02 v1.0](technical-specifications/TS-02_Products_and_Pricing_v1.0.md) | Products and Pricing |
| 03 | [04C v1.1](functional-specifications/Document_04C_Inventory_and_Stock_Management_v1.1.md) | [TS-03 v1.0](technical-specifications/TS-03_Inventory_and_Stock_Management_v1.0.md) | Inventory and Stock Management |
| 04 | [04D v1.1](functional-specifications/Document_04D_Financial_Transaction_Foundation_v1.1.md) | [TS-04 v1.0](technical-specifications/TS-04_Financial_Transaction_Foundation_v1.0.md) | Financial Transaction Foundation |
| 05 | [04E v1.1](functional-specifications/Document_04E_Purchasing_and_Supplier_Accounts_v1.1.md) | [TS-05 v1.0](technical-specifications/TS-05_Purchasing_and_Supplier_Accounts_v1.0.md) | Purchasing and Supplier Accounts |
| 06 | [04F v1.1](functional-specifications/Document_04F_POS_and_Customer_Accounts_v1.1.md) | [TS-06 v1.0](technical-specifications/TS-06_POS_and_Customer_Accounts_v1.0.md) | POS and Customer Accounts |
| 07 | [04G v1.1](functional-specifications/Document_04G_Invoices_Returns_and_Refunds_v1.1.md) | [TS-07 v1.0](technical-specifications/TS-07_Invoices_Returns_and_Refunds_v1.0.md) | Invoices Returns and Refunds |
| 08 | [04H v1.1](functional-specifications/Document_04H_Payments_Expenses_and_Accounting_v1.1.md) | [TS-08 v1.0](technical-specifications/TS-08_Payments_Expenses_and_Accounting_v1.0.md) | Payments Expenses and Accounting |
| 09 | [04I v1.1](functional-specifications/Document_04I_Reporting_and_Notifications_v1.1.md) | [TS-09 v1.0](technical-specifications/TS-09_Reporting_and_Notifications_v1.0.md) | Reporting and Notifications |
| 10 | [04J v1.1](functional-specifications/Document_04J_FBR_Integration_and_Operations_v1.1.md) | [TS-10 v1.0](technical-specifications/TS-10_FBR_Integration_and_Operations_v1.0.md) | FBR Integration and Operations |

## Module reference inventory

[Reference register](references/README.md) and all ten module indexes are present. Public content is sanitized textual inventory only: no images or original archives. Private archives, original index text, canonical screenshots and provenance hashes are under ignored `.local-only/pos-references/`. All source screenshots remain UNSANITIZED; visual verification and sanitized publication are pending owner review.

| Module | Public textual index | Canonical private screenshot count | Published images |
|---|---|---|---|
| 01 | [module-01](references/module-01/README.md) | 11 | 0 |
| 02 | [module-02](references/module-02/README.md) | 13 | 0 |
| 03 | [module-03](references/module-03/README.md) | 4 | 0 |
| 04 | [module-04](references/module-04/README.md) | 0 | 0 |
| 05 | [module-05](references/module-05/README.md) | 15 | 0 |
| 06 | [module-06](references/module-06/README.md) | 18 | 0 |
| 07 | [module-07](references/module-07/README.md) | 11 | 0 |
| 08 | [module-08](references/module-08/README.md) | 14 | 0 |
| 09 | [module-09](references/module-09/README.md) | 1 | 0 |
| 10 | [module-10](references/module-10/README.md) | 0 | 0 |

131 archived image occurrences reduce to 87 canonical private screenshots by SHA256. All 50 repeated file members (44 images, 6 indexes) match; no conflicting copies. Module-05 overlap is assigned to the original owning module, not duplicated. Modules 04 and 10 have cross-reference-only indexes and original design requirements. The [legacy reference location](reference/README.md) explains the move; no original archive was destroyed.

## Architecture, roadmap and policy gaps

| Document | Purpose / version | Availability and approval |
|---|---|---|
| [Document 05 - System Architecture](architecture/Document_05_System_Architecture_v1.0.md) | Shared services, transaction boundaries, schema/API/runtime design; v1.0/doc-r2 | Owner accepted as architecture baseline for Document 06 preparation; PostgreSQL/runtime validation and affected policy gates remain pending. |
| [Document 06 - Implementation Roadmap](roadmap/Document_06_Implementation_Roadmap_v1.0.md) | Three cumulative delivery targets, ID-level first-release boundary, milestones and release gates; v1.0/doc-r3 | Owner accepted 30 November 2026 as an adaptable implementation planning baseline; [acceptance and review record](roadmap/Document_06_Review_Resolution_2026-11-30.md). D11 resolved for sequencing. Proposed deferrals and final launch scope remain unapproved; D12 and implementation/release gates remain open. |
| Standalone money, permissions, security, offline, UI/UX and operations policies | Detailed approved policies; versions unknown | Legacy named files absent; draft module coverage exists but does not establish approved decisions |

## Baseline audit and original scope

| Document | Purpose / version | Known approval status |
|---|---|---|
| [Original Phase 1 SOW](../POS_Inventory_MVP_Requirements_Scope_of_Work.pdf) | Historical scope baseline; version not reverified | Historical authority only; no expansion authorization |
| [01_EXECUTIVE_SUMMARY.md](audit/01_EXECUTIVE_SUMMARY.md) | executive summary; 2026-11-26 audit, no separate version declared | Static historical evidence; not implementation approval or runtime acceptance |
| [02_PHASE1_REQUIREMENTS_AUDIT.md](audit/02_PHASE1_REQUIREMENTS_AUDIT.md) | phase1 requirements audit; 2026-11-26 audit, no separate version declared | Static historical evidence; not implementation approval or runtime acceptance |
| [03_ERP_EXPANSION_GAP_ANALYSIS.md](audit/03_ERP_EXPANSION_GAP_ANALYSIS.md) | erp expansion gap analysis; 2026-11-26 audit, no separate version declared | Static historical evidence; not implementation approval or runtime acceptance |
| [04_DATABASE_AND_ARCHITECTURE_AUDIT.md](audit/04_DATABASE_AND_ARCHITECTURE_AUDIT.md) | database and architecture audit; 2026-11-26 audit, no separate version declared | Static historical evidence; not implementation approval or runtime acceptance |
| [05_API_AND_FRONTEND_INVENTORY.md](audit/05_API_AND_FRONTEND_INVENTORY.md) | api and frontend inventory; 2026-11-26 audit, no separate version declared | Static historical evidence; not implementation approval or runtime acceptance |
| [06_SECURITY_AND_DATA_INTEGRITY_AUDIT.md](audit/06_SECURITY_AND_DATA_INTEGRITY_AUDIT.md) | security and data integrity audit; 2026-11-26 audit, no separate version declared | Static historical evidence; not implementation approval or runtime acceptance |
| [07_WORKFLOW_AND_TESTING_AUDIT.md](audit/07_WORKFLOW_AND_TESTING_AUDIT.md) | workflow and testing audit; 2026-11-26 audit, no separate version declared | Static historical evidence; not implementation approval or runtime acceptance |
| [08_FEATURE_MATRIX.csv](audit/08_FEATURE_MATRIX.csv) | feature matrix; 2026-11-26 audit, no separate version declared | Static historical evidence; not implementation approval or runtime acceptance |
| [09_IMPLEMENTATION_READINESS.md](audit/09_IMPLEMENTATION_READINESS.md) | implementation readiness; 2026-11-26 audit, no separate version declared | Static historical evidence; not implementation approval or runtime acceptance |

## Engineering workflow and task records

| Document | Purpose / version | Known approval status |
|---|---|---|
| [Root AGENTS.md](../AGENTS.md) | Engineering invariants; v2.0 plus dated additions | Previous workflow update accepted by owner in D01-D05 request; current inventory correction awaits review |
| [PLANS.md](../PLANS.md) | LITE/FULL planning; v2.0 plus traceability fields | Previous workflow update accepted by owner in D01-D05 request; gates unchanged |
| [code_review.md](../code_review.md) | Independent review; v2.0 plus consistency checklist | Previous workflow update accepted by owner in D01-D05 request; gates unchanged |
| [Frontend instructions](../frontend/AGENTS.md) | Root inheritance and local UI guidance; no separate version declared | Previous workflow update accepted by owner in D01-D05 request; unchanged here |
| [Root README](../README.md) | Existing application setup/run overview; no declared version | Unchanged; commands are not execution evidence |
| [Workflow changelog](workflow-changelog.md) | v2.0 history and dated changes | Historical record plus current review entry |
| [Plans directory](plans/) | Task scope and individual approval evidence | Read each plan's status; directory presence is not approval |
| [2026-11-27 corrections](plans/2026-11-27-workflow-documentation-corrections.md) | Prior LITE documentation task | Historical task record; no future implementation authorization |
| [2026-11-29 workflow update](plans/2026-11-29-commercial-workflow-update.md) | Current LITE documentation task | Owner accepted previous workflow update in the D01-D05 request; historical record unchanged |
| [M0 Engineering Foundation FULL plan](plans/2026-11-30-m0-engineering-foundation.md) | Focused M0/0.1–0.4 implementation plan, acceptance and exact Git documentation-baseline allowlist; draft 1 | DRAFT; separate owner approval required before implementation, installs, DB writes or Git staging/commit |

Missing source-register artifacts include `POS_Improvement_Requirements_v1.docx` and `Document_01A_POS_Reference.md`; `POS audit.zip` is not present under that name, while extracted audit files exist. These are provenance gaps, not newly authorized deliverables.

Current correction tasks: [D01–D05 LITE plan](plans/2026-11-29-d01-d05-documentation-corrections.md) and [correction record](documentation-corrections-d01-d05-2026-11-29.md); [D06–D10 FULL plan](plans/2026-11-29-system-architecture-reconciliation.md) and Document 05/TS-03–10 doc-r2 revisions. The owner accepted Document 05 v1.0/doc-r2 and the D06–D10 structural revisions as the architecture baseline, then accepted Document 06 v1.0/doc-r3 as the adaptable implementation planning baseline on 30 November 2026. D11 is resolved within roadmap sequencing scope. PostgreSQL/worker/runtime evidence and affected business, accounting, infrastructure and regulatory decisions remain gated for implementation milestones; D12 remains open for M0 and later approved plans. No blanket product, implementation, merge or release approval follows from these documentation decisions.
