# Project Status — Academic Program Assessment System

| Field | Value |
|---|---|
| Last updated | 2026-11-27 |
| Current phase | **Phase 1 — Requirements Analysis** (all owner questions answered) |
| Phase status | All owner questions (Q-01 – Q-52) answered. Institutional actions outstanding. Ready for follow-up review and for SRS drafting once authorized. |
| Branch | `phase/requirements` (v0.2 – v0.4 changes uncommitted; no commit has been authorized) |
| Next checkpoint | Follow-up review → owner authorization to draft the SRS → SRS review → Phase 1 approval |

## Phase Overview

Phase numbering follows `CLAUDE.md` (D-054).

| Phase | Name | Status |
|---|---|---|
| P1 | Requirements analysis | **In progress.** Review v0.4 delivered. SRS not started. |
| P2 | Assessment methodology design | Not started. Blocked on P1 approval and OIE ratification (D-018). The methodology questions (Q-41, Q-42, Q-46) are answered. |
| P3 | External integration feasibility | Not started. Constraint known: LTI 1.3 only (D-045). The sandbox request to DSU IT is pending. |
| P4 | System architecture | Not started. Hosting, operations, RPO/RTO and sizing are known (D-043, D-062). Stack preferences are known (D-044). |
| P5 | Database design | Not started |
| P6 | User interface and workflow design | Not started |
| P7 | Implementation planning | Not started |
| P8 | Incremental implementation | Not started. No production code is authorized. |
| P9 | Testing, deployment and documentation | Not started |

## Work Completed

### 2026-11-27 — Small-population rule (v0.4)

- The owner's answers to Q-49 – Q-51 are recorded as D-066 – D-068:
  - *k* counts **students per section**: a section with fewer than 5 students retains no evidence, and a section with 5 or more retains all of it, even datasets with fewer than 5 observations;
  - a record of withheld evidence is kept, with no counts or scores;
  - the determination was made by the Office of Assessment.
- Review §13.3.1 was rewritten, with a revised SA-02 and a new worked example: PLO 2 = 206/56 = 3.68, with one section withheld. R-03's display suppression is active again for retained datasets with fewer than 5 observations.
- PRV-012 (withheld-evidence record) moved into the MVP. The catalogue now has 229 entries (187 M, 18 D, 11 F, 10 X, 3 R).
- Follow-up question Q-52 asked the owner to confirm the details that follow from these answers. The owner accepted them as written (D-069), including the spec amendment wording SA-02. SA-02 has **not** been applied to `PROJECT_SPECIFICATION.md`; that edit awaits the owner's authorization.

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
| `docs/requirements/REQUIREMENTS_REVIEW.md` | v0.4. §13.3.1 applies the small-population rule. |
| `docs/requirements/OPEN_QUESTIONS.md` | v0.4. Q-01 – Q-52 answered. |
| `docs/requirements/REQUIREMENTS_PRIORITIZATION.md` | v0.4. IDs remain provisional until the SRS. |
| `docs/DECISION_LOG.md` | D-001 – D-069 recorded; PD-032 approved as amended |
| `docs/GLOSSARY.md` | v0.4 |
| `docs/reviews/REV-001-RESPONSE.md` | Development response to REV-001 (unchanged since the response) |
| SRS | **Not started.** No owner questions block it; it awaits authorization. |

## Outstanding Items

### Owner decisions

| Question | Topic | Needed before |
|---|---|---|
| — | None open. Pending owner authorizations: apply the approved spec amendments (SA-02 to §4.1; the R-01 amendment to §5.10) to `PROJECT_SPECIFICATION.md`, and start SRS drafting. | — |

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

1. **Owner:** authorize SRS drafting and the spec amendments. Continue the institutional actions listed above.
2. **Codex:** follow-up review of the v0.3 documents against REV-001.
3. **Claude Code (after authorization):** draft the SRS with user stories, acceptance criteria and a traceability matrix.

## Change History

| Date | Change |
|---|---|
| 2026-11-24 | Initial status document created at the conclusion of the Phase 1 requirements review |
| 2026-11-27 | Updated after applying the owner's answers and responding to REV-001 |
| 2026-11-27 | Updated after applying the owner's answers to Q-41 – Q-48, including the privacy determination |
| 2026-11-27 | Updated after applying the owner's answers to Q-49 – Q-52 |
