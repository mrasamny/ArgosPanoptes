# Development Response to REV-023 — UI Design Review

| Field | Value |
|---|---|
| Responds to | `docs/reviews/REV-023-UI.md` (2026-12-01) |
| Response date | 2026-12-01 |
| Author | Claude Code (development agent) |
| Reviewed revision | `phase/ui-workflow` at `11c703e`, plus the uncommitted `UI_WORKFLOW_DESIGN.md` v0.2 and ADR-014 |
| Revised documents | `UI_WORKFLOW_DESIGN.md` v0.3; `PROJECT_STATUS.md` |
| Original review report | Not modified |

## 1. Summary

The reviewer reported three Medium findings and found ADR-014 suitable. **All three findings are accepted.** None needs an owner decision: each brings the design into line with approved requirements and decisions.

The reviewer also noted that the design must not present the 12-hour timeout as unqualified WCAG 2.2 AA conformance. **That note is accepted too.**

| Finding | Classification | Correction | Owner approval |
|---|---|---|---|
| UI-001 Restricted report trace exposes section detail | Accepted | Trace depth by viewer class; restricted viewers stop at course × term, with no section or instrument nodes, in the UI or the API (§11.4) | No |
| UI-002 Correction message assumes staging pull is active | Accepted | Status, banner and task text driven by the server's correction state, defined for pull and local-only modes (§7.5) | No |
| UI-003 Directors lack a discoverable path to instructor-account provisioning | Accepted | "Create instructor account" in the assign-instructor dialog, and an Instructors tab on Sections, with a reduced form (§10.1, S-19a) | No |
| §5 note: WCAG conformance wording | Accepted | Conformance statement naming the D-109 exception (§15, UI-11) | No (D-109 already decided) |

## 2. Finding-by-Finding Response

### UI-001 — Restricted report trace exposes section detail (Medium)

**Classification: Accepted.**

**Rationale.** The finding is correct. Showing "CSC 201-02 (suppressed for your view)" disclosed that the section exists, and its number, to a viewer whose smallest unit is course × term (BR-R09). The example also contradicted the sentence after it.

**Correction (§11.4, §11.3):**

- **A table of trace depths by viewer class.**
  - Full-detail viewers trace PLO → CLO → course × term → section or group → instrument → dataset.
  - Restricted viewers stop at course × term. Section and group nodes, section numbers and identifiers, and instrument and dataset nodes are never shown.
- **Two examples**, one for each viewer class. The full-detail example now shows the small section with its badge rather than "suppressed".
- **The API enforces the same depth.** The visibility filter (architecture §11) removes those nodes and identifiers before serialization, so the response a restricted viewer receives contains none of them.
- **Mixed viewers.** A viewer can be full-detail for one course and restricted for another, and each branch of the trace follows that course's class.
- **Course report.** §11.3 now states that restricted viewers see no section breakdown at all.
- **What remains.** Aggregate counts that AC-30.1 and AC-15.4 require on the PLO card ("3 sections", "1 section withheld") are kept. They are approved report content and identify no section.

**Verification.** As the reviewer specifies, a cross-program Director and a stakeholder cannot obtain section identifiers or section-level nodes from the report UI or its API response. This is added to the role × scope test cases (NFR-TST-003) in Phase 7.

### UI-002 — Correction message assumes staging pull is active (Medium)

**Classification: Accepted.**

**Rationale.** The finding is correct. In local-only mode, ADR-009 skips the staging step and acknowledges a correction once the local ledger and its mirror are written and verified. The v0.2 text would have told users their correction awaited an off-server copy that local-only mode never makes.

**Correction (§7.5, renamed "Corrections That Remove Evidence: Status by Backup Mode").** The interface no longer infers anything; it shows the text for the server's reported state:

| Server state | Mode | User-visible text |
|---|---|---|
| `awaiting_receipt` | Pull | "…protected once the off-server copy is confirmed, normally within 15 minutes." Administrators are alerted after 1 hour. |
| `awaiting_local_write` | Local-only, only on a local write or verification failure | "…could not be recorded on this server yet; an Administrator has been alerted." Immediate alert. |
| `recorded` | Both | "Correction recorded. The section's evidence has been removed." The task is removed. |

The dashboard and task wording elsewhere (§4.1, §5.1, §5.3) now says "not yet recorded" instead of "awaiting off-server confirmation". Only Administrators see the backup mode itself, on the system status page.

**Verification.** A correction is walked through in both modes in Phase 8, checking each message and task transition against ADR-009, as the reviewer specifies.

### UI-003 — Directors lack a discoverable path to instructor-account provisioning (Medium)

**Classification: Accepted.**

**Rationale.** The finding is correct. S-19 was reachable only under Admin, which Directors never see.

**Correction (§10.1, §10.2, §4.2, §4.3):**

- **Entry points in Sections, which Directors use:**
  - the assign-instructor dialog searches existing accounts and offers **Create instructor account**;
  - a new **Instructors** tab lists the instructors of sections in scope, with **Add instructor account**.
- **A reduced form** with display name, username, email and section(s) in scope only.
  - Creating the account shows a one-time password once, which must be changed at first sign-in, following the AC-02.6 pattern. OIDC email linking applies where it is enabled (AC-02.5).
  - The form has no role, scope, sign-in-method, identity, reset or deactivation controls. Both actions are audited.
- **S-19 (Users and roles)** is now Administrator-only, and a new screen **S-19a** covers the Director's form. The navigation map shows it under Sections.

**Verification.** A Director can find, create and assign an instructor account through visible navigation, and cannot reach any other user or role control. This is checked in the Phase 9 usability test (Director tasks) and in the role × scope tests.

### §5 note — WCAG conformance wording

**Accepted.**

- §15 now opens with a **conformance statement**: the design targets WCAG 2.2 AA except SC 2.2.1 for the 12-hour absolute limit (D-109); the idle limit meets SC 2.2.1.
- Principle UI-11 says the same, and states that no document or page claims unqualified AA conformance.

## 3. Changes Requiring Owner Approval

None.

## 4. Validation Performed

**Walk-throughs:**

- the trace and course report for a full-detail Director, a Director of another program including the course, and a stakeholder, against BR-R09 and AC-03.2;
- a correction in pull mode and in local-only mode, including a local write failure, against architecture §9.1 and ADR-009;
- a Director creating and assigning an instructor account, against the permission matrix (architecture §7).

**Cross-references.** All D-, Q-, AC- and ADR identifiers in the changed document resolve.

**Tests.** No application code exists; no tests were run.

## 5. Readiness for Follow-Up Review

`UI_WORKFLOW_DESIGN.md` v0.3 is ready for follow-up review. ADR-014 is unchanged. No owner questions are open.
