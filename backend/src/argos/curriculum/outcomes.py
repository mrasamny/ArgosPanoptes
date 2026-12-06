"""CLOs and PLOs: creation, the change dialog and framework adoption (US-07 – US-09;
AC-07.1, AC-07.2, AC-07.4, AC-08.1 – AC-08.4, AC-09.2; BR-R14; D-032, D-038; database
design §5.4, §6.1; UI design §9.1, §9.2).

Each outcome is an identity row with append-only versions. The change dialog classifies
every change (AC-07.2):

- **correction** (wording only): the code, title or description of an existing version
  is edited in place, with an audit record. These columns are descriptive and cannot
  change a result (D-032; architecture §14).
- **revision**: a new version effective from a later term, with the Director's
  declaration of whether it is comparable with the previous version (D-032; MR-36).
  Revising a CLO flags other programs' mappings to it "needs confirmation" from the
  revision's term (AC-08.2; D-038).
- **replacement**: a new outcome that names the one it replaces, which is discontinued
  from the same term (BR-R14). Mappings do not carry over: the new outcome is mapped anew.
- **discontinuation**: a version with status `discontinued` (DB-02).

Finalized sections and reports keep the versions they were finalized with (AC-07.1,
AC-08.4): versions are never changed in their result-affecting columns (§6.2), and a
finalized unit reads versions only up to its revision (ADR-013; I-8).
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Literal

from sqlalchemy import Connection, Engine, bindparam, text

from argos.audit import service as audit
from argos.curriculum.common import (
    Context,
    bound,
    effective_term,
    in_effect_sql,
    latest,
    next_version_no,
    required_text,
    term_sequence,
    write_audit,
)
from argos.db.revision import versioning
from argos.errors import Duplicate, Invalid, NotFound

Kind = Literal["clo", "plo"]
CHANGE_CLASSES = ("correction", "revision", "replacement", "discontinuation")


@dataclass(frozen=True)
class _Spec:
    table: str
    version_table: str
    owner_column: str  # course_id or program_id
    replaces_column: str
    has_title: bool
    label: str


_SPECS: dict[Kind, _Spec] = {
    "clo": _Spec("clo", "clo_version", "course_id", "replaces_clo_id", False, "CLO"),
    "plo": _Spec("plo", "plo_version", "program_id", "replaces_plo_id", True, "PLO"),
}


def _identity(conn: Connection, kind: Kind, outcome_id: int) -> Any:
    spec = _SPECS[kind]
    row = conn.execute(
        text(f"SELECT * FROM {spec.table} WHERE id = :i FOR UPDATE"),  # noqa: S608
        {"i": outcome_id},
    ).one_or_none()
    if row is None:
        raise NotFound(f"The {spec.label} does not exist.")
    return row


def _check_code_free(
    conn: Connection, kind: Kind, owner_id: int, code: str, except_id: int | None = None
) -> None:
    """A code is used by at most one outcome of the course or program that is not
    discontinued (its latest version)."""
    spec = _SPECS[kind]
    taken = conn.execute(
        text(
            f"SELECT o.id FROM {spec.table} o WHERE o.{spec.owner_column} = :owner"  # noqa: S608
            f" AND (:except IS NULL OR o.id <> :except) AND EXISTS ("
            f" SELECT 1 FROM {spec.version_table} v WHERE v.id = ("
            f"  SELECT l.id FROM {spec.version_table} l WHERE l.{kind}_id = o.id"
            "   ORDER BY l.effective_from_seq DESC, l.version_no DESC LIMIT 1)"
            " AND v.status = 'active' AND v.code = :code)"
        ),
        {"owner": owner_id, "except": except_id, "code": code},
    ).first()
    if taken is not None:
        raise Duplicate(f"Another {spec.label} already uses the code {code!r}.")


def _insert_version(
    conn: Connection,
    kind: Kind,
    outcome_id: int,
    *,
    term_id: int,
    sequence: int,
    revision_no: int,
    change_class: str,
    comparable: bool | None,
    status: str,
    code: str,
    description: str,
    title: str | None,
) -> int:
    spec = _SPECS[kind]
    columns = (
        f"{kind}_id, version_no, effective_from_term_id, effective_from_seq, revision_no,"
        " change_class, comparable_to_previous, status, code, description"
        + (", title" if spec.has_title else "")
    )
    values = ":o, :v, :t, :s, :r, :cc, :cmp, :st, :code, :d" + (
        ", :title" if spec.has_title else ""
    )
    return int(
        conn.execute(
            text(f"INSERT INTO {spec.version_table} ({columns}) VALUES ({values})"),  # noqa: S608
            {
                "o": outcome_id,
                "v": next_version_no(conn, spec.version_table, outcome_id),
                "t": term_id,
                "s": sequence,
                "r": revision_no,
                "cc": change_class,
                "cmp": comparable,
                "st": status,
                "code": code,
                "d": description,
                "title": title,
            },
        ).lastrowid
    )


def _texts(kind: Kind, values: dict[str, Any]) -> tuple[str, str, str | None]:
    code = required_text(values.get("code"), "A code", 20)
    description = required_text(values.get("description"), "A description", None)
    title = required_text(values.get("title"), "A title", 200) if _SPECS[kind].has_title else None
    return code, description, title


# --- Creating -----------------------------------------------------------------------------


def _create(
    conn: Connection,
    ctx: Context,
    revision_no: int,
    kind: Kind,
    owner_id: int,
    values: dict[str, Any],
    term_id: int,
    *,
    replaces_id: int | None = None,
    adopted_outcome_id: int | None = None,
) -> int:
    spec = _SPECS[kind]
    code, description, title = _texts(kind, values)
    term = effective_term(conn, term_id)
    _check_code_free(conn, kind, owner_id, code, except_id=replaces_id)
    if kind == "clo":
        outcome_id = conn.execute(
            text(
                "INSERT INTO clo (course_id, replaces_clo_id, created_at)"
                " VALUES (:o, :r, UTC_TIMESTAMP(6))"
            ),
            {"o": owner_id, "r": replaces_id},
        ).lastrowid
    else:
        outcome_id = conn.execute(
            text(
                "INSERT INTO plo (program_id, replaces_plo_id, adopted_outcome_id)"
                " VALUES (:o, :r, :a)"
            ),
            {"o": owner_id, "r": replaces_id, "a": adopted_outcome_id},
        ).lastrowid
    version_id = _insert_version(
        conn,
        kind,
        int(outcome_id),
        term_id=term.id,
        sequence=term.sequence,
        revision_no=revision_no,
        change_class="initial",
        comparable=None,
        status="active",
        code=code,
        description=description,
        title=title,
    )
    write_audit(
        ctx,
        conn,
        f"{kind}_created",
        spec.table,
        int(outcome_id),
        revision_no=revision_no,
        new={
            spec.owner_column: owner_id,
            "code": code,
            "description": audit.FREE_TEXT_CHANGED,
            **({"title": audit.FREE_TEXT_CHANGED} if spec.has_title else {}),
            "effective_from_term": term.code,
            "version_id": version_id,
            **({"replaces_id": replaces_id} if replaces_id else {}),
            **({"adopted_outcome_id": adopted_outcome_id} if adopted_outcome_id else {}),
        },
    )
    return int(outcome_id)


def create_clo(
    engine: Engine, ctx: Context, course_id: int, values: dict[str, Any], term_id: int
) -> int:
    """AC-08.3: a CLO belongs to one course, with a code, description, effective term and
    status (its optional target is a setting, `argos.settings`)."""
    with versioning(engine, "clo_create", ctx.actor.user_id) as rev:
        if not rev.connection.execute(
            text("SELECT EXISTS (SELECT 1 FROM course WHERE id = :c)"), {"c": course_id}
        ).scalar():
            raise NotFound("The course does not exist.")
        return _create(rev.connection, ctx, rev.revision_no, "clo", course_id, values, term_id)


def create_plo(
    engine: Engine, ctx: Context, program_id: int, values: dict[str, Any], term_id: int
) -> int:
    """AC-07.4: a PLO with a code, title, description, effective term and status."""
    with versioning(engine, "plo_create", ctx.actor.user_id) as rev:
        if not rev.connection.execute(
            text("SELECT EXISTS (SELECT 1 FROM program WHERE id = :p)"), {"p": program_id}
        ).scalar():
            raise NotFound("The program does not exist.")
        return _create(rev.connection, ctx, rev.revision_no, "plo", program_id, values, term_id)


# --- Changing (the change dialog, AC-07.2) ------------------------------------------------


def _flag_other_programs(
    conn: Connection, ctx: Context, clo_id: int, term_id: int, sequence: int, revision_no: int
) -> list[int]:
    """AC-08.2, D-038: a revised CLO's mappings in programs not owned by the course's
    owning unit need confirmation from the revision's term. Returns the mapping ids."""
    rows = conn.execute(
        text(
            "SELECT m.id, l.confirmed_clo_version_id FROM clo_plo_mapping m"
            " JOIN clo c ON c.id = m.clo_id JOIN course co ON co.id = c.course_id"
            " JOIN program p ON p.id = m.program_id"
            " JOIN clo_plo_mapping_version l ON l.id = ("
            "  SELECT x.id FROM clo_plo_mapping_version x WHERE x.mapping_id = m.id"
            "  ORDER BY x.effective_from_seq DESC, x.version_no DESC LIMIT 1)"
            " WHERE m.clo_id = :clo AND p.owning_unit_id <> co.owning_unit_id AND l.active = 1"
            " ORDER BY m.id"
        ),
        {"clo": clo_id},
    ).all()
    flagged = []
    for r in rows:
        conn.execute(
            text(
                "INSERT INTO clo_plo_mapping_version (mapping_id, version_no,"
                " effective_from_term_id, effective_from_seq, revision_no, active, confirmation,"
                " confirmed_clo_version_id)"
                " VALUES (:m, :v, :t, :s, :r, TRUE, 'needs_confirmation', :c)"
            ),
            {
                "m": r.id,
                "v": next_version_no(conn, "clo_plo_mapping_version", int(r.id)),
                "t": term_id,
                "s": sequence,
                "r": revision_no,
                "c": r.confirmed_clo_version_id,
            },
        )
        write_audit(
            ctx,
            conn,
            "clo_mapping_needs_confirmation",
            "clo_plo_mapping",
            int(r.id),
            revision_no=revision_no,
            new={
                "clo_id": clo_id,
                "confirmation": "needs_confirmation",
                "effective_from_seq": sequence,
            },
        )
        flagged.append(int(r.id))
    return flagged


def _correct(
    conn: Connection, ctx: Context, kind: Kind, outcome: Any, values: dict[str, Any]
) -> None:
    spec = _SPECS[kind]
    version = conn.execute(
        text(
            f"SELECT * FROM {spec.version_table} WHERE id = :v AND {kind}_id = :o FOR UPDATE"  # noqa: S608
        ),
        {"v": values.get("version_id"), "o": outcome.id},
    ).one_or_none()
    if version is None:
        raise Invalid(f"Choose a version of this {spec.label} to correct.")
    new: dict[str, Any] = {}
    if values.get("code") is not None:
        new["code"] = required_text(values["code"], "A code", 20)
    if values.get("description") is not None:
        new["description"] = required_text(values["description"], "A description", None)
    if spec.has_title and values.get("title") is not None:
        new["title"] = required_text(values["title"], "A title", 200)
    new = {k: v for k, v in new.items() if getattr(version, k) != v}
    if not new:
        raise Invalid("Nothing would change.")
    if "code" in new and version.status == "active":
        _check_code_free(conn, kind, getattr(outcome, spec.owner_column), new["code"], outcome.id)
    sets = ", ".join(f"{k} = :{k}" for k in new)
    conn.execute(
        text(f"UPDATE {spec.version_table} SET {sets} WHERE id = :id"),  # noqa: S608
        {**new, "id": version.id},
    )
    write_audit(
        ctx,
        conn,
        f"{kind}_corrected",
        spec.table,
        outcome.id,
        previous={k: (version.code if k == "code" else audit.FREE_TEXT_CHANGED) for k in new},
        new={
            "version_no": version.version_no,
            **{k: (v if k == "code" else audit.FREE_TEXT_CHANGED) for k, v in new.items()},
        },
    )


def change(
    engine: Engine, ctx: Context, kind: Kind, outcome_id: int, values: dict[str, Any]
) -> dict[str, Any]:
    """Apply one classified change from the change dialog. Returns what was created:
    `version_no`, a replacement's `replacement_id`, and the mappings flagged for
    confirmation (AC-08.2)."""
    change_class = values.get("change_class")
    if change_class not in CHANGE_CLASSES:
        raise Invalid("Classify the change: correction, revision, replacement or discontinuation.")
    spec = _SPECS[kind]
    if change_class == "correction":
        with engine.begin() as conn:
            outcome = _identity(conn, kind, outcome_id)
            _correct(conn, ctx, kind, outcome, values)
        return {"flagged_mapping_ids": []}
    with versioning(engine, f"{kind}_{change_class}", ctx.actor.user_id) as rev:
        conn = rev.connection
        outcome = _identity(conn, kind, outcome_id)
        current = latest(conn, spec.version_table, outcome.id, lock=True)
        if current.status != "active":
            raise Invalid(f"This {spec.label} is discontinued.")
        term = effective_term(conn, values.get("effective_from_term_id") or 0)
        owner_id = getattr(outcome, spec.owner_column)
        result: dict[str, Any] = {"flagged_mapping_ids": []}
        if change_class == "revision":
            if term.sequence <= current.effective_from_seq:
                raise Invalid(
                    "A revision takes effect from a later term than the version it revises."
                    " To fix wording, use a correction."
                )
            comparable = values.get("comparable_to_previous")
            if not isinstance(comparable, bool):
                raise Invalid("Say whether the revision is comparable with the previous version.")
            justification = (values.get("justification") or "").strip()
            if comparable and not justification:
                raise Invalid("Give a justification for treating the versions as comparable.")
            code, description, title = _texts(kind, values)
            if code != current.code:
                _check_code_free(conn, kind, owner_id, code, outcome.id)
            version_id = _insert_version(
                conn,
                kind,
                outcome.id,
                term_id=term.id,
                sequence=term.sequence,
                revision_no=rev.revision_no,
                change_class="revision",
                comparable=comparable,
                status="active",
                code=code,
                description=description,
                title=title,
            )
            if kind == "clo":
                result["flagged_mapping_ids"] = _flag_other_programs(
                    conn, ctx, outcome.id, term.id, term.sequence, rev.revision_no
                )
            write_audit(
                ctx,
                conn,
                f"{kind}_revised",
                spec.table,
                outcome.id,
                revision_no=rev.revision_no,
                previous={"version_no": current.version_no, "code": current.code},
                new={
                    "version_id": version_id,
                    "code": code,
                    "description": audit.FREE_TEXT_CHANGED,
                    "effective_from_term": term.code,
                    "comparable_to_previous": comparable,
                    "flagged_mapping_ids": result["flagged_mapping_ids"],
                },
                # The comparability justification (D-032, MR-36). The schema has no column
                # for it; the event is not about a reporting unit, so a reason is allowed.
                reason=justification or None,
            )
        else:
            if term.sequence < current.effective_from_seq:
                raise Invalid("The change cannot take effect before the latest version.")
            _insert_version(
                conn,
                kind,
                outcome.id,
                term_id=term.id,
                sequence=term.sequence,
                revision_no=rev.revision_no,
                change_class="discontinuation",
                comparable=None,
                status="discontinued",
                code=current.code,
                description=current.description,
                title=current.title if spec.has_title else None,
            )
            write_audit(
                ctx,
                conn,
                f"{kind}_discontinued",
                spec.table,
                outcome.id,
                revision_no=rev.revision_no,
                new={"effective_from_term": term.code, "reason": change_class},
            )
            if change_class == "replacement":
                result["replacement_id"] = _create(
                    conn,
                    ctx,
                    rev.revision_no,
                    kind,
                    owner_id,
                    values,
                    term.id,
                    replaces_id=outcome.id,
                )
        result["version_no"] = int(
            conn.execute(
                text(f"SELECT MAX(version_no) FROM {spec.version_table} WHERE {kind}_id = :o"),  # noqa: S608
                {"o": outcome.id},
            ).scalar_one()
        )
        return result


# --- Reading ------------------------------------------------------------------------------


def _versions(conn: Connection, kind: Kind, ids: list[int]) -> dict[int, list[dict[str, Any]]]:
    if not ids:
        return {}
    spec = _SPECS[kind]
    rows = conn.execute(
        text(
            f"SELECT v.id, v.{kind}_id AS outcome_id, v.version_no, v.effective_from_term_id,"  # noqa: S608
            " t.code AS effective_from_code, v.revision_no, v.change_class,"
            " v.comparable_to_previous, v.status, v.code, v.description"
            + (", v.title" if spec.has_title else "")
            + f" FROM {spec.version_table} v JOIN term t ON t.id = v.effective_from_term_id"
            f" WHERE v.{kind}_id IN :ids ORDER BY v.effective_from_seq, v.version_no"
        ).bindparams(bindparam("ids", expanding=True)),
        {"ids": ids},
    ).all()
    out: dict[int, list[dict[str, Any]]] = {}
    for r in rows:
        item = dict(r._mapping)
        item["comparable_to_previous"] = (
            None if item["comparable_to_previous"] is None else bool(item["comparable_to_previous"])
        )
        out.setdefault(int(r.outcome_id), []).append(item)
    return out


def outcomes_at(
    conn: Connection, kind: Kind, owner_id: int, term_id: int, revision: int | None = None
) -> list[dict[str, Any]]:
    """Every outcome of a course or program with the version in effect at the term (or
    `None` if none is yet), and its full version history."""
    spec = _SPECS[kind]
    seq, rev = term_sequence(conn, term_id), bound(conn, revision)
    rows = conn.execute(
        text(
            f"SELECT o.id, o.{spec.replaces_column} AS replaces_id,"  # noqa: S608
            + (" o.adopted_outcome_id," if kind == "plo" else "")
            + f" {in_effect_sql(spec.version_table, 'e', 'o.id')} AS version_id"
            f" FROM {spec.table} o WHERE o.{spec.owner_column} = :owner ORDER BY o.id"
        ),
        {"owner": owner_id, "seq": seq, "rev": rev},
    ).all()
    history = _versions(conn, kind, [int(r.id) for r in rows])
    items = []
    for r in rows:
        versions = history.get(int(r.id), [])
        current = next((v for v in versions if v["id"] == r.version_id), None)
        items.append(
            {
                "id": int(r.id),
                "replaces_id": r.replaces_id,
                **({"adopted_outcome_id": r.adopted_outcome_id} if kind == "plo" else {}),
                "in_effect": current,
                "versions": versions,
            }
        )
    items.sort(
        key=lambda i: (i["in_effect"] is None, (i["in_effect"] or i["versions"][-1])["code"])
    )
    return items


# --- Framework adoption (AC-09.2) ---------------------------------------------------------


def _title_from(text_: str) -> str:
    """The PLO title copied from the outcome text: the whole text when it fits in 200
    characters, otherwise its start, cut at a word and marked with an ellipsis."""
    text_ = " ".join(text_.split())
    if len(text_) <= 200:
        return text_
    cut = text_[:199].rsplit(" ", 1)[0]
    return cut + "…"


def adopt(
    engine: Engine,
    ctx: Context,
    program_id: int,
    outcome_ids: list[int],
    term_id: int,
) -> list[int]:
    """AC-09.2: create one PLO per chosen framework outcome from the framework text, with a
    1:1 PLO→outcome mapping, all effective from the term. Nothing is typed by hand."""
    if not outcome_ids or len(set(outcome_ids)) != len(outcome_ids):
        raise Invalid("Choose the framework outcomes to adopt, each once.")
    with versioning(engine, "framework_adoption", ctx.actor.user_id) as rev:
        conn = rev.connection
        if not conn.execute(
            text("SELECT EXISTS (SELECT 1 FROM program WHERE id = :p)"), {"p": program_id}
        ).scalar():
            raise NotFound("The program does not exist.")
        term = effective_term(conn, term_id)
        outcomes = conn.execute(
            text(
                "SELECT o.id, o.code, o.text FROM accreditation_outcome o WHERE o.id IN :ids"
                " ORDER BY o.code"
            ).bindparams(bindparam("ids", expanding=True)),
            {"ids": outcome_ids},
        ).all()
        if len(outcomes) != len(outcome_ids):
            raise Invalid("A chosen framework outcome does not exist.")
        already = (
            conn.execute(
                text(
                    "SELECT adopted_outcome_id FROM plo WHERE program_id = :p"
                    " AND adopted_outcome_id IN :ids"
                ).bindparams(bindparam("ids", expanding=True)),
                {"p": program_id, "ids": outcome_ids},
            )
            .scalars()
            .all()
        )
        if already:
            raise Invalid("The program has already adopted some of these outcomes.")
        created = []
        for o in outcomes:
            plo_id = _create(
                conn,
                ctx,
                rev.revision_no,
                "plo",
                program_id,
                {"code": o.code, "title": _title_from(o.text), "description": o.text},
                term.id,
                adopted_outcome_id=int(o.id),
            )
            mapping_id = conn.execute(
                text("INSERT INTO plo_outcome_mapping (plo_id, outcome_id) VALUES (:p, :o)"),
                {"p": plo_id, "o": o.id},
            ).lastrowid
            conn.execute(
                text(
                    "INSERT INTO plo_outcome_mapping_version (mapping_id, version_no,"
                    " effective_from_term_id, effective_from_seq, revision_no, active)"
                    " VALUES (:m, 1, :t, :s, :r, TRUE)"
                ),
                {"m": mapping_id, "t": term.id, "s": term.sequence, "r": rev.revision_no},
            )
            created.append(plo_id)
        write_audit(
            ctx,
            conn,
            "framework_outcomes_adopted",
            "program",
            program_id,
            revision_no=rev.revision_no,
            new={
                "outcome_ids": sorted(outcome_ids),
                "plo_ids": created,
                "effective_from_term": term.code,
            },
        )
        return created
