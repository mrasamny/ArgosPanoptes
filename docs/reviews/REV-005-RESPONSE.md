# Development Response to REV-005 — SRS Review (SRS-001)

| Field | Value |
|---|---|
| Responds to | `docs/reviews/REV-005-SRS.md` (review ID SRS-001, 2026-11-28) |
| Response date | 2026-11-28 |
| Author | Claude Code (development agent) |
| Reviewed revision | `phase/requirements` at `2a3ec1b`, plus the uncommitted SRS v0.1 and traceability matrix |
| Revised documents | `SRS.md` v0.2, `TRACEABILITY_MATRIX.md` v0.2, `REQUIREMENTS_PRIORITIZATION.md` v0.10, `OPEN_QUESTIONS.md` v0.9, `DECISION_LOG.md`, `PROJECT_STATUS.md` |
| Original review report | Not modified |

## 1. Summary

The reviewer reported 1 High and 5 Medium findings. Each finding was evaluated on its own merits:

| Finding | Classification | Owner approval needed |
|---|---|---|
| SRS-001-01 Import preview exposes small-section data | Accepted | No: applies the approved PRV-011 |
| SRS-001-02 Shared-course finalization authority | Accepted | **Yes: Q-57 (PD-037)** |
| SRS-001-03 Bulk import coverage | Accepted | No: clarifies wording from the approved source (MIS-05) |
| SRS-001-04 Authentication coverage | Partially accepted | No: aligns with the approved R-05 |
| SRS-001-05 Configurable thresholds | Accepted | **Yes, for the configuration level: Q-58 (PD-038)** |
| SRS-001-06 Requirement-level traceability | Accepted | No |

Correcting SRS-001-06 required mapping every MVP requirement to specific acceptance criteria. That exposed **further gaps the reviewer did not list**: 20 MVP requirements were listed under a story but were untested or only partly tested. All of them are now covered, and one AC-29.2 scope error was corrected. Details are in §3.

## 2. Finding-by-Finding Response

### SRS-001-01 — The import preview could show small-section scores (High)

**Classification: Accepted.**

**Rationale.** The finding is correct. AC-13.4 showed distributions unconditionally, which conflicts with the approved rule in PRV-011: the preview "states that a section will be withheld, without showing scores". Anonymous imports have the same exposure, which the reviewer did not mention. Before a valid declaration is accepted, eligibility is unknown, so under fail-closed handling nothing should be shown.

**Correction (SRS v0.2).**

- **AC-13.4 is now conditional.**
  - With at least 5 eligible students, the preview shows per-component N, exclusions and the distribution.
  - Below 5, it states only that the evidence will be withheld and names the instruments. It shows no score, distribution, statistic, N, exclusion count or student count.
  - Each section of a combined shell is evaluated separately.
- **New AC-14.7.** An anonymous import shows no computed distribution, N or statistic until a declaration of at least 5 eligible students, not below the largest component N, has been accepted.

**Verification.** Previews for CSC 499-01 (1 student) and for an anonymous import with no declaration, or a declaration of 4, show only the withheld statement.

### SRS-001-02 — Finalization authority for shared courses (Medium)

**Classification: Accepted.**

**Rationale.** The finding is correct, and it reaches further than the reviewer states:

- D-036 assigns finalization to "the owning-program Director". The catalogue, however, gives a course an owning **unit**, a department or college (CRS-001, ORG-001), not a program.
- The same undefined phrase, "course-owning program", also determines who is a **full-detail viewer** (D-035, BR-R09). That is a privacy-relevant definition.
- D-036 does not say who finalizes when no eligible Director can act.

Resolving this is a workflow-authority policy decision, so the development agent **has not changed the approved rule**. It has written a proposal (PD-037) and raised owner question Q-57.

**Proposed corrective action (PD-037, Q-57).**

- **Recommended, A:** each course records one **responsible program**, chosen by an Administrator from the programs whose curricula include it.
  - Directors with manage scope over that program, directly or through its department or college, finalize and reopen the course's sections. They are also its full-detail viewers.
  - If no eligible Director can act (the role is vacant, or every eligible Director submitted the assessment), an Administrator finalizes.
  - Administrators may reopen, as D-036 already allows.
- **Alternative, B:** authority derives from the course's owning unit (Directors with manage scope over that department or college). It needs no new course attribute. However, a Director whose scope is only the CS program could not finalize unless also given department scope.

**Synthetic scenario (meets the reviewer's verification request).** It is in `OPEN_QUESTIONS.md` Q-57 and in AC-27.8, which is marked *pending Q-57*. CSC 201 is owned by the Department of Computing and is in the CS and Mathematics curricula:

- Under A, a CS Director finalizes and a Mathematics Director cannot.
- If the only CS Director self-submitted, an Administrator finalizes.

**Owner approval required:** yes. AC-27.8, BR-R15 and BR-R09 are final once Q-57 is answered.

### SRS-001-03 — Bulk import coverage (Medium)

**Classification: Accepted.**

**Rationale.** The finding is correct. AC-11.2 tested only sections, and nothing tested bulk course creation. The meaning of "assignments" can be settled from the approved record, so no owner question is needed:

- The source of SCT-007 is MIS-05, which reads "CSV bulk import of courses, sections and **instructor** assignments".
- `REQUIREMENTS_REVIEW.md` §13.3.2 part D says the same.

**Correction.**

- **Catalogue.** SCT-007 now reads "instructor assignments", with an editorial note in `REQUIREMENTS_PRIORITIZATION.md` v0.10. The meaning is unchanged.
- **AC-11.2 is revised.** Section rows carry the course, term, section number, an optional CRN and Canvas ID, and instructors identified by existing account. Each invalid row is reported with its reason:
  - an unknown course or term;
  - a duplicate section, whether existing or repeated in the file;
  - an instructor with no account.

  The import creates no accounts, because bulk user provisioning (USR-009) is post-MVP.
- **New AC-11.8, course CSV.** Duplicates (an existing or repeated subject and number) are reported and change nothing. Rows with an unknown owning unit or term, or a missing required field, are reported with the reason.
- **New AC-11.9.** A bulk import is available only to users who may create the same entities individually, and each import is audited with its counts.

### SRS-001-04 — Authentication coverage (Medium)

**Classification: Partially accepted.**

**Rationale.**

- **Per-user controls: accepted.** Neither per-user local disablement nor per-user OIDC disablement had a criterion.
- **Global OIDC disablement: not accepted as a gap.** The approved rule R-05 item 7 (`REQUIREMENTS_REVIEW.md` §13.6, approved by D-065) defines global disablement **for local login only**: "local login can be disabled entirely once OIDC is established, keeping one documented break-glass Administrator account". USR-013's wording ("per user and globally") was looser than the approved rule. That looseness is a defect in the catalogue wording, not a missing test. Adding global OIDC disablement would expand the approved scope. The owner may still request it.

**Correction.**

- **Catalogue.** USR-013 is aligned with R-05 item 7 (editorial; v0.10).
- **New AC-02.9 and AC-02.10.** Per-user disablement of local and of OIDC login. The other method keeps working, and only sessions established through the disabled method end. This reads R-05 item 8, "session invalidation on … method disablement", as applying to sessions created by that method. Deactivation still ends all sessions (AC-01.4).
- **AC-02.7** now states that global disablement applies to local login only.
- **New AC-02.11.** Administrator linking and unlinking of external identities. This was found while mapping USR-011.

### SRS-001-05 — Configurable thresholds (Medium)

**Classification: Accepted.**

**Rationale.** The finding is correct. CAL-020 and the approved AMB-05 recommendation call for configurable thresholds, but BR-R12 stated fixed values. The same applies to CAL-023 and BR-R13 (instrument 50%, course 60%), which the reviewer did not list. The specification (§5.14.12) requires such thresholds to be "configurable and approved".

**Correction.**

- **BR-R12 and BR-R13** now state the values as configurable defaults that never affect official attainment.
- **AC-24.2** uses the configured low-N threshold.
- **New AC-24.4.** With the difference threshold at 1.10 and the low-N threshold at 40, the 1.02 difference is not flagged, the capstone CLO (N 30) is marked low-N, and official attainment stays 4.27.
- **New AC-25.5.** With the instrument-share threshold at 95%, the 90.9% share is not flagged.

**Owner approval required, for one point only.** The approved decisions do not say at what level the thresholds are configured. The SRS assumes institution-wide Administrator settings, audited, recorded with each result and kept in finalized snapshots (AS-09, PD-038). This is raised as Q-58, with a recommendation to accept.

### SRS-001-06 — Requirement-level traceability (Medium)

**Classification: Accepted.**

**Rationale.** The finding is correct. The v0.1 matrix counted a requirement as covered if any story listed it. That count, 187 of 187, overstated coverage.

**Correction.**

- **New SRS Appendix A** maps each of the 187 MVP requirements to the specific acceptance criteria that verify it. It explicitly states any part outside the MVP or completed in a later phase: 14 requirements, such as TRM-005's academic years, IMP-005's Phase 3 file pairs and RPT-010's dashboards.
- **The matrix (v0.2) is generated from Appendix A.** A requirement counts as covered only if it has at least one existing AC or a §5 verification. The generator also checks that every cited AC exists.
- **Additional gaps found and closed.** Beyond those the reviewer named, 20 MVP requirements had no criterion that tested them, or had criteria that tested only part of them:

| Requirement | New criterion |
|---|---|
| USR-001 (modify users) | AC-01.6 |
| USR-003 (department scope) | AC-03.5 |
| USR-011 (Administrator linking) | AC-02.11 |
| ORG-001 (units and hierarchy) | AC-04.4 |
| CRS-006 (minimal curriculum data) | AC-06.4 |
| PLO-001 (create PLOs) | AC-07.4 |
| STA-007 (target precedence) | AC-07.5 |
| CLO-001, CLO-002 | AC-08.3, AC-08.4 |
| ACR-002 (many-to-many framework mapping) | AC-09.4 |
| MAP-003 (curriculum map views) | AC-10.5 |
| SCT-002 (individual section creation) | AC-11.7 |
| INS-001 (instrument attributes) | AC-12.5 |
| IMP-005 (partial; completed in Phase 3) | AC-13.9 |
| IMP-008 (adapter equivalence) | AC-13.10 |
| PRV-005 (transient storage disposal) | AC-13.11 |
| IMP-002 (manual entry) | AC-14.6 |
| STA-002 (half-up rounding) | AC-26.6 |
| RPT-003, RPT-004 (section and course reports) | AC-29.5 |

- **Scope error corrected.** AC-29.2 listed unit, instructor and instrument-type filters in the MVP, beyond the catalogued partial scope of RPT-002. It now matches the catalogue.

**Result.** 187 of 187 MVP requirements now trace to specific acceptance criteria or a §5 verification. There are 177 acceptance criteria (150 in v0.1).

## 3. Disposition of the Reviewer's Outstanding Questions

| Reviewer question | Disposition |
|---|---|
| Which Director controls a shared course when its owning unit is not a program | Q-57 (PD-037), with recommendation A |
| Whether "assignments" in SCT-007 means instructor assignments | Yes: settled from MIS-05, its approved source. Catalogue wording clarified (§2, SRS-001-03). |
| OIE ratification and the other institutional actions | Unchanged; tracked in `PROJECT_STATUS.md` |

## 4. Interpretations Introduced

These interpretations are stated in the SRS. They are not new policy, but the owner or reviewer may wish to confirm them:

- **Disabling a login method** ends only the sessions created through that method (AC-02.9, AC-02.10).
- **Target precedence** resolves each of the three target measures separately (AC-07.5).
- **Instructors in a bulk section import** must already have accounts (AC-11.2). This follows from USR-009 being post-MVP.
- **The temporary-upload maximum age** is set in Phase 4 (AC-13.11).

## 5. Changes Requiring Owner Approval

- **Q-57 (PD-037):** shared-course finalization authority and full-detail viewers.
- **Q-58 (PD-038):** the configuration level of the thresholds.
- **Editorial catalogue clarifications** to SCT-007 and USR-013. They do not change meaning, but the owner may reject them.
- **SRS approval,** after follow-up review.

## 6. Validation Performed

- **Generator checks.** The traceability generator was re-run in check mode:
  - 230 catalogue rows and 35 stories;
  - 0 MVP requirements without coverage;
  - 0 cited ACs that do not exist;
  - 0 §5 references without a §5 entry.

  Three ACs are cited by no requirement (AC-09.3, AC-19.2, AC-33.4). They are scope statements by design.
- **New example arithmetic,** checked with exact rationals:
  - 1.02 < 1.10, so not flagged;
  - CLO N 30 < 40, so low-N;
  - 300/330 = 90.9% < 95%;
  - half-up of exact 3.125 → 3.13 and of exact 3.135 → 3.14. In binary floating point, 3.135 is held as 3.13499…, so the test distinguishes exact from binary rounding.
- **Cross-references.** All Q, D, PD, AC and requirement identifiers cited in the SRS resolve.
- No application code or tests exist; none were run.

## 7. Readiness for Follow-Up Review

The response is ready for follow-up review of SRS v0.2, especially §3 (BR-R12, BR-R13, BR-R15), US-02, US-11, US-13, US-14, US-24, US-25, US-27, US-29 and Appendix A. SRS-001-02 and the configuration-level part of SRS-001-05 can be closed once the owner answers Q-57 and Q-58.

## 8. Owner Decision After the Response (2026-11-28)

| Question | Owner answer (verbatim) | Decision | Effect |
|---|---|---|---|
| Q-57 | Accept Option A | D-076 | Each course has one Administrator-assigned **responsible program**. Its Directors (manage scope, directly or through the department or college) finalize and reopen the course's sections and are its full-detail viewers. An Administrator finalizes when no eligible Director can act. |

PD-037 is approved. D-035 and D-036 are annotated. The answer was applied to:

- SRS BR-R09, BR-R15, AC-06.1, AC-11.8, AC-27.4 and AC-27.8 (no longer marked pending);
- catalogue CRS-001 (new course attribute) and WKF-007;
- the glossary (new term "responsible program"; "full-detail viewer" updated).

SRS-001-02 is addressed by an approved rule and is ready for the reviewer's verification. 

## 9. Owner Decision on Q-58 (2026-11-28)

| Question | Owner answer (verbatim) | Decision | Effect |
|---|---|---|---|
| Q-58 | Accept | D-077 | The diagnostic-difference, low-N, instrument-share and course-share thresholds are institution-wide settings maintained by Administrators. Changes are audited, each result records the values it used, and finalized snapshots keep theirs. |

PD-038 is approved. AS-09 is confirmed, and BR-R12, BR-R13, CAL-020 and CAL-023 cite D-077. SRS-001-05 is fully addressed.

All six REV-005 findings are now addressed by approved rules or corrections. No owner questions remain open. SRS v0.2 and matrix v0.2 are ready for follow-up review.

