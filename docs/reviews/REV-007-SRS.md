| ID | Severity / category | Evidence and impact | Correction and acceptance criterion |
|---|---|---|---|
|  |  | deployment demonstration is the “remaining control.” This could be read as permission to sign in without the required claim. | State explicitly that Administrator OIDC sign-in remains refused when the claim is unavailable; report provider incompatibility to the owner. Verify with a token lacking acceptable amr/acr, even when provider MFA is configured. |
| SRS-004-02 | Medium — workflow authority | D-076 assigns each course a responsible program and permits Administrator finalization when no eligible Director can act. AC-06.5 lets an Administrator finalize a pending course after merely being prompted to assign one. The program responsible for that finalized assessment could remain undefined. | Require assignment of a valid responsible program before finalization, or obtain an explicit owner decision allowing finalized pending courses. Verify that a prompt cannot simply be dismissed to finalize without an assignment. |
| SRS-004-03 | Low — traceability accuracy | The matrix story index says US-06 has “AC-06.1 – AC-06.4 (6).” The revision added AC-06.5 and AC-06.6, so the range is stale. | Show AC-06.1 – AC-06.6 (6) and verify generated story ranges as well as counts. |

### Validation and recommendation

I checked the revised privacy, authentication, course-import, and pending-course criteria against D-076 and D-078. Appendix A has 187 MVP rows and 182 defined acceptance criteria, with no undefined explicit AC references. No application tests were run; no repository files were changed. No owner questions remain open; the pending institutional actions remain tracked separately.

Recommend revision and follow-up review of these three points before SRS approval. The recommendation is advisory; only the project owner approves the phase.