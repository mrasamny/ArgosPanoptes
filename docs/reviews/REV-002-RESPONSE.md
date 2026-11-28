# Development Response to REV-002 — Follow-Up Requirements Review

| Field | Value |
|---|---|
| Responds to | `docs/reviews/REV-002-REQUIREMENTS.md` (REV-002, 2026-11-27) |
| Response date | 2026-11-27 |
| Author | Claude Code (development agent) |
| Reviewed revision | `phase/requirements` at `e2bd1b7` |
| Revised documents | `REQUIREMENTS_REVIEW.md` v0.5 (new §13.3.2), `OPEN_QUESTIONS.md` v0.5, `REQUIREMENTS_PRIORITIZATION.md` v0.5, `DECISION_LOG.md`, `GLOSSARY.md`, `PROJECT_STATUS.md` |
| Original review report | Not modified |

## 1. Summary

The reviewer found six of the seven REV-001 findings resolved. The small-population finding (IR-P1-002-03) was partially resolved, with three new High findings. Each was evaluated on its merits, and **all three are accepted**. Each identifies a real case in which the approved rule cannot be enforced as written:

- a correction that brings a section below 5 students;
- raising *k*;
- establishing the student count for anonymous imports.

Each corrective action would amend part of the owner's approved decision D-069. The development agent therefore **has not changed the approved rule**. It has:

- written proposed rules, with synthetic examples and acceptance criteria (`REQUIREMENTS_REVIEW.md` §13.3.2; PD-033 – PD-035);
- raised owner questions Q-53 – Q-55;
- marked the affected approved items as "under revision" in every document.

The approved text remains in force until the owner decides.

## 2. Finding-by-Finding Response

### REV-002-01 — A correction below the privacy threshold retains earlier evidence (High)

**Classification: Accepted.**

**Rationale.** The finding is correct. D-069(e) keeps earlier versions and finalized snapshots after a correction shows the section has fewer than 5 students, so its scores remain stored. That conflicts with the determination that no data is retained when *k* < 5 (D-064).

The conflict is between two approved principles: the privacy determination and historical reproducibility (D-055, `CLAUDE.md`). Only the owner, with the Office of Assessment, can decide which yields.

There is also a gap the reviewer did not raise. Backups taken before a purge still hold the data, and with the approved 4-month RPO, backups are long-lived. Any purge rule must address them.

**Proposed corrective action (PD-033, Q-53).**

- **Option A (recommended):** purge all evidence versions and derived statistics for the section, and add a withheld record. After finalization, reissue affected snapshots without the section; this is a documented exception to D-055. Keep a non-identifying purge ledger and replay it after any backup restore.
- **Option B:** purge only when the section never met *k*; keep history when it fell below later.

**Synthetic example.** CSC 330 goes from 5 students to 4. PLO 2 moves from 177.5/45 = 3.94 to 160/40 = 4.00, and no CSC 330 data remains. This meets the reviewer's acceptance criterion: a correction from 5 to 4 has an explicit, testable storage and report outcome.

**Owner approval required:** yes. This is a privacy and reproducibility policy decision. The purge is a destructive database operation designed into the system (`CLAUDE.md`). The Office of Assessment must accept the backup lag.

### REV-002-02 — Raising *k* cannot be applied using the retained eligibility flag (High)

**Classification: Accepted.**

**Rationale.** The finding is correct. Storing only a "met *k*" flag (D-069(b)) and allowing *k* to be raised (D-069(c)) are incompatible. A flag cannot distinguish a 6-student section from a 12-student one, and the source files are discarded.

The development agent proposed both items in v0.4 and missed the interaction.

**Proposed corrective action (PD-034, Q-54).**

- Fix *k* at 5 in the application, with no Administrator setting. Any future change requires a new determination and an owner-approved, audited migration.
- Store the student count of each retained section. Every retained section has at least 5 students, and the count is a section attribute, not student-linked information.

The alternative is a setting that applies only to future imports. It is simpler but treats sections of the same size inconsistently.

**Synthetic example.** Sections of 6 and 12 students, with *k* raised from 5 to 10. With stored counts, a migration can select the 6-student section. Without them, it cannot. This meets the reviewer's acceptance criterion.

**Owner approval required:** yes. This reverses D-069(b) and (c).

### REV-002-03 — Anonymous frequency and manual imports cannot establish the student threshold (High)

**Classification: Accepted.**

**Rationale.** The finding is correct and important. Frequency files and manual entry contain observations, not students. §13.3.1 assumed a count "computed during import", which only student-row files support. Treating observations as students would retain prohibited data.

The response uses one fact the reviewer did not mention. Each student contributes at most one observation to each component, so the largest component N is a lower bound on the section's student count. It can prove that a section has 5 or more students, but never that it has fewer.

**Proposed corrective action (PD-035, Q-55; new requirement PRV-013).**

- Student-row imports count eligible rows in memory.
- Anonymous imports require the importer's audited declaration of the section's student count, or an administrative enrollment count where one exists (for example, from SCT-007).
- A declaration smaller than the largest component N is rejected as inconsistent.
- If no count can be established, the import is withheld (fail closed).
- A false declaration cannot be detected from anonymous data. This residual risk is documented; attestation and audit are the control.

**Synthetic example.** 30 observations from 4 students across 8 components, with a largest component N of 4:

- no declaration → withheld;
- a declaration of 3 → rejected;
- a declaration of 4 → withheld;
- a declaration of 6 → retained under attestation.

This meets the reviewer's acceptance criterion: the file cannot pass solely because of its 30 observations.

**Owner approval required:** yes. It defines how D-066 applies to anonymous imports, and it adds an attestation step to the MVP import workflow. The owner may want the Office of Assessment to confirm that attestation is acceptable.

## 3. Disposition of the Reviewer's Outstanding Questions

| Reviewer question | Disposition |
|---|---|
| How the non-retention rule applies to historical versions after a correction | Q-53 (owner + Office of Assessment), with recommendation A |
| How a raised *k* applies to existing evidence | Q-54, with a recommendation to fix *k* and store the count |
| How frequency-only imports establish section size | Q-55, with a recommendation to use an attestation or an enrollment count, failing closed |

## 4. Changes Requiring Owner Approval

All three corrective actions (PD-033 – PD-035) require the owner's decision. They are recorded as proposals only. Separately, the following were approved earlier but await authorization:

- applying the approved spec amendments (SA-02 to §4.1; the R-01 amendment to §5.10) to `PROJECT_SPECIFICATION.md`;
- starting SRS drafting.

## 5. Validation Performed

- The new examples were checked with exact rational arithmetic:
  - 177.5/45 = 3.9444, which rounds to 3.94;
  - 160/40 = 4.00;
  - normalized scores 8, 6, 10, 4 and 7 out of 10 give 4.0 + 3.0 + 5.0 + 2.0 + 3.5 = 17.5;
  - 4 × 7 + 2 = 30 observations with a largest component N of 4.
- All Q, D and PD identifiers resolve across `docs/`.
- The catalogue counts were recomputed: 230 entries (188 M, 18 D, 11 F, 10 X, 3 R).
- No application code or tests exist; none were run.

## 6. Readiness for Follow-Up Review

The response is ready for follow-up review of `REQUIREMENTS_REVIEW.md` §13.3.2 and the related entries. The findings cannot be closed until the owner answers Q-53 – Q-55, and Q-53 also needs the Office of Assessment's confirmation.

## 7. Owner Decisions After the Response (2026-11-27)

| Question | Owner answer (verbatim) | Decision | Effect |
|---|---|---|---|
| Q-53 | A | D-070 | Corrections below *k* purge all of a section's evidence versions. Affected finalized snapshots are reissued without the section (an exception to D-055). A purge ledger is replayed after any backup restore. |
| Q-54 | Accept | D-071 | *k* is fixed at 5, with no Administrator setting. Each retained section's student count is stored. |
| Q-55 | Accept | D-072 | Anonymous imports require an audited student-count declaration, or an enrollment count; failing closed. |

`REQUIREMENTS_REVIEW.md` §13.3.2 is now approved (v0.6) and supersedes §13.3.1 items 1 (count storage), 2 and 4. PD-033 – PD-035 are approved, and PRV-013 is approved.

**Remaining institutional action.** The Office of Assessment should confirm that backups may hold purged data until they expire (D-070, part A item 4). With the approved 4-month RPO, backup retention determines how long that lag lasts.

All three REV-002 findings are addressed by approved rules and are ready for the reviewer's verification.
