# ADR-006: Scoped versioning and snapshot manifests

| Field | Value |
|---|---|
| Status | **Accepted** by the owner with Phase 4 approval (D-101; `docs/architecture/ARCHITECTURE.md` v1.0) |
| Date | 2026-11-29 |
| Deciders | Owner (approval); Claude Code (proposal) |

## Context

Outcomes, mappings, components, evidence, methodology and settings must be historically reproducible (HIS-001 – HIS-003, D-055). Full bitemporal modelling is complex (SIMP-04).

## Decision

**Immutable versions** are effective from a term sequence, for:
- PLOs and CLOs;
- CLO→PLO and PLO→outcome mappings;
- component definitions;
- targets and settings;
- evidence.

**In-place edits are limited** (revised for REV-015 ARCH-001-02):

- only descriptive fields that cannot change a result may be corrected in place, with an audit record: titles, descriptions, and wording or formatting (D-032);
- **every change to a result-affecting field creates a new version**, even when classified as a correction. Result-affecting fields are:
  - targets, thresholds and category boundaries;
  - mapping existence and confirmation state;
  - effective terms and status;
  - selection mode;
  - component maxima and minima.
- the data layer makes result-affecting columns immutable once a version exists.

**Other rules:**
- organizational units and names keep a simple change history;
- sections are bound to versions at finalization;
- each snapshot stores a manifest of every version it used, **and copies of every result-affecting value** (targets, thresholds, category boundaries, component maxima, minima and modes), so reproduction never depends on a mutable row.

## Alternatives Considered

- **Full bitemporal modelling:** every query needs two time axes; this is not required.
- **Snapshots only, without versions:** preliminary history and comparisons are lost.

## Consequences

- Reproduction from a manifest is exact. Verification: recomputing an older snapshot after correcting a target, setting, mapping or maximum gives the original result exactly (except under BR-R08).
- Organizational history is less queryable; this is accepted.
- Phase 5 implements the version tables.

## References

SIMP-04; D-032, D-038, D-055; BR-R14; AC-11.6, AC-28.1 – AC-28.4
