"""Component→CLO mappings, the exclusive selection mode and reuse across sections (US-18,
US-19; AC-18.1 – AC-18.3, AC-19.1, AC-19.2; database design §5.7; UI design §6.5, §6.6).

- **Mappings are versioned identities.** A mapping row exists once per (component, CLO);
  every change appends a version, active or not, stamped with the revision clock
  (ADR-013). Component→CLO mappings are not term-effective: a unit's mappings belong to
  its term (database design §5.7).
- **The exclusive selection mode (BR-R03)** is enforced here when a mapping is written:
  in Total mode only a total-level component may be mapped, and only one of them; in Items
  mode only item-level components (AC-18.1). A refusal names the current mode.
- **A mode change** (AC-18.2) needs explicit confirmation, appends an instrument version
  and an inactive version of each of the instrument's mappings in one transaction, and is
  audited. Like every write here it is possible only while the assessment is a draft or
  returned for revision; I-8 adds the submitted and finalized states (plan §10.2b).
- **Copying mappings** (AC-19.1) matches instruments and components by identity, within the
  same course and term only (AC-19.2), validates every proposed mapping against the target's
  instruments and BR-R03, and reports what is unmatched or conflicting before anything is
  applied. A copy adds mappings; it never removes the target's own.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal
from typing import Any

from sqlalchemy import Connection, Engine, text

from argos.audit import service as audit
from argos.curriculum.common import in_effect_sql, term_sequence
from argos.db.revision import current_revision, versioning
from argos.errors import Conflict, Invalid, NotFound
from argos.evidence import payload as pl
from argos.evidence import service as evidence

Context = evidence.Context

MODES = ("total", "items")
LEVEL_FOR_MODE = {"total": "total", "items": "item"}
MODE_LABEL = {"total": "Total score", "items": "Individual questions or criteria"}


# --- Reads ----------------------------------------------------------------------------------


def _unit_row(conn: Connection, unit_id: int) -> Any:
    row = conn.execute(
        text("SELECT id, course_id, term_id FROM reporting_unit WHERE id = :u"), {"u": unit_id}
    ).one_or_none()
    if row is None:
        raise NotFound("The section does not exist.")
    return row


def clos_in_effect(
    conn: Connection, unit_id: int, revision: int | None = None
) -> list[dict[str, Any]]:
    """The course's CLOs in effect and active at the unit's term: the columns of the mapping
    grid (UI design §6.5) and the CLOs of the section preview (AC-20.1)."""
    unit = _unit_row(conn, unit_id)
    params = {
        "seq": term_sequence(conn, int(unit.term_id)),
        "rev": current_revision(conn) if revision is None else revision,
        "course": unit.course_id,
    }
    return [
        {"clo_id": int(r.clo_id), "code": r.code, "description": r.description}
        for r in conn.execute(
            text(
                "SELECT c.id AS clo_id, v.code, v.description FROM clo c"  # noqa: S608
                " JOIN clo_version v ON v.id = "
                + in_effect_sql("clo_version", "x", "c.id")
                + " WHERE c.course_id = :course AND v.status = 'active' ORDER BY v.code, c.id"
            ),
            params,
        ).all()
    ]


def _instruments(conn: Connection, unit_id: int) -> list[Any]:
    return list(
        conn.execute(
            text(
                "SELECT i.id, i.source, i.user_key, i.external_id, v.version_no, v.name,"
                " v.evidence_type, v.selection_mode, v.group_graded, v.instrument_type,"
                " v.assessment_date FROM instrument i JOIN instrument_version v"
                " ON v.instrument_id = i.id AND v.version_no = (SELECT MAX(x.version_no)"
                "  FROM instrument_version x WHERE x.instrument_id = i.id)"
                " WHERE i.reporting_unit_id = :u ORDER BY v.name, i.id"
            ),
            {"u": unit_id},
        ).all()
    )


def _components(conn: Connection, unit_id: int) -> list[Any]:
    """Current components, with the maximum of their latest saved version."""
    return list(
        conn.execute(
            text(
                "SELECT c.id, c.instrument_id, c.course_id, c.component_key, c.title, c.level,"
                " c.component_type, (SELECT ev.max_score FROM evidence_version ev"
                "  JOIN evidence_dataset d ON d.id = ev.dataset_id WHERE d.component_id = c.id"
                "  ORDER BY d.administration_no DESC, ev.version_no DESC LIMIT 1) AS max_score"
                " FROM component c WHERE c.reporting_unit_id = :u AND c.retired_at IS NULL"
                " ORDER BY c.instrument_id, c.level = 'total' DESC, c.id"
            ),
            {"u": unit_id},
        ).all()
    )


def _active_mappings(conn: Connection, unit_id: int) -> list[Any]:
    return list(
        conn.execute(
            text(
                evidence.ACTIVE_MAPPING  # noqa: S608
                + " AND m.component_id IN (SELECT id FROM component WHERE reporting_unit_id = :u"
                " AND retired_at IS NULL) ORDER BY m.component_id, m.clo_id"
            ),
            {"u": unit_id},
        ).all()
    )


def _definition_changes(conn: Connection, unit_id: int) -> dict[int, int]:
    """For each component, the latest revision at which its maximum or minimum changed
    (architecture §9: affected mappings are flagged for review). A change is a version whose
    definition differs from the one it follows: the previous version of the same dataset, or,
    for the first version of a later administration, the latest version written before it
    for an earlier administration (REV-036 I6-001). Derived, not stored."""
    rows = conn.execute(
        text(
            "SELECT d.component_id, MAX(ev.revision_no) AS revision_no FROM evidence_version ev"
            " JOIN evidence_dataset d ON d.id = ev.dataset_id"
            " JOIN evidence_version prev ON prev.id = ("
            "  SELECT p.id FROM evidence_version p JOIN evidence_dataset pd ON pd.id = p.dataset_id"
            "  WHERE pd.component_id = d.component_id AND p.id < ev.id"
            "  AND (p.dataset_id = ev.dataset_id"
            "   OR (ev.version_no = 1 AND pd.administration_no < d.administration_no))"
            "  ORDER BY p.dataset_id = ev.dataset_id DESC, p.id DESC LIMIT 1)"
            " WHERE ev.reporting_unit_id = :u"
            " AND (ev.max_score <> prev.max_score OR ev.min_score <> prev.min_score)"
            " GROUP BY d.component_id"
        ),
        {"u": unit_id},
    ).all()
    return {int(r.component_id): int(r.revision_no) for r in rows}


def _other_clos(conn: Connection, unit_id: int, active: set[int]) -> list[dict[str, Any]]:
    """CLOs that still have an active mapping in the unit but are not active at its term
    (discontinued, or not yet in effect). They are shown so the mapping can be removed; they
    count in no result (REV-036 I6-002)."""
    ids = sorted({int(m.clo_id) for m in _active_mappings(conn, unit_id)} - active)
    out = []
    for clo_id in ids:
        v = conn.execute(
            text(
                "SELECT code, description FROM clo_version WHERE clo_id = :c"
                " ORDER BY effective_from_seq DESC, version_no DESC LIMIT 1"
            ),
            {"c": clo_id},
        ).one()
        out.append({"clo_id": clo_id, "code": v.code, "description": v.description})
    return sorted(out, key=lambda c: (c["code"], c["clo_id"]))


def _key(row: Any) -> str:
    return str(row.user_key if row.source == "external" else row.external_id)


def unit_mappings(conn: Connection, unit_id: int) -> dict[str, Any]:
    """Step 2 of the workspace: the CLO columns, and each instrument's mode, components and
    current mappings (UI design §6.5)."""
    clos = clos_in_effect(conn, unit_id)
    components = _components(conn, unit_id)
    mapped: dict[int, list[int]] = {}
    review: dict[int, list[int]] = {}
    changes = _definition_changes(conn, unit_id)
    for m in _active_mappings(conn, unit_id):
        component = int(m.component_id)
        mapped.setdefault(component, []).append(int(m.clo_id))
        # Each mapping is reviewed on its own: only a version written after the change
        # (a review, or a new mapping) clears it (REV-036 I6-001).
        if changes.get(component, 0) > int(m.revision_no):
            review.setdefault(component, []).append(int(m.clo_id))
    instruments = []
    for i in _instruments(conn, unit_id):
        own = [c for c in components if int(c.instrument_id) == int(i.id)]
        if not own:
            continue
        instruments.append(
            {
                "id": int(i.id),
                "key": _key(i),
                "name": i.name,
                "evidence_type": i.evidence_type,
                "group_graded": bool(i.group_graded),
                "selection_mode": i.selection_mode,
                "version_no": int(i.version_no),
                "components": [
                    {
                        "id": int(c.id),
                        "key": c.component_key,
                        "title": c.title,
                        "level": c.level,
                        "component_type": c.component_type,
                        "max_score": None
                        if c.max_score is None
                        else pl.canonical_decimal(Decimal(c.max_score)),
                        "clo_ids": mapped.get(int(c.id), []),
                        "review_clo_ids": review.get(int(c.id), []),
                    }
                    for c in own
                ],
            }
        )
    covered = {clo for ids in mapped.values() for clo in ids}
    return {
        "clos": clos,
        "other_clos": _other_clos(conn, unit_id, {c["clo_id"] for c in clos}),
        "instruments": instruments,
        "coverage": [{"clo_id": c["clo_id"], "mapped": c["clo_id"] in covered} for c in clos],
    }


# --- Writes ---------------------------------------------------------------------------------


def _clo_in_effect(conn: Connection, unit_id: int, clo_id: int) -> None:
    if clo_id not in {c["clo_id"] for c in clos_in_effect(conn, unit_id)}:
        raise Invalid("The CLO is not an active CLO of this course for this term.")


def _instrument_head(conn: Connection, instrument_id: int) -> Any:
    return conn.execute(
        text(
            "SELECT * FROM instrument_version WHERE instrument_id = :i"
            " ORDER BY version_no DESC LIMIT 1 FOR UPDATE"
        ),
        {"i": instrument_id},
    ).one()


def _check_mode(conn: Connection, head: Any, component: Any) -> None:
    """BR-R03 for one new mapping (AC-18.1)."""
    mode = head.selection_mode
    if component.level != LEVEL_FOR_MODE[mode]:
        wanted = "its total score" if mode == "total" else "its individual questions or criteria"
        raise Conflict(
            f"{head.name} is mapped by {MODE_LABEL[mode].lower()} ({mode} mode), so only"
            f" {wanted} can be mapped. Change the mapping mode first."
        )
    if mode == "total":
        other = conn.execute(
            text(
                evidence.ACTIVE_MAPPING  # noqa: S608
                + " AND m.component_id IN (SELECT id FROM component"
                " WHERE instrument_id = :i AND level = 'total' AND retired_at IS NULL"
                " AND id <> :c) LIMIT 1"
            ),
            {"i": component.instrument_id, "c": component.id},
        ).first()
        if other is not None:
            raise Conflict(
                f"{head.name} is mapped by its total score, and another total of it is already"
                " mapped. Only one total-level component can be mapped (BR-R03)."
            )


def _append(conn: Connection, component: Any, clo_id: int, active: bool, revision_no: int) -> int:
    """Append a mapping version (creating the identity the first time); returns its id."""
    row = conn.execute(
        text(
            "SELECT m.id, (SELECT MAX(v.version_no) FROM component_clo_mapping_version v"
            " WHERE v.mapping_id = m.id) AS version_no FROM component_clo_mapping m"
            " WHERE m.component_id = :c AND m.clo_id = :clo FOR UPDATE"
        ),
        {"c": component.id, "clo": clo_id},
    ).one_or_none()
    if row is None:
        mapping_id = int(
            conn.execute(
                text(
                    "INSERT INTO component_clo_mapping (component_id, clo_id, course_id)"
                    " VALUES (:c, :clo, :course)"
                ),
                {"c": component.id, "clo": clo_id, "course": component.course_id},
            ).lastrowid
        )
        version_no = 1
    else:
        mapping_id, version_no = int(row.id), int(row.version_no or 0) + 1
    conn.execute(
        text(
            "INSERT INTO component_clo_mapping_version (mapping_id, version_no, revision_no,"
            " active) VALUES (:m, :v, :r, :a)"
        ),
        {"m": mapping_id, "v": version_no, "r": revision_no, "a": active},
    )
    return mapping_id


def _is_active(conn: Connection, component_id: int, clo_id: int) -> bool:
    return (
        conn.execute(
            text(evidence.ACTIVE_MAPPING + " AND m.component_id = :c AND m.clo_id = :clo"),
            {"c": component_id, "clo": clo_id},
        ).first()
        is not None
    )


def set_mapping(
    engine: Engine, ctx: Context, unit_id: int, component_id: int, clo_id: int, mapped: bool
) -> dict[str, Any]:
    """Map or unmap one component to one CLO (autosaved, UI design §6.1). Idempotent: the
    state already saved adds nothing. The first mapping starts the assessment."""
    with versioning(engine, "component_mapping", ctx.actor.user_id) as rev:
        conn = rev.connection
        status = evidence.unit_status(conn, unit_id, lock=True)
        evidence.require_writable(status)
        component = conn.execute(
            text(
                "SELECT id, instrument_id, course_id, level, title, retired_at FROM component"
                " WHERE id = :c AND reporting_unit_id = :u"
            ),
            {"c": component_id, "u": unit_id},
        ).one_or_none()
        if component is None or component.retired_at is not None:
            raise NotFound("The component does not exist in this section.")
        head = _instrument_head(conn, int(component.instrument_id))
        if _is_active(conn, component_id, clo_id) == mapped:
            return {"changed": False, "mapped": mapped}
        if mapped:
            _clo_in_effect(conn, unit_id, clo_id)
            _check_mode(conn, head, component)
        mapping_id = _append(conn, component, clo_id, mapped, rev.revision_no)
        audit.write(
            conn,
            actor=ctx.actor,
            action="component_mapping_changed",
            entity_type="component_clo_mapping",
            entity_id=mapping_id,
            request_id=ctx.request_id,
            reporting_unit_id=unit_id,
            revision_no=rev.revision_no,
            previous={"active": not mapped},
            new={"component_id": component_id, "clo_id": clo_id, "active": mapped},
        )
        evidence.start(conn, ctx, unit_id, status)
        return {"changed": True, "mapped": mapped}


def review_mapping(
    engine: Engine, ctx: Context, unit_id: int, component_id: int, clo_id: int
) -> dict[str, Any]:
    """Keep a mapping after its component's definition changed (architecture §9): a new
    active version records that it was reviewed, so its flag clears and the other mappings
    of the component stay flagged until reviewed themselves (REV-036 I6-001). Audited."""
    with versioning(engine, "component_mapping_review", ctx.actor.user_id) as rev:
        conn = rev.connection
        evidence.require_writable(evidence.unit_status(conn, unit_id, lock=True))
        component = conn.execute(
            text(
                "SELECT id, instrument_id, course_id FROM component"
                " WHERE id = :c AND reporting_unit_id = :u AND retired_at IS NULL"
            ),
            {"c": component_id, "u": unit_id},
        ).one_or_none()
        if component is None:
            raise NotFound("The component does not exist in this section.")
        if not _is_active(conn, component_id, clo_id):
            raise Conflict("This component is not mapped to that CLO, so there is nothing to keep.")
        mapping_id = _append(conn, component, clo_id, True, rev.revision_no)
        audit.write(
            conn,
            actor=ctx.actor,
            action="component_mapping_reviewed",
            entity_type="component_clo_mapping",
            entity_id=mapping_id,
            request_id=ctx.request_id,
            reporting_unit_id=unit_id,
            revision_no=rev.revision_no,
            new={"component_id": component_id, "clo_id": clo_id, "active": True},
        )
        return {"changed": True, "mapped": True}


def _new_mode_version(conn: Connection, head: Any, mode: str, revision_no: int) -> None:
    conn.execute(
        text(
            "INSERT INTO instrument_version (instrument_id, version_no, revision_no,"
            " evidence_type, selection_mode, group_graded, name, instrument_type,"
            " assessment_date, max_score) VALUES (:i, :v, :r, :et, :m, :gg, :n, :t, :d, :mx)"
        ),
        {
            "i": head.instrument_id,
            "v": int(head.version_no) + 1,
            "r": revision_no,
            "et": head.evidence_type,
            "m": mode,
            "gg": head.group_graded,
            "n": head.name,
            "t": head.instrument_type,
            "d": head.assessment_date,
            "mx": head.max_score,
        },
    )


def _current_component_ids(
    conn: Connection, instrument_id: int, level: str | None = None
) -> list[int]:
    sql = "SELECT id FROM component WHERE instrument_id = :i AND retired_at IS NULL"
    if level is not None:
        sql += " AND level = :l"
    return [int(r.id) for r in conn.execute(text(sql), {"i": instrument_id, "l": level}).all()]


def set_mode(
    engine: Engine, ctx: Context, unit_id: int, instrument_id: int, mode: str, *, confirm: bool
) -> dict[str, Any]:
    """Change an instrument's selection mode (AC-18.2): explicit confirmation; the
    instrument's mappings are removed; a new instrument version; audited."""
    if mode not in MODES:
        raise Invalid("The mode must be 'total' or 'items'.")
    if not confirm:
        raise Invalid("Changing the mapping mode removes the instrument's mappings; confirm it.")
    with versioning(engine, "selection_mode", ctx.actor.user_id) as rev:
        conn = rev.connection
        status = evidence.unit_status(conn, unit_id, lock=True)
        evidence.require_writable(status)
        owner = conn.execute(
            text("SELECT id FROM instrument WHERE id = :i AND reporting_unit_id = :u"),
            {"i": instrument_id, "u": unit_id},
        ).one_or_none()
        if owner is None:
            raise NotFound("The instrument does not exist in this section.")
        head = _instrument_head(conn, instrument_id)
        if head.selection_mode == mode:
            return {"changed": False, "selection_mode": mode, "removed": 0}
        if not _current_component_ids(conn, instrument_id, LEVEL_FOR_MODE[mode]):
            what = "a total score" if mode == "total" else "individual questions or criteria"
            raise Conflict(f"{head.name} has no {what} to map, so its mode cannot change.")
        _new_mode_version(conn, head, mode, rev.revision_no)
        removed = evidence.deactivate_mappings(
            conn, _current_component_ids(conn, instrument_id), rev.revision_no
        )
        audit.write(
            conn,
            actor=ctx.actor,
            action="selection_mode_changed",
            entity_type="instrument",
            entity_id=instrument_id,
            request_id=ctx.request_id,
            reporting_unit_id=unit_id,
            revision_no=rev.revision_no,
            previous={"selection_mode": head.selection_mode},
            new={"selection_mode": mode, "removed_mapping_ids": removed},
        )
        evidence.start(conn, ctx, unit_id, status)
        return {"changed": True, "selection_mode": mode, "removed": len(removed)}


# --- Copying mappings (US-19) ---------------------------------------------------------------


@dataclass
class _InstrumentPlan:
    name: str
    target_id: int | None
    mode: str
    mode_change: bool = False
    add: list[tuple[Any, int]] = field(default_factory=list)
    already: int = 0
    unmatched: list[str] = field(default_factory=list)
    conflicts: list[str] = field(default_factory=list)


def copy_sources(conn: Connection, unit_id: int) -> list[dict[str, Any]]:
    """The course's other units in the same term (AC-19.2: no cross-term reuse), each with
    its number of active mappings. The caller filters them to those it may view."""
    unit = _unit_row(conn, unit_id)
    rows = conn.execute(
        text(
            "SELECT ru.id, COUNT(m.id) AS mappings FROM reporting_unit ru"  # noqa: S608
            " LEFT JOIN component c ON c.reporting_unit_id = ru.id AND c.retired_at IS NULL"
            " LEFT JOIN (" + evidence.ACTIVE_MAPPING + ") m ON m.component_id = c.id"
            " WHERE ru.course_id = :c AND ru.term_id = :t AND ru.id <> :u"
            " GROUP BY ru.id ORDER BY ru.id"
        ),
        {"c": unit.course_id, "t": unit.term_id, "u": unit_id},
    ).all()
    return [{"unit_id": int(r.id), "mappings": int(r.mappings)} for r in rows]


def _plan(conn: Connection, target_id: int, source_id: int) -> tuple[list[_InstrumentPlan], int]:
    target, source = _unit_row(conn, target_id), _unit_row(conn, source_id)
    if target_id == source_id:
        raise Invalid("Choose another section to copy from.")
    if (target.course_id, target.term_id) != (source.course_id, source.term_id):
        raise Invalid(
            "Mappings can be copied only from another section of the same course in the same"
            " term (AC-19.2)."
        )
    src_instruments = {int(i.id): i for i in _instruments(conn, source_id)}
    src_components = {int(c.id): c for c in _components(conn, source_id)}
    src_maps = [
        m for m in _active_mappings(conn, source_id) if int(m.component_id) in src_components
    ]
    allowed_clos = {c["clo_id"] for c in clos_in_effect(conn, target_id)}

    tgt_instruments = {(i.source, pl.same_key(_key(i))): i for i in _instruments(conn, target_id)}
    tgt_components = _components(conn, target_id)
    tgt_by_key = {(int(c.instrument_id), pl.same_key(c.component_key)): c for c in tgt_components}
    tgt_active: dict[int, set[int]] = {}
    for m in _active_mappings(conn, target_id):
        tgt_active.setdefault(int(m.component_id), set()).add(int(m.clo_id))

    by_instrument: dict[int, list[Any]] = {}
    for m in src_maps:
        by_instrument.setdefault(int(src_components[int(m.component_id)].instrument_id), []).append(
            m
        )

    plans = []
    for src_id, maps in sorted(by_instrument.items(), key=lambda x: src_instruments[x[0]].name):
        si = src_instruments[src_id]
        ti = tgt_instruments.get((si.source, pl.same_key(_key(si))))
        plan = _InstrumentPlan(si.name, None if ti is None else int(ti.id), si.selection_mode)
        plans.append(plan)
        if ti is None:
            plan.unmatched = sorted({src_components[int(m.component_id)].title for m in maps})
            continue
        own = [c for c in tgt_components if int(c.instrument_id) == int(ti.id)]
        mapped_here = {int(c.id) for c in own if tgt_active.get(int(c.id))}
        if ti.selection_mode != si.selection_mode:
            if mapped_here:
                plan.conflicts.append(
                    f"{ti.name} is mapped by {MODE_LABEL[ti.selection_mode].lower()} in this"
                    f" section and by {MODE_LABEL[si.selection_mode].lower()} in the other, and"
                    " it already has mappings here. Nothing was copied for it."
                )
                continue
            plan.mode_change = True
        level = LEVEL_FOR_MODE[si.selection_mode]
        totals: set[int] = {
            i for i in mapped_here if any(int(c.id) == i and c.level == "total" for c in own)
        }
        for m in maps:
            sc = src_components[int(m.component_id)]
            tc = tgt_by_key.get((int(ti.id), pl.same_key(sc.component_key)))
            if tc is None:
                if sc.title not in plan.unmatched:
                    plan.unmatched.append(sc.title)
                continue
            if tc.level != level:
                plan.conflicts.append(
                    f"{tc.title} is {'a total' if tc.level == 'total' else 'an item'} in this"
                    " section but not in the other, so its mapping was not copied."
                )
                continue
            if int(m.clo_id) not in allowed_clos:
                continue  # the same course and term: cannot happen, kept as a guard
            if int(m.clo_id) in tgt_active.get(int(tc.id), set()):
                plan.already += 1
                continue
            if level == "total" and totals and int(tc.id) not in totals:
                plan.conflicts.append(
                    f"{ti.name} already has another total mapped in this section, so {tc.title}"
                    " was not mapped (BR-R03)."
                )
                continue
            if level == "total":
                totals.add(int(tc.id))
            plan.add.append((tc, int(m.clo_id)))
    return plans, len(src_maps)


def _plan_item(plan: _InstrumentPlan, codes: dict[int, str]) -> dict[str, Any]:
    return {
        "name": plan.name,
        "matched": plan.target_id is not None,
        "selection_mode": plan.mode,
        "mode_change": plan.mode_change,
        "add": [{"component": c.title, "clo_code": codes.get(clo, "")} for c, clo in plan.add],
        "already": plan.already,
        "unmatched": plan.unmatched,
        "conflicts": plan.conflicts,
    }


def preview_copy(conn: Connection, target_id: int, source_id: int) -> dict[str, Any]:
    """What a copy would do, without doing it (AC-19.1: unmatched components are reported,
    not silently dropped)."""
    evidence.require_writable(evidence.unit_status(conn, target_id))
    plans, total = _plan(conn, target_id, source_id)
    codes = {c["clo_id"]: c["code"] for c in clos_in_effect(conn, target_id)}
    return {
        "source_mappings": total,
        "instruments": [_plan_item(p, codes) for p in plans],
        "added": sum(len(p.add) for p in plans),
    }


def copy(engine: Engine, ctx: Context, target_id: int, source_id: int) -> dict[str, Any]:
    """Apply a copy: the plan is recomputed under the unit lock, so what is applied is
    validated against the target as it is now. Audited once, with identifiers only."""
    with versioning(engine, "component_mapping_copy", ctx.actor.user_id) as rev:
        conn = rev.connection
        status = evidence.unit_status(conn, target_id, lock=True)
        evidence.require_writable(status)
        plans, total = _plan(conn, target_id, source_id)
        added: list[int] = []
        modes: list[int] = []
        for p in plans:
            if p.target_id is None or not p.add:
                continue
            if p.mode_change:
                _new_mode_version(
                    conn, _instrument_head(conn, p.target_id), p.mode, rev.revision_no
                )
                modes.append(p.target_id)
            for component, clo in p.add:
                added.append(_append(conn, component, clo, True, rev.revision_no))
        if added:
            audit.write(
                conn,
                actor=ctx.actor,
                action="component_mappings_copied",
                entity_type="reporting_unit",
                entity_id=target_id,
                request_id=ctx.request_id,
                reporting_unit_id=target_id,
                revision_no=rev.revision_no,
                new={
                    "source_unit_id": source_id,
                    "mapping_ids": added,
                    "mode_changed_instrument_ids": modes,
                },
            )
            evidence.start(conn, ctx, target_id, status)
        codes = {c["clo_id"]: c["code"] for c in clos_in_effect(conn, target_id)}
        return {
            "source_mappings": total,
            "instruments": [_plan_item(p, codes) for p in plans],
            "added": len(added),
        }


# --- The validation checklist (UI design §6.6) ----------------------------------------------


def checklist(conn: Connection, unit_id: int) -> list[dict[str, Any]]:
    """Everything that would make the submission incomplete or surprising. Only "no
    evidence" blocks submission; a unit whose evidence was withheld can still be submitted."""
    items: list[dict[str, Any]] = []
    unit = evidence.get_unit(conn, unit_id)
    withheld = conn.execute(
        text("SELECT 1 FROM withheld_record WHERE reporting_unit_id = :u LIMIT 1"),
        {"u": unit_id},
    ).first()
    grid = unit_mappings(conn, unit_id)

    def add(code: str, severity: str, step: str, message: str) -> None:
        items.append({"code": code, "severity": severity, "step": step, "message": message})

    if not grid["instruments"] and withheld is None:
        add("no_evidence", "blocking", "evidence", "No evidence has been added yet.")
    for i in grid["instruments"]:
        if not any(c["clo_ids"] for c in i["components"]):
            add(
                "instrument_unmapped",
                "warning",
                "mapping",
                f"{i['name']} is not mapped to any CLO, so it will not count.",
            )
    codes = {c["clo_id"]: c["code"] for c in grid["clos"] + grid["other_clos"]}
    inactive = {c["clo_id"] for c in grid["other_clos"]}
    for i in grid["instruments"]:
        for c in i["components"]:
            if c["review_clo_ids"]:
                listed = ", ".join(codes.get(x, "a CLO") for x in c["review_clo_ids"])
                add(
                    "definition_changed",
                    "warning",
                    "mapping",
                    f"{i['name']}: the maximum or minimum of {c['title']} changed after it was"
                    f" mapped. Check its mapping to {listed}.",
                )
            for x in c["clo_ids"]:
                if x in inactive:
                    add(
                        "clo_not_active",
                        "warning",
                        "mapping",
                        f"{i['name']}: {c['title']} is mapped to {codes[x]}, which is not active"
                        " for this term. The mapping does not count; remove it.",
                    )
    for c in grid["coverage"]:
        if not c["mapped"]:
            add(
                "clo_unmapped",
                "warning",
                "mapping",
                f"{codes[c['clo_id']]} has no evidence in this section.",
            )
    for r in conn.execute(
        text(
            "SELECT DISTINCT v.name, c.title FROM evidence_version ev"
            " JOIN evidence_dataset d ON d.id = ev.dataset_id"
            " JOIN component c ON c.id = d.component_id AND c.retired_at IS NULL"
            " JOIN instrument_version v ON v.instrument_id = c.instrument_id AND v.version_no = ("
            "  SELECT MAX(x.version_no) FROM instrument_version x"
            "  WHERE x.instrument_id = c.instrument_id)"
            " WHERE ev.reporting_unit_id = :u AND ev.n_valid = 0 AND ev.version_no = ("
            "  SELECT MAX(y.version_no) FROM evidence_version y WHERE y.dataset_id = ev.dataset_id)"
            " ORDER BY v.name, c.title"
        ),
        {"u": unit_id},
    ).all():
        add(
            "no_valid_scores",
            "warning",
            "evidence",
            f"{r.name}: {r.title} has no valid scores; it cannot be calculated.",
        )
    if withheld is not None:
        add(
            "withheld",
            "information",
            "evidence",
            "Evidence for this section was withheld (fewer than 5 students).",
        )
    if unit["pending_assignment"]:
        add(
            "pending_assignment",
            "information",
            "submit",
            "This section can be submitted, but it cannot be finalized until an Administrator"
            " assigns a responsible program.",
        )
    return items
