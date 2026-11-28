# Development Response to REV-001 (IR-P1-002) — Requirements Review

| Field | Value |
|---|---|
| Responds to | `docs/reviews/REV-001-REQUIREMENTS.md` (IR-P1-002, 2026-11-27) |
| Response date | 2026-11-27 |
| Author | Claude Code (development agent) |
| Reviewed revision | `phase/requirements` at `5fea74c`, plus the owner's uncommitted answers in `OPEN_QUESTIONS.md` |
| Revised documents | `REQUIREMENTS_REVIEW.md` v0.2, `OPEN_QUESTIONS.md` v0.2, `REQUIREMENTS_PRIORITIZATION.md` v0.2, `DECISION_LOG.md`, `GLOSSARY.md`, `PROJECT_STATUS.md` |
| Original review report | Not modified |

## 1. Summary

Each of the seven findings was evaluated on its merits. **All seven are accepted.** The reviewer correctly found that the owner's answers had not been carried through the decision log, catalogue, glossary and status documents. Several draft recommendations now contradicted the owner's direction (authentication, zero handling, Watermark packaging and overlap rules).

The response does two things:

- **Applies the owner's answers.** They are recorded as decisions D-018 – D-057, statuses are updated, and superseded recommendations are marked. No owner answer was altered or reinterpreted silently.
- **Proposes the operational rules the findings asked for (R-01 – R-07).** These rules define *how* to apply the answers. They are proposals and require owner approval (Q-48 and the related follow-up questions). Nothing in them is presented as approved.

Three determinations cannot be completed by the development agent, and they remain outstanding:

- the DSU privacy authority's determination (finding 03);
- OIE ratification of the methodology decisions (per Q-01);
- the DSU IT actions for the Canvas sandbox and LTI 1.3.

## 2. Finding-by-Finding Response

### IR-P1-002-01 — Owner answers are absent from the decision and requirements records (High)

**Classification: Accepted.**

**Rationale.** The finding is correct. All 40 answers existed only in the status table, and the dependent documents still described them as open.

**Actions taken.**

- `DECISION_LOG.md`:
  - new §2 records D-018 – D-057, one decision per question, with status and affected requirements;
  - new §3 records the outcome of PD-001 – PD-023 (approved, amended, rejected or partly decided);
  - new status values distinguish "ratification pending" (OIE, per Q-01) and "determination pending" (named institutional action) from a missing answer.
- `OPEN_QUESTIONS.md`:
  - every status was changed from "Open" to Answered (accepted, amended or rejected), with its decision reference and any pending institutional action;
  - the owner's verbatim answers are unchanged;
  - a status vocabulary states explicitly that "pending" notes do not mean the owner's answer is missing.
- `REQUIREMENTS_PRIORITIZATION.md`: about 60 rows were updated and 11 added, with "Approved (Q-xx, D-xxx)" status. Rejected items were reclassified to a new class **R**. Conflicting requirements were rewritten. The counts were recomputed (227 entries: 185 M, 18 D, 11 F, 10 X, 3 R).
- `REQUIREMENTS_REVIEW.md`: an "Owner decision (v0.2)" note was added to 40 issues; superseded table recommendations were marked; and a resolution column was added to the issue register.
- `GLOSSARY.md`: proposal markers were removed from approved terms, and the terms were updated to match the decisions.
- `PROJECT_STATUS.md`: updated.

**Acceptance check.** Each question's answer is now consistent across `OPEN_QUESTIONS.md`, `DECISION_LOG.md` (D-018 + n − 1) and the catalogue's status column. Matters awaiting DSU input are labelled as pending actions, not as missing answers.

### IR-P1-002-02 — Instrument-level exclusivity does not remove observation-weighting sensitivity (High)

**Classification: Accepted.**

**Rationale.** The owner's rule removes within-instrument overlap. It does not make the Total and Items modes equivalent in weight. I independently confirmed 4.2727 versus 3.2500. The owner rejected the granularity guidance and the equal-weighted-instrument diagnostic. The consequence must therefore be documented and disclosed through the contribution analysis the specification already requires (§5.14.12, baseline D-009). No rejected mechanism has been reintroduced.

**Actions taken.**

- PD-005 and PD-006 are marked **Rejected** and superseded by D-022 and D-023.
- CMP-009, CAL-021 and CAL-024 were reclassified as **R**.
- CMP-008 now states the exclusive rule.
- INS-002 replaces "parent/child relationships" with "component level (total-level or item-level)". This change amends spec §5.10 as directed by Q-06.
- Proposed rule **R-01** (review §13.2; PD-024) specifies:
  - the selection unit (each instrument in a section; Total mode = exactly one total-level component; Items mode = any item-level components);
  - validation behaviour (mixed mappings rejected; changing mode clears mappings, draft only, audited; templates validated);
  - the treatment of groups (item-level);
  - a documented limitation (overlap between different instruments is not detected);
  - disclosure (CAL-027: mode, item count, observations and share per instrument; the approved 50% instrument-share warning applies).
- The weighting example is retained as a documented consequence, with shares of 90.9%/9.1% versus 50%/50%.

**Acceptance check.** R-01 states three acceptance criteria that match the reviewer's: mixed mapping rejected, deduplication across repeated paths, and the example reproduced with visible shares. They become test cases in Phase 9.

### IR-P1-002-03 — Small-population storage still needs the stated privacy authority's determination (High)

**Classification: Accepted.** The development agent cannot obtain the determination itself, so this is completed as far as the agent's authority allows.

**Rationale.** The owner's acceptance of Q-02 sets the direction. The recommendation itself called for a privacy-authority determination, which has not been obtained.

**Actions taken.**

- D-019 is recorded as "Approved — ratification and privacy determination pending."
- The proposed specification amendment **SA-01** (wording in review §13.3) documents the exception to spec §4.1. **`PROJECT_SPECIFICATION.md` was not edited.** The amendment awaits owner approval and the privacy determination.
- Proposed rule **R-03** (PD-026) defines:
  - the viewer classes (full-detail and restricted);
  - suppression below *k*;
  - **complementary suppression**, which covers aggregate differencing across disjoint parts *and* across term units within multi-term aggregates;
  - export behaviour (the requester's visibility applies; detailed exports are labelled);
  - storage protections;
  - documented residual risks, including differencing across overlapping outcomes.
- A synthetic example covers a one-student section (CSC 499) and complementary suppression of CSC 310.
- New follow-up question **Q-47** asks the owner to identify the DSU privacy authority and submit R-03 and SA-01.

**Remaining.** The institutional determination itself (owner action). The synthetic cases become tests in Phase 9.

### IR-P1-002-04 — The zero and missing-data rules need precedence (Medium)

**Classification: Accepted.**

**Rationale.** The finding is correct. BR-01 still recommended excluding non-submissions, which contradicts the amended Q-10. A Canvas record can carry both a "missing" flag and a numeric zero.

**Actions taken.**

- BR-01 is marked superseded.
- D-027 records the amended rule. IMP-010 was rewritten.
- Proposed rule **R-02** (PD-025) gives a top-down precedence:

  test student → withdrawn → excused → *numeric score present, including an auto-assigned 0* = valid → missing → ungraded → no score.

  - It covers a numeric auto-zero (valid), a missing record without a numeric grade (excluded), and a zero of unknown provenance (valid).
  - It also covers withdrawn or excused records that carry a numeric score (excluded).
- A synthetic 10-point example gives N = 28, three zeros retained, exclusions tallied by reason, and an attainment of 101/28 = 3.61.
- Two interpretations of the owner's wording are flagged for confirmation in **Q-42**:
  - "do not count" means excluded records are not observations, but they are still tallied in metadata, as spec §5.13.2 requires;
  - the unamended parts of the Q-10 recommendation stand.

### IR-P1-002-05 — Authentication requirements conflict with Q-25 (Medium)

**Classification: Accepted.**

**Actions taken.**

- USR-008 was rewritten to cover local accounts **and** OAuth/OIDC on one user record, with no assumption of a DSU SSO trust.
- The MIS-01 and TD-08 recommendations are marked superseded.
- Proposed rule **R-05** (PD-028) covers the security rules the reviewer listed:
  - account linking (by Administrator action, or by a verified email matching exactly one user; no self-registration);
  - Administrator MFA;
  - password recovery (Administrator-initiated reset in the MVP, because email is deferred under Q-35; I identified this dependency between the two answers);
  - disabling an access path (per user and globally, with a break-glass account);
  - password storage and session rules.
- New catalogue entries: USR-011 – USR-013 and NFR-SEC-007.
- "OAuth authentication" is interpreted as OpenID Connect. This is stated explicitly.

### IR-P1-002-06 — Watermark-specific packaging remains in the candidate MVP (Medium)

**Classification: Accepted.**

**Actions taken.**

- EXP-003 was reclassified to **F** (deferred, depending on DSU's Watermark modules).
- A new entry, **EXP-009**, adds a mandatory general export to the MVP.
- Proposed rule **R-06** (PD-029) specifies its contents: a Markdown report (with the full list of report elements) plus five CSV files. Visibility and suppression rules apply. It does not depend on any knowledge of Watermark.
- MVP item 15 was updated accordingly.

### IR-P1-002-07 — Overlapping DSU terms need an explicit period-selection rule (Medium)

**Classification: Accepted.**

**Actions taken.** Proposed rule **R-04** (PD-027) defines:

- *term identity*: every term or session is an Administrator-defined record, with dates allowed to overlap;
- *session relationships*: an optional single-level parent;
- *ordering*: an Administrator-assigned sequence, inherited by sessions;
- *term-effective version selection*: sessions use their parent's effective versions, a stated consequence;
- *period membership*: an explicit term set, never a date range, with a parent's sessions included by default.

A synthetic example (Fall semester plus Accelerated I and II, with placeholder codes) counts each dataset once: N = 57, attainment 3.63. Without the sessions: N = 30, attainment 4.00. It also shows why date-range selection fails.

Other changes:

- CON-09's earlier "start date plus sequence" ordering is marked superseded.
- TRM-001, TRM-002 and TRM-005 were revised and TRM-006 was added.
- The glossary terms (academic term, session, term sequence, assessment period, assessment cycle) were updated, removing "consecutive terms."

## 3. Reviewer's Outstanding Questions

| Reviewer question | Disposition |
|---|---|
| Source-field precedence for a counted auto-zero carrying a "missing" flag | Answered by proposed R-02 (the numeric score takes precedence). Owner confirmation via Q-42. Phase 3 will verify which Canvas sources expose the flags. |
| How DSU's privacy authority will classify and govern small-section distributions | Owner action via Q-47. R-03 and SA-01 are prepared for submission. |
| Which Canvas file formats support New Quizzes, Classic Quizzes and rubrics at component level | A Phase 3 deliverable (capability matrix). The constraints are now known: LTI 1.3 only, no REST key, no personal access tokens (D-045). |

## 4. Additional Change Not Raised by the Reviewer

- **METH-15 (new, High): group-graded rubrics.** The owner's Q-29 answer states that rubrics are used mostly on group projects. Under observation weighting, group-graded work is replicated once per team member. It is raised as Q-46, with a recommendation, for the owner to decide (PD-031). No methodology change has been made.
- **Q-31 interpretation.** The recommendation was conditional on the pilots being accredited, and CS is not yet accredited. Proposed R-07 (Q-43): the ABET framework and 1:1 adoption are in the MVP; accreditation-organized calculation and reports move to the first post-MVP release.
- **Q-08 option.** The accepted recommendation left a choice between options (b) and (c). Option (b) is assumed pending confirmation (Q-41).

## 5. Changes Requiring Owner Approval

| Item | Question |
|---|---|
| R-01, R-03, R-04, R-05, R-06 (PD-024, PD-026 – PD-029) | Q-48 |
| R-02 precedence and interpretations (PD-025) | Q-42 |
| R-07 MVP accreditation scope (PD-030) | Q-43 |
| METH-15 group-graded rubrics (PD-031) | Q-46 |
| Q-08 option (b) | Q-41 |
| SA-01 specification amendment to §4.1 | Q-47, Q-48, plus the privacy determination |
| Specification amendment of §5.10 (component relationships), implied by D-023 | Recorded. The owner may wish to update `PROJECT_SPECIFICATION.md`; it has not been edited. |

## 6. Validation Performed

- All new numerical examples were recomputed in Python:
  - R-01: 4.2727 and 3.2500; shares 90.91% and 9.09%.
  - R-02: N = 28, T = 101, mean 3.6071.
  - R-03: total 199.5/53 = 3.7642; suppressed combined mean 39.5/13 = 3.0385.
  - R-04: 207/57 = 3.6316.
- Automated cross-reference checks: every Q-xx, issue ID and decision ID cited across the six documents resolves to a definition. The catalogue counts were recomputed from the table rows.
- No application code or tests exist. None were run or claimed.

## 7. Readiness

The revised Phase 1 documents are ready for follow-up review. The outstanding institutional determinations (privacy authority, OIE ratification, DSU IT) and owner follow-up questions Q-41 – Q-48 are tracked in `OPEN_QUESTIONS.md`.
