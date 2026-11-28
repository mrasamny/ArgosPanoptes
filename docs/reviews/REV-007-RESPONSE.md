# Development Response to REV-007 — Follow-Up SRS Review

| Field | Value |
|---|---|
| Responds to | `docs/reviews/REV-007-SRS.md` (findings SRS-004-01 – SRS-004-03, 2026-11-28) |
| Response date | 2026-11-28 |
| Author | Claude Code (development agent) |
| Reviewed revision | SRS v0.3 and matrix v0.3 (uncommitted, on `phase/requirements` at `2a3ec1b`) |
| Revised documents | `SRS.md` v0.4, `TRACEABILITY_MATRIX.md` v0.4, `OPEN_QUESTIONS.md` v0.11, `DECISION_LOG.md`, `GLOSSARY.md`, `PROJECT_STATUS.md` |
| Original review report | Not modified |

## 1. Summary

**The review file is truncated at the start.** The header, executive summary, prior-finding status, and the ID, severity and opening of SRS-004-01 are missing. The file begins mid-way through that finding's evidence. The finding's subject, correction and verification are present, so all three findings could be evaluated. Its severity is not known.

| Finding | Classification | Owner approval needed |
|---|---|---|
| SRS-004-01 Administrator OIDC sign-in could be read as allowed without the MFA claim | Accepted | **Yes: Q-60 (PD-040)**, because the accepted Q-59 recommendation contains the ambiguous wording |
| SRS-004-02 (Medium) A pending-assignment course could be finalized without a responsible program | Accepted | No: withdraws the development agent's own extension of D-076 |
| SRS-004-03 (Low) Stale story range in the matrix | Accepted | No |

## 2. Finding-by-Finding Response

### SRS-004-01 — Administrator OIDC sign-in without the required claim (severity not visible)

**Classification: Accepted.**

**Rationale.** The finding is correct. AC-02.12 v0.3 said that if the provider cannot emit the claim, "the demonstration is the remaining control". That can be read as permission to accept Administrator sign-ins on the strength of provider configuration, which the application cannot verify. The source of the ambiguity is the development agent's own PD-039 / Q-59 recommendation, which the owner accepted: "if it cannot, the deployment demonstration (AC-02.12) remains the control". D-078 itself states the check without exception ("accepted only if the ID token asserts a second factor"). The two texts conflict, and only the owner can say which governs.

**Correction (SRS v0.4, pending Q-60).**

- **AC-02.12** now states that provider MFA configuration never substitutes for the claim. A token without an acceptable `amr`/`acr` value is refused **even when the provider is configured to require MFA**. This is the reviewer's verification case.
- **If the provider cannot emit an acceptable claim,** Administrator OIDC sign-in stays refused. Administrators use local login with TOTP (AC-02.4), and the incompatibility is reported to the owner.

**Why fail closed costs little.** Administrators always have local login with TOTP, so refusing OIDC never locks them out.

**Owner approval required:** yes, Q-60 (PD-040). It replaces the PD-039 fallback wording. AC-02.12 is marked pending Q-60.

### SRS-004-02 — A pending course could be finalized without a responsible program (Medium)

**Classification: Accepted.**

**Rationale.** The finding is correct. In v0.3, the development agent extended D-076's Administrator fallback ("no eligible Director can act") to courses with no responsible program. D-076 contemplated a vacancy or self-submission within an assigned program, not the absence of one. The extension allowed finalized assessments with no responsible program, and a prompt that could be ignored.

**Correction (the reviewer's first option; no owner decision needed).**

- **BR-R15 and AC-06.5.** No one, including an Administrator, can finalize a section of a course pending assignment until a responsible program is assigned. A finalize request through the UI or the API is refused with a message naming the missing assignment, and there is no option to dismiss it and proceed. This is the reviewer's verification.
- **After assignment,** BR-R15 applies in full, including the D-076 Administrator fallback.
- **A course in no curriculum** cannot be assigned (AC-06.1), so its sections stay unfinalized until it is included in one. Such sections contribute to no program in the meantime.
- **Reopening.** An Administrator may still reopen a finalized section of a course that later returns to pending (D-036, AC-06.6).
- The glossary is aligned.

### SRS-004-03 — Stale story range in the matrix (Low)

**Classification: Accepted.**

**Rationale.** The finding is correct, and the cause was a process error rather than the generator's counting. In v0.3, the matrix was regenerated **before** AC-06.4 was moved back into numeric order, so the index read "AC-06.1 – AC-06.4 (6)". The criteria count was right; the range was stale.

**Correction.**

- **Ranges are now derived from the story's numbering.** The generator no longer takes the range from the first and last criteria in document order.
- **New check.** The generator refuses to write the matrix if any story's criteria are out of order, non-contiguous or numbered under another story. Its check mode reports the same.
- **Regenerated last.** The matrix is regenerated after all SRS edits. US-06 now reads "AC-06.1 – AC-06.6 (6)".

## 3. Changes Requiring Owner Approval

- **Q-60 (PD-040):** fail-closed Administrator OIDC sign-in.
- **SRS approval,** after follow-up review.

## 4. Validation Performed

- **Generator checks.** The generator was re-run in check mode:
  - 230 rows and 35 stories;
  - 0 MVP requirements without coverage;
  - 0 undefined AC references;
  - 0 stories with out-of-order or non-contiguous criteria;
  - 182 acceptance criteria.
- **Identifiers.** All D-, PD- and Q- identifiers cited in the SRS and this response resolve.
- No application code or tests exist; none were run.

## 5. Readiness for Follow-Up Review

SRS v0.4 is ready for follow-up review of BR-R15, AC-02.12, AC-06.5 and the matrix story index. SRS-004-02 and SRS-004-03 are closed by corrections. SRS-004-01 is corrected in the SRS and closes when the owner answers Q-60.

## 6. Owner Decision After the Response (2026-11-28)

| Question | Owner answer (verbatim) | Decision | Effect |
|---|---|---|---|
| Q-60 | Accept | D-079 | Administrator OIDC sign-in is refused without an acceptable `amr`/`acr` claim, even when provider MFA is configured. If the provider cannot emit the claim, Administrators use local login with TOTP, and the incompatibility is reported to the owner. |

PD-040 is approved. D-078 and R-05 rule 5 are annotated, and AC-02.12 is no longer pending. All three REV-007 findings are addressed by approved rules or corrections. No owner questions remain open, and SRS v0.4 is ready for follow-up review.

