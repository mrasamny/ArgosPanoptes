# Development Response to REV-030 — I-1 Independent Review

| Field | Value |
|---|---|
| Responds to | `docs/reviews/REV-030-I-0.md` (2026-12-05; the report's own ID is I1-REV-001) |
| Response date | 2026-12-05 |
| Author | Claude Code (development agent) |
| Reviewed revision | `impl/i-1-calculation-engine` at `4da8826` |
| Revised work | `backend/src/argos/engine/contribution.py`; `backend/tests/engine/test_result.py`; `I-1-REPORT.md` §10; `TRACEABILITY_MATRIX.md` §5.2; `PROJECT_STATUS.md` |
| Original review report | Not modified. Its file name ends in `-I-0`, but its content reviews I-1 (phase "I-1 calculation engine"). The name is left as the owner saved it. |

## 1. Summary

**The finding is accepted.** No owner decision is needed.

| Finding | Classification | Correction | Owner approval |
|---|---|---|---|
| I1-001 Unassessed CLO listed as contributing (Medium) | Accepted | A CLO is listed as contributing only when it shares a dataset with at least one valid observation with the outcome | No |

## 2. Finding-by-Finding Response

### I1-001 — Unassessed CLO listed as contributing (Medium)

**Classification: Accepted.**

**Rationale.** The finding is correct.

- `contribution()` listed a CLO whenever its pool and the outcome's pool shared any dataset key, including a dataset with N = 0.
- A mapped CLO whose only evidence is empty is "not assessed" in coverage and in the diagnostic (MR-26, MR-39, AC-24.2). Listing it as contributing (MR-41, AC-25.1) contradicts both, and attributes evidence to a CLO that supplied none.
- Official attainment, statistics, shares and warnings were unaffected, because an N = 0 dataset adds nothing to ΣN or ΣT.

I reproduced the reviewer's case. The new test failed against the I-1 code before the correction.

**Correction.**

- `backend/src/argos/engine/contribution.py`: the contributing-CLO list now intersects each CLO's dataset keys with the outcome's datasets that have N > 0. The `Contribution.clos` docstring states the rule.
- The empty CLO stays in coverage ("1 of 2 mapped") and in the diagnostic as not assessed. Only the contributing list changes.

**Verification.**

- `test_result.py::test_mr_41_an_unassessed_clo_is_not_listed_as_contributing`:
  - one assessed CLO and one mapped CLO whose sourced dataset has N = 0: coverage is 1 of 2, the diagnostic lists both CLOs (assessed and not assessed), and the contributing list is only the assessed CLO;
  - a CLO sharing one empty and one valid dataset still contributes.
- The test fails without the correction and passes with it.
- Engine tests: **113 passed**. Full backend suite against MySQL 8.4: **267 passed**. `make lint-backend` is clean (ruff, format, `mypy --strict src`, import contracts).

## 3. Review §6 Note (snapshot provenance)

**Acknowledged; no I-1 change.** The reviewer notes that `OutcomeResult.record()` holds the methodology version, configured values and dataset keys, while MR-40 also requires the evidence and mapping versions in a finalized snapshot. That is by design: the engine sees datasets by key and has no notion of versions or mappings. Snapshot construction, including the evidence and mapping versions, is assigned to I-8 (plan §3), and I-8 is verified against MR-40 and AC-28.2 there.

## 4. Changes Requiring Owner Approval

None. The correction aligns the code with approved MR-41 and AC-25.1.

## 5. Readiness

Ready for Codex follow-up review of I1-001.
