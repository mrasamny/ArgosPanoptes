# Decision Log — Academic Program Assessment System

This log records project decisions, their status and their authority. Approved decisions supersede earlier proposals (`CLAUDE.md`). Only the project owner may approve a decision. The development agent records proposals. Independent review findings are recorded in `docs/reviews/`, not here.

**Status values**

| Status | Meaning |
|---|---|
| Approved (baseline) | Stated by the owner in `docs/PROJECT_SPECIFICATION.md` or `CLAUDE.md` |
| Approved | Approved by the owner |
| Approved — ratification pending | Approved by the owner as the project's direction. Under D-018, it awaits ratification by the Office of Institutional Effectiveness (OIE). |
| Approved — ratified by OIE | Approved by the owner and ratified by OIE under D-018. |
| Approved — determination pending | Approved by the owner. It awaits a named institutional determination before the affected requirements are final. |
| Proposed | Recommended and awaiting owner decision |
| Rejected | Considered and not adopted |
| Superseded | Replaced by a later decision |

**How to record a decision.** When a question in `docs/requirements/OPEN_QUESTIONS.md` is answered, add or update the entry here. Include the date, the approving authority, the rationale and the affected requirement identifiers.

---

## 1. Baseline Decisions (Approved Through the Specification and Agent Instructions)

Under `CLAUDE.md`, changing any of these requires the owner's explicit approval.

| ID | Decision | Source |
|---|---|---|
| D-001 | Assessment scores are normalized to a 0-to-5 scale, with raw / max × 5 as the default formula. *Refined by D-025 for rubrics with a nonzero minimum level.* | Spec §5.14.2; `CLAUDE.md` |
| D-002 | Observation-weighted aggregation of distinct normalized evidence is the default official methodology at every level. | Spec §4.4, §5.14; `CLAUDE.md` |
| D-003 | Attainment is calculated from distinct eligible underlying evidence. Repeated mapping paths are counted once per outcome. | Spec §5.14.7; `CLAUDE.md` |
| D-004 | Evidence is stored as anonymous exact score-frequency distributions. No student-linked information is persisted. *Narrowed by D-064 and D-066: under DSU's privacy determination, no evidence is retained from a section with fewer than 5 students.* | Spec §4.1, §5.13; `CLAUDE.md` |
| D-005 | Historical versions of evidence, outcomes, mappings and methodologies are preserved. Finalized results are never altered retroactively. | Spec §4.2, §5.20; `CLAUDE.md` |
| D-006 | Observations are distinguished from unique students. Unique-student counts are never claimed. | Spec §5.14.1, §5.15; `CLAUDE.md` |
| D-007 | Official attainment equals the mean of the corresponding pooled score distribution. | Spec §4.4, §5.15.1; `CLAUDE.md` |
| D-008 | Equal-weighted CLO attainment is a diagnostic statistic only. | Spec §5.14.11; `CLAUDE.md` |
| D-009 | Potentially disproportionate contributions are identified and reported. | Spec §5.14.12; `CLAUDE.md` |
| D-010 | Assessment evidence is stored separately from outcome mappings. | Spec §4.3; `CLAUDE.md` |
| D-011 | Modular monolithic architecture, unless an alternative is justified and approved. | Spec §6.3; `CLAUDE.md` |
| D-012 | Independence from Canvas and Watermark. | Spec §4.5; `CLAUDE.md` |
| D-013 | Three primary roles, with resource-scoped authorization. | Spec §5.2; `CLAUDE.md` |
| D-014 | Corrective action planning and closing-the-loop workflows are out of scope. | Spec §2.5, §5.18 |
| D-015 | Phased approval checkpoints. No production code before the planning phases are approved. | `CLAUDE.md`; Spec §7 |
| D-016 | Synthetic data only. No commit, merge or push without explicit authorization. | `CLAUDE.md` |
| D-017 | Codex is the independent reviewer. Review findings are evaluated individually. | `CLAUDE.md` |

---

## 2. Owner Decisions on the Phase 1 Questions (Q-01 – Q-40)

The owner's answers were recorded in `docs/requirements/OPEN_QUESTIONS.md` and applied on 2026-11-27. The owner's verbatim wording remains in that document. The decision text below states the adopted direction. "Rec." means the recommendation in `OPEN_QUESTIONS.md` was accepted as written.

| ID | Q | Decision | Status | Affects |
|---|---|---|---|---|
| D-018 | Q-01 | The owner decides methodology and academic policy. The **Office of Institutional Effectiveness** ratifies. | Approved | GOV-04 |
| D-019 | Q-02 | Small-population policy per Rec.: store all evidence; treat the database as sensitive; suppress below *k* = 5 for viewers other than full-detail viewers; amend spec §4.1. *The "store all evidence" clause and the §4.1 exception (SA-01) are superseded by D-064.* | Approved — **partly superseded by D-064**; ratified by OIE (D-084) | CON-01, PRV-007, PRV-010 |
| D-020 | Q-03 | Evidence is tied to course sections in the MVP. The design must allow other assessment contexts later. | Approved | CON-02, EVD-009 |
| D-021 | Q-04 | Combined shells are split per section, or attributed to a same-course section group. Cross-listed different courses are split, or the import is rejected. | Approved | BR-15, SCT-005, IMP-011 |
| D-022 | Q-05 | **The owner's rule replaces the recommendation.** For each instrument, the instructor maps *either* the total score *or* individual questions/criteria to CLOs, never both. The granularity guidance and the equal-weighted-instrument diagnostic are **not** adopted. | Approved — ratified by OIE (D-084) | METH-01, CMP-008 |
| D-023 | Q-06 | **The owner's rule replaces the recommendation.** No parent/child component relationship. Overlap is prevented by D-022. | Approved — ratified by OIE (D-084) | METH-02, INS-002 |
| D-024 | Q-07 | A group score is the per-student sum, computed transiently from a single upload. Grouping is excluded from the MVP. | Approved — ratified by OIE (D-084) | METH-03, CMP-003 |
| D-025 | Q-08 | Nonzero-minimum rubrics use (b) min–max or (c) a conversion table. Point scores keep raw / max × 5. Non-numeric grades are excluded unless an approved conversion exists. Option (b), min–max, was confirmed (Q-41, D-058). | Approved — ratified by OIE (D-084) | METH-04, CAL-002 |
| D-026 | Q-09 | Cap normalized observations at 5.00 and floor them at 0.00, counting both. Store raw values uncapped. Reject components with a zero or missing maximum. | Approved — ratified by OIE (D-084) | METH-05, CAL-003 |
| D-027 | Q-10 | **Amended.** An auto-assigned zero counts as a real zero. Missing, excused, ungraded, withdrawn and test-student records are excluded and not counted as observations. The precedence R-02 was approved (Q-42, D-059). | Approved — ratified by OIE (D-084) | BR-01 – BR-10, IMP-010 |
| D-028 | Q-11 | Classify evidence as direct or indirect. Only direct evidence contributes to official attainment. Graded surveys are indirect. | Approved — ratified by OIE (D-084) | MIS-02, INS-004 |
| D-029 | Q-12 | A minimal expected-evidence model. A full assessment-plan module is out of scope. | Approved | MIS-03, MAP-006, SCT-006 |
| D-030 | Q-13 | **Amended.** Administrators define terms, codes and durations, including overlapping accelerated sessions. The model R-04 was approved (Q-48, D-065). | Approved | AMB-01, TRM-* |
| D-031 | Q-14 | Official eligibility: finalized assessments; curriculum and mappings effective in the section's term; direct evidence. | Approved — ratified by OIE (D-084) | AMB-02, CAL-013 |
| D-032 | Q-15 | Corrections are edited in place (audited). Revisions create versions, comparable only by designation. Replacements are new outcomes. Calculations use term-effective mappings. | Approved — ratified by OIE (D-084) | AMB-03, AMB-04, PLO-003 |
| D-033 | Q-16 | Accreditation attainment is per program. Cross-program frameworks are future. | Approved | AMB-11, ACR-004 |
| D-034 | Q-17 | Three roles. Scope is (role, scope type, access ∈ {manage, read-only}). Stakeholders receive read-only scope. | Approved | AMB-07, USR-003, USR-007 |
| D-035 | Q-18 | Section-level results are visible to the instructor, the owning-program Directors and Administrators. Cross-program Directors see course-level aggregates. *"Owning program" is the course's responsible program (D-076).* | Approved (DSU faculty-evaluation policy check recommended) | CON-07, RPT-017 |
| D-036 | Q-19 | The owning-program Director finalizes. That Director or an Administrator reopens, with a reason and a new version. Program-report finalization creates an immutable snapshot. *"Owning program" is the course's responsible program; vacancy and self-submission handled by D-076.* | Approved | BR-11, MIS-04, WKF-007, WKF-008 |
| D-037 | Q-20 | Reassignment with an audited reason. Self-submitted assessments are finalized by a different authorized person. | Approved | CON-04, USR-010 |
| D-038 | Q-21 | A revised shared CLO flags other programs' mappings "needs confirmation". Unconfirmed mappings are excluded from later terms. | Approved | BR-14, CLO-004 |
| D-039 | Q-22 | Target precedence (institution → program → outcome). Defaults: mean 3.50; observation threshold 3.00; 75%; diagnostic difference 0.50; instrument share 50%; course share 60%; low-N CLO marker 10. | Approved — ratified by OIE (D-084) | AMB-05, AMB-08, METH-09, METH-10 |
| D-040 | Q-23 | Summary-only evidence is not eligible for official attainment. A labelled legacy class may be added if needed. | Approved | CON-05, EVD-008 |
| D-041 | Q-24 | Client-side sanitization is a preference. Phase 4 decides where sanitization runs. | Approved | CON-06, PRV-006 |
| D-042 | Q-25 | **Amended.** Support both local password and OAuth/OIDC authentication. Do not assume a DSU WS-Federation/ADFS trust. A self-hosted OIDC server (for example, Authentik) is intended. The rules R-05 were approved (Q-48, D-065). | Approved | MIS-01, USR-008 |
| D-043 | Q-26 | **Amended (partial).** The application is hosted on an existing server in DSU's cloud tenancy. Operations ownership, RPO/RTO and scale were answered in D-062 (Q-45). | Approved | MIS-08, NFR-OPS-001 |
| D-044 | Q-27 | No technology-stack constraints. The owner is familiar with Python/Flask, React and MySQL and wants oversight. Any different stack requires the owner's permission. | Approved | TD-07, NFR-ARC-006 |
| D-045 | Q-28 | File-based import first. DSU may permit **an LTI 1.3 registration only**: no REST developer key and no personal access tokens. The proof of concept uses a sandbox with fabricated students. | Approved (DSU IT action pending) | TD-01, GOV-03, IMP-006 |
| D-046 | Q-29 | Recorded facts: New Quizzes is predominant; Classic Quizzes is used for exams migrated from Blackboard; Canvas Outcomes is not used yet, but program-wide use is planned; rubrics are mostly on group projects and presentations. | Approved (information) | TD-03, TD-04, METH-15 |
| D-047 | Q-30 | **Amended.** Defer Watermark-specific packaging. Retain a general results and findings export in the MVP (R-06, approved in D-065). | Approved | TD-05, EXP-003, EXP-009 |
| D-048 | Q-31 | Computer Science is the pilot. It uses the ABET outcomes as its PLOs, is not yet accredited, and targets accreditation in about 3 years. The MVP interpretation R-07 was approved (Q-43, D-060). | Approved | CON-08, ID-05 |
| D-049 | Q-32 | Legacy data import is deferred beyond the MVP. If needed, it uses a labelled summary class. | Approved | MIS-14 |
| D-050 | Q-33 | Retain evidence and finalized results for at least 10 years, subject to the DSU records schedule. | Approved (schedule check pending) | MIS-07, NFR-OPS-002 |
| D-051 | Q-34 | CSV bulk section import goes in the MVP if the pilot has more than about 20 sections per term; otherwise post-MVP. The pilot has about 50 (Q-44, D-061), so it is in the MVP. | Approved | MIS-05, SCT-007 |
| D-052 | Q-35 | In-app task lists in the MVP. Email notifications later. | Approved | MIS-06, WKF-009 |
| D-053 | Q-36 | Instructors see course-level aggregates and anonymized section comparisons, subject to the minimum-N rules. | Approved | MIS-12 |
| D-054 | Q-37 | The `CLAUDE.md` 9-phase numbering is authoritative. The spec's §8 deliverables are delivered progressively. | Approved | GOV-01, GOV-02 |
| D-055 | Q-38 | Finalized results are stored as authoritative snapshots, and recomputation is verified by tests. *Exception: D-070 (privacy purge).* | Approved | AMB-10, RPT-015 |
| D-056 | Q-39 | I/R/M is an optional descriptive attribute of CLO→PLO mappings, usable as a report breakdown. It has no calculation effect. | Approved — ratified by OIE (D-084) | METH-14, MAP-007 |
| D-057 | Q-40 | Population SD; Hyndman–Fan type 7 quantiles; inclusive thresholds; half-up rounding to 2 decimals; exact arithmetic with zero tolerance. | Approved — ratified by OIE (D-084) | AMB-12, AMB-13, METH-06 |

### Follow-up questions (Q-41 – Q-56)

Answered by the owner and recorded on 2026-11-27. The numbering continues the D-(17 + n) pattern.

| ID | Q | Decision | Status | Affects |
|---|---|---|---|---|
| D-058 | Q-41 | Rubrics with a nonzero minimum level use option (b), min–max normalization: (score − min) / (max − min) × 5. Per-rubric conversion tables (option (c)) are not used. | Approved — ratified by OIE (D-084) | METH-04, CAL-002 |
| D-059 | Q-42 | R-02 (exceptional-data precedence) is approved as written, including interpretations (i) – (iv). | Approved — ratified by OIE (D-084) | BR-01 – BR-10, BR-17, IMP-010 |
| D-060 | Q-43 | R-07 is approved. The ABET framework and the 1:1 adoption of its outcomes as CS PLOs are in the MVP. Accreditation-organized calculation and reports (CAL-011, RPT-008) are in the first post-MVP release. (Multi-term aggregation, CAL-012, is deferred separately by D-032.) | Approved | CON-08, ORG-004, ACR-001 – ACR-003, CAL-011, RPT-008 |
| D-061 | Q-44 | CS offers about 50 sections per term. This exceeds the D-051 threshold, so CSV bulk section import (SCT-007) is in the MVP. | Approved | MIS-05, SCT-007 |
| D-062 | Q-45 | The owner operates and supports the application after delivery. Backup **RPO is 4 months** and **RTO is 1 week**. Sizing: about 20 users and 60 sections per term. | Approved | MIS-08, MIS-15, NFR-ARC-005, NFR-PRF-001, NFR-OPS-001 |
| D-063 | Q-46 | Group-graded rubrics (METH-15) per PD-031: one observation per student as recorded; the instrument is flagged as group-graded and disclosed in contribution analysis. Phase 2 analyzes the per-group option. | Approved — ratified by OIE (D-084) | METH-15, CAL-028 |
| D-064 | Q-47 | **Privacy determination.** The owner confirmed with DSU's authorized office (the Office of Assessment, D-068) that **no data is retained when *k* < 5**. This supersedes the "store all evidence" clause of D-019 and withdraws SA-01. *k* counts students (D-066). The application is in PD-032. | Approved (details confirmed, Q-52, D-069) | CON-01, D-004, PRV-007, PRV-010, PRV-011 |
| D-065 | Q-48 | R-01, R-03, R-04, R-05 and R-06 are approved as written. *(R-05 rule 5 amended by D-078.)* For R-03, D-064 takes precedence: rule 6 (retain all evidence) and SA-01 are superseded, and the residual risk of full-detail viewers seeing small-N values no longer arises. *(Under D-066 that risk returns for sections with 5 or more students but fewer than 5 observations on a component; R-03's display controls apply.)* | Approved | METH-01, CON-01, AMB-01, MIS-01, TD-05, and the requirements citing R-01, R-03 – R-06 |
| D-066 | Q-49 | **Amended.** *k* counts the **students in a section** (or section group), not observations. A section with fewer than 5 students retains no evidence. A section with 5 or more students retains all its evidence, including datasets with fewer than 5 observations (owner: "If there are 10 students in the class but only 4 observations, then the observations should be included"). The other parts were confirmed in Q-52 (D-069). | Approved (details confirmed, Q-52, D-069) | CON-01, PRV-007, PRV-011 |
| D-067 | Q-50 | Keep a record of withheld evidence: the section, the instruments, the reason and the audit details, with no student count, observation count or score. Reports disclose withheld evidence. | Approved | PRV-012, RPT-* |
| D-068 | Q-51 | The privacy determination (D-064) was made by the **Office of Assessment**. The date and the form (written or verbal) were not stated; this record was made on 2026-11-27. | Approved | D-064 |
| D-069 | Q-52 | *Items (b), (c) and (e), and how (a) applies to anonymous imports, are superseded by D-070 – D-072 (review REV-002).* The details of the small-population rule in review §13.3.1 are approved as written: (a) "students" excludes the Canvas Test Student and identified withdrawn students, and a combined shell counts the section group's total; (b) only whether the section meets *k* is stored, not the count; (c) *k* is never below 5 and may be raised; (d) data from a section below *k* is processed in memory only; (e) a correction that brings a section below *k* withdraws its evidence from current calculations; (f) R-03 display suppression counts observations; (g) the spec amendment **SA-02** wording is approved. | Approved | CON-01, PRV-007, PRV-010 – PRV-012, spec §4.1 |
| D-070 | Q-53 | **Option A.** When an accepted correction shows that a section has fewer than *k* students, all its evidence versions and the statistics derived from them are **purged**, and a withheld record replaces them. After finalization, affected snapshots are reissued without the section, with an audited note, and the originals are deleted: an exception to D-055. A non-identifying purge ledger is replayed after any backup restore. The owner authorizes this purge as a designed, audited destructive operation. | Approved; backup lag accepted by the Office of Assessment (D-074) | PRV-011, HIS-*, RPT-015, NFR-ARC-005 |
| D-071 | Q-54 | *k* is fixed at 5 in the application, with no Administrator setting. A future change requires a new determination and an owner-approved, audited migration. Each retained section's student count (always ≥ 5) is stored. Supersedes D-069(b) and (c). | Approved | PRV-007, PRV-011 |
| D-072 | Q-55 | *The administrative-count path is removed by D-073 (review REV-003).* Retention eligibility by import path. Student-row imports count eligible rows in memory. Anonymous imports require the importer's audited declaration of the section's student count, rejected if below the largest component N, or an administrative enrollment count where one exists. Fail closed when no count is available. | Approved | PRV-013, IMP-001, IMP-002 |
| D-073 | Q-56 | The administrative-count path in D-072 is removed. For anonymous imports, retention eligibility comes only from the importer's audited declaration of **eligible** students: those enrolled at grading, excluding identified withdrawn students and the Canvas Test Student, totalled across a section group. The definition is shown on the form. No enrollment figure from another source establishes eligibility. | Approved | PRV-013, IMP-001, IMP-002 |
| D-074 | — | **Institutional determination** (relayed by the owner): the Office of Assessment confirmed that backups may hold deleted small-section data until those backups expire. This completes D-070 (backup lag) and closes the last condition on REV-002-01. | Approved | D-070, NFR-ARC-005, PRV-011 |
| D-075 | — | **Requirements analysis approved.** The owner approved the Phase 1 requirements analysis (the v0.9 documents: requirements review, open questions, catalogue, decision log and glossary), on the independent reviewer's recommendation after REV-001 – REV-004. The owner also authorized applying the approved spec amendments, drafting the SRS, and committing the work. Phase 1 completes when the SRS is approved. | Approved | Phase 1 |
| D-076 | Q-57 | **Shared-course workflow authority (Option A).** Each course records one **responsible program**, chosen by an Administrator from the programs whose curricula include it. Directors with manage scope over that program (directly, or through its department or college) finalize and reopen the course's sections, and are the "course-owning program" Directors who are full-detail viewers (D-035, R-03). If no eligible Director can act (the role is vacant, or every eligible Director submitted the assessment themselves), an Administrator finalizes. Administrators may reopen (D-036). Clarifies D-035 and D-036. | Approved | WKF-007, RPT-017, PRV-007, BR-R09, BR-R15 |
| D-077 | Q-58 | **Threshold configuration level.** The diagnostic-difference threshold (default 0.50), the low-N CLO marker (default 10) and the instrument and course contribution warnings (defaults 50%, 60%) are institution-wide settings maintained by Administrators. Changes are audited, each result records the values it used, and finalized snapshots keep theirs. Thresholds never affect official attainment. | Approved — ratified by OIE (D-085) | CAL-020, CAL-023, BR-R12, BR-R13; D-039 |
| D-078 | Q-59 | **Administrator MFA over OIDC, checked by the application.** For a user holding the Administrator role, an OIDC sign-in is accepted only if the ID token asserts a second factor (an `amr` value indicating MFA, or a configured `acr` value); otherwise it is refused and audited. The provider must also enforce MFA (deployment demonstration). Phase 3/4 confirms the provider emits the claim; if it cannot, the gap is reported to the owner. Amends R-05 rule 5 (D-065). *No fallback to provider configuration (D-079).* | Approved | USR-008, NFR-SEC-007, AC-02.12 |
| D-079 | Q-60 | **Fail-closed Administrator OIDC sign-in.** The D-078 claim check has no fallback. A token without an acceptable `amr`/`acr` value is refused even when provider MFA is configured. If the provider cannot emit an acceptable claim, Administrator OIDC sign-in stays refused, Administrators use local login with TOTP, and the incompatibility is reported to the owner. Supersedes the PD-039 wording "the deployment demonstration remains the control". | Approved | USR-008, AC-02.12; D-078 |
| D-080 | — | **SRS approved; Phase 1 complete.** The owner approved the SRS (as v1.0, the v0.4 content) and authorized committing the Phase 1 work. Independent reviews REV-005 – REV-007 were addressed; the owner approved without a further follow-up review of v0.4. Requirement identifiers are baselined. Phase 2 has not been authorized. | Approved | SRS, TRACEABILITY_MATRIX, REQUIREMENTS_PRIORITIZATION |
| D-081 | Q-61 | **Amended.** Performance category thresholds are set by a program's **Director**, not OIE. They are configurable and updatable; updates never change previously finalized results or findings. Initial thresholds are the recommended set: Exceeds ≥ 4.00; Meets 3.00 – < 4.00; Approaching 2.00 – < 3.00; Below < 2.00. Methodology MR-44. | Approved — ratified by OIE (D-085) | STA-008; PD-041 |
| D-082 | Q-62 | Two disclosures are added in the MVP: the dichotomous share of each outcome's observations (contribution analysis), and per-section instruments in course reports with a note when instrument sets differ. No calculation changes. Methodology MR-41, MR-45; SRS v1.1 AC-25.6, AC-29.6. | Approved — ratified by OIE (D-085) | CAL-022, RPT-004; PD-042 |
| D-083 | — | The owner approved methodology changes **C-08** (instrument-level distribution selection, MR-28), **C-09** (multi-term compatibility, settings and diagnostic rules, MR-35a, MR-36, MR-39a) and **C-12** (methodology versioning M-1.0, MR-40), after reviews REV-008 – REV-011. | Approved — ratified by OIE (D-085) | `ASSESSMENT_METHODOLOGY.md` §6 |
| D-084 | — | **OIE ratification** (relayed by the owner): the Office of Institutional Effectiveness ratified the methodology and policy decisions awaiting ratification under D-018: D-019, D-022 – D-028, D-031, D-032, D-039, D-056 – D-059 and D-063. The Phase 2 additions were ratified subsequently (D-085). | Approved | D-018 |
| D-085 | — | **Methodology approved; Phase 2 complete.** The owner approved the assessment methodology specification as a whole (`ASSESSMENT_METHODOLOGY.md` v1.0, methodology version M-1.0: MR-01 – MR-45, MR-35a, MR-39a). OIE ratified the rules added in Phase 2 (C-08 – C-12, D-077, D-081, D-082), relayed by the owner. Phase 3 has not been authorized. | Approved — ratified by OIE | Methodology M-1.0 |
| D-086 | Q-63 | **Amended.** For Canvas quiz Student Analysis CSVs (Classic and New Quizzes) and Bulk Download Rubrics CSVs, the instructor declares each section's (or section group's) eligible-student count in the same submission, under the anonymous-import declaration rules (audited; definition shown; not below the largest component N; withheld without a declaration). The file's rows are not used as the count, and no Gradebook CSV upload is required. Gradebook CSV imports still count rows in memory. Amends PRV-013 and BR-R07; SRS v1.2 AC-13.13. | Approved | PRV-013, BR-R07, D-066, D-072, D-073; PD-043 |
| D-087 | Q-64 | **Accepted.** Canvas export files containing only fabricated students or the Canvas Test Student (or access to the DSU IT sandbox) will be supplied before Phase 7, to verify the documented file layouts (feasibility §8) with a throwaway parser outside the application. Exports containing real students are never used. | Approved | AS-08; `INTEGRATION_FEASIBILITY.md` §8 |
| D-088 | Q-65, Q-66 | **Watermark set aside for now.** Watermark is not considered further at this time: no Watermark-specific analysis, export format or record-keeping decision is pursued, and Q-65 is withdrawn. The general export (R-06, EXP-009) is unchanged, so the plain-text copy blocks and .txt rendering (PD-044) are not added. Independence from Watermark (D-012) and the deferral of Watermark packaging (D-047) stand. | Approved | D-012, D-047, EXP-009; PD-044 |
| D-089 | Q-67 | **Accepted (PD-045).** (a) Quiz attempt selection: the instructor states the quiz's Canvas scoring policy at upload. Question-level evidence uses the only attempt, the highest-numbered attempt ("keep latest") or the highest-total attempt ("keep highest"). It is declined for the whole quiz when the graded attempt is ambiguous (averaged scoring; unstated policy with multiple attempts; tied highest attempts with different question scores); the overall score stays usable. (b) SRS v1.3: provenance rule for files without a section column (AC-13.5); formats and file pairs identified in Phase 3 and confirmed with test-only files before Phase 7, unconfirmed ones unsupported in the MVP (AC-13.8, AC-13.9, AS-01, AS-02); key-only pairing with exclusion of unmatched items; quiz and rubric files in the "Files in" row. | Approved | MR-08, D-021, D-063, D-087; IMP-004, IMP-005; PD-045 |
| D-090 | Q-68 | The owner confirmed SRS v1.4: AC-13.14 (tests of the D-089 quiz attempt-selection rule) and the Appendix A IMP-005 note aligned with AC-13.9. | Approved | IMP-004, IMP-005; D-089 |
| D-091 | — | **Integration feasibility approved; Phase 3 complete.** The owner approved the Phase 3 work: `INTEGRATION_FEASIBILITY.md` v1.0 (the v0.5 content), after reviews REV-012 – REV-014, with SRS v1.4. File-based import is the MVP integration path, and LTI 1.3 is not in the MVP. Formats and file pairs not confirmed with test-only files before Phase 7 are unsupported in the MVP (D-087). Watermark is set aside (D-088). Phase 4 has not been authorized. | Approved | Phase 3; D-045, D-086 – D-090 |

---

## 3. Phase 1 Proposals (PD-001 – PD-023): Outcome

| ID | Proposal (summary) | Outcome |
|---|---|---|
| PD-001 | Phase numbering | Approved → D-054 |
| PD-002 | Methodology approval authority | Approved → D-018 |
| PD-003 | Small-population policy | Approved → D-019; storage clause superseded by D-064 |
| PD-004 | Section-only evidence; section groups | Approved → D-020, D-021 |
| PD-005 | Keep observation weighting, plus granularity guidance and an equal-weighted-instrument diagnostic | **Rejected.** Superseded by D-022. |
| PD-006 | Cross-CLO overlap permitted, detected and disclosed | **Rejected.** Superseded by D-022, D-023. |
| PD-007 | Grouping semantics; excluded from the MVP | Approved → D-024 |
| PD-008 | Min–max for nonzero-minimum rubrics | Approved → D-025, D-058 |
| PD-009 | Cap, floor and invalid-maximum rules | Approved → D-026 |
| PD-010 | Exceptional-data defaults | **Amended** → D-027 |
| PD-011 | Direct/indirect classification | Approved → D-028 |
| PD-012 | Minimal expected-evidence model | Approved → D-029 |
| PD-013 | Official eligibility | Approved → D-031 |
| PD-014 | Version semantics | Approved → D-032 |
| PD-015 | Per-program accreditation attainment | Approved → D-033 |
| PD-016 | Role and scope model | Approved → D-034 |
| PD-017 | Cross-program visibility | Approved → D-035 |
| PD-018 | Finalization and reopening | Approved → D-036 |
| PD-019 | Exact arithmetic | Approved → D-057 |
| PD-020 | File-based import first | Approved, **amended by the DSU constraint** → D-045 |
| PD-021 | Sandbox proof of concept | Approved → D-045 |
| PD-022 | Snapshot plus recomputation | Approved → D-055 |
| PD-023 | Simplifications SIMP-02 – SIMP-09 | **Partly decided.** SIMP-01, SIMP-06 and SIMP-07 were adopted through D-045, D-024 and D-029. SIMP-02 – SIMP-05, SIMP-08 and SIMP-09 remain **Proposed** (to be confirmed in P4/P5). |

---

## 4. Operational Proposals (PD-024 – PD-045)

These proposals define how to apply the owner's decisions. PD-024 – PD-031 respond to review REV-001 and were decided on 2026-11-27. PD-032 applies the privacy determination (D-064). It was approved as amended (D-066, D-067, D-069). PD-033 – PD-035 respond to review REV-002 and were approved (D-070 – D-072). The full text and synthetic examples are in `docs/requirements/REQUIREMENTS_REVIEW.md` §13.

| ID | Proposal | Implements | Q | Status |
|---|---|---|---|---|
| PD-024 | **R-01 Instrument selection mode.** Components are total-level or item-level. Each instrument has a Total or Items mode. Mixed mappings are rejected. Changing mode clears the instrument's mappings (draft only, audited). Groups count as item-level. Contribution analysis discloses mode, item count, observations and share. | D-022, D-023 | Q-48 | Approved → D-065 |
| PD-025 | **R-02 Exceptional-data precedence**, evaluated top-down: test student → withdrawn → excused → numeric score present (including an auto-zero) = valid → missing → ungraded → no score. Exclusions are tallied by reason. The unamended Q-10 items stand. | D-027 | Q-42 | Approved → D-059 |
| PD-026 | **R-03 Small-population controls**: full-detail and restricted viewer classes; suppression below *k*; complementary suppression across disjoint parts and term units; export labelling. **SA-01**: amend spec §4.1 with a small-population exception. | D-019, D-035 | Q-47, Q-48 | Approved → D-065, **amended by D-064** (storage rule and SA-01 superseded; see PD-032) |
| PD-027 | **R-04 Term model**: Administrator-defined terms and sessions; an optional single-level parent; an Administrator-assigned sequence inherited by sessions; sequence-based effective dating; periods as explicit term sets (never date ranges). | D-030 | Q-48 | Approved → D-065 |
| PD-028 | **R-05 Authentication**: local accounts and OIDC on one user record; no self-registration; Administrator or verified-email account linking; NIST 800-63B password rules; Administrator MFA; Administrator-initiated reset in the MVP; per-user and global method disablement, with a break-glass account. | D-042 | Q-48 | Approved → D-065 |
| PD-029 | **R-06 General export**: a Markdown report plus CSV files (contents per §13.7). Visibility and suppression rules apply. Watermark packaging is future. | D-047 | Q-48 | Approved → D-065 |
| PD-030 | **R-07 CS pilot MVP scope**: the ABET framework and 1:1 adoption in the MVP; accreditation-organized calculation, reports and multi-term aggregation in the first post-MVP release. | D-048 | Q-43 | Approved → D-060 |
| PD-031 | **METH-15 Group-graded rubrics**: count per student as recorded; flag the instrument as group-graded; disclose in contribution analysis. Phase 2 analyzes the per-group option. | D-046 | Q-46 | Approved → D-063 |
| PD-032 | **R-03 amendment: applying the privacy determination** (`REQUIREMENTS_REVIEW.md` §13.3.1). *k* = 5 applies to each evidence dataset (one component in one section or section group, at one version), counted as valid observations after the R-02 exclusions. *k* cannot be set below 5; it may be raised, which suppresses display of retained datasets below the new value but deletes nothing. A dataset below *k* is processed only in memory and is never written to the database, logs, backups, exports or error reports. A correction that brings the current version below *k* withdraws the dataset from current calculations; finalized snapshots are unaffected. **SA-02** replaces SA-01 as the proposed spec §4.1 amendment. | D-064 | Q-49, Q-50, Q-52 | **Approved as amended** → D-066, D-067, D-069. The approved text is review §13.3.1 (v0.4) as amended by §13.3.2 (D-070 – D-072), not the summary in this row. |
| PD-033 | **Corrections below *k* (REV-002-01).** When an accepted correction shows that a section has fewer than *k* students, purge all its evidence versions and the statistics derived from them, and add a withheld record. After finalization, reissue affected snapshots without the section (a documented exception to D-055). Keep a non-identifying purge ledger, replayed after any backup restore. Alternative: purge only if the section never met *k*. | D-064, D-069 | Q-53 | Approved → D-070 (Option A) |
| PD-034 | **Fixed *k* and stored count (REV-002-02).** *k* is fixed at 5 in the application; a change requires a new determination and an approved migration. Store the student count of each retained section (always ≥ 5). Reverses D-069(b), (c). | D-069 | Q-54 | Approved → D-071 |
| PD-035 | **Student count for anonymous imports (REV-002-03).** Student-row imports count rows in memory. Anonymous imports require the importer's audited declaration of the section's student count, checked against the largest component N, or an administrative enrollment count where one exists. Fail closed if no count is available. | D-066 | Q-55 | Approved → D-072 |
| PD-036 | **Remove the administrative-count path (REV-003-01).** For anonymous imports, retention eligibility comes only from the importer's audited declaration of *eligible* students (the D-069(a) definition, shown on the form; section groups summed). No enrollment figure from another source establishes eligibility. Alternative: an Administrator-entered, attested eligible-student count. | D-072 | Q-56 | Approved → D-073 |
| PD-037 | **Shared-course workflow authority (REV-005 SRS-001-02).** Each course records one **responsible program**: one of the programs whose curriculum includes it, set by an Administrator. Directors with manage scope over that program (directly, or through its department or college) finalize and reopen the course's sections, and are the "course-owning program" Directors for full-detail visibility (BR-R09, D-035). If no eligible Director can act (the role is vacant, or every eligible Director submitted the assessment themselves), an Administrator finalizes. Administrators may reopen (D-036). Alternative: derive authority from the course's owning unit (Directors with manage scope over that department or college). | D-035, D-036, D-037 | Q-57 | Approved → D-076 |
| PD-038 | **Configurable thresholds (REV-005 SRS-001-05).** The diagnostic-difference threshold (default 0.50), the low-N CLO marker (default 10) and the instrument and course contribution warnings (defaults 50%, 60%) are institution-wide settings maintained by Administrators. Changes are audited; each result records the values used, and finalized snapshots keep theirs. Thresholds never affect official attainment. | D-039; CAL-020, CAL-023 | Q-58 | Approved → D-077 |
| PD-039 | **Application check of Administrator MFA over OIDC (REV-006 SRS-002-02).** For a user holding the Administrator role, the application accepts an OIDC sign-in only if the ID token asserts a second factor (an `amr` value indicating MFA, or a configured `acr` value); otherwise the sign-in is refused and audited. This adds defence in depth to R-05 rule 5, which relies on provider configuration alone. Phase 3/4 confirms that the configured provider emits the claim; if it cannot, the deployment demonstration (AC-02.12) remains the control. | D-065 (R-05 rule 5) | Q-59 | Approved → D-078 |
| PD-040 | **Fail-closed Administrator OIDC sign-in (REV-007 SRS-004-01).** The D-078 claim check has no fallback: if the provider cannot emit an acceptable `amr`/`acr` claim, Administrator OIDC sign-in stays refused, Administrators use local login with TOTP, and the incompatibility is reported to the owner. Provider MFA configuration never substitutes for the claim. Replaces the PD-039 wording "the deployment demonstration remains the control". | D-078 | Q-60 | Approved → D-079 |
| PD-041 | **Performance categories (Phase 2).** Approve the category structure in methodology §4.15. Defer thresholds and labels to OIE when STA-008 is scheduled. | — | Q-61 | **Amended** → D-081 (thresholds set by program Directors, not deferred to OIE) |
| PD-042 | **Additional disclosures (Phase 2).** Report the dichotomous share of each outcome's observations, and per-section instruments in course reports, with a note when sections' instrument sets differ. No calculation changes. | D-039 | Q-62 | Approved → D-082 |
| PD-043 | **Eligible-student count for quiz and rubric imports (Phase 3).** A Gradebook CSV uploaded in the same submission supplies the per-section eligible count (in memory); otherwise the audited declaration (PRV-013). A performance file's own rows count only when it lists all enrolled students. | PRV-013, D-066, D-072, D-073 | Q-63 | **Amended** → D-086 (the instructor's declaration replaces the Gradebook CSV count) |
| PD-044 | **Watermark-ready additions to the general export (Phase 3).** Plain-text copy blocks per PLO matching P&SS fields, and a .txt rendering of the Markdown report. | D-047, R-06 | Q-66 | **Not adopted** → D-088 (Watermark set aside) |
| PD-045 | **Quiz attempt selection and SRS alignment (REV-012).** (a) The instructor states the quiz's Canvas scoring policy at upload. Question-level evidence uses the only attempt, the highest-numbered attempt ("keep latest") or the highest-total attempt ("keep highest"). It is **declined for the whole quiz** for "average", for an unstated policy with multiple attempts, or for tied highest attempts with different question scores. The overall Gradebook score stays usable. (b) SRS v1.3: AC-13.5 provenance rule for files without a section column; AC-13.8 and AC-13.9 make formats and pairs identified in Phase 3 and confirmed before Phase 7 (D-087), with key-only matching and exclusion of unmatched items; quiz and rubric files in the "Files in" row. | MR-08, D-021, D-063, D-087; IMP-004, IMP-005 | Q-67 | Approved → D-089 |

---

## 5. Decision History

| Date | IDs | Change | By |
|---|---|---|---|
| 2026-11-24 | D-001 – D-017 | Baseline decisions recorded | Claude Code (recorded); Owner (source) |
| 2026-11-24 | PD-001 – PD-023 | Phase 1 proposals recorded | Claude Code |
| 2026-11-27 | D-018 – D-057 | Owner answers to Q-01 – Q-40 recorded. PD-001 – PD-023 outcomes recorded. D-001 and D-004 annotated. | Owner (decisions); Claude Code (recorded) |
| 2026-11-27 | PD-024 – PD-031 | Operational proposals responding to REV-001 | Claude Code |
| 2026-11-27 | D-058 – D-065 | Owner answers to Q-41 – Q-48 recorded, including the privacy determination (D-064). PD-024 – PD-031 outcomes recorded. D-004 and D-019 annotated. | Owner (decisions); Claude Code (recorded) |
| 2026-11-27 | PD-032 | Proposed application of the privacy determination (R-03 amendment, SA-02) | Claude Code |
| 2026-11-27 | D-066 – D-068 | Owner answers to Q-49 – Q-51 recorded. PD-032 amended. D-004, D-064 and D-065 annotated. | Owner (decisions); Claude Code (recorded) |
| 2026-11-27 | D-069 | Owner answer to Q-52 recorded. PD-032 approved as amended; SA-02 wording approved. | Owner (decisions); Claude Code (recorded) |
| 2026-11-27 | PD-033 – PD-035 | Proposals responding to review REV-002; D-069 annotated | Claude Code |
| 2026-11-27 | D-070 – D-072 | Owner answers to Q-53 – Q-55 recorded. PD-033 – PD-035 approved. D-055 and D-069 annotated. | Owner (decisions); Claude Code (recorded) |
| 2026-11-27 | PD-036 | Proposal responding to review REV-003; D-072 annotated | Claude Code |
| 2026-11-27 | D-073 | Owner answer to Q-56 recorded. PD-036 approved. | Owner (decision); Claude Code (recorded) |
| 2026-11-27 | D-074 | Office of Assessment acceptance of the backup lag recorded; D-070 status updated | Office of Assessment via the owner; Claude Code (recorded) |
| 2026-11-27 | D-075 | Owner approval of the requirements analysis recorded. Spec amendments SA-02 (§4.1) and R-01 (§5.10) applied to `PROJECT_SPECIFICATION.md`. | Owner (decision); Claude Code (recorded) |
| 2026-11-28 | PD-037, PD-038 | Proposals responding to review REV-005 (shared-course authority; configurable thresholds) | Claude Code |
| 2026-11-28 | D-076 | Owner answer to Q-57 recorded (Option A). PD-037 approved. D-035 and D-036 annotated. | Owner (decision); Claude Code (recorded) |
| 2026-11-28 | D-077 | Owner answer to Q-58 recorded. PD-038 approved. | Owner (decision); Claude Code (recorded) |
| 2026-11-28 | PD-039 | Proposal responding to review REV-006 (application check of Administrator MFA over OIDC) | Claude Code |
| 2026-11-28 | D-078 | Owner answer to Q-59 recorded. PD-039 approved. D-065 annotated. | Owner (decision); Claude Code (recorded) |
| 2026-11-28 | PD-040 | Proposal responding to review REV-007 (fail-closed Administrator OIDC sign-in) | Claude Code |
| 2026-11-28 | D-079 | Owner answer to Q-60 recorded. PD-040 approved. D-078 annotated. | Owner (decision); Claude Code (recorded) |
| 2026-11-28 | D-080 | Owner approval of the SRS recorded; Phase 1 complete | Owner (decision); Claude Code (recorded) |
| 2026-11-28 | PD-041, PD-042 | Phase 2 methodology proposals (performance categories; additional disclosures) | Claude Code |
| 2026-11-28 | D-081, D-082 | Owner answers to Q-61 (amended) and Q-62 recorded. SRS amended to v1.1 for D-082. | Owner (decisions); Claude Code (recorded) |
| 2026-11-28 | D-083, D-084 | Owner approval of C-08, C-09 and C-12; OIE ratification of the pending methodology decisions, with their statuses updated | Owner (decision); OIE via the owner (ratification); Claude Code (recorded) |
| 2026-11-28 | D-085 | Owner approval of the methodology specification (Phase 2 complete); OIE ratification of the Phase 2 additions | Owner (decision); OIE via the owner (ratification); Claude Code (recorded) |
| 2026-11-28 | PD-043, PD-044 | Phase 3 integration proposals (eligibility count for quiz and rubric imports; Watermark-ready export additions) | Claude Code |
| 2026-11-28 | D-086 – D-088 | Owner answers to Q-63 (amended), Q-64 (accepted), Q-65 and Q-66 (Watermark set aside) recorded. PD-043 amended; PD-044 not adopted. SRS amended to v1.2 and catalogue to v0.11 for D-086. | Owner (decisions); Claude Code (recorded) |
| 2026-11-28 | PD-045 | Proposal responding to review REV-012 (quiz attempt selection; SRS v1.3 alignment) | Claude Code |
| 2026-11-28 | D-089 | Owner answer to Q-67 recorded. PD-045 approved; SRS v1.3 approved. | Owner (decision); Claude Code (recorded) |
| 2026-11-28 | D-090, D-091 | Owner confirmation of SRS v1.4 (Q-68) and approval of the integration feasibility report (Phase 3 complete) | Owner (decisions); Claude Code (recorded) |
