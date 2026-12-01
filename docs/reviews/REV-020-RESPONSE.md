# Development Response to REV-020 — Database Design Review (DB-001)

| Field | Value |
|---|---|
| Responds to | `docs/reviews/REV-020-DATABASE.md` (review ID DB-001, 2026-11-29) |
| Response date | 2026-12-01 |
| Author | Claude Code (development agent) |
| Reviewed revision | `phase/database` at `a35d81e`, plus the uncommitted `DATABASE_DESIGN.md` v0.2 and ADR-013 |
| Revised documents | `DATABASE_DESIGN.md` v0.3; `OPEN_QUESTIONS.md` v0.26 (Q-78); `PROJECT_STATUS.md`. Addendum: v0.4 after Q-78 (D-104) |
| Original review report | Not modified |

## 1. Summary

The reviewer reported two High and two Medium findings. **All four are accepted.** Each one names a real gap between the schema and a rule the design already states.

The corrections specify the schema without changing any approved decision. One related gap, found while fixing DB-001-02, does need the owner and is raised as **Q-78**: findings that cover a purged section without being recorded on it.

| Finding | Classification | Correction | Owner approval |
|---|---|---|---|
| DB-001-01 Evidence and eligibility links do not enforce a common reporting unit (High) | Accepted | Composite same-unit (and same-instrument) foreign keys across dataset, version, submission and declaration (DB-10) | No |
| DB-001-02 Purge leaves fields that can retain quoted statistics (High) | Accepted | Free-text classes with a fixed purge treatment; unit reasons cleared; audit events about a unit carry no free text (§7.3) | No; related gap raised as Q-78 |
| DB-001-03 Component classification lacks a historical version boundary (Medium) | Accepted | Immutable instrument and component rows; a replacement component for a classification change (DB-11) | No |
| DB-001-04 An external instrument can have no usable identity key (Medium) | Accepted | Exactly one non-blank source key; `identity_key` `NOT NULL` | No |

## 2. Finding-by-Finding Response

### DB-001-01 — Evidence and eligibility links do not enforce a common reporting unit (High)

**Classification: Accepted.**

**Rationale.** The finding is correct. `evidence_version` had separate `dataset_id`, `reporting_unit_id` and `submission_id` columns with no key tying them together, and `evidence_submission` referenced a declaration by `id` alone. The purge deletes by `reporting_unit_id`, so it is only complete if no row can carry a different unit from its parent. The reviewer's second scenario is also right: a submission using another unit's declaration of 5 or more would bypass BR-R07.

**Correction (§2 DB-10, §5.6).** The design already used this pattern for "same course" (DB-05), and now uses it for the evidence chain:

| Table | New key |
|---|---|
| `instrument` | UNIQUE (`id`, `reporting_unit_id`) |
| `component` | UNIQUE (`id`, `instrument_id`, `reporting_unit_id`) |
| `evidence_dataset` | gains `instrument_id`; FK (`component_id`, `instrument_id`, `reporting_unit_id`) → `component`; UNIQUE (`id`, `instrument_id`, `reporting_unit_id`) |
| `evidence_submission` | FK (`instrument_id`, `reporting_unit_id`) → `instrument`; **FK (`eligibility_declaration_id`, `reporting_unit_id`) → `eligibility_declaration` (`id`, `reporting_unit_id`)**; UNIQUE (`id`, `instrument_id`, `reporting_unit_id`) |
| `evidence_version` | gains `instrument_id`; FK (`dataset_id`, `instrument_id`, `reporting_unit_id`) → `evidence_dataset`; FK (`submission_id`, `instrument_id`, `reporting_unit_id`) → `evidence_submission` |
| `eligibility_declaration` | UNIQUE (`id`, `reporting_unit_id`); FK → `reporting_unit` |

The correction goes slightly beyond the finding: it also carries `instrument_id`, so a version's dataset and submission must belong to the **same instrument**, not just the same unit. A submission's fingerprint is per unit and instrument (architecture §9), so a version produced by a submission for another instrument would be equally wrong.

**Effect on the purge.** Every row reachable from a unit's datasets now carries that unit's `reporting_unit_id`, so `WHERE reporting_unit_id = :unit` deletes all of it. The keys have no cascade, so the purge's existing order (versions, datasets, submissions, declarations) is the only one that succeeds. Which declaration a submission uses (the unit's latest) remains a service rule.

**Verification (§15).** Cross-unit and cross-instrument inserts are refused. After a purge, no version reachable from any of the unit's datasets remains.

### DB-001-02 — Purge leaves fields that can retain quoted statistics (High)

**Classification: Accepted.**

**Rationale.** The finding is correct. D-103 (b) covered findings and return comments, but `unit_assessment.status_reason`, `unit_assessment.reopen_reason` and `audit_event.reason` could also hold "N=5, mean=3.50", and the purge did not reach them. The development agent also found a further path: an audit record's `previous_values` and `new_values` could have copied those free-text columns.

**Correction (new §7.3, §5.8, §5.11, §7.2).** Every free-text column is now assigned a class in the column catalogue (§11), and each class has a fixed purge treatment:

| Class | Treatment |
|---|---|
| Unit-linked reasons and comments: `status_reason`, `reopen_reason`, `assessment_event.comment` (return comments, and now reassignment reasons, AC-27.6) | **Cleared by the purge.** The finalized-cycle trigger allows this only with `@purge_id` set. |
| Findings recorded on the unit | Deleted (D-103 (b)) |
| Program findings on a reissued snapshot | Relinked and flagged (D-103 (b)) |
| Other findings whose scope includes the unit | **Q-78** (§3) |
| `audit_event.reason` | **CHECK `reporting_unit_id IS NULL OR reason IS NULL`:** an event about a unit, identified by a new `reporting_unit_id` column, cannot carry free text. The reason stays in the unit's row and the audit refers to it by `entity_id`. Free-text columns are never copied into `previous_values` or `new_values`; the audit records `{"changed": true}` instead. |
| Codes (`declined_items`) and system text (`reissue_note`, `withheld_record.reason`) | No user text |
| Labels: instrument and component names, group labels, the withheld record's instrument names | Kept; see the residual below |

**The reviewer's question:** "Which evidence-related actions may accept free-text reasons that persist after a purge?" **None.** The reasons the SRS requires (reopening, AC-27.4; reassignment, AC-27.6) are stored in the unit's own rows and audited by reference. The audit record is permanent; the text is not. AC-34.1 asks for previous and revised values only "where appropriate" (spec §5.21), so recording that a free-text field changed, without its text, satisfies it.

The reviewer's alternative, controlled reason codes, was not adopted. It would replace the free-text reason that AC-27.4 implies with a fixed list, which would be a requirement change. It is not needed once the text lives in purgeable rows.

**Residual (§18).** Labels survive a purge, and AC-15.1 requires the withheld record to name the instruments. A user could still name an instrument "Exam 1 (N=4, mean 3.5)". Labels normally come from the Canvas file, and the forms will say that labels must not contain statistics. No reliable automatic check exists. This is recorded as a Low risk rather than hidden.

**Verification (§15).** The reviewer's acceptance test is adopted for every reason and comment path: seed each one with `N=4 mean=3.1234`, purge the unit, and search every table, including `audit_event`, for the string. An audit insert with both `reporting_unit_id` and `reason` is refused.

### DB-001-03 — Component classification lacks a historical version boundary (Medium)

**Classification: Accepted.**

**Rationale.** The finding is correct. `level` decides which selection mode a mapping may use (BR-R03), yet it was an unprotected column on an unversioned row. Editing it in place would change how earlier finalized sections are interpreted. `instrument` had the same gap for its identity columns.

**The reviewer's question:** should a classification change create a replacement component or a component version? **A replacement component** (DB-11). This is a schema design choice within the approved architecture, so no owner decision is needed.

**Correction (§5.6, §6.2).**

- `instrument` rows are immutable. `component` rows are immutable except `title` and a new `replaced_by_component_id`, which is set once. Triggers enforce both.
- `component` uniqueness moves to (`instrument_id`, `current_key`), where `current_key` is `NULL` once a component is replaced. Only one current component per key can exist.
- A classification change, in one revision-clock transaction:
  1. creates a new component with the same key and the new classification;
  2. marks the old one replaced;
  3. appends inactive versions of its mappings, as a mode change already does (AC-18.2).
- A section finalized before the change still resolves through the old component and its mapping versions at its `finalized_revision_no`. Preliminary results use only the new component once it is mapped and evidence is resubmitted.

**Why not a component version table.** Classification changes are rare corrections. Versioning them would add a `LATERAL` step to every resolution query (§8.1), and the replacement already gives the boundary the finding requires.

**Verification (§15).** An update of `level` or `component_type` is refused. After a replacement, an earlier finalized section resolves to the old classification.

### DB-001-04 — An external instrument can have no usable identity key (Medium)

**Classification: Accepted.**

**Rationale.** The finding is correct. The CHECK constrained only Canvas instruments. An external instrument with no `user_key` produced a `NULL` `identity_key`, which a MySQL unique index does not compare, so repeated imports could create duplicates.

**Correction (§5.6, §7.1, DA-03).**

- CHECK `(source = 'canvas' AND external_id IS NOT NULL AND user_key IS NULL) OR (source = 'external' AND user_key IS NOT NULL AND external_id IS NULL)`;
- CHECK that the key is not blank after trimming;
- `identity_key` is a `STORED NOT NULL` generated column, so an insert that would produce `NULL` fails.

**Repeated imports.** The importer trims the key and looks it up by unit and key. The case-insensitive collation treats `Exam 1` and `exam 1` as one key. A concurrent second insert fails on the unique index and re-reads the first row.

**Related clarification (DA-03).** An instrument confirmed by the instructor because the file carried only a quiz ID has `source = 'external'`. `source` names where the identity key comes from; the file format stays on the submission. Without this, DA-03 contradicted the new CHECK.

**Verification (§15).** The reviewer's acceptance cases, including concurrent imports, are listed.

## 3. Changes Requiring Owner Approval

**Q-78 — Findings that cover a purged section without being recorded on it.**

- **The gap.** D-103 (b) deletes findings recorded on the section, and flags program findings on a reissued snapshot. Other findings can also quote the section's statistics: course- or CLO-level findings for its term, and PLO or program findings on preliminary results for a period that includes the term. For a single-section course, the course mean *is* the section mean.
- **Options:**
  - **(A)** keep them and flag them `needs_review`;
  - **(B)** delete them;
  - **(C)** leave them unchanged.
- **Recommendation: (A).** It is consistent with D-103 (b). These findings interpret more than the section, so deleting them would lose work. Like D-103 (b), it relies on the author to remove a quoted statistic.

No other change needs approval. Until Q-78 is answered, the purge SQL leaves a "pending Q-78" marker (§7.2).

## 4. Validation Performed

**Walk-throughs:**

- the purge of a unit, with each evidence foreign key in place, confirming that the deletion order succeeds and nothing of the unit remains;
- the reviewer's free-text example through every reason and comment path, and through the audit trail;
- a component reclassification, followed by resolution at an earlier finalized revision and at the current revision;
- external-instrument inserts with no key, both keys, a blank key and a repeated key.

**Cross-references.** All D-, Q-, AC- and DB- identifiers in the changed documents resolve.

**Tests.** No schema migration or application code exists; no tests were run. The new acceptance tests are in §15 for Phase 8.

## 5. Readiness for Follow-Up Review

`DATABASE_DESIGN.md` v0.3 is ready for follow-up review of DB-001-01 to DB-001-04. Q-78 is open for the owner and does not block the review.

## Addendum — Q-78 Answered (2026-12-01)

The owner chose Option A (D-104). The purge now flags `needs_review` on findings that cover the purged unit without being recorded on it (`DATABASE_DESIGN.md` v0.4, §7.2 and §7.3). No questions are open, and v0.4 is ready for follow-up review.
