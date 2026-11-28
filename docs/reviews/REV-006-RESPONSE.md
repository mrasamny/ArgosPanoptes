# Development Response to REV-006 — Follow-Up SRS Review (SRS-002)

| Field | Value |
|---|---|
| Responds to | `docs/reviews/REV-006-SRC.md` (review ID SRS-002, 2026-11-28) |
| Response date | 2026-11-28 |
| Author | Claude Code (development agent) |
| Reviewed revision | `phase/requirements` at `2a3ec1b`, plus the uncommitted SRS v0.2 and the REV-005 response |
| Revised documents | `SRS.md` v0.3, `TRACEABILITY_MATRIX.md` v0.3, `OPEN_QUESTIONS.md` v0.10, `REQUIREMENTS_PRIORITIZATION.md` v0.10, `REQUIREMENTS_REVIEW.md` (R-05 rule 5 annotation), `DECISION_LOG.md`, `GLOSSARY.md`, `PROJECT_STATUS.md` |
| Original review report | Not modified |

## 1. Summary

The reviewer confirmed that all six REV-005 findings are resolved, and reported two High findings and one Medium finding.

The first copy of `REV-006-SRC.md` was truncated: SRS-002-02 ended mid-sentence and SRS-002-03 was missing. The owner supplied the complete report, and this response covers all three findings.

| Finding | Classification | Owner approval needed |
|---|---|---|
| SRS-002-01 Temporary uploads conflict with non-retention | Accepted | No: applies the approved PRV-011 and PRV-005 |
| SRS-002-02 Administrator OIDC MFA has no criterion | Accepted | Yes, for the application check the reviewer asks for: Q-59 (PD-039), **accepted (D-078)** |
| SRS-002-03 Bulk course creation cannot establish the responsible program | Accepted | No: defines a state the approved D-076 already implies |

## 2. Finding-by-Finding Response

### SRS-002-01 — Temporary uploads conflict with small-section non-retention (High)

**Classification: Accepted.**

**Rationale.** The finding is correct, and the development agent introduced the defect. In v0.2, AC-13.11 allowed uploads and intermediate data in a temporary location, deleted later by a sweep. Eligibility is not known until the file is parsed. So every below-five upload, and every anonymous upload whose eligibility is unknown, would be written to temporary storage, which PRV-011 forbids.

Two related gaps not raised by the reviewer:

- **Anonymous imports.** If a declaration could be supplied after the upload, the content would have to be held somewhere while it waited, with eligibility unknown.
- **Memory paging.** In-memory processing can still reach disk through swap or crash dumps.

**Correction.** The correction goes further than the reviewer's suggestion of an in-memory check *before* file-backed staging. It removes file-backed staging entirely:

- **AC-13.11 (rewritten).** Each upload is received, parsed, de-identified and eligibility-checked **in memory, within the submitting request**:
  - Nothing is written to disk, a temporary file, a cache, a queue or a log. The framework's disk spooling of uploads is disabled.
  - The upload size limit (NFR-SEC-004) keeps in-memory processing feasible at pilot scale.
  - If the section has fewer than 5 eligible students, or its eligibility is unknown, all content is discarded and only the withheld record may be created.
  - For an eligible section, only sanitized distributions, with no identifiers, may be held for the preview and confirmation, and they expire if not confirmed.
  - Phase 4 sets the deployment controls on swap and crash dumps.
- **AC-14.2.** The declaration is entered in the **same submission** as the anonymous upload or manual entry. Content is never kept to await a declaration.
- **New AC-13.12** implements the reviewer's verification. Three cases, each seeded with synthetic identifiers and distinctive score values:
  - a 4-student gradebook upload;
  - an import interrupted by terminating the server process;
  - an anonymous upload with no declaration.

  After each, no seeded value is found in the database, temporary directories, other file stores, logs, error reports, caches, queues or a later backup.

**Why not stage eligible uploads on disk?** Staging would be allowed for sections with 5 or more students, but it would add a second code path and a disposal mechanism to secure. It would also expose identifiers, since gradebook files contain student names. Pilot-scale files fit comfortably in memory. Phase 4 can revisit this if file sizes require it.

### SRS-002-02 — Administrator OIDC MFA has no acceptance criterion (High)

**Classification: Accepted.**

**Rationale.** The finding is correct. USR-008 requires MFA for Administrators, and R-05 rule 5 requires the OIDC provider to enforce it. No criterion verified the OIDC half, yet Appendix A marked USR-008 as covered.

**Correction.**

- **New AC-02.12.** Administrator MFA over OIDC is verified by **demonstration at deployment and after any provider configuration change**: an Administrator account that has not completed a second factor cannot complete OIDC sign-in. The operator guide documents the setting. This matches R-05, which defines the control as deployment configuration.

**Application check (PD-039, Q-59; approved as D-078).** The complete report asks for a criterion that *refuses* Administrator OIDC access unless MFA is verified. A configuration-only control cannot refuse anything itself, and it fails silently if the provider policy changes. AC-02.12 now requires the application to refuse an Administrator's OIDC sign-in unless the ID token asserts a second factor (`amr`, or a configured `acr`), and to audit the refusal. The deployment demonstration and the documented provider setting remain part of acceptance, as the reviewer asks. This amends approved R-05 rule 5. The owner accepted it (Q-59, D-078), and R-05 rule 5 is annotated. Phase 3/4 confirms that the provider emits the claim; if it cannot, the gap is reported to the owner.

### SRS-002-03 — Bulk course creation cannot establish the required responsible program (Medium)

**Classification: Accepted.**

**Rationale.** The finding is correct, and the development agent introduced the contradiction in v0.2:

- AC-06.1 required every course to have a responsible program from its own curricula.
- AC-11.8 created courses without curriculum associations, and left Director-imported courses unassigned.

The underlying gap is wider than bulk import. Under D-076, only an Administrator assigns the responsible program, but Directors create courses (US-06). **Any** Director-created course therefore exists for a time without one, so an unassigned state must be defined whatever the import path.

**Correction.** The reviewer offered two corrections. Both are applied, since each covers a different case:

- **Atomic import path (AC-11.8, rewritten).** A row may carry the course's curriculum inclusions and, for Administrators, its responsible program. Each row is created atomically, or not at all. A row is rejected if:
  - its responsible program is not among its curriculum programs;
  - a Director's row names a responsible program;
  - a Director's row adds a curriculum association outside the Director's scope.
- **Defined pending state (AC-06.5).** A course without a responsible program is *pending assignment*:
  - It is otherwise fully usable: curricula, CLOs, sections, evidence, mappings and submission.
  - No Director can finalize or reopen its sections, and none is a full-detail viewer of them.
  - Under D-076's fallback ("no eligible Director can act"), only an Administrator can finalize, and is prompted to assign a responsible program.
  - Pending courses appear in Administrators' task lists and the progress view.
- **Integrity rule (AC-06.6).** The curriculum association of a course's responsible program cannot be ended while that program is responsible, so a course never points outside its curricula.

AC-06.1, BR-R15 and the glossary are aligned with these rules.

**Verification (Administrator and Director imports, as the reviewer requires).** The AC-11.8 example covers four rows:

| Row | Importer | Contents | Result |
|---|---|---|---|
| CSC 410 | Administrator | Curricula CS and Mathematics; responsible program CS | Created and assigned |
| CSC 411 | Administrator | Curriculum Mathematics only; responsible program CS | Rejected |
| CSC 412 | CS Director | Curriculum CS; no responsible program | Created *pending assignment* |
| CSC 413 | CS Director | Names a responsible program | Rejected |

No owner approval is needed. The pending state applies D-076 as approved: the Administrator still chooses the responsible program, and the Administrator fallback already covers sections with no eligible Director.

## 3. Substantive Recheck of Appendix A

The reviewer noted that a cited criterion still needs a substantive check, so every MVP requirement was re-read against its full catalogue text and the criteria cited for it. Besides USR-008 (above), the recheck found:

| Requirement | Uncovered clause | Correction |
|---|---|---|
| TRM-001 | Term attributes, including status and submission deadline | New AC-05.5 |
| PRV-011 | "Each retained section's student count is stored" (student-row path) | AC-15.2 now checks that the count of 10 is stored. AC-14.3, AC-13.11 and AC-13.12 added to the row. |
| STA-004 | Pooled distributions at each level, not only at outcome level | AC-26.2 lists the levels |
| CMP-008 | "Templates are validated" | AC-19.1 (already testing it) added to the row |
| STA-001 | Number of datasets | AC-30.1 (already testing it) added to the row |

No other row was found to cite a criterion that misses part of its requirement. Per-row judgements are visible in Appendix A for the reviewer to check.

## 4. Changes Requiring Owner Approval

- Q-59 (PD-039) was accepted by the owner (D-078).
- **SRS approval,** after follow-up review.

## 5. Validation Performed

- **Generator checks.** The traceability generator was re-run:
  - 230 rows and 35 stories;
  - 0 MVP requirements without coverage;
  - 0 cited ACs that do not exist;
  - 182 acceptance criteria.
- **Cross-references.** All D-, Q- and PD- identifiers resolve.
- No application code or tests exist; none were run.

## 6. Readiness for Follow-Up Review

SRS v0.3 is ready for follow-up review of BR-R15, AC-02.12, AC-05.5, AC-06.1, AC-06.5, AC-06.6, AC-11.8, AC-13.11, AC-13.12, AC-14.2, AC-15.2, AC-26.2 and Appendix A. All three REV-006 findings are addressed by approved rules or corrections. No owner questions remain open.
