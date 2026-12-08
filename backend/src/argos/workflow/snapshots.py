"""Program report finalization and snapshots (US-28; AC-28.1 – AC-28.4; architecture §10.4;
database design §5.10; UI design §11.7).

Finalizing a program report for a period stores, in one row that can never be updated:

- **the report model**: the unfiltered program report, exact values as rational strings,
  with program, outcome and unit names as they are at finalization (AC-04.2);
- **a manifest**: the period's terms; the units and the revision each was finalized at; every
  evidence version pooled, with its maximum, minimum and selection mode; the CLO, mapping,
  PLO and curriculum versions; the methodology; and **the values used**, exactly (targets,
  thresholds, category boundaries), so reproduction never depends on a mutable row.

**Reproduction** (AC-28.2) re-runs resolution and the engine with the units pinned at their
recorded revisions and the manifest's expected CLOs, and compares every result with the
stored model. Finalization refuses to store a snapshot that does not reproduce.

**Scope.** A period is an explicit set of terms (MR-34). Multi-term aggregation is post-MVP
(CAL-012), so a program report covers one term with some or all of its sessions.

The visibility filter applies to a snapshot exactly as to a live report (BR-R09).
"""

from __future__ import annotations

import copy
import hashlib
import json
from dataclasses import dataclass
from typing import Any

from sqlalchemy import Connection, Engine, bindparam, text

from argos import engine as calc
from argos.audit import service as audit
from argos.curriculum.common import in_effect_sql, term_sequence
from argos.errors import Conflict, Invalid, NotFound
from argos.reporting import model as report_model
from argos.reporting import reports
from argos.resolution import service as resolution
from argos.workflow.service import Context

MULTI_TERM = (
    "A program report covers one term, with or without some of its sessions. Reports over"
    " several terms are not in this release."
)

DESCRIPTIVE = frozenset(
    {
        "label",
        "course",
        "course_title",
        "program",
        "program_name",
        "program_status",
        "term",
        "name",
        "title",
        "code",
        "description",
        "summary",
        "clo",
        "unit",
        "shared_with",
        "outcome_codes",
        "caution",
        "limitations",
        "withheld_sections",
        "units",
    }
)
"""Names and states, not results: kept in the snapshot as they were (AC-04.2) but not part
of the reproduction, which compares what was calculated from the recorded versions."""


@dataclass(frozen=True)
class Period:
    id: int
    code: str
    name: str
    term_id: int
    terms: list[int]
    sessions: bool


def period_scope(conn: Connection, period_id: int) -> Period:
    """The period as a report scope: exactly one term, and none or some of its sessions."""
    row = conn.execute(
        text("SELECT id, code, name FROM period WHERE id = :p"), {"p": period_id}
    ).one_or_none()
    if row is None:
        raise NotFound("The period does not exist.")
    members = conn.execute(
        text(
            "SELECT t.id, t.parent_term_id FROM period_term pt JOIN term t ON t.id = pt.term_id"
            " WHERE pt.period_id = :p ORDER BY t.sequence, t.id"
        ),
        {"p": period_id},
    ).all()
    bases = [int(m.id) for m in members if m.parent_term_id is None]
    if len(bases) != 1 or any(
        m.parent_term_id is not None and int(m.parent_term_id) != bases[0] for m in members
    ):
        raise Invalid(MULTI_TERM)
    base = bases[0]
    sessions = [int(m.id) for m in members if m.parent_term_id is not None]
    return Period(int(row.id), row.code, row.name, base, [base, *sessions], bool(sessions))


def periods_for(conn: Connection) -> list[dict[str, Any]]:
    """Periods a program report can be finalized for, newest term first."""
    out = []
    for r in conn.execute(
        text("SELECT p.id, p.code, p.name FROM period p ORDER BY p.name, p.id")
    ).all():
        try:
            scope = period_scope(conn, int(r.id))
        except Invalid:
            continue
        out.append(
            {
                "id": scope.id,
                "code": scope.code,
                "name": scope.name,
                "term_id": scope.term_id,
                "sessions": scope.sessions,
            }
        )
    return out


def _report(conn: Connection, program_id: int, period: Period, **kw: Any) -> dict[str, Any]:
    return reports.program_report(
        conn, program_id, period.term_id, period.sessions, "official", terms=period.terms, **kw
    )


def _jsonable(value: Any) -> Any:
    """The model as JSON stores it (integer keys become strings)."""
    return json.loads(json.dumps(value, default=str))


def projection(model_: dict[str, Any]) -> Any:
    """The results of a report model, without its names and states (DESCRIPTIVE)."""

    def strip(node: Any) -> Any:
        if isinstance(node, dict):
            return {k: strip(v) for k, v in node.items() if k not in DESCRIPTIVE}
        if isinstance(node, list):
            return [strip(v) for v in node]
        return node

    return strip(_jsonable(model_))


def _values(cfg: calc.Configuration) -> dict[str, Any]:
    """The configured values exactly, as rational strings (architecture §10.4)."""
    return {
        "mean_target": calc.rational_string(cfg.mean_target),
        "observation_threshold": calc.rational_string(cfg.observation_threshold),
        "percentage_target": calc.rational_string(cfg.percentage_target),
        "diagnostic_difference_threshold": calc.rational_string(
            cfg.diagnostic_difference_threshold
        ),
        "low_n_threshold": cfg.low_n_threshold,
        "instrument_share_threshold": calc.rational_string(cfg.instrument_share_threshold),
        "course_share_threshold": calc.rational_string(cfg.course_share_threshold),
        "categories": [
            {"label": c.label, "lower_bound": calc.rational_string(c.lower_bound)}
            for c in cfg.categories.categories
        ],
    }


def manifest(
    conn: Connection, program_id: int, period: Period, model_: dict[str, Any]
) -> dict[str, Any]:
    """What the snapshot was calculated from (AC-28.1; database design §5.10)."""
    pinned: dict[int, int] = model_["pinned"]
    units = resolution.units(conn, period.terms, "official", pinned=pinned)
    pooled = {i for p in model_["plos"] for i in p["card"]["evidence_version_ids"] or []}
    evidence: dict[int, dict[str, Any]] = {}
    clo_versions: set[int] = set()
    by_clo: dict[int, set[int]] = {}
    mapping_versions: set[int] = set()
    instrument_versions: set[int] = set()
    paths: dict[str, set[int]] = {
        "clo_plo_mapping_versions": set(),
        "plo_versions": set(),
        "curriculum_versions": set(),
    }
    unit_rows = []
    for u in units:
        cycle_no = conn.execute(
            text(
                "SELECT cycle_no FROM unit_assessment WHERE reporting_unit_id = :u"
                " AND finalized_revision_no = :r"
            ),
            {"u": u.unit_id, "r": u.asof},
        ).scalar_one_or_none()
        unit_rows.append(
            {
                "unit_id": u.unit_id,
                "label": u.label,
                "term_id": u.term_id,
                "cycle_no": cycle_no,
                "finalized_revision_no": u.asof,
            }
        )
        for r in resolution.unit_clo_evidence(conn, u):
            if r.evidence_version_id not in pooled:
                continue
            evidence[r.evidence_version_id] = {
                "evidence_version_id": r.evidence_version_id,
                "unit_id": u.unit_id,
                "component_id": r.component_id,
                "max_score": str(r.max_score),
                "min_score": str(r.min_score),
                "selection_mode": r.selection_mode,
            }
            clo_versions.add(r.clo_version_id)
            by_clo.setdefault(r.clo_id, set()).add(r.clo_version_id)
            mapping_versions.add(r.mapping_version_id)
            instrument_versions.add(r.instrument_version_id)
        for key, ids in resolution.path_versions(conn, program_id, u).items():
            paths[key].update(ids)
    rev = int(model_["report_revision"])
    plo_values = {
        str(p["plo_id"]): _values(
            report_model.configuration(
                conn, period.term_id, program_id=program_id, plo_id=p["plo_id"], revision=rev
            )
        )
        for p in model_["plos"]
    }
    clo_values = {
        str(t["clo_id"]): _values(
            report_model.configuration(
                conn, period.term_id, clo_id=t["clo_id"], program_id=program_id, revision=rev
            )
        )
        for p in model_["plos"]
        for t in p["trace"]
    }
    # AC-28.3: the version of every reported PLO, and every version each CLO's evidence read,
    # by outcome, so reports listed together can be compared definition by definition.
    plo_in_effect = {
        str(p["plo_id"]): int(
            conn.execute(
                text("SELECT " + in_effect_sql("plo_version", "x", ":plo")),
                {"plo": p["plo_id"], "seq": term_sequence(conn, period.term_id), "rev": rev},
            ).scalar_one()
        )
        for p in model_["plos"]
    }
    terms = conn.execute(
        text(
            "SELECT id, code, name, parent_term_id FROM term WHERE id IN :t ORDER BY id"
        ).bindparams(bindparam("t", expanding=True)),
        {"t": period.terms},
    ).all()
    return {
        "period": {"id": period.id, "code": period.code, "name": period.name},
        "terms": [
            {
                "term_id": int(t.id),
                "code": t.code,
                "name": t.name,
                "session": t.parent_term_id is not None,
            }
            for t in terms
        ],
        "report_revision": rev,
        "units": unit_rows,
        "evidence_versions": [evidence[i] for i in sorted(evidence)],
        "clo_versions": sorted(clo_versions),
        "component_clo_mapping_versions": sorted(mapping_versions),
        "instrument_versions": sorted(instrument_versions),
        **{k: sorted(v) for k, v in paths.items()},
        "expected_clos": sorted(reports.expected_clos(conn, program_id, period.term_id)),
        "methodology_version": calc.METHODOLOGY_VERSION,
        "values": {"plos": plo_values, "clos": clo_values},
        "outcome_versions": {
            "plos": plo_in_effect,
            "clos": {str(c): sorted(v) for c, v in sorted(by_clo.items())},
        },
    }


def reproduce(
    conn: Connection,
    program_id: int,
    period: Period,
    stored: dict[str, Any],
    recorded: dict[str, Any],
) -> list[str]:
    """Re-run the report from the manifest and list every result that differs (AC-28.2).
    An empty list means the snapshot reproduces exactly."""
    pinned = {int(u["unit_id"]): int(u["finalized_revision_no"]) for u in recorded["units"]}
    again = _report(
        conn,
        program_id,
        period,
        pinned=pinned,
        expected=set(recorded["expected_clos"]),
        revision=int(recorded["report_revision"]),
    )
    differences: list[str] = []
    _diff(projection(stored), projection(again), "report", differences)
    pooled = sorted({i for p in again["plos"] for i in p["card"]["evidence_version_ids"] or []})
    if pooled != [e["evidence_version_id"] for e in recorded["evidence_versions"]]:
        differences.append("manifest.evidence_versions")
    return differences


def _diff(a: Any, b: Any, path: str, out: list[str]) -> None:
    if len(out) >= 20:
        return
    if isinstance(a, dict) and isinstance(b, dict):
        for k in sorted(set(a) | set(b)):
            _diff(a.get(k), b.get(k), f"{path}.{k}", out)
    elif isinstance(a, list) and isinstance(b, list) and len(a) == len(b):
        for i, (x, y) in enumerate(zip(a, b, strict=True)):
            _diff(x, y, f"{path}[{i}]", out)
    elif a != b:
        out.append(path)


def preview(conn: Connection, program_id: int, period_id: int) -> dict[str, Any]:
    """What finalizing would include (UI design §11.7): the finalized units, and the units of
    the program's courses that are not finalized, with their status."""
    period = period_scope(conn, period_id)
    model_ = _report(conn, program_id, period)
    pinned = model_["pinned"]
    included, excluded, not_required = [], [], 0
    for u in model_["units"]:
        current = conn.execute(
            text(
                "SELECT ua.status, co.responsible_program_id IS NULL AS pending"
                " FROM unit_assessment ua JOIN reporting_unit ru ON ru.id = ua.reporting_unit_id"
                " JOIN course co ON co.id = ru.course_id WHERE ua.reporting_unit_id = :u"
                " ORDER BY ua.cycle_no DESC LIMIT 1"
            ),
            {"u": u["unit_id"]},
        ).one()
        entry = {
            "unit_id": u["unit_id"],
            "label": u["label"],
            "status": current.status,
            "pending_assignment": bool(current.pending),
        }
        if u["unit_id"] in pinned:
            included.append({**entry, "reopened": current.status != "finalized"})
        elif current.status == "not_required":
            not_required += 1
        else:
            excluded.append(entry)
    return {
        "program_id": program_id,
        "period_id": period.id,
        "period": period.name,
        "included": included,
        "not_included": excluded,
        "not_required": not_required,
    }


def finalize(engine: Engine, ctx: Context, program_id: int, period_id: int) -> int:
    """Store the snapshot (AC-28.1) after checking that it reproduces (AC-28.2). Program
    report finalization does not take the revision clock: its manifest records explicit
    version identifiers (database design §6.3)."""
    with engine.begin() as conn:
        period = period_scope(conn, period_id)
        model_ = _report(conn, program_id, period)
        if not model_["pinned"]:
            raise Conflict(
                "No section of this program's courses is finalized for the period, so there is"
                " nothing to finalize."
            )
        recorded = manifest(conn, program_id, period, model_)
        differences = reproduce(conn, program_id, period, model_, recorded)
        if differences:
            raise Conflict(
                "The report could not be reproduced from its recorded versions, so it was not"
                " finalized: " + ", ".join(differences[:5])
            )
        stored_model = _jsonable(model_)
        body = json.dumps(
            {"report_model": stored_model, "manifest": recorded}, sort_keys=True, default=str
        )
        methodology = conn.execute(
            text("SELECT id FROM methodology_version WHERE code = :c"),
            {"c": calc.METHODOLOGY_VERSION},
        ).scalar_one()
        snapshot_id = int(
            conn.execute(
                text(
                    "INSERT INTO program_report_snapshot (program_id, period_id,"
                    " methodology_version_id, finalized_by, finalized_at, report_model, manifest,"
                    " content_sha256) VALUES (:p, :pe, :m, :u, UTC_TIMESTAMP(6), :rm, :mf, :h)"
                ),
                {
                    "p": program_id,
                    "pe": period.id,
                    "m": methodology,
                    "u": ctx.actor.user_id,
                    "rm": json.dumps(stored_model, default=str),
                    "mf": json.dumps(recorded, default=str),
                    "h": hashlib.sha256(body.encode()).digest(),
                },
            ).lastrowid
        )
        for u in recorded["units"]:
            conn.execute(
                text(
                    "INSERT INTO snapshot_reporting_unit (snapshot_id, reporting_unit_id)"
                    " VALUES (:s, :u)"
                ),
                {"s": snapshot_id, "u": u["unit_id"]},
            )
        audit.write(
            conn,
            actor=ctx.actor,
            action="program_report_finalized",
            entity_type="program_report_snapshot",
            entity_id=snapshot_id,
            request_id=ctx.request_id,
            new={
                "program_id": program_id,
                "period_id": period.id,
                "units": len(recorded["units"]),
                "methodology_version": calc.METHODOLOGY_VERSION,
            },
        )
        return snapshot_id


_SNAPSHOTS = (
    # The period's name as finalized, from the manifest: a later rename of the period must
    # not relabel an immutable report (AC-28.1; REV-042 I8-004).
    "SELECT s.id, s.program_id, s.period_id,"
    " JSON_UNQUOTE(JSON_EXTRACT(s.manifest, '$.period.name')) AS period, s.finalized_at,"
    " u.display_name AS finalized_by, m.code AS methodology_version,"
    " s.reissue_of_finalized_at, s.reissue_note, HEX(s.content_sha256) AS sha256,"
    " (SELECT COUNT(*) FROM snapshot_reporting_unit x WHERE x.snapshot_id = s.id) AS units"
    " FROM program_report_snapshot s"
    " JOIN user_account u ON u.id = s.finalized_by"
    " JOIN methodology_version m ON m.id = s.methodology_version_id"
)


def _summary(r: Any) -> dict[str, Any]:
    return {
        "id": int(r.id),
        "program_id": int(r.program_id),
        "period_id": int(r.period_id),
        "period": r.period,
        "finalized_at": r.finalized_at,
        "finalized_by": r.finalized_by,
        "methodology_version": r.methodology_version,
        "units": int(r.units),
        "reissued": r.reissue_of_finalized_at is not None,
        "reissue_note": r.reissue_note,
        "sha256": str(r.sha256).lower(),
    }


def list_snapshots(conn: Connection, program_id: int) -> list[dict[str, Any]]:
    """The program's finalized reports, newest first (UI design §11.7)."""
    rows = conn.execute(
        text(_SNAPSHOTS + " WHERE s.program_id = :p ORDER BY s.finalized_at DESC, s.id DESC"),
        {"p": program_id},
    ).all()
    out = [_summary(r) for r in rows]
    # AC-28.3: reports listed together are labelled when their outcome definitions or
    # methodology differ from the newest one's, and when one combines several versions of
    # an outcome's definition.
    definitions = [_definitions(conn, int(r.id)) for r in rows]
    for item, mine in zip(out, definitions, strict=True):
        item["definitions_differ"] = item["methodology_version"] != out[0][
            "methodology_version"
        ] or _differ(conn, mine, definitions[0])
        item["mixed_definitions"] = any(len(v) > 1 for v in mine["clos"].values())
    return out


def _definitions(conn: Connection, snapshot_id: int) -> dict[str, dict[int, Any]]:
    """The version of each reported PLO, and the versions each CLO's evidence read."""
    recorded = _load(
        conn.execute(
            text("SELECT manifest FROM program_report_snapshot WHERE id = :s"), {"s": snapshot_id}
        ).scalar_one()
    )
    found = recorded.get("outcome_versions") or {}
    return {
        "plos": {int(k): int(v) for k, v in (found.get("plos") or {}).items()},
        "clos": {
            int(k): frozenset(int(x) for x in v) for k, v in (found.get("clos") or {}).items()
        },
    }


def _replaced(conn: Connection, table: str, column: str, ids: set[int]) -> dict[int, int]:
    """Outcome → the outcome it replaces, for those that replace one (BR-R14)."""
    if not ids:
        return {}
    return {
        int(r.id): int(r.replaced)
        for r in conn.execute(
            text(
                f"SELECT id, {column} AS replaced FROM {table}"  # noqa: S608
                f" WHERE id IN :ids AND {column} IS NOT NULL"
            ).bindparams(bindparam("ids", expanding=True)),
            {"ids": sorted(ids)},
        ).all()
    }


def _differ(conn: Connection, a: dict[str, dict[int, Any]], b: dict[str, dict[int, Any]]) -> bool:
    """Whether two reports' outcome definitions differ (AC-28.3):

    - the program's PLOs: a different set of PLOs (a replacement is a new PLO), or a
      different version of any PLO;
    - CLOs: a different set of versions for a CLO both report on, or a CLO in one that
      replaces, or is replaced by, a CLO in the other. A CLO reported in only one of them,
      with no replacement link, is a difference of coverage (its course was not assessed),
      not of definition."""
    if a["plos"] != b["plos"]:
        return True
    shared = set(a["clos"]) & set(b["clos"])
    if any(a["clos"][c] != b["clos"][c] for c in shared):
        return True
    only_a, only_b = set(a["clos"]) - shared, set(b["clos"]) - shared
    links = _replaced(conn, "clo", "replaces_clo_id", only_a | only_b)
    return any(
        (c in only_a and links.get(c) in b["clos"]) or (c in only_b and links.get(c) in a["clos"])
        for c in links
    )


def get(conn: Connection, snapshot_id: int) -> dict[str, Any]:
    """One snapshot: its summary, the stored model (internal keys restored to integers for
    the visibility filter) and its manifest."""
    row = conn.execute(text(_SNAPSHOTS + " WHERE s.id = :s"), {"s": snapshot_id}).one_or_none()
    if row is None:
        raise NotFound("The snapshot does not exist.")
    stored = conn.execute(
        text("SELECT report_model, manifest FROM program_report_snapshot WHERE id = :s"),
        {"s": snapshot_id},
    ).one()
    model_ = _load(stored.report_model)
    model_["course_clo_n"] = {
        int(c): {int(k): int(n) for k, n in v.items()}
        for c, v in (model_.get("course_clo_n") or {}).items()
    }
    model_["pinned"] = {int(k): int(v) for k, v in (model_.get("pinned") or {}).items()}
    return {**_summary(row), "model": model_, "manifest": _load(stored.manifest)}


def _load(value: Any) -> dict[str, Any]:
    return copy.deepcopy(json.loads(value) if isinstance(value, (str, bytes)) else value)


def recorded_scope(recorded: dict[str, Any]) -> Period:
    """The scope a snapshot was finalized over, from its manifest: the period's terms as they
    were then. The period itself may have been edited since (REV-041 I8-001)."""
    terms = recorded["terms"]
    base = next(int(t["term_id"]) for t in terms if not t["session"])
    sessions = [int(t["term_id"]) for t in terms if t["session"]]
    period = recorded["period"]
    return Period(
        int(period["id"]), period["code"], period["name"], base, [base, *sessions], bool(sessions)
    )


def reproduction(conn: Connection, snapshot_id: int) -> dict[str, Any]:
    """The reproduction check for a stored snapshot (architecture §10.4; AC-28.2), over the
    scope the manifest records."""
    found = get(conn, snapshot_id)
    period = recorded_scope(found["manifest"])
    differences = reproduce(conn, found["program_id"], period, found["model"], found["manifest"])
    return {"snapshot_id": snapshot_id, "reproduces": not differences, "differences": differences}


def for_term(conn: Connection, term_id: int) -> list[tuple[int, int]]:
    """(snapshot, program) of every snapshot whose report covers the term, with or without
    its sessions: the finalized reports a viewer's suppression must agree with (D-129;
    REV-041 I8-002)."""
    return [
        (int(r.id), int(r.program_id))
        for r in conn.execute(
            text(
                "SELECT id, program_id FROM program_report_snapshot"
                " WHERE JSON_EXTRACT(report_model, '$.term_id') = :t ORDER BY id"
            ),
            {"t": term_id},
        ).all()
    ]


def list_program(conn: Connection, snapshot_id: int) -> int | None:
    """The program a snapshot belongs to, or None when there is no such snapshot."""
    found = conn.execute(
        text("SELECT program_id FROM program_report_snapshot WHERE id = :s"), {"s": snapshot_id}
    ).scalar_one_or_none()
    return None if found is None else int(found)


def term_names(conn: Connection, term_ids: list[int]) -> list[str]:
    """The terms' names, the base term first (a period's terms, for the export)."""
    rows = conn.execute(
        text(
            "SELECT name FROM term WHERE id IN :t ORDER BY parent_term_id IS NOT NULL, sequence, id"
        ).bindparams(bindparam("t", expanding=True)),
        {"t": term_ids},
    ).all()
    return [str(r.name) for r in rows]


def slug(name: str) -> str:
    """A name as a file-name part: letters, digits and hyphens."""
    return "-".join("".join(c if c.isalnum() else " " for c in name).split()) or "period"


def course_revisions(conn: Connection, recorded: dict[str, Any]) -> dict[int, int]:
    """Each course's official results in a snapshot, as the revision an official course report
    reads at: the latest finalization among the course's units in it (D-134)."""
    units = {int(u["unit_id"]): int(u["finalized_revision_no"]) for u in recorded["units"]}
    if not units:
        return {}
    out: dict[int, int] = {}
    for r in conn.execute(
        text("SELECT id, course_id FROM reporting_unit WHERE id IN :u").bindparams(
            bindparam("u", expanding=True)
        ),
        {"u": sorted(units)},
    ).all():
        course = int(r.course_id)
        out[course] = max(out.get(course, 0), units[int(r.id)])
    return out


# --- Reissue under BR-R08 (AC-16.6, AC-28.4; database design §7.2) -----------------------------

REISSUE_NOTE = "Amended under the small-population rule"
"""The audited note on a reissued snapshot (AC-16.6): system text, never typed."""

_NAMES = DESCRIPTIVE - {"caution", "limitations", "withheld_sections", "units"}
_ID_KEYS = ("plo_id", "clo_id", "unit_id", "course_id", "evidence_version_id")


def containing(conn: Connection, unit_id: int) -> list[int]:
    """The snapshots that include the unit (database design §5.10 index)."""
    return [
        int(i)
        for i in conn.execute(
            text(
                "SELECT snapshot_id FROM snapshot_reporting_unit WHERE reporting_unit_id = :u"
                " ORDER BY snapshot_id"
            ),
            {"u": unit_id},
        ).scalars()
    ]


def _element_key(node: Any) -> tuple[tuple[str, Any], ...]:
    return tuple((k, node[k]) for k in _ID_KEYS if isinstance(node, dict) and k in node)


def _carry_names(new: Any, old: Any) -> None:
    """Copy names and states from the original model into the reissued one wherever the same
    entity appears (AC-04.2: a finalized report keeps the names it was finalized with)."""
    if isinstance(new, dict) and isinstance(old, dict):
        for key in new:
            if key not in old:
                continue
            if key in _NAMES:
                new[key] = copy.deepcopy(old[key])
            else:
                _carry_names(new[key], old[key])
    elif isinstance(new, list) and isinstance(old, list):
        keyed = {_element_key(o): o for o in old if _element_key(o)}
        if keyed and len(keyed) == len(old):
            for item in new:
                match = keyed.get(_element_key(item))
                if match is not None:
                    _carry_names(item, match)
        elif len(new) == len(old):
            for item, match in zip(new, old, strict=True):
                _carry_names(item, match)


def _reissued_model(
    new: dict[str, Any], original: dict[str, Any], unit_id: int, course_id: int
) -> dict[str, Any]:
    out: dict[str, Any] = _jsonable(new)
    _carry_names(out, original)
    if isinstance(original.get("units"), list):
        # The units as they were at finalization, with the purged unit now withheld.
        out["units"] = [
            {**u, "state": "withheld"} if int(u["unit_id"]) == unit_id else u
            for u in copy.deepcopy(original["units"])
        ]
    old_plos = {int(p["plo_id"]): p for p in original.get("plos") or []}
    for plo in out.get("plos") or []:
        before = old_plos.get(int(plo["plo_id"]))
        if before is None:
            continue
        courses = {
            int(c["course_id"])
            for c in out.get("coverage_map") or []
            if int(c["plo_id"]) == int(plo["plo_id"])
        }
        plo["withheld_sections"] = int(before.get("withheld_sections") or 0) + (
            1 if course_id in courses else 0
        )
    return out


def reissue(conn: Connection, snapshot_id: int, unit_id: int, course_id: int) -> int:
    """Inside the purge transaction, after the unit's evidence is deleted: store the snapshot
    again without the unit (AC-16.6). The report is recalculated from the original manifest,
    with the unit removed, at the original report revision; it must reproduce (AC-28.2).
    The original's finalizer and methodology are kept, and its finalization time is recorded
    (`reissue_of_finalized_at`). The caller relinks findings and deletes the original."""
    row = conn.execute(
        text(
            "SELECT program_id, methodology_version_id, finalized_by, finalized_at, report_model,"
            " manifest FROM program_report_snapshot WHERE id = :s"
        ),
        {"s": snapshot_id},
    ).one()
    original_model, recorded = _load(row.report_model), _load(row.manifest)
    program_id = int(row.program_id)
    period = recorded_scope(recorded)
    pinned = {
        int(u["unit_id"]): int(u["finalized_revision_no"])
        for u in recorded["units"]
        if int(u["unit_id"]) != unit_id
    }
    model_ = _report(
        conn,
        program_id,
        period,
        pinned=pinned,
        expected=set(recorded["expected_clos"]),
        revision=int(recorded["report_revision"]),
    )
    again = manifest(conn, program_id, period, model_)
    differences = reproduce(conn, program_id, period, model_, again)
    if differences:
        raise Conflict(
            "The reissued report could not be reproduced from its recorded versions: "
            + ", ".join(differences[:5])
        )
    stored_model = _reissued_model(model_, original_model, unit_id, course_id)
    body = json.dumps(
        {"report_model": stored_model, "manifest": again}, sort_keys=True, default=str
    )
    new_id = int(
        conn.execute(
            text(
                "INSERT INTO program_report_snapshot (program_id, period_id,"
                " methodology_version_id, finalized_by, finalized_at, report_model, manifest,"
                " content_sha256, reissue_of_finalized_at, reissue_note) VALUES (:p, :pe, :m,"
                " :u, UTC_TIMESTAMP(6), :rm, :mf, :h, :was, :note)"
            ),
            {
                "p": program_id,
                "pe": period.id,
                "m": row.methodology_version_id,
                "u": row.finalized_by,
                "rm": json.dumps(stored_model, default=str),
                "mf": json.dumps(again, default=str),
                "h": hashlib.sha256(body.encode()).digest(),
                "was": row.finalized_at,
                "note": REISSUE_NOTE,
            },
        ).lastrowid
    )
    for u in again["units"]:
        conn.execute(
            text(
                "INSERT INTO snapshot_reporting_unit (snapshot_id, reporting_unit_id)"
                " VALUES (:s, :u)"
            ),
            {"s": new_id, "u": u["unit_id"]},
        )
    return new_id


def delete_reissued(conn: Connection, snapshot_id: int) -> None:
    """Delete the original of a reissued snapshot (AC-16.6). Refused by its trigger outside
    the purge transaction."""
    conn.execute(text("DELETE FROM program_report_snapshot WHERE id = :s"), {"s": snapshot_id})
