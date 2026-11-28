# Project Status — Academic Program Assessment System

| Field | Value |
|---|---|
| Last updated | 2026-11-28 |
| Current phase | **Phase 1 — Requirements Analysis** — **complete** (requirements analysis approved, D-075; SRS v1.0 approved, D-080) |
| Phase status | **Phase 1 is complete.** The owner approved the requirements analysis (D-075) and the SRS v1.0 (D-080) on 2026-11-28, after independent reviews REV-005 – REV-007 were addressed. The owner approved v0.4's content without a further follow-up review. No owner questions are open. Phase 2 requires the owner's explicit authorization. |
| Branch | `phase/requirements`. The requirements analysis (`2a3ec1b`) and the approved SRS are committed. Not merged or pushed. |
| Next checkpoint | Owner authorization to begin Phase 2 (assessment methodology design) |

## Phase Overview

Phase numbering follows `CLAUDE.md` (D-054).

| Phase | Name | Status |
|---|---|---|
| P1 | Requirements analysis | **In progress.** Requirements analysis (v0.9) approved (D-075). **Complete.** Requirements analysis approved (D-075); SRS v1.0 approved (D-080). |
| P2 | Assessment methodology design | Not started. Awaiting the owner's authorization. OIE ratification (D-018) remains pending. The methodology questions (Q-41, Q-42, Q-46) are answered. |
| P3 | External integration feasibility | Not started. Constraint known: LTI 1.3 only (D-045). The sandbox request to DSU IT is pending. |
| P4 | System architecture | Not started. Hosting, operations, RPO/RTO and sizing are known (D-043, D-062). Stack preferences are known (D-044). |
| P5 | Database design | Not started |
| P6 | User interface and workflow design | Not started |
| P7 | Implementation planning | Not started |
| P8 | Incremental implementation | Not started. No production code is authorized. |
| P9 | Testing, deployment and documentation | Not started |

## Work Completed

### 2026-11-28 — SRS approved; Phase 1 complete

- The owner approved the SRS (D-080). `SRS.md` is v1.0 (the v0.4 content), and `TRACEABILITY_MATRIX.md` v1.0 was regenerated: 187 of 187 MVP requirements covered by 182 acceptance criteria.
- The catalogue is marked approved, with identifiers baselined.
- Phase 1 work committed on `phase/requirements` at the owner's request.
- Note: v0.4 (the REV-007 corrections and D-079) was approved without a further Codex follow-up review.

### 2026-11-28 — Response to follow-up review REV-007 (SRS v0.4)

- All three findings accepted (`docs/reviews/REV-007-RESPONSE.md`). The review file is truncated at the start: its header, summary and the opening of SRS-004-01 are missing, but every finding's correction and verification are present.
- SRS-004-01: Administrator OIDC sign-in now fails closed without an acceptable MFA claim, even when provider MFA is configured. The accepted Q-59 wording allowed another reading, so the change was raised as Q-60 (PD-040); the owner accepted it (D-079).
- SRS-004-02: no one, including an Administrator, can finalize a section of a course pending assignment until a responsible program is assigned (BR-R15, AC-06.5). This withdraws the v0.3 extension of the D-076 fallback.
- SRS-004-03: the matrix's US-06 range was stale because the matrix was generated before a reordering edit. The generator now derives ranges from the story numbering and refuses to run if a story's criteria are out of order or non-contiguous.

### 2026-11-28 — Response to follow-up review REV-006 (SRS v0.3)

- REV-005's six findings were confirmed resolved. All three new findings were accepted and corrected (`docs/reviews/REV-006-RESPONSE.md`). The first copy of the review file was truncated; the owner supplied the complete report.
- SRS-002-01: imports are now processed entirely in memory, with no file-backed staging. Anonymous declarations are made in the same submission. New AC-13.12 tests below-five, interrupted and undeclared uploads for surviving data.
- SRS-002-02: new AC-02.12 verifies Administrator MFA over OIDC by deployment demonstration. The owner accepted Q-59 (D-078): the application also refuses an Administrator's OIDC sign-in unless the token asserts a second factor. R-05 rule 5 is annotated.
- SRS-002-03: course import rows are now atomic (course, curricula and, for Administrators, responsible program). A course without a responsible program is defined as *pending assignment*: only an Administrator can finalize its sections *(changed in v0.4: no one can, until one is assigned)*. The responsible program's curriculum association cannot be ended while it is responsible (AC-06.5, AC-06.6, AC-11.8).
- A substantive recheck of Appendix A found five more partly covered requirements (TRM-001, PRV-011, STA-004, CMP-008, STA-001), now corrected. 182 acceptance criteria.

### 2026-11-28 — Response to SRS review REV-005 (SRS v0.2)

- Six findings evaluated (`docs/reviews/REV-005-RESPONSE.md`): five accepted, one partially accepted (SRS-001-04; global OIDC disablement is not in the approved R-05).
- The import preview no longer shows any data for a section below 5 students, or for an anonymous import before a valid declaration (AC-13.4, AC-14.7).
- Bulk course and section import, per-user login controls and configurable thresholds now have acceptance criteria.
- New SRS Appendix A maps every MVP requirement to specific acceptance criteria. The matrix (v0.2) is generated from it. This exposed 20 further untested or partly tested requirements, which are now covered. 177 acceptance criteria; 187 of 187 MVP requirements covered; 14 with an explicitly stated uncovered part.
- AC-29.2 was corrected to the catalogued MVP filter scope.
- Catalogue v0.10: editorial clarifications to SCT-007 ("instructor assignments", per MIS-05) and USR-013 (per R-05 item 7).
- Proposals PD-037 (shared-course authority) and PD-038 (threshold configuration level) raised as Q-57 and Q-58.
- **Q-57 answered: Option A (D-076).** Each course has one Administrator-assigned responsible program, whose Directors finalize, reopen and see full section detail; an Administrator finalizes when none can act. Applied to BR-R09, BR-R15, AC-06.1, AC-11.8, AC-27.4, AC-27.8, CRS-001, WKF-007 and the glossary.
- **Q-58 accepted (D-077).** The thresholds are institution-wide Administrator settings. AS-09 is confirmed; BR-R12, BR-R13, CAL-020 and CAL-023 cite D-077.

### 2026-11-27 — SRS v0.1 drafted

- `docs/requirements/SRS.md`:
  - introduction, overall description, constraints, assumptions (AS-01 – AS-08) and release scope;
  - 15 consolidated business rules (BR-R01 – BR-R15) citing the approved decisions;
  - **35 user stories (US-01 – US-35) with 150 acceptance criteria**, using the approved synthetic worked examples;
  - NFR verification methods; interfaces; approvals; carried-forward risks.
- `docs/requirements/TRACEABILITY_MATRIX.md`, generated from the catalogue and the SRS: all 230 requirements, with source, decisions, release, stories and verification.
  - All 187 MVP requirements are covered by a story or by the NFR verification table.
  - All AC, D-, Q-, US- and requirement references in the SRS resolve.
- The catalogue remains the authoritative requirement text. Requirement IDs are now baselined.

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
| `docs/requirements/OPEN_QUESTIONS.md` | v0.11. Q-01 – Q-60 answered. |
| `docs/requirements/REQUIREMENTS_PRIORITIZATION.md` | v0.10, approved (D-075, D-080). IDs baselined. |
| `docs/DECISION_LOG.md` | D-001 – D-074 recorded; no proposals pending except PD-023 simplifications (P4/P5) |
| `docs/GLOSSARY.md` | v0.4 |
| `docs/reviews/REV-001-RESPONSE.md` | Development response to REV-001 |
| `docs/reviews/REV-002-RESPONSE.md` | Development response to REV-002, with the owner's decisions (§7) |
| `docs/reviews/REV-003-RESPONSE.md` | Development response to REV-003, with the owner's decision (§7) |
| `docs/reviews/REV-004-RESPONSE.md` | Development response to REV-004 |
| `docs/reviews/REV-005-SRS.md` | Independent review of SRS v0.1 (reviewer's report; not modified) |
| `docs/reviews/REV-005-RESPONSE.md` | Development response to REV-005, with the owner's decisions (§8, §9) |
| `docs/reviews/REV-006-SRC.md` | Follow-up review of SRS v0.2 (reviewer's report; not modified; complete copy supplied by the owner) |
| `docs/reviews/REV-006-RESPONSE.md` | Development response to REV-006 |
| `docs/reviews/REV-007-SRS.md` | Follow-up review of SRS v0.3 (reviewer's report; not modified; truncated at the start) |
| `docs/reviews/REV-007-RESPONSE.md` | New. Development response to REV-007. |
| `docs/requirements/SRS.md` | **v1.0, approved (D-080).** |
| `docs/requirements/TRACEABILITY_MATRIX.md` | v1.0, generated from the catalogue and SRS Appendix A |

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

1. **Owner:** decide whether to authorize Phase 2 (assessment methodology design). Phase 2's methodology decisions remain subject to OIE ratification (D-018).
2. **Owner (optional):** have Codex verify the REV-007 corrections in SRS v1.0, since v0.4 was approved without a follow-up review.
3. **Owner:** decide whether to merge `phase/requirements` into `main`.
4. **Owner:** continue the institutional actions listed above.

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
| 2026-11-27 | SRS v0.1 and traceability matrix drafted |
| 2026-11-28 | Updated after responding to SRS review REV-005 |
| 2026-11-28 | Owner answer to Q-57 recorded (D-076) |
| 2026-11-28 | Owner answer to Q-58 recorded (D-077) |
| 2026-11-28 | Updated after responding to follow-up review REV-006 (partial: report truncated) |
| 2026-11-28 | Complete REV-006 report addressed (SRS-002-03); owner answer to Q-59 recorded (D-078) |
| 2026-11-28 | Updated after responding to follow-up review REV-007 |
| 2026-11-28 | Owner answer to Q-60 recorded (D-079) |
| 2026-11-28 | SRS approved (D-080); Phase 1 complete; work committed |
