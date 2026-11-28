# Development Response to REV-011 — Methodology Follow-Up Review (METH-004)

| Field | Value |
|---|---|
| Responds to | `docs/reviews/REV-011-METHODOLOGY.md` (review ID METH-004, 2026-11-28) |
| Response date | 2026-11-28 |
| Author | Claude Code (development agent) |
| Reviewed revision | `phase/methodology` at `10900ce`, plus the uncommitted methodology specification v0.5 |
| Revised documents | `ASSESSMENT_METHODOLOGY.md` v0.6, `DECISION_LOG.md`, `OPEN_QUESTIONS.md`, `SRS.md` (§7.2 status note), `PROJECT_STATUS.md` |
| Original review report | Not modified |

## 1. Summary

The reviewer confirmed that METH-003-01 is resolved, reported one Low finding, and recommends approval subject to it. The finding is accepted and corrected.

## 2. Finding-by-Finding Response

### METH-004-01 — General pooling rule contradicts its diagnostic exception (Low)

**Classification: Accepted.**

**Rationale.** The finding is correct. MR-35a still said the diagnostic value is "always pooled", which contradicts MR-39a. The development agent added MR-39a without revising the general rule.

**Correction (MR-35a).**

- Attainment, *N*, the distribution and contribution shares are always pooled.
- The diagnostic value and coverage are pooled **"when available under MR-39a"**.
- When a contributing CLO's versions are not comparable, the diagnostic and coverage are shown per term, while official attainment still pools.

**Verification.** MR-35a and MR-39a now state the same treatment: official attainment pools; the diagnostic and coverage are shown by term.

## 3. Owner Decisions Recorded with This Response

| Decision | Content |
|---|---|
| D-083 | The owner approved C-08 (MR-28), C-09 (MR-35a, MR-36, MR-39a) and C-12 (MR-40). |
| D-084 | OIE ratified the decisions awaiting ratification under D-018: D-019, D-022 – D-028, D-031, D-032, D-039, D-056 – D-059 and D-063. Their statuses are updated in the decision log and open questions. |

## 4. Validation Performed

- All D-, Q-, requirement and AC identifiers cited in the specification resolve.
- No application code or tests exist; none were run.

## 5. Readiness

The reviewer's recommendation of approval was subject only to this wording correction, which is made. Whether the owner's approval of C-08, C-09 and C-12 also approves the specification as a whole (completing Phase 2) is the owner's decision.
