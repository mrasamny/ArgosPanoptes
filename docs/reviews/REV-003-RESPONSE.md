# Development Response to REV-003 — Follow-Up Requirements Review

| Field | Value |
|---|---|
| Responds to | `docs/reviews/REV-003-REQUIREMENTS.md` (REV-003, 2026-11-27) |
| Response date | 2026-11-27 |
| Author | Claude Code (development agent) |
| Reviewed revision | `phase/requirements` at `e2bd1b7`, plus the uncommitted v0.6 documentation |
| Revised documents | `REQUIREMENTS_REVIEW.md` v0.7 (new §13.3.2 part D), `OPEN_QUESTIONS.md` v0.7, `REQUIREMENTS_PRIORITIZATION.md` v0.7, `DECISION_LOG.md`, `GLOSSARY.md`, `PROJECT_STATUS.md` |
| Original review report | Not modified |

## 1. Summary

The reviewer found REV-002-02 resolved, REV-002-01 partially resolved pending the Office of Assessment's acceptance of the backup lag, and REV-002-03 partially resolved because of one new High finding. **That finding is accepted.**

The corrective action would amend the owner's approved decision D-072. The development agent therefore **has not changed the approved rule**. It has written a proposal (PD-036, `REQUIREMENTS_REVIEW.md` §13.3.2 part D) and raised owner question Q-56.

## 2. Finding-by-Finding Response

### REV-003-01 — Administrative enrollment counts may include ineligible students (High)

**Classification: Accepted.**

**Rationale.** The finding is correct, and the gap is wider than the reviewer states:

- The "administrative enrollment count" in D-072 has no defined source, timing, scope or eligibility filter. Enrollment lists commonly include students who later withdrew, so evidence from a section with 4 eligible students could be retained, as the reviewer shows.
- No requirement anywhere defines such a count. SCT-007, cited as an example, imports courses, sections and instructor assignments, not enrollment figures.
- The rule text is internally inconsistent: the count is "used instead" of the declaration, yet "the declaration is checked against it".

The development agent introduced this path in PD-035 without defining it.

**Proposed corrective action (PD-036, Q-56).**

- **Recommended: remove the administrative-count path.** For anonymous imports, retention eligibility comes only from the importer's audited declaration of **eligible** students. The form states the D-069(a) definition: students enrolled at grading, excluding identified withdrawn students and the Canvas Test Student, totalled across a section group. No enrollment figure from another source can establish eligibility. All other checks are unchanged: rejection below the largest component N, withholding below 5, and failing closed when no declaration is given.
  - *Why:* it is the simplest rule that is fully defined. The importer is the person closest to the final roster. It adds no data source or data-entry task.
- **Alternative: define the administrative path fully.** It would be an Administrator-entered eligible-student count per section:
  - source: the end-of-term roster, excluding withdrawals;
  - timing: effective at the grading deadline;
  - section groups: the total across the group's sections;
  - control: an audited attestation.

  This adds work and a second attestor further from the data, and it does not remove the residual risk.

**Synthetic example (meets the reviewer's acceptance criterion).** CSC 350-01 lists 6 enrollments; 2 withdrew, leaving 4 eligible. An anonymous file has a largest component N of 4.

- The enrollment figure of 6 with no declaration → withheld; the 6 is never used.
- A declaration of 4 → withheld.
- A false declaration of 6 → retained under audited attestation. This is the residual risk already documented in part C item 4.

**Owner approval required:** yes. It amends D-072.

## 3. Disposition of the Reviewer's Outstanding Items

| Item | Disposition |
|---|---|
| REV-002-01: Office of Assessment acceptance of the backup lag (D-070) | An institutional action already tracked in `PROJECT_STATUS.md`. The owner must obtain it; the development agent cannot. |
| REV-002-03: the administrative-count path | Addressed by PD-036, pending Q-56 |
| OIE ratification and the other institutional actions | Unchanged; tracked in `PROJECT_STATUS.md` |

## 4. Changes Requiring Owner Approval

- PD-036 (Q-56).
- Still pending from earlier responses:
  - applying the approved spec amendments (SA-02 to §4.1; the R-01 amendment to §5.10) to `PROJECT_SPECIFICATION.md`;
  - starting SRS drafting.

## 5. Validation Performed

- The example was checked against the stated rule: largest component N 4 ≤ declared 4 < 5, so the evidence is withheld.
- All Q, D and PD identifiers resolve across `docs/`.
- No application code or tests exist; none were run.

## 6. Readiness for Follow-Up Review

The response is ready for follow-up review of `REQUIREMENTS_REVIEW.md` §13.3.2 part D. The finding can be closed once the owner answers Q-56. REV-002-01 can be closed once the Office of Assessment accepts the backup lag.

## 7. Owner Decision After the Response (2026-11-27)

| Question | Owner answer (verbatim) | Decision | Effect |
|---|---|---|---|
| Q-56 | Accept | D-073 | The administrative-count path is removed. For anonymous imports, retention eligibility comes only from the importer's audited declaration of eligible students, with the definition shown on the form. |

`REQUIREMENTS_REVIEW.md` §13.3.2 part D is approved (v0.8). PD-036 is approved, and PRV-013 is rewritten. REV-003-01 is addressed by an approved rule and is ready for the reviewer's verification.

REV-002-01 remains open only for the Office of Assessment's acceptance of the backup lag (D-070).
