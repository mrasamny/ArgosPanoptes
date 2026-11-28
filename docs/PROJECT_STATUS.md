# Project Status — Academic Program Assessment System

| Field | Value |
|---|---|
| Last updated | 2026-11-27 |
| Current phase | **Phase 1 — Requirements Analysis** (requirements analysis **approved**, D-075; SRS drafting authorized) |
| Phase status | The requirements analysis was approved by the owner on the reviewer's recommendation (D-075). The approved spec amendments are applied. The SRS is being drafted; Phase 1 completes when it is approved. |
| Branch | `phase/requirements` (the approved requirements analysis is committed, with the owner's authorization) |
| Next checkpoint | SRS draft → independent review → owner approval → Phase 1 complete |

## Phase Overview

Phase numbering follows `CLAUDE.md` (D-054).

| Phase | Name | Status |
|---|---|---|
| P1 | Requirements analysis | **In progress.** Requirements analysis (v0.9) approved (D-075). SRS drafting in progress. |
| P2 | Assessment methodology design | Not started. Blocked on P1 approval and OIE ratification (D-018). The methodology questions (Q-41, Q-42, Q-46) are answered. |
| P3 | External integration feasibility | Not started. Constraint known: LTI 1.3 only (D-045). The sandbox request to DSU IT is pending. |
| P4 | System architecture | Not started. Hosting, operations, RPO/RTO and sizing are known (D-043, D-062). Stack preferences are known (D-044). |
| P5 | Database design | Not started |
| P6 | User interface and workflow design | Not started |
| P7 | Implementation planning | Not started |
| P8 | Incremental implementation | Not started. No production code is authorized. |
| P9 | Testing, deployment and documentation | Not started |

## Work Completed

### 2026-11-27 — Requirements analysis approved

- The owner approved the requirements analysis (D-075).
- The approved spec amendments were applied to `PROJECT_SPECIFICATION.md`:
  - SA-02, the small-population rule, in §4.1;
  - the R-01 component-level and exclusive-selection rule, in §5.10, with the replaced text struck through.
- With the owner's authorization, the work was committed on `phase/requirements`.

### 2026-11-27 — Independent reviewer recommends approval

- The owner reports that the independent reviewer (Codex) has recommended approval of the reviewed requirements analysis after verifying the REV-004 correction. No separate review report was added to `docs/reviews/`.
- Approval itself is the owner's decision (`CLAUDE.md`), and it has not yet been recorded.

### 2026-11-27 — Office of Assessment backup determination

- The Office of Assessment confirmed, via the owner, that backups may hold deleted small-section data until they expire. It is recorded as D-074, and D-070 is now unconditional. This was the last open condition on REV-002-01.

### 2026-11-27 — Response to follow-up review REV-004 (v0.9)

- Finding REV-004-01 (Medium) was accepted and corrected (`docs/reviews/REV-004-RESPONSE.md`). PRV-011 and §13.3.1 still described keeping earlier evidence after a correction below *k*, contrary to D-070.
- PRV-011 now states the purge and snapshot-reissue rule. The superseded §13.3.1 items 1, 2 and 4 and criteria (e) and (f) are struck through, with the D-070 and D-071 rules stated inline. Two further stale D-071 items found during the check were corrected in the same way.
- No decision changed; no owner approval was needed.

### 2026-11-27 — Response to follow-up review REV-003 (v0.7)

- Finding REV-003-01 was accepted (`docs/reviews/REV-003-RESPONSE.md`). The "administrative enrollment count" path for anonymous imports in D-072 is undefined: it has no source or timing, and it does not exclude withdrawn students or the Test Student. It could retain evidence from a section with only 4 eligible students.
- Proposal PD-036 (review §13.3.2 part D) removes the path. Anonymous imports would rely only on the importer's audited declaration of eligible students, with the definition shown on the form. A synthetic example and acceptance criteria are included.
- Owner question Q-56 was added, and the owner accepted it (D-073). The administrative-count path is removed, and PRV-013 is rewritten accordingly.

### 2026-11-27 — Response to follow-up review REV-002 (v0.5)

- All three findings were accepted (`docs/reviews/REV-002-RESPONSE.md`). Each shows that part of the approved small-population rule (D-069) cannot be enforced as written:
  - REV-002-01: a correction that brings a section below 5 students leaves earlier evidence stored;
  - REV-002-02: *k* cannot be raised using only a stored "met *k*" flag;
  - REV-002-03: anonymous frequency and manual imports contain no student count.
- Proposals PD-033 – PD-035 are in review §13.3.2, with synthetic examples and acceptance criteria:
  - purge, with a purge ledger for backups;
  - fix *k* at 5 and store the section's student count;
  - an audited student-count declaration for anonymous imports, failing closed.
- Owner questions Q-53 – Q-55 were added. A new proposed requirement, PRV-013, brings the catalogue to 230 entries (188 M, 18 D, 11 F, 10 X, 3 R).
- The owner then approved all three (Q-53: Option A; Q-54 and Q-55: accepted), recorded as D-070 – D-072. §13.3.2 is approved and supersedes §13.3.1 items 1 (count storage), 2 and 4. D-055 now notes the privacy-purge exception.

### 2026-11-27 — Small-population rule (v0.4)

- The owner's answers to Q-49 – Q-51 are recorded as D-066 – D-068:
  - *k* counts **students per section**: a section with fewer than 5 students retains no evidence, and a section with 5 or more retains all of it, even datasets with fewer than 5 observations;
  - a record of withheld evidence is kept, with no counts or scores;
  - the determination was made by the Office of Assessment.
- Review §13.3.1 was rewritten, with a revised SA-02 and a new worked example: PLO 2 = 206/56 = 3.68, with one section withheld. R-03's display suppression is active again for retained datasets with fewer than 5 observations.
- PRV-012 (withheld-evidence record) moved into the MVP. The catalogue now has 229 entries (187 M, 18 D, 11 F, 10 X, 3 R).
- Follow-up question Q-52 asked the owner to confirm the details that follow from these answers. The owner accepted them as written (D-069), including the spec amendment wording SA-02. SA-02 was later applied to `PROJECT_SPECIFICATION.md` §4.1 (D-075).

### 2026-11-27 — Owner answers to the follow-up questions (v0.3)

- The owner's answers to Q-41 – Q-48 are recorded verbatim and as decisions D-058 – D-065:
  - nonzero-minimum rubrics use min–max normalization (D-058);
  - the exceptional-data precedence R-02 is approved (D-059);
  - the CS pilot's MVP scope R-07 is approved (D-060);
  - about 50 CS sections per term, so CSV bulk section import is in the MVP (D-061);
  - the owner operates and supports the system; RPO 4 months; RTO 1 week; about 20 users and 60 sections per term (D-062);
  - group-graded rubrics count per student, flagged and disclosed (D-063);
  - **privacy determination:** no data is retained when *k* < 5 (D-064);
  - R-01, R-03, R-04, R-05 and R-06 are approved (D-065).
- The privacy determination supersedes the "store all evidence" part of D-019 and withdraws the proposed spec amendment SA-01. The proposed application (PD-032, review §13.3.1) includes a replacement amendment, SA-02, and a revised worked example (PLO 2 = 196/52 = 3.77).
- New follow-up questions Q-49 – Q-51 on applying the determination.
- The catalogue was revised: 229 entries (186 M, 19 D, 11 F, 10 X, 3 R). PRV-011 (non-retention below *k*) and PRV-012 (record of withheld datasets, pending Q-50) were added.
- The glossary was updated; the markers on approved terms were removed.

### 2026-11-27 — Response to independent review REV-001 (IR-P1-002)

All seven findings were accepted and addressed (`docs/reviews/REV-001-RESPONSE.md`). The owner's answers to Q-01 – Q-40 were recorded as D-018 – D-057. Rules R-01 – R-07 and issue METH-15 were proposed, with follow-up questions Q-41 – Q-48.

### 2026-11-24 — Initial requirements review

The initial review, 40 open questions, the preliminary catalogue, the decision log and the glossary (v0.1).

## Deliverables

| Document | Status |
|---|---|
| `docs/requirements/REQUIREMENTS_REVIEW.md` | v0.9. The small-population rule is §13.3.1 as amended by §13.3.2 (parts A – D). |
| `docs/requirements/OPEN_QUESTIONS.md` | v0.8. Q-01 – Q-56 answered. |
| `docs/requirements/REQUIREMENTS_PRIORITIZATION.md` | v0.9. IDs remain provisional until the SRS. |
| `docs/DECISION_LOG.md` | D-001 – D-074 recorded; no proposals pending except PD-023 simplifications (P4/P5) |
| `docs/GLOSSARY.md` | v0.4 |
| `docs/reviews/REV-001-RESPONSE.md` | Development response to REV-001 |
| `docs/reviews/REV-002-RESPONSE.md` | Development response to REV-002, with the owner's decisions (§7) |
| `docs/reviews/REV-003-RESPONSE.md` | Development response to REV-003, with the owner's decision (§7) |
| `docs/reviews/REV-004-RESPONSE.md` | New. Development response to REV-004. |
| SRS | **Not started.** No owner questions block it; it awaits authorization. |

## Outstanding Items

### Owner decisions

| Question | Topic | Needed before |
|---|---|---|
| — | None open | — |

### Institutional actions (owner to initiate)

- OIE ratification of the methodology and policy decisions (D-018).
- DSU IT: a Canvas sandbox with fabricated students, and confirmation of the LTI 1.3 registration (D-045).
- Academic Affairs: a faculty-evaluation policy check on section-level visibility (D-035).
- Records management: confirmation of retention periods (D-050).

## Risks (Summary)

| Risk | Level | Reference |
|---|---|---|
| Loss of evidence from sections with fewer than 5 students (independent studies, small capstones) may bias PLO results | Medium | CON-01, D-064, §13.3.1 |
| Retained datasets with fewer than 5 observations (for example, 4 of 10 students) are visible to full-detail viewers; R-03 suppresses them for others | Medium | §13.3.1, R-03 |
| An RPO of 4 months can lose up to a term of imports; recovery depends on re-importing source files that may no longer exist | High | D-062, NFR-ARC-005 |
| One person operates and supports the system | Medium | D-062, NFR-OPS-001 |
| Official attainment sensitive to the instrument selection mode (Total versus Items), mitigated only by disclosure | High | METH-01, R-01 |
| Group-graded rubric evidence counted per team member | Medium | METH-15, D-063 |
| LTI 1.3 may not expose question-level or rubric data, leaving file import as the only path | High | TD-01, D-045 |
| Methodology decisions awaiting OIE ratification | High | D-018 |
| Identifiable data leaking through transient processing channels | High | SEC-02, PRV-011 |
| Local password accounts increase the credential-security burden | Medium | R-05 |

## Recommended Next Steps

1. **Claude Code:** draft the SRS with user stories, acceptance criteria and a traceability matrix (authorized, D-075).
2. **Codex:** review the SRS.
3. **Owner:** approve the SRS, completing Phase 1. Continue the institutional actions listed above.

## Change History

| Date | Change |
|---|---|
| 2026-11-24 | Initial status document created at the conclusion of the Phase 1 requirements review |
| 2026-11-27 | Updated after applying the owner's answers and responding to REV-001 |
| 2026-11-27 | Updated after applying the owner's answers to Q-41 – Q-48, including the privacy determination |
| 2026-11-27 | Updated after applying the owner's answers to Q-49 – Q-52 |
| 2026-11-27 | Updated after responding to review REV-002 and applying the owner's answers to Q-53 – Q-55 |
| 2026-11-27 | Updated after responding to review REV-003 and applying the owner's answer to Q-56 |
| 2026-11-27 | Updated after responding to review REV-004 |
| 2026-11-27 | Office of Assessment backup determination recorded (D-074) |
| 2026-11-27 | Independent reviewer's approval recommendation recorded |
| 2026-11-27 | Requirements analysis approved (D-075); spec amendments applied; work committed |
