## SRS review

Review ID: SRS-001
Date: 2026-11-28
Phase: Phase 1 — Requirements Analysis
Reviewed revision: phase/requirements at commit 2a3ec1b595260bcd73b64ea48d3b0b657ab7d8ac, including the uncommitted SRS v0.1 and traceability matrix. Original approved project baseline: main at e7afc4816e76dedd370af961e13b65d5af43a8d1.
Scope: SRS.md, its traceability matrix, the approved specification, requirements catalogue and analysis, owner answers, decision log, glossary, project status, and prior independent reviews and responses.

### Executive summary

The SRS carries forward the approved Q-05/Q-06 exclusive selection method and the later small-population purge decisions. The numerical examples checked are correct. One acceptance criterion conflicts with the approved privacy rule for import previews. Several approved capabilities lack specific acceptance coverage, and shared-course finalization authority remains ambiguous.

Findings: 0 Critical · 1 High · 5 Medium · 0 Low · 0 Advisory.

### Detailed findings

| ID | Severity / category | Evidence and impact | Recommended correction and verification |
|---|---|---|---|
| SRS-001-01 | High — privacy consistency | AC-13.4 says the import preview shows each component’s distribution. Approved PRV-011 requires a below-five section’s preview to state that evidence is withheld without showing scores. An unconditional preview could expose prohibited small-section data before retention is denied. | Make AC-13.4 conditional on eligibility. Verify that previews for sections or section groups below five show neither scores nor distributions. |
| SRS-001-02 | Medium — workflow authority | AC-06.1 gives a shared course an owning unit, while BR-R15 and AC-27.4 assign finalization and reopening to the “owning-program Director.” For a course owned by a department and used by several programs, the authorized person is undefined. This affects the single workflow required by WKF-006 and decision D-036. | Define how a course’s owning unit determines one authorized finalizer and reopener, including a vacancy or self-submission case. Verify the rule with a shared-course scenario. |
| SRS-001-03 | Medium — MVP acceptance coverage | Approved SCT-007 includes CSV bulk import of courses, sections and assignments. AC-11.2 checks only sections with instructor assignments; no criterion checks bulk course creation. The MVP could pass the story while missing part of the catalogued capability. | Clarify “assignments” in SCT-007 and add acceptance criteria for each approved bulk-import entity, including invalid-row handling. |
| SRS-001-04 | Medium — authentication coverage | USR-013 requires local and OIDC login to be disableable per user and globally. AC-02.7 tests only global local-login disablement. Per-user controls and global OIDC disablement have no explicit acceptance criterion. | Add cases for both methods at both scopes; verify that existing sessions are handled consistently with USR-013. |
| SRS-001-05 | Medium — approved configurability | CAL-020 requires a configurable diagnostic-difference threshold, default 0.50. The approved diagnostic analysis also calls for a configurable low-N marker. BR-R12 and AC-24 state fixed values of 0.50 and 10, without testing configuration. | State these as defaults and add acceptance cases using changed values, while preserving the official attainment calculation. |
| SRS-001-06 | Medium — traceability | SRS §8 says the matrix maps each requirement to its acceptance criteria. The matrix lists story IDs and “Story AC,” but no requirement-level AC IDs. Thus its 187/187 coverage count can include a story that does not actually test the full requirement, as SCT-007 illustrates. | Link each MVP requirement to the specific AC IDs that verify it, or mark an uncovered part explicitly. Recheck the coverage count after doing so. |

### Validation performed

I independently recalculated the SRS examples: Items mode 1410/330 = 4.27, Total mode 195/60 = 3.25, the exceptional-data mean 101/28 = 3.61 with population SD 1.45, the session aggregate 207/57 = 3.63, and the privacy-purge change from 177.5/45 = 3.94 to 160/40 = 4.00. I checked the approved Q-05/Q-06 method, eligibility and purge rules, workflow and access decisions, MVP catalogue entries, and traceability claims. This was a documentation review; no application tests were executed and no repository files were changed.

### Outstanding questions

The owner or requirements team needs to resolve which Director controls a shared course when its owning unit is not a program, and clarify whether “assignments” in SCT-007 means instructor assignments. OIE ratification and the other institutional actions remain tracked in the project status.

### Overall recommendation

Recommend revision and follow-up review. Resolve the privacy-preview conflict and make the affected MVP acceptance criteria traceable before SRS approval. Phase approval remains the project owner’s decision.