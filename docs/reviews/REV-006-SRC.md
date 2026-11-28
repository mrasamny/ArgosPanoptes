## Follow-up SRS review — SRS-002

Date: 2026-11-28 · Phase: Phase 1 — Requirements Analysis
Reviewed revision: phase/requirements at 2a3ec1b595260bcd73b64ea48d3b0b657ab7d8ac, including the uncommitted SRS v0.2 and response. Baseline: main at e7afc4816e76dedd370af961e13b65d5af43a8d1.
Scope: SRS.md, traceability matrix, REV-005-RESPONSE.md, the original review, and the applicable specification, catalogue, analysis, decisions, owner answers, glossary, and project status.

### Executive summary

The response resolves the six REV-005 findings. In particular, the preview now withholds small-section scores, Q-57 defines shared-course authority, Q-58 approves threshold settings, and the matrix links requirements to specific criteria. I found two security and privacy gaps and one contradiction introduced or exposed by the revisions.

New findings: 0 Critical · 2 High · 1 Medium · 0 Low · 0 Advisory.

### Prior finding status

| Finding | Status |
|---|---|
| SRS-001-01 — import preview | Resolved. AC-13.4 and AC-14.7 apply the below-five rule before showing distributions. |
| SRS-001-02 — shared-course authority | Resolved. D-076 and AC-27.8 identify the responsible program and administrator fallback. |
| SRS-001-03 — bulk import coverage | Resolved. Course and section import criteria were added; a new course-creation contradiction is reported below. |
| SRS-001-04 — authentication coverage | Resolved. Per-user controls are covered. The response correctly cites approved R-05 for global local login disablement. |
| SRS-001-05 — configurable thresholds | Resolved. D-077 and the revised criteria cover configuration and historical values. |
| SRS-001-06 — requirement-level traceability | Resolved structurally. Appendix A has 187 MVP rows and cites existing AC IDs. The new MFA gap shows that a cited criterion still needs a substantive coverage check. |

### New findings

SRS-002-01 — Temporary uploads conflict with small-section non-retention
High · Privacy and data handling. Approved PRV-011 requires below-five evidence to be processed in memory and never written to temporary files. New AC-13.11 places uploaded files and intermediate data in a temporary location, with a later sweep for leftovers. It does not exempt imports whose eligibility is unknown or below five. An implementation following that criterion could write prohibited scores to temporary storage. Correction: Specify an in-memory eligibility check before any file-backed staging, and test a below-five upload and an interrupted import for surviving files, logs, and backups.

SRS-002-02 — Administrator OIDC MFA has no acceptance criterion
High · Authentication. Approved R-05 rule 5 requires the OIDC provider to enforce MFA for Administrators. AC-02.4 covers only local TOTP; AC-02.5 covers OIDC linking without MFA. Appendix A nevertheless marks USR-008 covered. An administrator could meet every stated sign-in criterion through an OIDC deployment without MFA. Correction: Add a deployment and sign-in criterion that refuses Administrator OIDC access unless provider-enforced MFA is verified; include its configuration check in acceptance.

SRS-002-03 — Bulk course creation cannot establish the required responsible program
Medium · Data integrity and workflow. AC-06.1 requires every course’s responsible program to be in that course’s curriculum. AC-11.8 creates new courses from CSV rows without creating that curriculum association; it also says a Director’s import leaves the responsible program for later assignment. That permits an invalid course state or leaves a valid course unable to satisfy its required fields. Correction: Define an atomic import path that creates or validates the curriculum association and responsible-program assignment, or explicitly define a restricted pending state. Verify both Administrator and Director imports.

### Validation and outstanding matters

I checked D-076/D-077 against the revised rules, the six prior findings against the response, the cited acceptance criteria, and Appendix A’s structure: 187 MVP rows, 177 defined acceptance criteria, and no undefined explicit AC references. The revised threshold examples are arithmetically consistent. No application tests exist or were run; no repository files were changed.

No owner question is currently open for the SRS. OIE ratification and the other institutional actions remain tracked in the project status.

### Overall recommendation

Recommend revision and follow-up review. Resolve the two High findings and the course-creation contradiction before SRS approval. Approval remains the project owner’s decision.