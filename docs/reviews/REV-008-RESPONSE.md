# Development Response to REV-008 — Assessment Methodology Review (METH-001)

| Field | Value |
|---|---|
| Responds to | `docs/reviews/REV-008-METHODOLOGY.md` (review ID METH-001, 2026-11-28) |
| Response date | 2026-11-28 |
| Author | Claude Code (development agent) |
| Reviewed revision | `phase/methodology` at `10900ce`, plus the uncommitted methodology specification v0.2 |
| Revised documents | `ASSESSMENT_METHODOLOGY.md` v0.3, `PROJECT_STATUS.md` |
| Original review report | Not modified |

## 1. Summary

The reviewer confirmed that all 17 evaluation topics and 12 example types are present, and independently reproduced Examples 2, 3, 4, 7, 9, 10, 11 and 12. Four Medium findings and one Low finding were reported. Each was evaluated on its merits, and **all five are accepted**. None requires an owner decision: each correction either completes a rule the development agent drafted, or brings the draft back within approved scope.

| Finding | Classification | Correction |
|---|---|---|
| METH-001-01 Section-group evidence has no per-section attribution | Accepted | MR-25 reporting unit; MR-41, MR-45 |
| METH-001-02 Multi-term comparisons when settings change | Accepted | New MR-35a |
| METH-001-03 Unmapped instrument with two totals | Accepted | MR-28 |
| METH-001-04 Contribution rules exceed MVP scope | Accepted | MR-41, MR-42, §4.12 |
| METH-001-05 Type-7 quartiles at *N* = 1 (Low) | Accepted | MR-30 |

## 2. Finding-by-Finding Response

### METH-001-01 — Grouped-section evidence has no valid per-section attribution (Medium)

**Classification: Accepted.**

**Rationale.** The finding is correct. Evidence that could not be split is one group dataset (D-021, MR-25). Per-section counts and shares for its members cannot be recovered. Showing the group's *N* under each member would double the displayed observations.

**Correction.** MR-25 defines the **reporting unit** as a section or a section group. Every per-section rule (MR-41 shares, MR-45 instruments and counts) reports per unit. Group evidence appears once, as a labelled row ("CSC 201-01/02 (combined)"), and is never divided among or repeated for its members.

**Verification (reviewer's case).** Group CSC 201-01/02 (*N* 10, *T* 35) and section 03 (*N* 20, *T* 80) give course CLO 1 = 115/30 = 3.83. This is shown as two units with shares of 33.33% and 66.67%, totalling *N* = 30, consistent with the course result.

### METH-001-02 — Multi-term target comparisons are undefined when settings change (Medium)

**Classification: Accepted.**

**Rationale.** The finding is correct. MR-40 makes targets, thresholds and categories term-effective settings without a new methodology version, so MR-36 can pool terms whose settings differ. The gap was introduced in v0.2 when settings were separated from the version (D-081).

**Correction (new MR-35a).** The reviewer offered two approaches. The correction takes the one that requires no academic policy choice:

- **Settings identical in every term:** one pooled comparison.
- **Any setting differs:**
  - pooled attainment, *N* and the distribution are still reported;
  - there is no single pooled target comparison, "% at or above threshold" or category percentage;
  - each term's observations are compared with its own settings, shown per term and labelled "Targets changed during this period".

The other approach, applying one term's settings (for example, the latest) to the whole period, would decide which settings govern past evidence. That is an academic policy choice, so it is not adopted. The owner may request it.

**Verification (reviewer's case).** Fall has 10 observations of 3.50 with threshold 3.00; Spring has 10 with threshold 4.00. Pooled attainment = 70/20 = 3.50. The report shows Fall at 100% and Spring at 0%, with the label, and no combined percentage.

### METH-001-03 — Unmapped instrument distribution is ambiguous with two totals (Medium)

**Classification: Accepted.**

**Rationale.** The finding is correct. CMP-004 and AC-12.2 allow two total-level components on one instrument, such as an assignment score and a rubric total. "Its total-level component" was therefore ambiguous.

**Correction (MR-28).**

- **Exactly one total-level component:** its distribution, labelled "unmapped".
- **Several total-level components:** **no single instrument distribution.** Each total is shown separately under its component name, never pooled, and none is chosen automatically.
- **No total-level component:** each item-level component is shown separately, labelled.
- **Mapped instruments** were already unambiguous, because MR-14 allows exactly one mapped total-level component, or only item-level components.

**Why no designation.** An explicit designation (the reviewer's alternative) would add a data-entry step for instruments that contribute to no outcome. Showing each total separately is deterministic and loses nothing.

### METH-001-04 — Contribution rules appear to expand MVP scope (Medium)

**Classification: Accepted.**

**Rationale.** The finding is correct. CAL-022 is approved as partial in the MVP: dataset, course and instrument shares, plus the D-082 dichotomous share. MR-41, MR-42 and §4.12 required section shares and CLO coverage charts without a release qualifier. The development agent introduced this scope expansion.

**Correction.**

- **MR-41:** unit (section or section group) shares are marked post-MVP. Contributing CLOs are **listed** in the MVP, without percentages.
- **MR-42:** CLO coverage percentages and charts are post-MVP. In the MVP, no CLO figure is presented as a share summing to 100% (AC-25.3).
- **§4.12:** the visualizations are split by release.

The methodology's MVP reporting obligations now match CAL-022, AC-25.1, AC-25.3 and AC-25.6.

### METH-001-05 — Type-7 quartiles need a singleton rule (Low)

**Classification: Accepted.**

**Rationale.** The finding is correct. The same gap affects any *p* where *h* is an integer, including *p* = 1. The formula then referenced *x*₍⌊*h*⌋₊₁₎, which does not exist at the top of the list.

**Correction (MR-30).** When *h* is an integer, Q(*p*) = *x*₍*h*₎. With *N* = 1, *h* = 1 for every *p*.

**Verification (reviewer's case).** A single observation of 2.50 gives Q1 = median = Q3 = 2.50 and population SD 0. This was confirmed with the reference computation. With *N* = 0, no statistic is calculable (MR-10).

## 3. Changes Requiring Owner Approval

None beyond approval of the methodology itself. MR-35a and the revised MR-28 are part of C-08 and C-09, which are approved with the document.

## 4. Validation Performed

- **Example arithmetic,** recomputed with exact fractions:
  - 115/30 = 3.83, with shares 1/3 and 2/3;
  - 70/20 = 3.50;
  - singleton quantiles 2.50 and SD 0.
- **Identifiers.** All D-, Q-, requirement and AC identifiers cited in the specification resolve. The rules are numbered MR-01 – MR-45 plus MR-35a.
- No application code or tests exist; none were run.

## 5. Readiness for Follow-Up Review

The methodology specification v0.3 is ready for follow-up review of MR-25, MR-28, MR-30, MR-35a, MR-41, MR-42, MR-45 and §4.12.
