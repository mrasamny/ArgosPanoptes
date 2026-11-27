# Decision Log — Academic Program Assessment System

This log records project decisions, their status and their authority. Approved decisions supersede earlier proposals (`CLAUDE.md`). Only the project owner may approve a decision. The development agent records proposals. Codex's review findings are recorded in `docs/reviews/`, not here.

**Status values**

| Status | Meaning |
|---|---|
| Approved (baseline) | Stated by the owner in `docs/PROJECT_SPECIFICATION.md` or `CLAUDE.md` |
| Approved | Approved by the owner after proposal |
| Proposed | Recommended and awaiting owner decision |
| Rejected | Considered and not adopted |
| Superseded | Replaced by a later decision |

**How to record a decision.** When an open question (`docs/requirements/OPEN_QUESTIONS.md`) is answered, add or update the entry here. Include the date, the approving authority, the rationale and the affected requirement identifiers.

---

## 1. Baseline Decisions (Approved by the Owner Through the Specification and Agent Instructions)

These decisions are fundamental. Under `CLAUDE.md`, changing any of them requires the owner's explicit approval.

| ID | Decision | Source | Date |
|---|---|---|---|
| D-001 | Assessment scores are normalized to a 0-to-5 scale using raw / max × 5 as the default formula. | Spec §5.14.2; `CLAUDE.md` | Baseline |
| D-002 | Observation-weighted aggregation of distinct normalized evidence is the default official methodology at every level. | Spec §4.4, §5.14; `CLAUDE.md` | Baseline |
| D-003 | Attainment is calculated from distinct eligible underlying evidence. Repeated mapping paths are counted once per outcome. | Spec §5.14.7; `CLAUDE.md` | Baseline |
| D-004 | Evidence is stored as anonymous exact score-frequency distributions. No student-linked information is persisted. | Spec §4.1, §5.13; `CLAUDE.md` | Baseline |
| D-005 | Historical versions of evidence, outcomes, mappings and methodologies are preserved. Finalized results are never altered retroactively. | Spec §4.2, §5.20; `CLAUDE.md` | Baseline |
| D-006 | Assessment observations are distinguished from unique students. Unique-student counts are never claimed. | Spec §5.14.1, §5.15; `CLAUDE.md` | Baseline |
| D-007 | Official attainment equals the mean of the corresponding pooled score distribution. | Spec §4.4, §5.15.1; `CLAUDE.md` | Baseline |
| D-008 | Equal-weighted CLO attainment is supported as a diagnostic statistic only. | Spec §5.14.11; `CLAUDE.md` | Baseline |
| D-009 | Potentially disproportionate contributions are identified and reported. | Spec §5.14.12; `CLAUDE.md` | Baseline |
| D-010 | Assessment evidence is stored separately from outcome mappings. | Spec §4.3; `CLAUDE.md` | Baseline |
| D-011 | Modular monolithic architecture, unless an alternative is justified and approved. | Spec §6.3; `CLAUDE.md` | Baseline |
| D-012 | Independence from Canvas and Watermark. Canvas is a source and Watermark a destination. Neither dictates the core design. | Spec §4.5; `CLAUDE.md` | Baseline |
| D-013 | Three primary roles (Administrator, Director, Instructor), with resource-scoped authorization. | Spec §5.2; `CLAUDE.md` | Baseline |
| D-014 | Corrective action planning and closing-the-loop workflows are out of scope (managed in Watermark). | Spec §2.5, §5.18 | Baseline |
| D-015 | Development follows phased approval checkpoints. No production code before requirements, methodology, architecture, database, workflows and the implementation plan are approved. | `CLAUDE.md`; Spec §7 | Baseline |
| D-016 | Synthetic assessment data only in development and testing. No commit, merge or push without explicit authorization. | `CLAUDE.md` | Baseline |
| D-017 | Codex is the independent reviewer. Review findings are evaluated individually, not accepted automatically. | `CLAUDE.md` | Baseline |

---

## 2. Proposed Decisions (Phase 1 — Awaiting Owner Approval)

Each proposal is explained in `docs/requirements/REQUIREMENTS_REVIEW.md` (issue column) and posed as a question in `OPEN_QUESTIONS.md`. Proposals marked **‡** would modify or refine a baseline principle and need explicit approval under `CLAUDE.md`.

| ID | Proposed decision | Issue | Q | Status |
|---|---|---|---|---|
| PD-001 | Use the 9-phase numbering in `CLAUDE.md` as authoritative. The specification's §8 initial deliverables are produced progressively in their respective phases. | GOV-01, GOV-02 | Q-37 | Proposed |
| PD-002 | The project owner decides methodology and policy items, and the institutional body named by the owner ratifies them. | GOV-04 | Q-01 | Proposed |
| PD-003 ‡ | Small-population policy: store all evidence; treat the database as sensitive; suppress distributions and detailed statistics below *k* (default 5, configurable) for non-owning viewers; amend spec §4.1 to state this. Subject to confirmation by DSU's privacy authority. | CON-01, SEC-01 | Q-02 | Proposed |
| PD-004 | Evidence is attached to course sections only in the MVP. The design must allow other assessment contexts later. Combined shells are split per section, or attributed to a declared same-course section group. | CON-02, BR-15 | Q-03, Q-04 | Proposed |
| PD-005 | Keep observation weighting as the official methodology. Add mapping-granularity guidance and warnings, and an equal-weighted-instrument diagnostic. | METH-01, CON-03 | Q-05 | Proposed |
| PD-006 | Overlap rules: same-CLO ancestor/descendant mapping is prohibited; cross-CLO overlap is permitted; overlap is detected and disclosed at every aggregation level. | METH-02 | Q-06 | Proposed |
| PD-007 | A grouped component means a per-student sum computed transiently from a single upload. Grouping is excluded from the MVP. | METH-03 | Q-07 | Proposed |
| PD-008 ‡ | Rubrics with a nonzero minimum level use min–max normalization (or an approved conversion table). Point scores keep raw / max × 5. | METH-04 | Q-08 | Proposed |
| PD-009 | Normalized observations are capped at 5.00 and floored at 0.00, with counts reported. Raw values are stored uncapped. Components with a zero or missing maximum are rejected. | METH-05, BR-05 – BR-07 | Q-09 | Proposed |
| PD-010 | Exceptional-data defaults as listed in the review §5.3 (missing, excused, ungraded, attempts, withdrawn, test student, late penalties, totals). | BR-01 – BR-10, BR-17 | Q-10 | Proposed |
| PD-011 ‡ | Classify evidence as direct or indirect. Only direct evidence contributes to official attainment. | MIS-02, BR-16 | Q-11 | Proposed |
| PD-012 | Adopt a minimal expected-evidence model. A full assessment-plan module is out of scope. | MIS-03 | Q-12 | Proposed |
| PD-013 | Official eligibility: finalized assessments; curriculum and mappings effective in the section's term; direct evidence. | AMB-02 | Q-14 | Proposed |
| PD-014 | Version semantics: corrections are edited in place with an audit entry; revisions create versions (comparable only by explicit designation); replacements are new outcomes; multi-term calculations use term-effective mappings. | AMB-03, AMB-04 | Q-15 | Proposed |
| PD-015 | Accreditation attainment is per program in the MVP. Cross-program institutional frameworks are a future enhancement. | AMB-11 | Q-16 | Proposed |
| PD-016 | Keep three roles. Scope is (role, scope type, access ∈ {manage, read-only}). | AMB-07 | Q-17 | Proposed |
| PD-017 | Cross-program Directors see course-level aggregates only. Section-level results are limited to the instructor, the owning-program Directors and Administrators. | CON-07 | Q-18 | Proposed |
| PD-018 | The owning-program Director finalizes sections. That Director or an Administrator reopens them, with a reason and a new version. Program-report finalization creates an immutable snapshot. | BR-11, MIS-04 | Q-19 | Proposed |
| PD-019 | Exact (rational or fixed-decimal) arithmetic; exact threshold comparisons; zero tolerance between the official result and the pooled mean. | METH-06, AMB-13 | Q-40 | Proposed |
| PD-020 | File-based import (standardized CSV, manual entry, Canvas gradebook CSV) is the MVP import path. The Canvas API is an enhancement after Phase 3 and DSU approval. | TD-01, SIMP-01 | Q-28 | Proposed |
| PD-021 | The Canvas proof of concept uses a sandbox with fabricated students only. | GOV-03 | Q-28 | Proposed |
| PD-022 | Finalized results are both stored as immutable snapshots and verified by recomputation tests. | AMB-10 | Q-38 | Proposed |
| PD-023 | Simplifications SIMP-02 to SIMP-09, as described in the review §8. | SIMP-* | — | Proposed |

---

## 3. Decision History

| Date | ID | Change | By |
|---|---|---|---|
| 2026-11-24 | D-001 – D-017 | Baseline decisions recorded from the specification and `CLAUDE.md` | Claude Code (recorded); Owner (source) |
| 2026-11-24 | PD-001 – PD-023 | Phase 1 proposals recorded | Claude Code |
