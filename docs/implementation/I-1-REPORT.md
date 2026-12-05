# Increment Report — I-1 Calculation Engine

| Field | Value |
|---|---|
| Increment | I-1 Calculation engine (implementation plan v1.0 §3) |
| Branch | `impl/i-1-calculation-engine` (from `main` at `d11602d`; commit `1e75bb1` and this report's CI record) |
| Date | 2026-12-03 |
| Author | Claude Code (development agent) |
| Methodology | M-1.0 (`docs/methodology/ASSESSMENT_METHODOLOGY.md` v1.0; D-085) |
| Status | **Approved by the owner and merged into `main` (D-118)**, after REV-030 and the AC-17.4 split (D-117). |

## 1. Work Completed

The pure `argos.engine` package. It imports only the Python standard library; the import-linter contract of I-0 enforces this. It has no database, HTTP or framework code. The `resolution` module (I-6 for one section, I-7 in general) will supply each outcome's distinct evidence set E(o), and the engine computes everything from it.

| Plan item (§3, I-1) | Delivered | Module |
|---|---|---|
| Normalization | raw/max × 5; min–max for rubrics with a minimum above 0; cap at 5 and floor at 0 per observation, counted; raw values kept uncapped; a component with a missing or zero maximum, or a maximum not above its minimum, rejected as non-assessable (MR-01 – MR-04) | `normalize.py` |
| Aggregation with exact fractions | One primitive, `pool(E)` (architecture §10.1): E is a set keyed by provenance, so a dataset on several paths counts once; a key reused for different content is refused; ΣT/ΣN exact; no attainment when N = 0 (MR-10, MR-20 – MR-22, MR-27). Floats are refused at the boundary. | `numbers.py`, `evidence.py` |
| Statistics (BR-R10) | N, dataset count, mean, median, Q1, Q3 (Hyndman–Fan type 7, exact, with the integer-h rule), population SD (exact variance; square root at 34 significant digits), minimum, maximum, frequency table, count and share at or above the observation threshold (inclusive, exact). Histogram counts as a display aid only. | `statistics.py` |
| Targets (BR-R11) | The mean target, the observation threshold and the percentage target, as three independent comparisons (MR-38) | `targets.py` |
| Diagnostic (BR-R12) | The unweighted mean of the course-level attainment of each assessed mapped CLO; per-CLO N; low-N marker (N below the threshold, CLO kept); unassessed CLOs excluded and counted; "n of m"; exact difference and flag (MR-39). A separate value, labelled `diagnostic`, that never replaces official attainment. | `diagnostic.py` |
| Contribution and warnings (BR-R13) | Dataset shares; per instrument: mode, component count, observations, share, warning, group-graded flag; course shares and warnings; contributing CLOs listed without percentages (MR-41 – MR-43) | `contribution.py` |
| Dichotomous share | The share of observations from datasets whose valid observations are all 0.00 or 5.00 (MR-41, D-082) | `evidence.py`, `contribution.py` |
| Performance categories | Validated category sets (start at 0, strictly increasing bounds up to 5, distinct labels); the initial set Exceeds / Meets / Approaching / Below; counts and shares from the exact distribution (MR-44) | `configuration.py`, `targets.py` |
| Result states | Not assessed, insufficient evidence, incomplete coverage (mapped or expected CLOs) and calculated (MR-26) | `result.py` |
| Configured values and methodology version | `Configuration` holds every configured value, range-checked as the settings table checks it. Each result records the methodology version and the values it used, as exact strings (MR-40). | `configuration.py`, `result.py` |
| Display formatting | Half-up rounding of the exact value to two decimals; percentages; rational strings for snapshots ("953/264"; architecture §10.4) | `numbers.py` |

`outcome_result()` assembles one result: status, statistics, targets, categories, contribution, and for a PLO coverage and the diagnostic. It serves every level (component, instrument, section CLO, course CLO, PLO, accreditation outcome); only the datasets supplied differ (MR-21, AC-21.5, AC-26.2). Results are immutable.

## 2. Files

| File | Change |
|---|---|
| `backend/src/argos/engine/__init__.py` | Public interface |
| `backend/src/argos/engine/numbers.py` | Exact inputs, half-up display, rational strings |
| `backend/src/argos/engine/normalize.py` | `Scale`, `normalize`, `NonAssessable` |
| `backend/src/argos/engine/evidence.py` | `Distribution`, `Source`, `Dataset`, `distinct`, `Pool`, `pool` |
| `backend/src/argos/engine/statistics.py` | Quantiles, variance, SD, threshold counts, `describe`, `histogram` |
| `backend/src/argos/engine/configuration.py` | `METHODOLOGY_VERSION`, `CategorySet`, `Configuration` |
| `backend/src/argos/engine/targets.py` | Target evaluation, category shares |
| `backend/src/argos/engine/diagnostic.py` | The diagnostic |
| `backend/src/argos/engine/contribution.py` | Contribution analysis and warnings |
| `backend/src/argos/engine/result.py` | `Status`, `Coverage`, `OutcomeResult`, `outcome_result` |
| `backend/tests/engine/` (new) | `conftest.py` (Hypothesis profile), `helpers.py`, `strategies.py`, `test_normalization.py`, `test_examples.py`, `test_statistics.py`, `test_properties.py`, `test_result.py` |
| `docs/implementation/I-1-REPORT.md` | This report |
| `docs/requirements/TRACEABILITY_MATRIX.md` | §5.2 I-1 |
| `docs/PROJECT_STATUS.md` | Updated |

No migration, API, frontend or dependency changes. Hypothesis was already a development dependency.

## 3. Requirements Addressed (plan §10.2, I-1 row)

| Criterion | Status at I-1 |
|---|---|
| AC-17.1, AC-17.2, AC-17.3 | Complete |
| AC-17.4 | **Engine part complete** (split confirmed, D-117): from the R-02 example's valid scores, N 28, T 101, attainment 101/28 (3.61) and the distribution 5.00 × 8, 4.00 × 10, 3.00 × 7, 0.00 × 3. The classification and the exclusion tally run in the browser import adapters (architecture §8.1), so they cannot be tested here. See §5, item 1, and §8. |
| AC-21.1, AC-21.4 | Complete |
| AC-22.1 | Complete at engine level (3.50, not 3.67) |
| AC-24.2 | Complete |
| AC-25.2, AC-25.6 | Complete |
| AC-26.1, AC-26.2, AC-26.6 | Complete. AC-26.2: one pooling function at every level, and the pooled mean equals attainment exactly (property 1). |
| The ten calculation properties | Engine level: one Hypothesis property each (§4) |
| *Part:* AC-24.1, AC-24.3 | Official 47/11 (4.27), diagnostic 13/4 (3.25), difference 45/44 (1.02) flagged, "2 of 2"; the diagnostic is a separate, labelled value. Display in the report is I-7 (plan §10.2b). |
| *Part:* AC-24.4 | Thresholds are engine inputs (1.10 and 40: no flag, the capstone CLO marked low-N, official still 4.27), and each result records the values it used. Auditing is I-2; snapshots are I-8. |
| *Part:* AC-25.5 | The 95% threshold as an engine input: no warning, attainment unchanged. Auditing is I-2. |
| *Part:* AC-26.3 – AC-26.5 | The engine reports observations only (no result field mentions students), produces no inferential statistics, and computes means from exact data, never from histogram bins. Report wording and the limitations statement are I-7. |

All twelve methodology worked examples are fixtures, together with the MR-25 section-group example and the Example 9 related cases. Their expected values are hand-derived fractions written in the tests (plan §6.2).

## 4. Tests and Results

| Suite | Result |
|---|---|
| Engine tests (`tests/engine`, no database) | **112 passed** in about 11 s (Hypothesis, 200 examples per property) |
| Full backend suite against MySQL 8.4 (rebuilt from empty) | **266 passed** (154 from I-0, plus 112) |
| ruff (lint and format), mypy `--strict` on `src`, import-linter (3 contracts) | Clean. The engine-purity contract holds. |
| CI run 47159091572 at `1e75bb1` | **Passed**: backend, frontend, and end-to-end on Chromium and Firefox |

**Statistics against reference implementations** (`test_statistics.py`):

- Quartiles are compared with Python's `statistics.quantiles(method="inclusive")` (type 7), and the median with `statistics.median`. Both keep `Fraction` exact, so equality is exact.
- Any p in [0, 1] is compared with a separate, naive type-7 implementation.
- The variance must equal `statistics.pvariance` exactly. The SD must agree with `math.sqrt` to 1e-12 relative, and its square must agree with the exact variance to within 10⁻³⁰.

**The ten properties** (`test_properties.py`), at engine level:

| # | Property | How the engine is tested |
|---|---|---|
| 1 | Pooled mean equals attainment exactly | For any evidence, and for each dataset alone |
| 2 | ΣT/ΣN equals the direct calculation | Compared with normalizing every individual observation and averaging |
| 3 | An extra mapping path changes nothing | Any datasets supplied again give an identical result; a PLO reached through two overlapping CLOs equals the plain pool |
| 4 | An unchanged reimport adds nothing | A freshly built identical dataset adds nothing; the same key with different content is refused |
| 5 | Identical scores stay distinguishable | A twin with the same scores under another key adds its N and T |
| 6 | Reordering changes nothing | Datasets and frequency rows shuffled |
| 7 | Zero is valid | Zeros raise N and leave T unchanged; all-zero evidence is a calculated attainment of 0 |
| 8 | No evidence is not zero | Empty datasets change nothing; all-empty evidence is "insufficient evidence"; none is "not assessed"; an unassessed CLO is excluded from the diagnostic |
| 9 | Changes after finalization alter nothing | Later evidence and different settings leave an earlier result and its record unchanged; recomputing from what it recorded reproduces it; settings never change attainment |
| 10 | Shared evidence is not duplicated | Two programs' PLOs over shared datasets: each counts a dataset once, and computing one does not affect the other; an accreditation outcome over both counts each once |

Properties 3, 4, 9 and 10 are completed at the levels that select, import and freeze evidence: I-5 (reimport), I-7 (resolution) and I-8 (finalization), as plan §6.2 assigns.

**Mutation check.** I made ten deliberate faults in the engine and ran the tests against each:

- cap removed;
- floor removed;
- no deduplication;
- strict threshold;
- rounding not half-up;
- unassessed CLO counted as 0;
- low-N inclusive;
- strict warning threshold;
- always interpolating quantiles;
- no "insufficient evidence" state.

Nine were caught at once. "Low-N inclusive" was not caught, so I added a test where N equals the threshold, and it is now caught. All engine sources were restored and compared with a backup.

## 5. Decisions and Clarifications (plan §11.3)

None of these changes approved behaviour. They are recorded for review.

1. **AC-17.4's classification is not engine code.** Architecture §8.1 assigns R-02 classification and the exclusion tally to the browser import adapters only ("no logic duplication"), and the anonymous payload carries the exclusion counts. A Python classifier in the engine would duplicate that logic, against the approved architecture, so none was written. I-1 verifies everything the engine does with the R-02 example. **The classification and tally part of AC-17.4 should be tested with the adapter library in I-5.** This moves part of a criterion between increments. **The owner confirmed the split on 2026-12-05 (D-117).**
2. **A negative minimum is rejected as non-assessable.** M-1.0 defines min–max only for a minimum above 0 (MR-02), and the database default is 0. A minimum below 0 is therefore undefined, and the engine refuses it rather than inventing a rule.
3. **The SD's square root uses `decimal` at 34 significant digits**, as architecture §10.1 states. MR-05 allows floating point for the SD; this is more precise and agrees with it at display.
4. **Comparisons use exact values, not displayed ones.** The diagnostic difference, warnings and targets are compared exactly (MR-30). For example, a difference of 0.497 displays as 0.50 but is not flagged against a 0.50 threshold.
5. **"Below the low-N threshold" means N < threshold** (AC-24.2, BR-R12), so a CLO with N = 10 is not marked at the default threshold of 10.
6. **Percentages are configured on a 0 – 100 scale**, as `setting_value` stores them. Shares are exact fractions (0 – 1), compared as share × 100 ≥ threshold.
7. **Dataset keys are strings** supplied by the caller, for example from the evidence version identifier. The engine treats a key as provenance, never values (AC-21.6).
8. **"Mapped item count" (BR-R13)** is the number of distinct components of the instrument in E(o): its mapped items in Items mode, 1 in Total mode.
9. **A dataset with no valid observations is not dichotomous.** This has no effect on the share, because it contributes no observations.

## 6. Assumptions

- The `resolution` module will supply, for a PLO, every mapped CLO with its course-level E(CLO), including CLOs with no evidence, so that "n of m" and the diagnostic are complete.
- The `settings` module resolves configured values by term and by precedence (institution → program → outcome) before calling the engine.

## 7. Known Limitations

- **Multi-term comparisons (MR-35a, MR-39a) are not implemented.** Multi-term aggregation is post-MVP (MR-35, CAL-012). The engine pools whatever it is given, so per-term results come from calling it once per term.
- **Instrument-level distribution selection (MR-28)** and reporting-unit shares (post-MVP, MR-41) are not in the engine. Choosing which components form an instrument's distribution is resolution's job (I-6, I-7); the engine pools what it receives.
- **Engine coverage is not measured with a coverage tool.** `pytest-cov` is not a dependency. The mutation check in §4 gives evidence instead. Plan §10.1 item 2 ("no lowered coverage") can be enforced from I-2 by adding `pytest-cov` and a CI floor, if the owner wants that dependency.
- **mypy does not type-check the tests against `argos`.** From `tests/`, mypy resolves the installed package as untyped (`Any`), an I-0 configuration. CI runs `mypy src` strictly, which covers the engine.

## 8. Outstanding Questions and Actions for the Owner

- **AC-17.4 split confirmed 2026-12-05 (D-117):** the engine part accepted at I-1; the R-02 classification and exclusion tally accepted at I-5 with the adapter library. Plan §10.2 and §10.2b gain one row at the next plan revision.
- No new Q- or PD- items.

## 9. Recommended Next Steps

1. **Codex:** follow-up review of I1-001 (§10).
2. **Owner:** approve I-1 and its merge into `main` (the AC-17.4 split is confirmed, D-117).
3. **Development agent:** I-2 (administration and structure, including settings and the audit of threshold changes) once I-1 is approved.

## 10. Revision After REV-030

| Finding | Correction |
|---|---|
| I1-001 (Medium) Unassessed CLO listed as contributing | `contribution()` lists a CLO only when it shares a dataset with at least one valid observation with the outcome. A mapped CLO with only N = 0 evidence stays in coverage and the diagnostic as not assessed (`docs/reviews/REV-030-RESPONSE.md`) |

**Tests.** `test_result.py::test_mr_41_an_unassessed_clo_is_not_listed_as_contributing` fails on the code reviewed and passes after the correction. Engine tests: **113 passed**. Full backend suite against MySQL 8.4: **267 passed**. `make lint-backend` clean.

**Not changed.** The review's §6 note on snapshot provenance (MR-40 evidence and mapping versions) belongs to I-8, which builds snapshots; the engine records configuration and dataset keys only.
