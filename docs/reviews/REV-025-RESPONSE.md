# Development Response to REV-025 — Implementation Plan Review

| Field | Value |
|---|---|
| Responds to | `docs/reviews/REV-025-IMPLEMENTATION.md` (2026-12-01). The report's own heading reads "REV-026"; this response uses the file name, REV-025. |
| Response date | 2026-12-01 |
| Author | Claude Code (development agent) |
| Reviewed revision | `phase/implementation-plan` at `d7de3b5`, plus the uncommitted `IMPLEMENTATION_PLAN.md` v0.2 |
| Revised documents | `IMPLEMENTATION_PLAN.md` v0.3; `PROJECT_STATUS.md` |
| Original review report | Not modified |

## 1. Summary

The reviewer reported two Medium findings, both about increment gates that required work the plan assigned to a later increment. **Both are accepted.** No owner decision is needed: the corrections only change where approved acceptance criteria are completed and verified.

| Finding | Classification | Correction | Owner approval |
|---|---|---|---|
| PLAN-001 I-5 privacy acceptance requires the later Canvas adapter | Accepted | Privacy cases split by increment (new §10.2a): I-5 tests anonymous inputs and the shared server safeguards; each Canvas adapter passes its student-row cases at I-11 before approval | No |
| PLAN-002 I-6 requires a preview endpoint delivered by I-7 | Accepted | I-6 delivers the single-section preview on the I-1 engine; I-7 generalizes it | No |

## 2. Finding-by-Finding Response

### PLAN-001 — I-5 privacy acceptance requires the later Canvas adapter (Medium)

**Classification: Accepted.**

**Rationale.** The finding is correct. AC-13.11 and AC-13.12 include cases that need a Canvas file with student rows, such as the four-student gradebook. Under D-112, those files cannot exist before I-11. Two other criteria had the same problem and were also moved:

- AC-15.1 and AC-15.3, whose examples are Gradebook imports, were also assigned whole to I-5;
- AC-13.10 includes the Gradebook in its equivalence.

**Correction (§10.2, new §10.2a).** A table assigns each case to the increment that can execute it:

| Case | I-5 | I-11 (each confirmed adapter) |
|---|---|---|
| Shared server safeguards: no upload endpoint, strict payload schema, refusal below 5, N ≤ declaration, no logged bodies | **Accepted here** | Re-run |
| Browser memory handling | Standardized CSV | Each adapter, with seeded identifiers |
| AC-13.10 equivalence | Standardized CSV versus manual entry | Adapter versus standardized CSV |
| AC-13.12 case 1 (4-student file) | — | Gradebook CSV |
| AC-13.12 case 2 (abandoned import) | Standardized CSV | Each adapter |
| AC-13.12 case 3 (no declaration) | Standardized CSV and manual entry | Quiz and rubric adapters |

- **I-5's row in §10.2** now names exactly what it accepts. That includes AC-15.1 through an anonymous import.
- **I-11's row** now carries the Gradebook-specific AC-15.1 and AC-15.3 cases and the student-row privacy cases, per confirmed adapter.
- **A rule is added:** no Canvas adapter is approved or enabled until its own cases pass. That matches D-112.

**Check.** Every SRS acceptance criterion is still assigned somewhere. The development agent re-ran the coverage check over §10.2 after the change, and none is missing.

### PLAN-002 — I-6 requires a preview endpoint delivered by I-7 (Medium)

**Classification: Accepted.** The reviewer offered three corrections. The plan takes the first: I-6 delivers the preview capability itself.

**Rationale.** The finding is correct: I-6 accepted AC-20.1 while depending on an I-7 endpoint.

**Why I-6, not I-7.**

- The preview needs only one section's evidence and mappings. That is the "Section CLO" variant of the resolution query (database design §8.3): no curriculum step, no periods, and no visibility filter, because the instructor is a full-detail viewer of their own section. Its calculations come from the I-1 engine.
- Building it in I-6 lets I-6's review verify the complete instructor path, which the spec singles out.
- The alternatives were weaker:
  - moving AC-20.1 to I-7 would leave I-6 approving a workspace without its review step;
  - reviewing I-6 and I-7 together would make one very large review.

**Correction (§3, §4, §10.2):**

- **I-6** now includes single-section CLO resolution and the section result model. Together they give preliminary attainment, N, distribution and contribution by instrument, all from the official engine.
- **I-7** extends that model to courses, programs and periods, and adds the visibility filter. The comparison with other sections (AC-29.4) remains in I-7.
- **The dependency graph** adds I-1 → I-6.
- **AC-20.1** is accepted complete at I-6.

**Verification.** As the reviewer specifies: at the I-6 gate, a synthetic section's preview shows every AC-20.1 value, computed by the I-1 engine.

## 3. Changes Requiring Owner Approval

None.

## 4. Validation Performed

**Gates.** Each increment's gate was re-checked against its dependencies. Every criterion in §10.2 and every case in §10.2a can be executed with the work delivered by that increment and the ones before it.

**Coverage.** All SRS acceptance criteria are assigned (checked by script).

**Tests.** No application code exists; no tests were run.

## 5. Readiness for Follow-Up Review

`IMPLEMENTATION_PLAN.md` v0.3 is ready for follow-up review. No owner questions are open.
