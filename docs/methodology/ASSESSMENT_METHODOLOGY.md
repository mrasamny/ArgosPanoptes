# Assessment Methodology Specification — Academic Program Assessment System

| Field | Value |
|---|---|
| Document | `docs/methodology/ASSESSMENT_METHODOLOGY.md` |
| Version | 1.0 (approved) |
| Date | 2026-11-28 (v0.1 – v0.6, v1.0) |
| Phase | Phase 2 — Assessment Methodology Design |
| Author | Claude Code (development agent) |
| Baseline | `PROJECT_SPECIFICATION.md` §5.12 – §5.15 as amended; SRS v1.1 (D-082); decisions D-001 – D-085 |
| Methodology version defined | **M-1.0** (§3) |
| Status | **Approved by the owner (D-085) and ratified by OIE (D-084, D-085), 2026-11-28.** Phase 2 is complete. Any change to an MR rule requires a new methodology version, owner approval and OIE ratification (MR-40). |

## 1. Introduction

### 1.1 Purpose

This document is the formal specification of the assessment methodology required by spec §7 Phase 2. It:

- states the default methodology as numbered, testable rules (§3);
- evaluates each element the specification lists (§4);
- gives the twelve required worked examples (§5);
- identifies every change from the methodology described in the specification (§6);
- lists the decisions needed (§7).

The calculation engine (Phase 4 onward) implements these rules. Its tests use the examples in §5 as independently verified expected results (spec §7 Phase 8).

### 1.2 Relationship to Approved Decisions

Most methodology questions were decided in Phase 1. This document **applies** those decisions; it does not reopen them. Under D-018, the Office of Institutional Effectiveness (OIE) ratifies methodology decisions. The Phase 1 methodology decisions it applies are ratified (D-084, relayed by the owner). OIE also ratified the rules this document adds (§6, C-08 – C-12; D-085).

| Topic | Decisions applied |
|---|---|
| Normalization, cap and floor, invalid maxima | D-001, D-025, D-026, D-058 |
| Exclusive Total/Items selection mode | D-022, D-023, D-065 (R-01) |
| Exceptional-data precedence | D-027, D-059 (R-02) |
| Official eligibility; direct and indirect evidence | D-028, D-031 |
| Versions, comparability, term-effective mappings | D-032, D-038 |
| Targets, diagnostic and warning thresholds | D-039, D-077 |
| Statistical conventions; exact arithmetic | D-057 |
| Group-graded instruments | D-063 |
| Performance categories; additional disclosures | D-081, D-082 |
| Small-population retention and display | D-064 – D-074 (R-03, §13.3) |
| Grouped components (excluded from the MVP) | D-024 |
| I/R/M levels (descriptive only) | D-056 |

### 1.3 Notation

| Symbol | Meaning |
|---|---|
| *x* | A normalized observation, 0 ≤ *x* ≤ 5 |
| *N*(d), *T*(d) | Valid observation count and sum of normalized values of evidence dataset d |
| *A* = *T*/*N* | Attainment |
| E(o) | The set of **distinct** eligible evidence datasets reaching outcome o in the selected period |
| ΣT, ΣN | Sums over E(o) |

An **evidence dataset** is the anonymous frequency distribution of one component in one section (or section group) at one evidence version (spec §5.14.1). Its identity is its provenance, never its values (EVD-006).

All numbers in this document are synthetic. Results are shown rounded half-up to two decimals; every calculation uses exact values.

## 2. Summary of the Default Methodology

The default methodology of spec §5.14.16 is **retained**. Observation-weighted pooling of distinct evidence is used at every level. It is the only aggregation under which one pooled distribution's mean equals official attainment at every level, and it composes exactly through ΣT/ΣN.

| Level | Calculation (M-1.0) | Spec | Change from the spec |
|---|---|---|---|
| Observation | raw / max × 5; min–max for nonzero-minimum rubrics; capped at 5, floored at 0 | §5.14.2 | Min–max, cap and floor added (approved, D-025, D-026, D-058) |
| Component | *T*/*N* over valid observations | §5.14.3 | None |
| Section CLO | ΣT/ΣN over E(CLO, section) | §5.14.4 | Exclusive selection mode replaces overlap rules (D-022) |
| Course CLO | ΣT/ΣN over E(CLO, course, term) | §5.14.5 | None |
| Program PLO | ΣT/ΣN over E(PLO, program, period) | §5.14.6 | None |
| Accreditation outcome | ΣT/ΣN over E(outcome, program, period); equal to PLO attainment under 1:1 adoption | §5.14.9 | Per program (D-033); post-MVP (D-060) |
| Multi-term | ΣT/ΣN over compatible evidence across the period's terms | §5.14.14 | Compatibility rules defined (§3.7); post-MVP |
| Pooled distribution | Frequencies of the observations in E(o) | §5.15.1 | None |
| Diagnostic | Unweighted mean of course-level CLO attainment over assessed CLOs | §5.14.11 | Definition and thresholds fixed (D-039, D-077) |

## 3. Methodology Rules (M-1.0)

Rules are numbered MR-nn. Each cites its source. A change to any rule creates a new methodology version (MR-40).

### 3.1 Observations and Normalization

- **MR-01 Normalization.** A valid raw score *r* on a component with maximum *m* > 0 normalizes to *x* = *r*/*m* × 5 (D-001).
- **MR-02 Nonzero-minimum rubrics.** A component with a recorded minimum *a* > 0 (a rubric whose lowest level is above zero) normalizes to *x* = (*r* − *a*)/(*m* − *a*) × 5 (D-025, D-058). The lowest level maps to 0.00 and the highest to 5.00.
- **MR-03 Cap and floor.** *x* is capped at 5.00 and floored at 0.00 **per observation, before any summation or pooling**. Capped and floored observations are counted. Raw values are stored uncapped (D-026).
- **MR-04 Invalid components.** A component with a missing or zero maximum, or with *m* ≤ *a*, is rejected as non-assessable. Non-numeric grades (letters, pass/fail, complete/incomplete) are excluded unless an approved conversion exists (D-025, D-026).
- **MR-05 Exact arithmetic.** Raw scores and maxima are stored as exact decimals. Normalized values, sums, means and threshold comparisons are computed with exact rational arithmetic. Floating point is used only for display and for the standard deviation (D-057).

### 3.2 Valid Observations and Exceptional Data

- **MR-06 Precedence.** Each source record is classified by the R-02 precedence, first match wins (D-027, D-059):
  1. Test Student;
  2. withdrawn (even with a score);
  3. excused (even with a score);
  4. a numeric score present, including an auto-assigned 0, makes it **valid**;
  5. missing;
  6. ungraded;
  7. no score.
- **MR-07 Exclusions are not zeros.** Excluded records are tallied by reason in the evidence metadata and never counted as observations. An actual 0 is a valid observation. Missing data is never zero.
- **MR-08 Attempts and penalties.** The attempt Canvas records as the grade is used. Pre-late-penalty scores are used where the source provides them (R-02).
- **MR-09 Non-mappable columns.** Course totals and assignment-group totals cannot be mapped (R-02).
- **MR-10 Empty datasets.** A dataset with *N* = 0 has no calculable attainment. It contributes nothing to any sum and is never treated as 0.

### 3.3 Retention Eligibility (Small Populations)

- **MR-11 Non-retention.** Evidence from a section (or section group) with fewer than 5 eligible students is never stored and contributes to no calculation. A withheld-evidence record is kept, without counts or scores (D-064, D-066, D-069 – D-073).
- **MR-12 Retained small datasets.** A section with 5 or more eligible students is retained in full, including components with fewer than 5 observations (D-066). Their display is governed by R-03 (D-065).
- **MR-13 Purge on correction.** A correction establishing fewer than 5 eligible students purges the section's evidence and reissues affected snapshots (D-070).

### 3.4 Mapping and Evidence Selection

- **MR-14 Exclusive selection mode.** For each instrument in a section, either exactly one total-level component or any item-level components are mapped to CLOs, never both (D-022). Within an instrument, no observation can therefore reach any outcome twice through a total and its items.
- **MR-15 Direct evidence only.** Only direct evidence contributes to official attainment. Indirect evidence (for example, graded surveys) may be reported separately, labelled as indirect (D-028).
- **MR-16 Official eligibility.** Official results use only finalized section assessments, the curriculum and mappings effective in each section's term, and direct evidence. Preliminary results use the same engine on unfinalized evidence and are labelled preliminary (D-031).
- **MR-17 Term-effective mappings.** Each section uses the CLO versions and the CLO→PLO and PLO→accreditation mappings effective at its term's sequence. Sessions use their parent term's versions (D-030, D-032, R-04).
- **MR-18 Unconfirmed shared mappings.** After a shared CLO is revised, another program's unconfirmed mappings to it are excluded from that program's terms after the revision (D-038).
- **MR-19 Group-graded instruments.** A group-graded instrument contributes one observation per student as recorded. It is flagged and disclosed in contribution analysis (D-063). The per-group alternative is analyzed in §4.9.

### 3.5 Aggregation and Deduplication

- **MR-20 Distinct evidence.** For any outcome o, E(o) is the **set** of eligible datasets that reach o through any mapping path. A dataset reaching o through several paths (several components → CLOs, CLOs → PLO, PLOs → accreditation outcome) appears in E(o) once.
- **MR-21 One formula at every level.** *A*(o) = Σ*T*(d) / Σ*N*(d) over d ∈ E(o). Levels differ only in how E(o) is selected (CAL-016):

| Level | E(o) contains the eligible datasets… |
|---|---|
| Section CLO | of the section, mapped to the CLO |
| Course CLO | of all the course's sections (and section groups) in the period, mapped to the CLO |
| Program PLO | of all sections in the period, mapped to any CLO that the program maps to the PLO |
| Accreditation outcome | of all sections in the period, reaching any of the program's PLOs mapped to the outcome |

- **MR-22 Never average averages.** No level is computed from rounded or unrounded lower-level means. Sums *T* and counts *N* are always taken from datasets.
- **MR-23 Reuse across outcomes and programs.** A dataset may contribute to several CLOs, PLOs, programs and accreditation outcomes. Deduplication applies only **within** one outcome's calculation.
- **MR-24 Shared courses.** Each program's PLO results use the same evidence of a shared course through that program's own mappings. Results represent the assessed sections, not the program's students (spec §5.14.8).
- **MR-25 Section groups.** Evidence attributed to a section group is one set of datasets of the group. The group counts as one unit for small-population purposes (MR-11) and is included once in the course level (D-021). **Reporting unit.** Wherever a rule reports per section (MR-41, MR-45), the reporting unit is the section **or** the section group. Group evidence is shown once, as a labelled group row (for example, "CSC 201-01/02 (combined)"), with the group's *N*, mean, instruments and share. It is never divided among, or repeated for, the member sections, because their individual counts cannot be recovered. Example: group CSC 201-01/02 (*N* 10, *T* 35) and section 03 (*N* 20, *T* 80) give course CLO 1 = 115/30 = 3.83, shown as two units with shares of 33.33% and 66.67%, totalling *N* = 30. *(v0.3, REV-008)*
- **MR-26 Coverage and status.** Each outcome result has one status (CAL-017):
  - *not assessed:* no eligible dataset reaches o;
  - *insufficient evidence:* datasets reach o, but none has a valid observation (Σ*N* = 0);
  - *incomplete coverage:* attainment is calculated, but some mapped (or expected) CLOs have no valid observations. The result is shown with this status;
  - otherwise a calculated attainment, which may be below target.

  The result reports "assessed CLOs *n* of *m* mapped" (and "*n* of *e* expected" where designated). An unassessed CLO never contributes 0. Withheld sections are listed separately from sections never imported.

### 3.6 Statistics and Distributions

- **MR-27 Pooled distribution.** The official distribution of an outcome is the sum of the frequency tables of E(o). Its mean equals *A*(o) exactly (STA-005).
- **MR-28 Instrument-level distribution.** The selection rule required by spec §5.15.1 (AMB-09, updated for R-01) depends on the instrument's mode:
  - *Total mode:* the distribution of its total-level component;
  - *Items mode:* the pooled distribution of its mapped item-level components;
  - *no mappings, exactly one total-level component:* that component, labelled "unmapped";
  - *no mappings, several total-level components* (for example, an assignment score and a rubric total, CMP-004): **no single instrument distribution**. Each total-level component's distribution is shown separately, labelled with its component name. They are never pooled, and none is chosen automatically. *(v0.3, REV-008)*
  - *no mappings, no total-level component:* the pooled distribution of **all** its item-level components, labelled "unmapped". Each item's own distribution is also available (component level). With no total present, pooling the items counts no observation twice. Example: items Q1 (*N* 30) and Q2 (*N* 28) give an instrument distribution of *N* 58. *(v0.3, REV-008; pooled v0.4, REV-009)*

  In Total and Items modes the choice is unambiguous: MR-14 allows exactly one mapped total-level component, or only item-level components.
- **MR-29 Statistics reported.** For each distribution: *N*; number of datasets; mean; median; Q1 and Q3; population standard deviation; minimum and maximum; the frequency table; and the percentage of observations at or above the observation threshold.
- **MR-30 Conventions.** These conventions apply (D-057):
  - **Standard deviation:** population SD, σ = √(Σ*f*(*x* − *A*)²/*N*), describing the observations.
  - **Quantiles:** Hyndman–Fan type 7 on the sorted observations. With *h* = (*N* − 1)*p* + 1, Q(*p*) = *x*₍⌊*h*⌋₎ + (*h* − ⌊*h*⌋)(*x*₍⌊*h*⌋₊₁₎ − *x*₍⌊*h*⌋₎). **When *h* is an integer, Q(*p*) = *x*₍*h*₎, and no next observation is used.** This covers *N* = 1, where *h* = 1 for every *p*: a single observation of 2.50 has Q1 = median = Q3 = 2.50, minimum = maximum = 2.50 and population SD 0. With *N* = 0, no statistic is calculable (MR-10). *(v0.3, REV-008)*
  - **Thresholds:** inclusive (≥), compared exactly.
  - **Rounding:** half-up to two decimals, applied only at presentation, to the exact value.
  - **Precision:** there is no tolerance; official means and pooled means are equal exactly.
- **MR-31 Histograms.** Histogram bins are display aids. Means are never computed from bins.
- **MR-32 Observations, not students.** Counts are labelled "observations". Unique students are never reported across components, instruments, sections or courses. A section's stored student count (D-071) may be shown for that section only, and never summed.
- **MR-33 No inferential statistics.** No confidence intervals, significance tests or claims of sampling precision (STA-010). Reports carry the limitations statement (§4.17).

### 3.7 Periods and Multi-Term Aggregation

- **MR-34 Periods.** A period is an explicit set of terms (with or without sessions), never a date range (D-030, R-04).
- **MR-35 Multi-term pooling.** Over a multi-term period, *A*(o) = ΣT/ΣN over E(o) across all the period's terms, with each section using its own term-effective mappings (MR-17). Term results are never averaged (spec §5.14.14). *Multi-term aggregation is post-MVP (CAL-012); this rule fixes its definition now.*
- **MR-35a Settings across terms.** Every configured value is effective by term (MR-40): the three targets and the observation threshold (MR-38), performance categories (MR-44), the diagnostic-difference and low-N thresholds (MR-39), and the instrument and course warning thresholds (MR-43). Over a multi-term period, attainment, *N*, the distribution and contribution shares are always pooled. The diagnostic value and coverage are pooled **when available under MR-39a**; when a contributing CLO's versions are not comparable, they are shown per term instead, while official attainment still pools. Each **comparison** with a configured value is then treated separately: *(v0.3, REV-008; extended v0.4, REV-009; qualified v0.6, REV-011)*
  - **If the values that comparison uses are identical in every term** of the period, it is made once on the pooled figures.
  - **If any of them differs,** no single pooled verdict is given for that comparison. It is shown per term instead, each term's figures compared with that term's own values, and labelled "Settings changed during this period". Comparisons whose values did not change are still made once on the pooled figures.

  | Comparison | Values it uses |
  |---|---|
  | Mean target met | Mean target |
  | % at or above threshold; percentage target met | Observation threshold, percentage target |
  | Category percentages | Category set |
  | Diagnostic flag | Diagnostic-difference threshold |
  | Low-N marker | Low-N threshold |
  | Instrument and course warnings | Instrument and course warning thresholds |

  - **Target example:** Fall has 10 observations of 3.50 with threshold 3.00; Spring has 10 observations of 3.50 with threshold 4.00. The pooled attainment is 70/20 = 3.50. The report shows Fall: 100% at or above 3.00, and Spring: 0% at or above 4.00, with the label. It shows no combined percentage.
  - **Diagnostic example:** the period's pooled official attainment is 4.27 and its diagnostic 3.25, a difference of 1.02. The diagnostic threshold is 0.50 in Fall and 1.10 in Spring. The report shows the pooled values and the 1.02 difference without a flag, plus each term's own official, diagnostic, difference and flag under that term's threshold, with the label. It never reports "flagged" or "not flagged" for the 1.02.
  - Configured values in finalized term results are unchanged (MR-40).
- **MR-36 Compatibility.** Evidence from different terms is pooled for an outcome only if all the following hold; otherwise results are reported separately, per compatible group:
  - **Outcome identity:**
    - corrections of the same outcome are always compatible;
    - a *revision* is compatible only if designated comparable when it was made (D-032);
    - a *replacement* is a new outcome and is never pooled with its predecessor.
  - **Methodology:** the same methodology version applies to all the evidence (MR-40).
  - **Program:** the same program, for PLOs and accreditation outcomes.
- **MR-37 Course-level CLO versions.** Sections bound to different CLO versions are pooled only under MR-36 (spec §5.14.5).

### 3.8 Targets, Diagnostics and Contribution

- **MR-38 Targets.** There are three independent measures (D-039, BR-R11). Each resolves separately through the precedence institution → program → outcome, effective by term:
  - a mean target (default 3.50), compared with *A*(o);
  - an observation threshold (default 3.00);
  - a percentage target (default 75%), compared with the percentage of observations at or above the threshold.

  Meeting one never implies meeting another.
- **MR-39 Diagnostic.** The equal-weighted CLO diagnostic of a PLO is the unweighted mean of the course-level pooled attainment of each mapped CLO with at least one valid observation in the period. It is reported with:
  - per-CLO N;
  - a low-N marker (default threshold 10);
  - "*n* of *m* mapped CLOs assessed";
  - a flag when |official − diagnostic| ≥ the configured threshold (default 0.50).

  Thresholds are institution-wide Administrator settings (D-039, D-077). The diagnostic never replaces official attainment.
- **MR-39a Diagnostic and coverage across non-comparable CLO versions.** Over a multi-term period, a PLO's official attainment may pool across terms (MR-36) even when a contributing CLO was revised without a comparability designation. That CLO then has no single course-level pooled attainment (MR-37). In that case: *(v0.5, REV-010)*
  - **Official attainment** is still pooled over the period.
  - **No pooled diagnostic is given.** The diagnostic, its difference and its flag are shown **per term** instead, each computed as in MR-39 from that term's CLO versions. A term binds each section to exactly one CLO version (MR-17), so every per-term diagnostic is defined. The pooled diagnostic is labelled: "Pooled diagnostic not available: CLO *x* was revised during this period and its versions are not comparable."
  - **Coverage ("*n* of *m*")** is likewise shown per term, with the same label.
  - **When every contributing CLO's versions are comparable** (MR-36), the diagnostic and coverage are pooled, and *m* counts each CLO once over all its comparable versions. A CLO mapped to the PLO in only some of the period's terms is included in *m*.
  - **Why no pooled value.** Counting the versions as two CLOs, combining them, or dropping the CLO would each give a different diagnostic, and choosing among them is not a calculation rule. In the example below, those choices give 2.92, 3.13 and 3.75 respectively.
  - **Example.** PLO 1 is unchanged over Fall + Spring. CLO A is unchanged: Fall *N* 40, *T* 160; Spring *N* 40, *T* 140. CLO B v1 is used in Fall (*N* 20, *T* 60); B is then revised to v2, not designated comparable, and v2 is used in Spring (*N* 20, *T* 40).
    - Official PLO 1 over the period: 400/120 = **3.33**.
    - Fall: official 220/60 = 3.67; diagnostic (4.00 + 3.00)/2 = 3.50; difference 0.17; coverage 2 of 2.
    - Spring: official 180/60 = 3.00; diagnostic (3.50 + 2.00)/2 = 2.75; difference 0.25; coverage 2 of 2.
    - Period: no pooled diagnostic or coverage, with the label.
- **MR-40 Methodology version.** Every result records the methodology version (M-1.0), the evidence and mapping versions, and the **configured values** it used (CAL-015): targets, diagnostic and warning thresholds, and performance categories. Changing an MR rule creates a new methodology version, approved by the owner and ratified by OIE. Changing a configured value does **not**: configured values are settings, effective by term, recorded with each result, and never alter a finalized result or the findings linked to it (MR-38, MR-39, MR-43, MR-44). Results under different versions are labelled when shown together (HIS-003).
- **MR-41 Contribution analysis.** For each outcome, report:
  - each distinct dataset's *N*, mean and share *N*(d)/ΣN;
  - each instrument's mode, mapped item count, observations and share;
  - each course's share; and, **post-MVP**, each reporting unit's (section or section group, MR-25) share (these groupings do not overlap; CAL-022 partial) *(v0.3, REV-008)*;
  - contributing CLOs (listed; coverage percentages are post-MVP, MR-42);
  - group-graded flags;
  - the **dichotomous share**: the percentage of the outcome's observations that come from datasets whose valid observations are all 0.00 or 5.00. Such datasets drive "% ≥ threshold" (D-082).
- **MR-42 Overlapping CLO contributions.** A dataset reaching a PLO through several CLOs belongs to each of those CLOs. CLO-level figures are therefore **coverage** percentages (the share of the PLO's observations reaching it through that CLO), may sum to more than 100%, and are never displayed as a pie or stacked bar. Instrument, course and unit shares are exclusive and may be. **Release:** in the MVP, contributing CLOs are listed without percentages, and no CLO-level figure is presented as a share summing to 100% (AC-25.3). CLO coverage percentages and charts are post-MVP (CAL-022 partial). *(v0.3, REV-008)*
- **MR-43 Warnings.** An instrument share ≥ 50% or a course share ≥ 60% of an outcome's observations is flagged as a rule-based indicator, not a finding. Thresholds are configurable (D-039, D-077).
- **MR-44 Performance categories.** A program's performance categories are an ordered set of contiguous intervals on the 0 – 5 normalized scale, each with a label and an inclusive lower bound, covering 0 – 5 exactly once, with the top category including 5.00 (D-081):
  - **Who sets them:** a Director with manage scope over the program. They are configurable and updatable.
  - **Initial values:** every program starts with Exceeds ≥ 4.00; Meets 3.00 – < 4.00; Approaching 2.00 – < 3.00; Below < 2.00.
  - **Updates** take effect by term, are audited, and never change a finalized result or finding. Each result records the category set it used (MR-40).
  - **Calculation:** the percentage of observations in each category comes from the exact pooled distribution, with exact comparisons (MR-30), never from histogram bins.
  - **Labels** are descriptive and are never presented as numeric scores (spec §5.14.2).
  - *Release:* STA-008 remains desirable and post-MVP; the data model accommodates it from the MVP.
- **MR-45 Course reports across sections.** Course-level reports show each reporting unit's (section or section group, MR-25) instruments and observation counts. A section comparison carries a note when the sections' instrument sets differ (D-082).

## 4. Evaluations Required by Spec §7 Phase 2

### 4.1 The Normalization Formula

**Evaluation.** Raw / max × 5 is appropriate for point-based scores. It is linear, preserves ratios to the maximum, maps 0 to 0 and composes with ΣT/ΣN. Its weaknesses, and how M-1.0 handles them:

| Weakness | Effect | M-1.0 treatment |
|---|---|---|
| Rubrics with lowest level 1 | Level 1 of 4 normalizes to 1.25, inflating the floor | Min–max (MR-02): 1 of 1 – 4 → 0.00; 3 → 3.33 |
| Extra credit (11/10) | 5.50 would leave the 0 – 5 scale | Capped at 5.00, counted (MR-03) |
| Penalties (−1/10) | Negative values | Floored at 0.00, counted (MR-03) |
| Zero or missing maximum | Division by zero | Rejected (MR-04) |
| Ordinal rubric levels | Equal spacing between levels is assumed | Documented limitation (§4.17) |
| Floating point (0.44/0.55 × 5 = 3.9999999999999996) | Wrong threshold decisions | Exact arithmetic (MR-05) |
| Dichotomous items (0 or 5 only) | Bimodal distributions; "% ≥ 3.00" equals proportion correct | Documented; dichotomous share disclosed (MR-41, D-082) |

**Recommendation.** Retain the formula as refined by the approved decisions. No further change.

### 4.2 Observation-Weighted Aggregation

**Strengths:**

- one formula at every level (MR-21);
- exact composition: course = ΣT/ΣN of its sections, and so on upward;
- a pooled distribution whose mean is the official result at every level (MR-27);
- deduplication is a set operation on datasets (MR-20);
- it uses only anonymous frequency tables, consistent with the privacy model.

**Weaknesses** (spec §5.14.10):

- observations are not students, and repeated measures dominate;
- the number of mapped components acts as an implicit weight (§4.9);
- large sections and instrument-heavy courses dominate.

These are disclosed, not corrected (MR-39, MR-41 – MR-43).

**Recommendation.** Retain as the official default (spec §5.14.11; CAL-025 alternatives are future, §4.16).

### 4.3 Section-Level and Course-Level CLO Attainment

- **Section level** pools the section's mapped datasets (Example 2). Averaging component means instead weights a 28-observation lab like a 30-observation exam question. The difference is small there (3.62 against 3.61), but grows with unequal *N*.
- **Course level** pools sections (Example 3). Averaging section means gives 3.15 against the correct 3.02. Pooling from **rounded** section means gives 3.03, which is why MR-22 forbids it.
- **Comparability across sections.** Sections that used different instruments are pooled validly, but are not like-for-like. Course reports therefore show each section's instruments and observation counts (MR-45; METH-13, D-082).

### 4.4 Program-Level PLO Attainment

PLO attainment is computed directly from E(PLO), never from CLO results (MR-22). Without overlap, the CLO-weighted form of spec §5.14.6 gives the same result (Example 4: 4.00). With overlap, only the direct form is correct (Example 5: 3.50, against 3.67 if CLO results were combined). For shared courses, each program's result uses its own mappings over the same evidence (Example 6).

### 4.5 Accreditation Outcome Aggregation

- **Per program** (D-033). E(outcome) is the union of E(PLO) over the program's PLOs mapped to the outcome, deduplicated (MR-20).
- **Never averaged.** Averaging the PLO results (Example 7: 3.11) or weighting them by PLO *N* (3.23) double-counts shared datasets. The correct value is 3.30.
- **1:1 adoption.** When a program adopts a framework's outcomes 1:1, as the CS pilot does with ABET (D-060), E(outcome) = E(PLO), and accreditation attainment **is** PLO attainment. No further aggregation is performed (spec §5.14.9).
- **Release.** Accreditation-organized calculation is post-MVP (CAL-011). This rule fixes the definition now.

### 4.6 Aggregation Across Terms

Multi-term pooling (MR-35) uses each section's term-effective mappings, so a mapping added in Spring does not reach Fall evidence (Example 10). Term means are never averaged (Example 11: pooled 3.83 against an average of term means of 4.05). Compatibility (MR-36) keeps revised-but-not-comparable outcomes and different methodology versions apart. Accelerated sessions join their parent term when the period includes sessions (R-04: 207/57 = 3.63). When any configured value used by a comparison (target, threshold, category, diagnostic or warning threshold) changed during the period, that comparison is shown per term under each term's own values (MR-35a). When a contributing CLO was revised without a comparability designation, the PLO's official attainment still pools, but its diagnostic and coverage are shown per term (MR-39a).

### 4.7 Evidence Deduplication Rules

1. Dataset identity is provenance: source, component, section (or group) and evidence version (EVD-006). Equal score distributions from different components are different datasets.
2. E(o) is a set; membership is decided per outcome calculation (MR-20).
3. Only the **current** evidence version of a component in a section is eligible. A revision replaces, never adds (IMP-009, AC-16.2). A new administration is a different dataset only when the user declares it.
4. Exact duplicate imports are rejected before storage (AC-16.1).
5. Deduplication never claims to deduplicate *students*; that is impossible without linkage (§4.17).

### 4.8 Overlapping Assessment Components

Under the exclusive selection mode (MR-14), within-instrument overlap (a total and its own items reaching the same outcome) cannot occur. The general overlap rules of spec §5.14.4 step 4 are therefore not needed (D-023; CAL-024 rejected). Two kinds of overlap remain, and both are handled:

| Remaining case | Treatment |
|---|---|
| One dataset mapped to several CLOs of the same PLO | Counted once in the PLO (MR-20; Example 5) |
| Different instruments measuring the same students (exam and project) | Not overlap: separate evidence, counted separately. Disclosed as repeated measures (MR-32, §4.17). |

Grouped components (summed per student) are excluded from the MVP (D-024).

### 4.9 Potential Unintended Weighting

| Source (spec §5.14.10) | Effect on official attainment | Mitigation in M-1.0 |
|---|---|---|
| Number of mapped components per instrument | An instructor's Items/Total choice can move a PLO by more than 1 point (Example 8: 4.27 against 3.25) | Mode, mapped item count and share disclosed (MR-41); instrument warning (MR-43); diagnostic (MR-39) |
| Number of instruments per course | Courses with many assessments dominate | Course share and warning (MR-41, MR-43) |
| Unequal section sizes | Larger sections weigh more | Correct for observation weighting; section shares disclosed |
| Instructor assessment practices | Section results not like-for-like | Per-section instrument disclosure (MR-45, D-082) |
| Coverage differences across CLOs | Well-assessed CLOs dominate | Diagnostic; "*n* of *m* CLOs assessed" (MR-26, MR-39) |
| Educational significance | A capstone weighs as little as one exam question | Not measurable; disclosed via contribution analysis. Configurable weights are future (CAL-025). |
| Repeated measurement of the same students | Observations exceed students | "Observations" wording; no inferential statistics (MR-32, MR-33) |
| Group-graded work | A team's work counts once per member | Flag and disclosure (MR-19). See below. |

**Group-graded instruments: option (b) analysis (D-063).** In a synthetic example, team A (5 members) scores 5.00 and team B (3 members) scores 2.00:

- option (a), per student as recorded: (5 × 5.00 + 3 × 2.00)/8 = **3.88**;
- option (b), per group: (5.00 + 2.00)/2 = **3.50**.

Option (b) counts each piece of work once, but it:

- needs group membership during import, which only some sources provide;
- makes an observation mean "a team" for some instruments and "a student" for others, so *N* is no longer homogeneous;
- reduces the instrument's weight.

**Recommendation: keep option (a)** for M-1.0, as approved, with flag and disclosure. Revisit if Phase 3 shows that Canvas exports group membership reliably.

### 4.10 Statistical Measures

| Measure | Assessment value |
|---|---|
| *N* (observations) and number of datasets | The size and breadth of the evidence. Small *N* signals instability. Many datasets with small *N* each suggest broad but thin coverage. |
| Mean | The official attainment; comparable with the mean target |
| Median, Q1, Q3 | A robust centre and spread, less affected by a few zeros; shows skew (mean below median indicates a tail of low scores) |
| Population SD | Typical deviation of observations; describes the evidence, not a population |
| Minimum and maximum | Detects floors and ceilings (many 5.00s indicate a ceiling effect) |
| Frequency table and histogram | The shape; shows bimodal (dichotomous) items |
| % at or above the threshold | The percentage target measure; never "% of students" |

Percentiles other than quartiles, and categories (§4.15), use the same conventions (MR-30). Categories are post-MVP (STA-008).

### 4.11 Pooled Score Distributions

The pooled distribution of o is the sum of the frequency tables of E(o) (MR-27). Because it is built from the same distinct datasets as the official sum, its mean equals the official attainment exactly (Example 12: 953/264 at both). Approximating the mean from histogram bin midpoints gives 3.57 instead of 3.61, which is why MR-31 applies. Diagnostic distributions (spec §5.15.3, STA-009, post-MVP) must be visually and textually distinct from the official distribution.

### 4.12 Contribution Analysis

Contribution analysis follows MR-41 – MR-43. For spec §5.14.12's request for visualization methods, the recommendations are:

- **Exclusive groupings:** a sorted bar chart of shares, summing to 100%, with the warning thresholds drawn as lines. In the MVP: datasets, instruments and courses. Post-MVP: reporting units (sections or section groups).
- **CLO contributions (post-MVP):** a separate bar chart of *coverage* percentages, labelled "may sum to more than 100%". Each bar is split into evidence unique to that CLO and evidence shared with other CLOs of the PLO. In the MVP, CLOs are listed without percentages.
- **No pie charts** for CLO contributions.

*Release scope corrected in v0.3 (REV-008 METH-001-04): v0.2 implied section shares and CLO coverage charts in the MVP, beyond CAL-022's approved partial scope.*

### 4.13 Diagnostic Attainment Measures

The equal-weighted CLO diagnostic (MR-39) detects disproportion **between** CLOs (Example 4: 4.00 official against 3.58 diagnostic). Its limits:

- **It does not detect weighting within a CLO.** In Example 8 the diagnostic happens to differ only because the exam and the capstone map to different CLOs. Instrument shares and warnings cover this case.
- **Small-N CLOs carry full weight.** A CLO with N = 3 counts as much as one with N = 300; hence the low-N marker.
- **Expected outcome:** a large difference is an indicator for review, never evidence of invalid assessment (spec §5.14.11).

**Additional disclosures (Q-62, accepted, D-082).** Two disclosures recommended in Phase 1 (METH-12, METH-13) are added in the MVP. They change no calculation:

- **(a)** the dichotomous share of each outcome's observations (MR-41), because dichotomous datasets drive "% ≥ threshold";
- **(b)** each section's instruments and observation counts in course-level reports, with a note on section comparisons when instrument sets differ (MR-45).

### 4.14 Missing and Exceptional Data

| Case (spec §5.14.13) | Rule |
|---|---|
| Missing submissions | Excluded unless a numeric score (including an auto-zero) is present (MR-06) |
| Excused | Excluded, even with a score |
| Ungraded | Excluded |
| Actual zero | Valid observation at 0.00 |
| Multiple attempts | The attempt Canvas records as the grade (MR-08) |
| Extra credit; negative scores | Capped at 5.00; floored at 0.00; counted (MR-03) |
| Invalid or zero maximum | Component rejected (MR-04) |
| Empty instruments or components | *N* = 0, no calculable attainment, never 0 (MR-10) |
| Withdrawn students | Excluded where identifiable (MR-06). Otherwise counted if scored, a documented limitation. |
| Components with different *N* | Correctly weighted by ΣT/ΣN |
| CLOs not assessed | Excluded from sums and from the diagnostic; counted in "*n* of *m*" (MR-26) |
| PLOs with incomplete coverage | Status "incomplete coverage" (MR-26) |
| Sections below 5 students | Evidence withheld, recorded and reported in coverage (MR-11) |

The expected-evidence model (MAP-006, D-029) distinguishes CLOs that should have been assessed from those not scheduled.

### 4.15 Attainment Targets and Performance Categories

**Targets** are fixed by MR-38. A result can meet one measure and fail another. In Example 9, the mean of 3.61 meets the 3.50 target and 89.29% at or above 3.00 meets the 75% target. Example 12's 79.55% also meets it, but a distribution of 3.61 made of many 5.00s and 0.00s could fail it.

**Performance categories** (STA-008, desirable, post-MVP) are defined by MR-44 (Q-61, amended by the owner, D-081):

- **Program Directors set the thresholds**, not OIE. They are configurable and updatable per program.
- **Updates never change finalized results or findings.** Each result records the category set it used.
- **Initial values** are the set below, which applies to every program until its Director changes it:

| Category | Interval |
|---|---|
| Exceeds | 4.00 – 5.00 |
| Meets | 3.00 – < 4.00 |
| Approaching | 2.00 – < 3.00 |
| Below | 0.00 – < 2.00 |

Applied to Example 9's distribution (N = 28): Exceeds 18 (64.29%), Meets 7 (25.00%), Approaching 0 (0.00%), Below 3 (10.71%). The four percentages sum to 100%, because categories partition the scale.

### 4.16 Alternative Calculation Methodologies

Applied to Example 8 (Items mode; exam CLO 1 with N 300, mean 4.50; capstone CLO 2 with N 30, mean 2.00):

| Method | Result | Assessment |
|---|---:|---|
| **Observation-weighted (default)** | **4.27** | Exact pooling; distribution-consistent; sensitive to mapping granularity |
| Equal CLO weighting | 3.25 | Removes between-CLO dominance; a small-N CLO gets full weight; needs a weighted distribution to stay distribution-consistent (METH-11) |
| Equal instrument weighting | 3.25 | Removes granularity effects; rejected as a diagnostic by the owner (CAL-021) |
| Equal course weighting | 3.25 when each instrument is in its own course | As above, at course level |
| Student-weighted | Not computable | Requires student linkage, which is prohibited |
| Median of observations | Depends on the distribution | Robust, but does not compose across levels and has no ΣT/ΣN form |
| Configurable weights | Depends on the weights | Future (CAL-025). Spec §5.14.11 forbids per-instructor weighting controls. |

**Recommendation.** Keep observation weighting as the official method. Report the equal-CLO diagnostic, and accommodate the others as future, approval-gated methodologies (MR-40). Any official alternative must define a weighted pooled distribution so that the distribution-consistency principle holds (METH-11).

### 4.17 Limitations from Not Retaining Student-Linked Data

The system cannot:

- compute individual student attainment of any CLO or PLO, or longitudinal student performance;
- count unique students across components, instruments, sections or courses, or distinguish 30 students × 10 questions from 300 students;
- report program cohort performance from shared courses (results describe assessed sections);
- form summed per-student groups after import (D-024);
- detect a student counted in two sections of a cross-listing it could not split;
- recompute results from raw student data: corrections need a re-import;
- verify an anonymous import's declared student count (D-072, residual risk);
- retain any evidence from sections below 5 students (MR-11), which can bias PLO results away from small courses;
- identify withdrawn students the source does not flag.

**Required report statement** (MR-33). It is shown with every report that displays statistics: "Results describe assessment observations, not students. Students may be counted once per assessed component. Statistics describe the evidence and are not estimates for a wider population."

## 5. Worked Examples

Each example is computed exactly. The engine's tests must reproduce every number (NFR-TST-001).

### Example 1 — Components with Different Maximum Scores

| Component | Raw | Max (min) | Formula | Normalized |
|---|---:|---:|---|---:|
| Quiz question | 2 | 2 | 2/2 × 5 | 5.00 |
| Lab | 15 | 20 | 15/20 × 5 | 3.75 |
| Exam | 85 | 100 | 85/100 × 5 | 4.25 |
| Rubric criterion | 3 | 4 (1) | (3 − 1)/(4 − 1) × 5 | 3.33 (exactly 10/3) |
| Rubric criterion | 1 | 4 (1) | (1 − 1)/(4 − 1) × 5 | 0.00 (raw/max would give 1.25) |
| Extra credit | 11 | 10 | min(5.50, 5) | 5.00, counted as capped |
| Penalty | −1 | 10 | max(−0.50, 0) | 0.00, counted as floored |
| Fractional points | 0.44 | 0.55 | exact | 4.00 (binary floating point: 3.9999999999999996) |

### Example 2 — Several Instruments Contributing to a CLO

CSC 201-01, CLO 2, three instruments:

| Dataset | Distribution (raw → normalized × frequency) | *N* | *T* | *A* |
|---|---|---:|---:|---:|
| Midterm Q3 (max 4) | 4→5.00 ×12; 3→3.75 ×10; 2→2.50 ×5; 0→0.00 ×3 | 30 | 110 | 3.67 |
| Lab 2 (max 20) | 20→5.00 ×9; 16→4.00 ×11; 12→3.00 ×6; 8→2.00 ×2 | 28 | 111 | 3.96 |
| Project, "Design" criterion (levels 1 – 4) | 4→5.00 ×8; 3→3.33 ×14; 2→1.67 ×6; 1→0.00 ×2 | 30 | 96.67 (290/3) | 3.22 |
| **Section CLO 2** | | **88** | **317.67** | **3.61** (953/264) |

The average of the three component means would be 3.62. The correct observation-weighted value is 3.61.

### Example 3 — Several Sections with Different Observation Counts

CSC 201, CLO 1, Fall 2025:

| Section | *N* | *T* | *A* |
|---|---:|---:|---:|
| 01 | 12 | 41 | 3.42 |
| 02 | 35 | 101 | 2.89 |
| **Course** | **47** | **142** | **3.02** |

| Wrong method | Result |
|---|---:|
| Average of section means | 3.15 |
| Weighted average of **rounded** section means: (12 × 3.42 + 35 × 2.89)/47 | 3.03 |

### Example 4 — Several CLOs Contributing to a PLO (No Overlap)

| Course | CLO | *N* | *A* |
|---|---|---:|---:|
| CSC 201 | CLO 1 | 100 | 4.50 |
| CSC 310 | CLO 2 | 20 | 2.50 |
| CSC 405 | CLO 3 | 80 | 3.75 |
| **PLO** | | **200** | **(450 + 50 + 300)/200 = 4.00** |

Diagnostic: (4.50 + 2.50 + 3.75)/3 = 3.58. The difference of 0.42 is below the 0.50 default and is not flagged.

### Example 5 — Evidence Mapped to Several CLOs of the Same PLO

Q1 (*N* 20, mean 4.00) is mapped to CLO 1 and CLO 2. Q2 (*N* 20, mean 3.00) is mapped to CLO 2. Both CLOs map to PLO 1.

| Outcome | E(o) | ΣN | ΣT | *A* |
|---|---|---:|---:|---:|
| CLO 1 | {Q1} | 20 | 80 | 4.00 |
| CLO 2 | {Q1, Q2} | 40 | 140 | 3.50 |
| **PLO 1** | **{Q1, Q2}** | **40** | **140** | **3.50** |
| PLO 1 without deduplication (wrong) | Q1 twice, Q2 | 60 | 220 | 3.67 |

CLO coverage: CLO 1 covers 50% and CLO 2 covers 100% of PLO 1's observations, a total of 150%. These are coverage figures, not shares (MR-42).

### Example 6 — A Shared Course in Two Programs

CSC 201 datasets:

- A (*N* 40, *T* 150), mapped to CLO 1;
- B (*N* 40, *T* 120), mapped to CLO 2;
- C (*N* 30, *T* 105), mapped to CLO 1 and CLO 2.

| Program and mapping | E(o) | ΣN | *A* |
|---|---|---:|---:|
| CS: CLO 1 → PLO 1 | {A, C} | 70 | 255/70 = 3.64 |
| CS: CLO 2 → PLO 2 | {B, C} | 70 | 225/70 = 3.21 |
| Mathematics: CLO 1 and CLO 2 → M1 | {A, B, C} | 110 | 375/110 = 3.41 |
| Mathematics M1 without deduplication (wrong) | A, C, B, C | 140 | 480/140 = 3.43 |

The evidence is stored once and used by both programs. Both reports state that the results describe CSC 201's assessed sections, not each program's students.

### Example 7 — Several PLOs Contributing to an Accreditation Outcome

Datasets:

- D1 (*N* 50, mean 4.00) reaches PLO 1;
- D2 (*N* 30, mean 3.00) reaches PLO 1 and PLO 3;
- D3 (*N* 20, mean 2.00) reaches PLO 3.

PLO 1 and PLO 3 both map to accreditation outcome X.

| Outcome | E(o) | ΣN | ΣT | *A* |
|---|---|---:|---:|---:|
| PLO 1 | {D1, D2} | 80 | 290 | 3.63 |
| PLO 3 | {D2, D3} | 50 | 130 | 2.60 |
| **Outcome X** | **{D1, D2, D3}** | **100** | **330** | **3.30** |
| Average of PLO results (wrong) | | | | 3.11 |
| PLO results weighted by *N* (wrong: D2 counted twice) | | 130 | 420 | 3.23 |

Under 1:1 adoption (CS and ABET), outcome X has exactly one PLO, so X = that PLO's result.

### Example 8 — Instruments with Very Different Observation Counts

30 students. Exam: 10 questions, each with mean 4.50, mapped to CLO 1. Capstone: one score, mean 2.00, mapped to CLO 2. Both CLOs map to PLO 1.

| Exam mode | Exam *N* | Capstone *N* | PLO 1 | Exam share | Diagnostic | Difference |
|---|---:|---:|---:|---:|---:|---:|
| Items | 300 | 30 | 1410/330 = **4.27** | 90.9% (warning, ≥ 50%) | 3.25 | 1.02 (flagged) |
| Total | 30 | 30 | 195/60 = **3.25** | 50.0% (warning, ≥ 50%) | 3.25 | 0.00 |

The contribution analysis shows the exam's mode, its 10 mapped items and its share, so that a Director sees why the result is 4.27.

### Example 9 — Missing and Exceptional Data

A 10-point assignment in one section. The records are classified by MR-06:

| Records | Count | Classification |
|---|---:|---|
| Test Student, score 0 | 1 | Excluded: test student |
| Withdrawn, blank | 1 | Excluded: withdrawn |
| Excused | 1 | Excluded: excused |
| Flagged missing, auto-assigned 0 | 2 | Valid at 0.00 |
| Flagged missing, blank | 1 | Excluded: missing |
| Submitted, ungraded | 1 | Excluded: ungraded |
| Earned 0 | 1 | Valid at 0.00 |
| Scored 10 / 8 / 6 | 8 / 10 / 7 | Valid at 5.00 / 4.00 / 3.00 |

Results:

- *N* = 28 and *T* = 101, so attainment = 3.61.
- Median 4.00; Q1 3.00; Q3 5.00; population SD 1.45.
- 25/28 = 89.29% of observations are at or above 3.00.
- Both the mean target (3.50) and the percentage target (75%) are met.

Related cases:

- **Empty component.** A second component with no valid observations has no calculable attainment. It is not 0, and its CLO counts as not assessed if no other evidence exists.
- **Small section.** CSC 499-01 has 1 eligible student, so its evidence is withheld. PLO 2 = 206/56 = 3.68, with "1 section withheld (fewer than 5 students)" (AC-15.4).

### Example 10 — Revised Outcomes and Historical Evidence

| Period | PLO 2 version | Mappings | Evidence | Result |
|---|---|---|---|---|
| Fall 2025 (finalized) | v1 | CLO 1 (CSC 201), CLO 3 (CSC 310), CLO 2 (CSC 320) | *N* 56, *T* 206 | 3.68, kept in the snapshot |
| Spring 2026 | v2: a *revision* | As Fall, plus CSC 330 CLO 4 → PLO 2, effective Spring 2026 | CSC 201 (*N* 38, *T* 144), CSC 330 (*N* 25, *T* 70) | 214/63 = 3.40 |

- The Fall 2025 snapshot is unchanged and recomputes to 3.68 from its recorded versions. The new mapping does not reach Fall evidence (MR-17).
- **Over Fall + Spring:**
  - if v2 was designated **comparable**, the results pool to 420/119 = **3.53** (MR-36);
  - if not, Fall (v1) 3.68 and Spring (v2) 3.40 are reported separately and labelled with their versions.
- A **correction** to v1's wording would have been edited in place (audited), with no effect on pooling.
- A **replacement** would create a new PLO, never pooled with PLO 2.

### Example 11 — Aggregation Across Terms

PLO 1, academic year 2025 – 26 (post-MVP, MR-35):

| Term | *N* | *T* | *A* |
|---|---:|---:|---:|
| Fall 2025 | 60 | 216 | 3.60 |
| Spring 2026 | 20 | 90 | 4.50 |
| **Year (pooled)** | **80** | **306** | **3.83** (exactly 3.825, rounded half-up) |
| Average of term means (wrong) | | | 4.05 |

With sessions (R-04): CSC 201-01 (*N* 30, *T* 120), session 80 (*N* 15, *T* 45) and session 81 (*N* 12, *T* 42). "Fall 2025 including sessions" gives 207/57 = 3.63. "Fall 2025 without sessions" gives 4.00.

### Example 12 — A Pooled Distribution That Reproduces Attainment

The pooled distribution of Example 2's section CLO 2:

| Value | 0.00 | 1.67 | 2.00 | 2.50 | 3.00 | 3.33 | 3.75 | 4.00 | 5.00 | Total |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Frequency | 5 | 6 | 2 | 5 | 6 | 14 | 10 | 11 | 29 | 88 |

(1.67 and 3.33 are exactly 5/3 and 10/3.)

| Statistic | Value |
|---|---:|
| Mean of the pooled distribution | 953/264 = **3.61** = official attainment (Example 2), exactly |
| Median (type 7) | 3.75 |
| Q1, Q3 | 3.00, 5.00 |
| Population SD | 1.35 |
| Minimum, maximum | 0.00, 5.00 |
| % ≥ 3.00 | 70/88 = 79.55% |
| Histogram-midpoint mean, bins [0,1), [1,2), [2,3), [3,4), [4,5] with counts 5, 6, 7, 30, 40 (display only; wrong as a mean) | 3.57 |

## 6. Changes from the Specification's Methodology

| # | Change | Spec | Status |
|---|---|---|---|
| C-01 | Min–max normalization for nonzero-minimum rubrics | §5.14.2 | Approved (D-025, D-058); ratified by OIE (D-084) |
| C-02 | Cap at 5.00 and floor at 0.00 per observation; invalid maxima rejected | §5.14.2 | Approved (D-026); ratified by OIE (D-084) |
| C-03 | Exclusive Total/Items selection mode replaces overlap rules; no component hierarchy | §5.12, §5.14.4 | Approved (D-022, D-023, D-065); ratified by OIE (D-084) |
| C-04 | An auto-assigned zero is a valid observation; R-02 precedence | §5.14.13 | Approved (D-027, D-059); ratified by OIE (D-084) |
| C-05 | No evidence retained from sections below 5 students | §4.1 (SA-02) | Approved (D-064 – D-074) |
| C-06 | Group-graded instruments counted per student, flagged | §5.14.10 | Approved (D-063); ratified by OIE (D-084); §4.9 analysis |
| C-07 | Diagnostic definition, low-N marker and thresholds | §5.14.11 | Approved (D-039, D-077); ratified by OIE (D-084, D-085) |
| C-08 | Instrument-level distribution selection rule, including several unmapped totals (MR-28) | §5.15.1 | Approved (D-083); ratified by OIE (D-085) |
| C-09 | Multi-term compatibility, settings and diagnostic rules (MR-35a, MR-36, MR-39a) | §5.14.14 | Approved (D-083); ratified by OIE (D-085) |
| C-10 | Performance categories set per program by Directors, versioned, with initial values (MR-44) | §5.15.2 | Approved (Q-61 amended, D-081); ratified by OIE (D-085) |
| C-11 | Dichotomous-share and per-section-instrument disclosures (MR-41, MR-45) | §5.14.12, §5.15 | Approved (Q-62, D-082); ratified by OIE (D-085) |
| C-12 | Methodology versioning M-1.0 (MR-40) | §5.14.15 | Approved (D-083); ratified by OIE (D-085) |

## 7. Decisions and Approvals

| Item | Outcome |
|---|---|
| Q-61, Q-62 | Answered (D-081, D-082) |
| C-08, C-09, C-12 | Approved by the owner (D-083) |
| Phase 1 methodology decisions | Ratified by OIE (D-084) |
| This specification as a whole (M-1.0), completing Phase 2 | **Approved by the owner (D-085)** after reviews REV-008 – REV-011 |
| Rules added in Phase 2 (C-08 – C-12, D-077, D-081, D-082) | **Ratified by OIE (D-085)** |

## 8. Traceability

| Spec §7 Phase 2 item | Section |
|---|---|
| Normalization formula | §3.1, §4.1, Example 1 |
| Observation-weighted aggregation | §3.5, §4.2 |
| Section- and course-level CLO attainment | §4.3, Examples 2, 3 |
| Program-level PLO attainment | §4.4, Examples 4 – 6 |
| Accreditation outcome aggregation | §4.5, Example 7 |
| Aggregation across terms | §3.7, §4.6, Examples 10, 11 |
| Evidence deduplication | §4.7, Example 5 |
| Overlapping components | §4.8 |
| Unintended weighting | §4.9, Example 8 |
| Statistical measures | §3.6, §4.10 |
| Pooled distributions | §4.11, Example 12 |
| Contribution analysis | §3.8, §4.12 |
| Diagnostic measures | §4.13, Examples 4, 8 |
| Missing and exceptional data | §3.2, §4.14, Example 9 |
| Targets and performance categories | §4.15 |
| Alternative methodologies | §4.16 |
| Limitations of no student-linked data | §4.17 |

SRS requirements implemented by these rules: CAL-001 – CAL-028, STA-001 – STA-011, EVD-001 – EVD-007, PRV-011 – PRV-013.

## 9. Change History

| Version | Date | Change |
|---|---|---|
| 0.1 | 2026-11-28 | First draft, for independent review |
| 0.2 | 2026-11-28 | Q-61 (amended, D-081): MR-44 performance categories set by program Directors, updatable without changing finalized results, with initial values. Q-62 (D-082): dichotomous share (MR-41) and per-section instruments (MR-45). MR-40 separates configured values from the methodology version. |
| 0.3 | 2026-11-28 | Revised for REV-008: section-group evidence reported as one labelled unit (MR-25, MR-41, MR-45); settings across terms (new MR-35a); several unmapped total-level components (MR-28); section shares and CLO coverage marked post-MVP (MR-41, MR-42, §4.12); type-7 quantiles at integer *h* and *N* = 1 (MR-30). |
| 0.4 | 2026-11-28 | Revised for REV-009: MR-35a extended to every configured value, comparison by comparison, including diagnostic, low-N and contribution warnings; MR-28 pools an unmapped item-only instrument's items into one labelled instrument distribution. |
| 0.5 | 2026-11-28 | Revised for REV-010: new MR-39a, diagnostic and coverage shown per term when a contributing CLO's versions are not comparable; official attainment still pooled. |
| 0.6 | 2026-11-28 | Revised for REV-011: MR-35a qualified to defer to MR-39a. Owner approval of C-08, C-09 and C-12 (D-083) and OIE ratification of the Phase 1 methodology decisions (D-084) recorded. |
| 1.0 | 2026-11-28 | Approved by the owner and ratified by OIE (D-085). Content unchanged from v0.6 apart from status and approval records. |
