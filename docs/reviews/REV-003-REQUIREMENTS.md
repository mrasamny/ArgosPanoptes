## 1. Review Metadata

- Review ID: REV-003, follow-up requirements review
- Date: 2026-11-27
- Reviewed revision: phase/requirements at e2bd1b7665715e6ca9801c0a375d2aae617f6cbc, plus the current uncommitted v0.6 documentation, compared with main at e7afc4816e76dedd370af961e13b65d5af43a8d1.
- Scope and documents: The Phase 1 specification, status, decision log, glossary, requirements documents, REV-002, and Claude Code’s response. No repository files were changed.

## 2. Executive Summary

The approved revisions address the three REV-002 enforceability gaps: corrections now purge earlier evidence and reissue affected reports; k is fixed at five with retained section counts; and anonymous imports require an audited count or fail closed. One privacy eligibility gap remains in the administrative-count path.

## 3. Summary of Findings

| Critical | High | Medium | Low | Advisory |
|---:|---:|---:|---:|---:|
| 0 | 1 | 0 | 0 | 0 |

REV-002 disposition: REV-002-01 is partially resolved pending Office of Assessment acceptance of the stated backup lag. REV-002-02 is resolved. REV-002-03 is partially resolved because of the finding below.

## 4. Detailed Finding

### REV-003-01 — Administrative enrollment counts may include ineligible students

- Severity / category: High / privacy and import validation
- Applicable decisions: D-066 and D-069 exclude identified withdrawn students and the Canvas Test Student from the section’s threshold count; D-072 permits an administrative enrollment count for anonymous imports.
- References: REQUIREMENTS_REVIEW.md:1285, REQUIREMENTS_REVIEW.md:1413, DECISION_LOG.md:114.
- Evidence: The import rule says an administrative count is used instead of the importer’s declaration, but does not require that count to represent the eligible students defined by the privacy rule. For example, an administrative count of six that includes two withdrawn students would pass k = 5, although only four eligible students remain.
- Potential impact: Evidence from a section below the approved privacy threshold could be retained.
- Recommended action: Define the administrative count’s source, effective time, section or section-group scope, and treatment of withdrawn and test-student records. When that count cannot establish five eligible students, fail closed or use the approved attestation path under a stated rule.
- Acceptance criteria: A synthetic section with six listed enrollments, two identified as withdrawn, and four eligible students does not retain anonymous evidence merely because the unfiltered enrollment count is six.

## 5. Validation Performed

I verified the revised privacy examples independently: the five-student section’s normalized total is 17.5; its removal changes the pooled result from 177.5/45 = 3.9444 to 160/40 = 4.00. The anonymous example contains 30 observations across eight components, with a largest component count of four. I checked that D-070–D-072 and PRV-013 record the owner’s Q-53–Q-55 answers.

These are document and arithmetic checks. No application tests were present or executed, and no student data was used.

## 6. Outstanding Questions

The Office of Assessment has yet to accept the period during which backups may contain evidence purged under D-070. OIE methodology ratification and the other institutional actions remain tracked in PROJECT_STATUS.md.

## 7. Overall Recommendation

Recommend revision and follow-up review of the administrative-count rule, followed by closure of the pending backup determination. This recommendation is advisory; only the project owner may approve Phase 1.
