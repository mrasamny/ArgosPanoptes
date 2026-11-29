# ADR-004: Exact arithmetic: store raw, derive normalized

| Field | Value |
|---|---|
| Status | **Accepted** by the owner with Phase 4 approval (D-101; `docs/architecture/ARCHITECTURE.md` v1.0) |
| Date | 2026-11-29 |
| Deciders | Owner (approval); Claude Code (proposal) |

## Context

M-1.0 requires exact rationals and half-up rounding only for presentation (D-057, MR-30). Rubric normalization yields non-terminating values (for example, 10/3).

## Decision

**Storage.** Raw scores, maxima and minima are stored as exact `DECIMAL`, with counts as integers.

**Calculation.** The engine derives normalized values, sums, means, variances and quantiles as `fractions.Fraction`:
- the standard deviation's square root uses `decimal` at 34 significant digits;
- floating point is never used in calculation;
- exact results are serialized as rational strings, for example "177/45".

## Alternatives Considered

- **Storing normalized values:** lossy for rubric scales, and a methodology change would need re-import.
- **Floats:** threshold comparisons and reproducibility break.

## Consequences

- Calculations are reproducible bit for bit.
- The pooled mean equals the official attainment by construction.
- A future methodology version can renormalize from the raw values.

## References

D-057; BR-R01, BR-R10; MR-01 – MR-03, MR-30; AC-17.5
