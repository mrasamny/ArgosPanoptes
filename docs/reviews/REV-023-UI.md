# REV-023 — UI design v0.2 and ADR-014

## 1. Review metadata

- Date: 2026-12-01
- Phase: User interface and workflow design
- Reviewed revision: phase/ui-workflow at commit 11c703e497df29646fe478e0df2b2640c79c02b1, including the uncommitted UI design v0.2 and ADR-014
- Scope and documents: UI_WORKFLOW_DESIGN.md, ADR-014, and relevant sections of the project specification, status, decision log, glossary, approved SRS, architecture, ADR-009, and prior reviews. No repository files were changed.

## 2. Executive summary

The design covers the principal instructor, Director, administrator, and reporting workflows. ADR-014 is a reasonable frontend choice: React Aria documents the proposed table (https://react-aria.adobe.com/Table), combo box (https://react-aria.adobe.com/ComboBox), and file trigger (https://react-aria.adobe.com/FileTrigger) components. Three UI specification issues need correction before approval.

## 3. Summary of findings

Critical: 0 · High: 0 · Medium: 3 · Low: 0 · Advisory: 0

## 4. Detailed findings

### UI-001 — Restricted report trace exposes section detail — Medium, privacy

Requirement: SRS BR-R09, AC-03.2. Reference: UI design §11.4.

The trace example shows a named section as “suppressed for your view.” That wording describes a restricted viewer, whose smallest permitted result unit is course × term. Showing a section node discloses section-level detail even when its score is hidden. The following sentence says the trace stops at the permitted depth, leaving contradictory implementation guidance.

Correction: Specify separate trace depths by viewer permission. For restricted viewers, stop at course × term and omit section and instrument nodes entirely.

Verify: A cross-program Director and a stakeholder cannot obtain section identifiers or section-level nodes from the report UI or its API response.

### UI-002 — Correction message assumes staging pull is active — Medium, workflow accuracy

Decision: D-100; ADR-009 local-only mode. Reference: UI design §7.5.

The prescribed status and banner say every correction awaits off-server confirmation. In approved local-only mode, ADR-009 acknowledges a correction after the local ledger and mirror are verified; the staging-receipt step is skipped. The UI text would misstate what protects and completes a correction in that mode.

Correction: Define mode-specific status, banner, and task-list behavior using the server’s actual correction state.

Verify: Walk through a correction in both pull and local-only modes; each message and task transition matches ADR-009.

### UI-003 — Directors lack a discoverable path to instructor-account provisioning — Medium, usability

Requirement: SRS AC-01.2. References: UI design §§4.1–4.3, §10.2.

S-19 allows Directors to create instructor accounts, but the navigation map places it only under Admin, which §4.1 says Directors never see. The design supplies no other link to the reduced Director form.

Correction: Add a Director-visible entry point, such as an account-provisioning action from Sections, while retaining the reduced permissions.

Verify: A Director can discover, create, and assign an instructor account through visible navigation; unrelated user and role controls remain inaccessible.

## 5. Validation performed

I compared the workflows with the approved access, privacy, correction, and reporting rules; checked the proposed React Aria primitives against its documentation; and checked the simple contribution example independently (300 ÷ 330 = 90.9% to one decimal). This was a documentation review. No application tests were run.

D-109 expressly accepts the 12-hour absolute timeout as a documented exception. The design records that exception; it should not be presented as unqualified WCAG 2.2 AA conformance, since WCAG 2.2 criterion 2.2.1 (https://www.w3.org/TR/wcag/#timing-adjustable) does not provide an exception for that timeout solely because a warning is shown.

## 6. Outstanding questions

None requiring a new owner policy decision. The three findings can be resolved within the approved requirements and decisions.

## 7. Overall recommendation

Recommend revision and follow-up review of the three UI issues. ADR-014 itself is suitable for owner consideration. Phase approval remains the project owner’s decision.