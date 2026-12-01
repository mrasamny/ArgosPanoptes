# Development Response to REV-021 — Database Design Follow-Up Review (DB-002)

| Field | Value |
|---|---|
| Responds to | `docs/reviews/REV-021-DATABASE.md` (review ID DB-002, 2026-12-01) |
| Response date | 2026-12-01 |
| Author | Claude Code (development agent) |
| Reviewed revision | `phase/database` at `a35d81e`, plus the uncommitted `DATABASE_DESIGN.md` v0.4 and ADR-013 |
| Revised documents | `DATABASE_DESIGN.md` v0.5; `OPEN_QUESTIONS.md` v0.28 (Q-79); `PROJECT_STATUS.md`. Addendum: v0.6 after Q-79 (D-105) |
| Original review report | Not modified |

## 1. Summary

The reviewer found that DB-001-01 and DB-001-04 are resolved, and DB-001-02 and DB-001-03 partially resolved. The review reports one High and one Medium finding. **Both are accepted.**

- **DB-002-02** is a defect in the development agent's v0.3 correction. It is fixed without owner involvement.
- **DB-002-01** is a conflict between two owner decisions (D-103 (b), D-104) and an approved requirement (AC-16.5). Only the owner can resolve it, so it is raised as **Q-79**.

| Finding | Classification | Correction | Owner approval |
|---|---|---|---|
| DB-002-01 Flagging retained findings does not remove purged statistics (High) | Accepted | Conflict documented (§7.3); Q-79 proposes clearing the text of flagged findings | **Yes: Q-79** |
| DB-002-02 A replacement component cannot be inserted in the specified order (Medium) | Accepted | Retire the old component first, then insert the new one with a backward link | No |

## 2. Finding-by-Finding Response

### DB-002-01 — Flagging retained findings does not remove purged statistics (High)

**Classification: Accepted.**

**Rationale.** The finding is correct.

- Setting `needs_review` leaves `finding.body` unchanged, so a course finding on a single-section course can keep that section's mean or N after the purge.
- AC-16.5 says no table holds them.
- The same is true of the program findings that D-103 (b) relinks to a reissued snapshot, so Q-79 covers both decisions.

When the development agent raised Q-78, it recommended flagging and said this "relies on the author". It did not state plainly that the result conflicts with AC-16.5. That omission was the development agent's, and the reviewer is right to surface it.

**Owner decision needed (Q-79).** The reviewer's question, whether D-104 authorizes retaining the quoted statistics, is the owner's to answer. The options:

| Option | Effect | Assessment |
|---|---|---|
| **(A) Clear the text** (recommended) | Each flagged finding keeps its record (author, scope, links, dates), and its body is replaced by a fixed notice asking the author to rewrite it | Satisfies AC-16.5 as written; testable with the seeded-statistic test. The author's text is lost. |
| (B) Exception to AC-16.5 | The text is kept, visible only to its author and Administrators until reviewed, and cleared automatically if not reviewed within a set time | Changes an approved requirement; the values stay stored, and in backups, until cleared |
| (C) Automatic redaction | The purge removes the section's own figures from the text | Unreliable. One figure can be written many ways (3.5, 3.50, 70%), and short numbers appear in unrelated text. The test could not pass reliably. |

**Interim design (v0.5).** The purge SQL and §7.3 mark the body treatment "pending Q-79". The free-text test excludes the two retained classes until Q-79 is answered, and will then be aligned with the chosen rule, as the reviewer asks.

**Related residual, not part of this finding.** Labels, such as instrument names, also survive a purge (§7.3, §18), because AC-15.1 requires the withheld record to name the instruments. This remains the documented Low risk.

### DB-002-02 — A replacement component cannot be inserted in the specified order (Medium)

**Classification: Accepted.**

**Rationale.** The finding is correct. MySQL checks unique and foreign keys row by row, not at commit.

- Inserting the new component first violated the one-current-key index.
- Marking the old component first required a forward reference to a row that did not exist yet.

**Correction (§5.6, §6.2).** The link now points backwards, and "current" is a property of the old row alone:

- `component.retired_at` is set once from `NULL`, and `current_key` is `NULL` once it is set;
- `component.replaces_component_id` is on the new row, with FK (`replaces_component_id`, `instrument_id`, `component_key`) → `component` (`id`, `instrument_id`, `component_key`). A replacement must name an earlier component of the same instrument and key.
- UNIQUE (`replaces_component_id`): a component is replaced at most once.
- A `BEFORE INSERT` trigger refuses a replacement of a component that is not retired.

**The transaction, in one revision-clock transaction:**

1. set `retired_at` on the old component, which frees the key;
2. insert the new component, pointing back to the old one, which exists and is retired;
3. append inactive versions of the old component's mappings.

Every statement satisfies the constraints at the moment it runs. A failure rolls back, and the old component stays current. Resolution (§8.1) never reads `retired_at`, so a section finalized earlier still resolves through the old component and its mapping versions at its `finalized_revision_no`.

**Verification (§15).** As the reviewer specifies, the transaction is run against the migrated constraints:

- it succeeds, and leaves exactly one current component per key;
- the reverse order fails;
- an earlier finalized section resolves through the old component;
- retiring twice, replacing a current component, or replacing a component under another key is refused.

## 3. Changes Requiring Owner Approval

**Q-79** (§2, DB-002-01). Recommendation: **(A)**, clear the text of flagged findings and keep their records. It applies to both D-103 (b) and D-104 findings. Option (B) would amend AC-16.5.

## 4. Validation Performed

**Walk-throughs:**

- the replacement transaction, statement by statement, against every unique key, foreign key and trigger on `component`;
- resolution at a revision before and after the replacement;
- a purge with a retained course finding quoting the section's N and mean, showing where the value remains under v0.4 and under each Q-79 option.

**Cross-references.** All D-, Q- and AC- identifiers in the changed documents resolve.

**Tests.** No schema migration or application code exists; no tests were run.

## 5. Readiness for Follow-Up Review

DB-002-02 is ready for follow-up review in `DATABASE_DESIGN.md` v0.5. DB-002-01 awaits the owner's answer to Q-79. Once it is answered, the design will be updated and the whole response will be ready.

## Addendum — Q-79 Answered (2026-12-01)

The owner chose Option A (D-105). In `DATABASE_DESIGN.md` v0.6, the purge replaces the text of every finding it flags under D-103 (b) or D-104 with a fixed notice, and keeps the finding's record (§7.2, §7.3). The free-text test (§15) now seeds those findings too, so the reviewer's acceptance case applies: after the purge, a retained course finding that quoted the section's N and mean holds only the notice. Both DB-002 findings are ready for follow-up review, and no questions are open.
