# Glossary — Academic Program Assessment System

Definitions follow `docs/PROJECT_SPECIFICATION.md` where it defines a term. Terms marked † are **proposed** in the Phase 1 requirements review and become authoritative only when the related decision is approved (`docs/DECISION_LOG.md`).

## Academic Structure

| Term | Definition |
|---|---|
| **Academic unit** | An organizational unit such as a college or department. Units own programs and courses. |
| **Academic program** | A degree or certificate program (for example, BS Computer Science) with its own PLOs and curriculum. It has a unique internal identifier unrelated to its name. |
| **Academic term** | A scheduled instructional period identified by an institutional **term code** (for example, 202601 = Fall 2025). Term codes are identifiers only. Chronology comes from term dates and an explicit sequence, never from the code. |
| **Academic year** † | An attribute of each term, maintained by the Administrator, grouping terms into a year (for example, Fall 2025 – Summer 2026). |
| **Assessment period** † | Any set of terms over which a calculation or report is produced (a single term, a range, an academic year or a cycle). |
| **Assessment cycle** † | A named span of consecutive terms defined for a program's assessment reporting (for example, a three-year PLO rotation). |
| **Course** | A catalog course (subject + number, such as CSC 201). It is owned by one academic unit and may be included in many programs' curricula without duplication. |
| **Course ownership** | The unit responsible for maintaining a course and its CLOs. This is distinct from **curricular inclusion**. |
| **Curricular inclusion** | An effective-dated association of a course with a program's curriculum, optionally designated required or elective. |
| **Shared course** | A course included in the curricula of more than one program. Its evidence is reused by each program without duplication. |
| **Course section** | A specific offering of a course in a term (for example, CSC 201-01, Fall 2025). It is the unit at which assessment evidence is collected. Section numbers are alphanumeric strings with leading zeros preserved. |
| **Section group** † | A declared set of sections of the *same* course in the same term whose evidence cannot be separated (for example, a combined Canvas shell without section data). It is treated as one assessment context. |
| **CRN** | Course Reference Number. A registrar identifier for a section. |

## Outcomes and Mappings

| Term | Definition |
|---|---|
| **PLO (Program Learning Outcome)** | A program-level statement of expected knowledge, skills or competencies. Also called SLO (Student Learning Outcome) at DSU. Versioned. |
| **CLO (Course Learning Outcome)** | A course-level outcome, stated in the syllabus and maintained by the course-owning unit. Versioned. |
| **Accreditation framework** | A versioned set of outcomes prescribed by an accrediting agency or commission (for example, the ABET Student Outcomes). |
| **Accreditation outcome** | An individual outcome within an accreditation framework. |
| **CLO → PLO mapping** | A program-specific, effective-dated association indicating that a CLO contributes evidence to a PLO in that program. |
| **PLO → accreditation outcome mapping** | An effective-dated association between a program's PLO and an accreditation outcome. |
| **Adoption (of accreditation outcomes)** | A program using a framework's outcomes as its PLOs. Proposed to be represented as PLOs with 1:1 mappings created from the framework text †. |
| **Outcome version** | An immutable revision of an outcome's definition with an effective period. |
| **Correction** † | A non-substantive edit (typo, formatting). It is made in place with an audit entry and creates no new version. |
| **Revision** † | A substantive change in an outcome's meaning. It creates a new version, comparable to the previous one only when explicitly designated. |
| **Replacement** † | A new outcome that supersedes an old one. It is never comparable automatically. |
| **Comparability designation** † | An explicit, justified declaration that two outcome versions may be combined or trended together. |
| **I/R/M levels** † | Introduced / Reinforced / Mastered. An optional, descriptive attribute of a CLO→PLO mapping. It does not affect official calculations. |
| **Expected evidence** † | A Director's designation of which (course, CLO) pairs are expected to be assessed in a term or cycle. It is used to distinguish "not assessed" from "not scheduled". |

## Assessment Instruments and Evidence

| Term | Definition |
|---|---|
| **Assessment instrument** | A measurable activity used to assess CLOs (an exam, assignment, project, rubric-scored task, etc.), belonging to a course section. |
| **Assessment component** | A measurable part of an instrument: its overall score, a question, a rubric criterion, the overall rubric score, a group, or a manually defined part. It has a maximum possible score. |
| **Parent / child component** | A structural relationship in which one component's score includes another's (for example, the overall exam score includes Question 5). Used to detect **overlap**. |
| **Grouped component** | A component formed from several questions or criteria, whose score is the per-student sum. It can be computed only transiently, from data containing per-student rows †. |
| **Assessment observation** | One valid score on one assessment component. It is **not** a student. |
| **Valid observation** | An observation that is included under the approved eligibility rules (for example, it is not missing, excused or a test-student record). |
| **Assessment evidence dataset** | The anonymous collection of observations for one component, in one section (or section group), at one evidence version. Its identity comes from provenance, never from its score values. |
| **Evidence version** | An immutable state of an evidence dataset. A revised import creates a new version. Finalized versions are never altered. |
| **Score-frequency distribution** | The stored form of a dataset: pairs of (exact raw score, count), with the maximum possible score. It contains no ordering or student linkage. |
| **Direct evidence** † | Evidence from evaluated student work or performance. Eligible for official attainment. |
| **Indirect evidence** † | Evidence of perceptions or participation (surveys, self-assessments, completion-graded items). Reported separately and excluded from official attainment by default. |
| **Summary-only evidence** † | A mean and count without a distribution (for example, from legacy records). Not eligible for official attainment. |
| **Mapping (component → CLO)** | An association indicating that a component's evidence measures a CLO. Many-to-many. |
| **Mapping path** | A chain of mappings by which a dataset reaches an outcome (for example, component → CLO 2 → PLO 1). |
| **Duplicate mapping path** | The *same* dataset reaching an outcome by more than one path. It is counted only once in that outcome. |
| **Overlapping components** | *Different* datasets that measure overlapping performance (a parent and its child). Governed by the overlap rules, not by deduplication. |
| **Mapping granularity** | The level at which an instrument is mapped (overall, group or individual items). Under observation weighting it determines the evidence's weight (METH-01). |
| **Reimport** | A repeated import of an instrument. It is classified as a duplicate (ignored), a revised score, a revised definition, a new instrument or a separate administration. |
| **Transient processing** | Short-lived, in-memory handling of identifiable source data during import, after which only sanitized evidence is retained. |
| **Sanitization** | The removal of all student identifiers and linkages from imported data, before anything is persisted. |

## Methodology and Statistics

| Term | Definition |
|---|---|
| **Normalized score** | Raw score ÷ maximum possible score × 5 (the default). The range is 0–5, subject to the cap and floor rules. |
| **N** | The number of valid observations in a dataset or evidence set. |
| **T** | The sum of the normalized values of the valid observations. |
| **Attainment score** | T ÷ N over the relevant distinct eligible evidence: a numerical score on the 0–5 scale. |
| **Observation-weighted aggregation** | Aggregation of ΣT ÷ ΣN over distinct evidence, so that every valid observation counts equally. The default official methodology. |
| **Distinct eligible evidence** | The set of evidence datasets included once in an outcome's calculation, after deduplication and eligibility rules are applied. |
| **Eligibility rules** | The rules determining which datasets contribute to an outcome for a period (finalization, effective mappings, evidence class, etc.). |
| **Pooled score distribution** | The combined frequencies of all distinct eligible observations for an outcome. Its mean equals the official attainment. |
| **Official attainment** | The attainment calculated by the approved default methodology from finalized, eligible evidence. |
| **Preliminary result** | A result that includes unfinalized (submitted or draft) evidence. It is always labelled. |
| **Equal-weighted CLO average (diagnostic)** | The mean of the contributing CLOs' attainment scores, each CLO weighted equally. A diagnostic, never official. |
| **Equal-weighted instrument average (diagnostic)** † | The mean of contributing instruments' attainment, each instrument weighted equally. Proposed to expose granularity effects. |
| **Relative contribution** | A dataset's (or group's) observations as a percentage of the outcome's total distinct observations. |
| **Disproportionate contribution** | A contribution exceeding an approved, configurable threshold share. An indicator, not a finding. |
| **Coverage** | The proportion of mapped (or expected †) CLOs that have valid evidence for a period. |
| **Not assessed / insufficient / incomplete coverage / low attainment** | Four distinct outcome states. They must not be conflated, and no evidence never means zero. |
| **Expected mean attainment (target)** | A target value for an outcome's mean attainment (for example, 3.50). |
| **Observation threshold** | The minimum normalized score an observation must reach to count as "meeting" (for example, 3.00). |
| **Target percentage** | The target share of observations at or above the observation threshold (for example, 75%). |
| **Performance category** | An optional descriptive band (for example, levels 1–5) with approved boundaries. It is distinct from the 0–5 numeric score. |
| **Methodology version** | An identified, immutable set of calculation rules and parameters (normalization, caps, eligibility, overlap rules, statistical conventions). |
| **Snapshot** | An immutable stored copy of a finalized result together with the manifest of the versions used to produce it. |
| **Retrospective analysis** | A recalculation of historical evidence under a different methodology. It never overwrites the original finalized result. |
| **Small population (*k*)** † | A dataset or result with fewer than *k* valid observations, subject to disclosure controls. |

## Roles and Workflow

| Term | Definition |
|---|---|
| **Administrator** | Manages users, the institutional structure, terms, frameworks, methodology configuration and corrections. Has full access. |
| **Director** | Manages assessment for scoped programs, departments or colleges. Access is *manage* or *read-only* †. |
| **Instructor** | Assesses their assigned sections: imports, maps, previews, documents and submits. |
| **Scope** | The academic entities over which a role assignment applies. |
| **Assessment (section)** | The workflow record for one section (or section group) in a term. Statuses: Not Started, In Progress, Submitted, Returned for Revision, Finalized, Not Required †. |
| **Finalization** | An authorized action making a section assessment (or a program report †) immutable and official. |
| **Reopening** | An authorized action that creates a new, editable version of a finalized assessment, preserving the prior version. |
| **Finding** | A documented interpretation of assessment results by an instructor or Director, attached to specific result or report versions. |
| **Analytical indicator** | An automatically generated, rule-based flag (for example, a disproportionate contribution). It is distinct from a finding. |

## External Systems

| Term | Definition |
|---|---|
| **Canvas** | DSU's learning management system. A *source* of assessment data. |
| **Developer key** | A Canvas administrator-issued credential enabling OAuth 2.0 or LTI access for an external application. |
| **Personal access token** | A user-generated Canvas API token carrying that user's full privileges. Proposed never to be stored. |
| **LTI 1.3** | The Learning Tools Interoperability standard for launching external tools from within Canvas. |
| **QTI** | Question and Test Interoperability. An XML format for quiz and question *definitions* (no scores). |
| **Common Cartridge** | A course content package format. Contains definitions, not student scores. |
| **Gradebook CSV** | A Canvas export of per-student assignment scores (identifiable; sanitized on import). |
| **Watermark** | The DSU institutional assessment platform. The *destination* for findings and reports. Corrective actions are managed there. |
| **Watermark-ready package** | An export containing the results, methodology, statistics, visualizations and findings formatted for transfer into Watermark. |

## Project Process

| Term | Definition |
|---|---|
| **SRS** | Software Requirements Specification. Finalized after the open questions are resolved. |
| **MVP** | Minimum Viable Product. The smallest release supporting a complete end-to-end assessment workflow. |
| **ADR** | Architecture Decision Record. |
| **Phase (P1 – P9)** | The approval checkpoints defined in `CLAUDE.md`. |
| **Codex** | The independent reviewing agent. |
