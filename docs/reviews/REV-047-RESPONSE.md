# Development Response to REV-047 — I-10 Follow-up Review

| Field | Value |
|---|---|
| Responds to | `docs/reviews/REV-047-I-10.md` (2026-12-28) |
| Response date | 2026-12-28 |
| Author | Claude Code (development agent) |
| Reviewed revision | `impl/i-10-purge-ops` at `e00bd29` |
| Revised work | `DECISION_LOG.md` (D-138, D-139); `I-10-REPORT.md`; `TRACEABILITY_MATRIX.md` §5.11; `PROJECT_STATUS.md`. No code change. |
| Original review report | Not modified |

## 1. Summary

**The one finding is accepted.** It cannot be closed by development work alone. The owner decided to keep I-10 open until the drill is done (D-139).

| Finding | Classification | Action | Owner approval |
|---|---|---|---|
| I10-003 (High): the required staging restore drill remains incomplete | Accepted | Not deferred. I-10 stays open until the owner provides the DSU staging server and the development agent runs and records the drill there. | **Yes (D-139)** |

REV-047 records I10-001 and I10-002 as resolved.

The review's outstanding question about I-10 report §5 items 1, 2 and 8 is also answered: **the owner confirmed all three (D-138).**

## 2. Finding-by-Finding Response

### I10-003 — Required staging restore drill remains incomplete (High)

**Classification: Accepted.**

**Rationale.** The review is right.
- Implementation plan §10.2 assigns a part of AC-35.1 to I-10. Under §10.2b, that part is a restore drill on staging carried out by the development agent.
- A criterion assigned to an increment must pass at that increment, or be deferred by the owner. I-10 report §7 already recorded the drill as not done, because the DSU staging server is not available (IA-03).
- The operations drill (`make drill`, also in CI) runs the same scripts and keys on one machine: backups, the staging pull over SSH, and a restore after host loss. It does not show the deployment and restore path on DSU's staging environment: its host, network, certificate and DNS (D-097).

**Decision (D-139, owner, 2026-12-28).** The owner was offered a deferral to a gate before go-live, and chose instead to **keep I-10 open until the drill is done**. I-10 is not approved until:
1. the owner provides the DSU staging server (IA-03), with access for the development agent, the wildcard certificate and staging DNS (D-097);
2. the development agent runs the documented restore on staging (`docs/operations/PURGE_AND_BACKUP_OPERATIONS.md`) with synthetic data and synthetic keys;
3. the result and the elapsed time are recorded in the I-10 report, for a follow-up review.

**Status.** Open, waiting on the owner's staging server. No development work is possible on it until then. The drill procedure, scripts and images are already in place and pass in CI.

## 3. Other Owner Decisions in This Response

**D-138 (owner, 2026-12-28): I-10 report §5 items 1, 2 and 8 confirmed.**
- **Item 1:** the `ops` module sits above `workflow` and `findings` (architecture §5.1).
- **Item 2:** the purge and snapshot reissue run when the correction is recorded, not on re-finalization (SRS AC-16.6 wording; architecture §9.1 step 3).
- **Item 8:** production runs a fifth container, `ops`, and staging runs a `collector` project (architecture §17.1).

## 4. Test Results

No code changed, so the results of CI run 52402346028 at `b205004` stand: backend, frontend, end-to-end on Chromium and Firefox, and the operations drill all passed.

## 5. Changes Requiring Owner Action

- **The DSU staging server (IA-03)**, with access, the wildcard certificate and staging DNS (D-097). Needed before I-10 can be approved (D-139).
- **The monthly retention count** for staging's backup copies, before go-live.
