# Development Response to REV-027 — Implementation Plan Follow-Up Review

| Field | Value |
|---|---|
| Responds to | `docs/reviews/REV-027-IMPLEMENTATION.md` (2026-12-01). The report's own heading reads "REV-028"; this response uses the file name, REV-027. |
| Response date | 2026-12-02 |
| Author | Claude Code (development agent) |
| Reviewed revision | `phase/implementation-plan` at `d7de3b5`, plus the uncommitted `IMPLEMENTATION_PLAN.md` v0.4 |
| Revised documents | `IMPLEMENTATION_PLAN.md` v0.5; `PROJECT_STATUS.md` |
| Original review report | Not modified |

## 1. Summary

The reviewer found PLAN-001 – PLAN-003 resolved, and reported one new Medium finding. **It is accepted.** No owner decision is needed: only the increment at which the criterion is verified changes.

The REV-026 sweep compared each criterion with the software its increment delivers, but not with the environments and guides it needs. Every criterion requiring a demonstration, a deployment or a documented procedure was therefore checked again. One more was found: AC-35.1.

| Finding | Classification | Correction | Owner approval |
|---|---|---|---|
| PLAN-004 I-2 cannot complete the Administrator OIDC MFA demonstration (Medium) | Accepted | The claim check is accepted at I-2; the provider demonstration completes AC-02.12 at I-12 on staging and is repeated on production at go-live. AC-35.1 was corrected the same way | No |

## 2. Finding-by-Finding Response

### PLAN-004 — I-2 cannot complete the Administrator OIDC MFA demonstration (Medium)

**Classification: Accepted.**

**Rationale.** The finding is correct.

- AC-02.12 has two parts: the application's fail-closed claim check, and a demonstration at deployment that the provider requires a second factor, with both settings in the operator guide.
- Staging arrives in I-10 and the operator guide in I-12, so I-2 can verify only the first part.
- §8 also listed the provider dependency as "I-2 testing on staging", which contradicted the environment schedule in §7.1.

**Correction (§10.2, §10.2b, §8, §7.4).**

| Part | Where | What is verified |
|---|---|---|
| Claim check | I-2, in CI against a test OIDC provider | Refusal of an Administrator token without an acceptable `amr` or `acr`, with the refusal audited; sign-in with one; a Director unaffected |
| Provider demonstration (completes AC-02.12) | I-12, on staging with the real Authentik configuration | The provider requires a second factor for an Administrator, **and** the application still refuses a token lacking an acceptable claim while provider MFA is configured; both settings documented in the operator guide |
| Repeat | Go-live on production (§7.4), and after any provider configuration change | The same demonstration, recorded |

The §8 dependency row now reads "I-12 demonstration on staging; go-live".

### The same problem elsewhere

**AC-35.1** requires a *documented* restore carried out *by the owner*. It was assigned to I-10, but the operator guide that documents the procedure arrives in I-12.

- **I-10** keeps the part it can verify: the restore scripts, and a drill on staging by the development agent, timed against the recovery time objective (RTO).
- **I-12** completes the criterion: the owner carries out the restore on staging, following the operator guide.
- **§7.4** repeats the restore before go-live, as before.

No other criterion depends on staging, production or the guides before they exist. AC-35.2 is an automated restore gate, testable on staging at I-10. AC-35.4 is already assigned to I-12.

## 3. Changes Requiring Owner Approval

None.

## 4. Validation Performed

**Checks.**

- Every SRS criterion containing "deployment", "demonstration", "staging", "production", "provider", "operator", "documented" or "restore" was compared with the environment schedule (§7.1) and the guide schedule (I-12).
- The script checks over §10.2 and §10.2b pass:
  - every criterion is assigned;
  - every part has a completing increment;
  - §10.2b lists exactly the criteria shown as parts.

**Tests.** No application code exists; no tests were run.

## 5. Readiness for Follow-Up Review

`IMPLEMENTATION_PLAN.md` v0.5 is ready for follow-up review. No owner questions are open.
