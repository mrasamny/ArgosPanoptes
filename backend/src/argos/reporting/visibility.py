"""The visibility filter (BR-R09; architecture §11 step 2; UI design §11.3 – §11.5; AC-03.2,
AC-29.4, AC-31.1, AC-31.2).

**One rule for every output.** Each report model passes through the function for its kind
before it is serialized, so the cards, tables, charts and API responses all receive the same
filtered model. Nothing below a viewer's level reaches them.

- **Full-detail** for a course: Administrators and Directors with manage scope over its
  responsible program (none while the course is pending assignment, AC-06.5). They see every
  level, with a "small population" badge on results with fewer than 5 observations (AC-31.2).
  An instructor is full-detail for their own units only.
- **Restricted** for a course: everyone else. Their smallest unit is course × term: no section
  or section-group nodes or identifiers, no instruments or datasets (AC-03.2). A course × term
  with fewer than 5 observations is **suppressed**, and so is the smallest other restricted
  unit among the disjoint siblings when only one would otherwise be suppressed
  (**complementary suppression**, AC-31.1), so no hidden value can be recovered by
  subtraction. An instructor sees the course aggregate and anonymized other-section figures,
  subject to the same suppression (AC-29.4).

The filter works on a deep copy; the unfiltered model is never returned.
"""

from __future__ import annotations

import copy
from dataclasses import dataclass, field
from typing import Any

from argos.reporting.model import SMALL

SUPPRESSED = "Suppressed (fewer than 5 observations)"
COMPLEMENTARY = "Suppressed to protect a small group"
_VALUE_KEYS = ("attainment", "attainment_display", "n", "share", "mean_display")


@dataclass(frozen=True)
class Viewer:
    """The viewer's class, course by course."""

    full_courses: frozenset[int] = field(default_factory=frozenset)
    own_units: frozenset[int] = field(default_factory=frozenset)
    all_courses: bool = False
    """An Administrator: full-detail everywhere."""

    def full(self, course_id: int) -> bool:
        return self.all_courses or course_id in self.full_courses


def _small(n: Any) -> bool:
    return isinstance(n, int) and 0 < n < SMALL


def _hide(node: dict[str, Any], reason: str) -> None:
    for key in _VALUE_KEYS:
        if key in node:
            node[key] = None
    node["status"] = "suppressed"
    node["suppressed"] = reason
    node["small_population"] = False


def _suppress(siblings: list[dict[str, Any]]) -> None:
    """Primary suppression below 5 observations, then complementary suppression among the
    siblings until at least two are hidden (AC-31.1). Only the restricted siblings passed
    in are candidates."""
    for node in siblings:
        if _small(node.get("n")):
            _hide(node, SUPPRESSED)
    hidden = [s for s in siblings if s.get("suppressed")]
    if len(hidden) == 1:
        rest = sorted(
            (s for s in siblings if not s.get("suppressed") and (s.get("n") or 0) > 0),
            key=lambda s: s["n"],
        )
        if rest:
            _hide(rest[0], COMPLEMENTARY)


def _card(card: dict[str, Any], restricted_courses: set[int], everywhere: dict[int, str]) -> None:
    """Contribution detail of a result card (UI design §11.5)."""
    if restricted_courses:
        card["evidence_version_ids"] = None
    contrib = card.get("contribution")
    if contrib:
        kept: list[dict[str, Any]] = []
        summaries: dict[int, dict[str, Any]] = {}
        unattributed = False
        for row in contrib["instruments"]:
            if row["course_id"] in restricted_courses:
                unattributed = unattributed or row["warning"]
                line = summaries.setdefault(
                    row["course_id"],
                    {"course_id": row["course_id"], "course": row["course"], "group_graded": False},
                )
                line["group_graded"] = line["group_graded"] or row["group_graded"]
            else:
                kept.append(row)
        contrib["instruments"] = kept
        restricted_rows = [c for c in contrib["courses"] if c["course_id"] in restricted_courses]
        for row in restricted_rows:
            if row["course_id"] in everywhere and (row.get("n") or 0) > 0:
                _hide(row, everywhere[row["course_id"]])
        _suppress(restricted_rows)
        contrib["course_lines"] = [
            {
                **line,
                "summary": f"Instruments in {line['course']} (detail not available at your"
                " access level)",
                "n": next((c["n"] for c in contrib["courses"] if c["course_id"] == cid), None),
                "share": next(
                    (c["share"] for c in contrib["courses"] if c["course_id"] == cid), None
                ),
            }
            for cid, line in summaries.items()
        ]
        contrib["instrument_warning_unattributed"] = unattributed


def _suppress_set(nodes: list[dict[str, Any]]) -> None:
    """Primary suppression below 5 observations, then, when exactly one node is hidden in
    all, the smallest other restricted node with observations (complementary)."""
    for t in nodes:
        if not t.get("suppressed") and _small(t.get("n")):
            _hide(t, SUPPRESSED)
    if sum(1 for t in nodes if t.get("suppressed")) == 1:
        rest = sorted(
            (t for t in nodes if not t.get("suppressed") and (t.get("n") or 0) > 0),
            key=lambda t: t["n"],
        )
        if rest:
            _hide(rest[0], COMPLEMENTARY)


def _diagnostic(card: dict[str, Any], hidden: dict[int, str], unknown: set[int]) -> None:
    """The diagnostic is the unweighted mean of its CLO rows. Rows hidden in the trace are
    hidden here too. When exactly one assessed row is unknown to the viewer in every report
    they may read (this one and the course reports), the mean would reveal it, so the
    diagnostic's value, difference and flag are withheld as well (REV-037, REV-038 I7-001).
    With two or more unknown, only their combined mean can be derived (as AC-31.1)."""
    diag = card.get("diagnostic")
    if not diag:
        return
    unknown_assessed = 0
    for row in diag["clos"]:
        assessed = (row["n"] or 0) > 0
        if row["clo_id"] in unknown and assessed:
            unknown_assessed += 1
        if row["clo_id"] in hidden:
            row["n"] = None
            row["attainment_display"] = None
            row["suppressed"] = hidden[row["clo_id"]]
    if unknown_assessed == 1:
        diag["value"] = None
        diag["value_display"] = None
        diag["difference_display"] = None
        diag["flagged"] = None
        diag["suppressed"] = COMPLEMENTARY


def consistent_hidden(models: list[dict[str, Any]], viewer: Viewer) -> dict[int, str]:
    """The restricted courses one viewer may not see in **any** report for a scope, given
    every unfiltered program report they may read (owner decision D-129; REV-039 I7-004).

    Each PLO's restricted course units are disjoint siblings under a visible total
    (AC-31.1). A course below 5 observations in any of them is hidden; then, until nothing
    changes, any PLO with exactly one hidden restricted course hides its smallest other
    restricted course with observations. A course hidden anywhere is hidden everywhere: in
    every program report and in its course report. So no single hidden course can be
    recovered by combining the responses the viewer may request."""
    groups: list[list[tuple[int, int]]] = []
    for model in models:
        for plo in model["plos"]:
            contrib = plo["card"].get("contribution")
            if not contrib:
                continue
            groups.append(
                [
                    (int(c["course_id"]), int(c["n"] or 0))
                    for c in contrib["courses"]
                    if not viewer.full(int(c["course_id"]))
                ]
            )
    hidden: dict[int, str] = {}
    for group in groups:
        for course, n in group:
            if _small(n):
                hidden[course] = SUPPRESSED
    changed = True
    while changed:
        changed = False
        for group in groups:
            if sum(1 for c, _ in group if c in hidden) != 1:
                continue
            rest = sorted((n, c) for c, n in group if c not in hidden and n > 0)
            if rest:
                hidden[rest[0][1]] = COMPLEMENTARY
                changed = True
    return hidden


def possibly_hidden(models: list[dict[str, Any]]) -> set[int]:
    """Every course that **some** viewer without full detail could have hidden in these
    reports (REV-044 I9-004): the courses below 5 observations, and every course sharing a
    PLO with one of them, directly or through a chain of shared PLOs. Which complement a
    viewer's suppression picks depends on which courses that viewer sees in full, so any
    restricted sibling of a hidden course may be the one hidden. This is a superset of
    `consistent_hidden` for every viewer."""
    groups = [
        [(int(c["course_id"]), int(c["n"] or 0)) for c in contrib["courses"]]
        for model in models
        for plo in model["plos"]
        if (contrib := plo["card"].get("contribution"))
    ]
    flagged = {c for group in groups for c, n in group if _small(n)}
    changed = True
    while changed:
        changed = False
        for group in groups:
            if any(c in flagged for c, _ in group):
                for c, _ in group:
                    if c not in flagged:
                        flagged.add(c)
                        changed = True
    return flagged


def hidden_clos(clo_ns: dict[int, int]) -> dict[int, str]:
    """The CLOs of one course a restricted viewer may not see, from their course-level N:
    those below 5 observations and, when exactly one is, the smallest other CLO with
    observations as its complement (AC-31.1). One rule for the course report and the program
    report, so neither reveals what the other hides (REV-038 I7-001)."""
    hidden = {c: SUPPRESSED for c, n in clo_ns.items() if _small(n)}
    if len(hidden) == 1:
        rest = sorted((n, c) for c, n in clo_ns.items() if c not in hidden and n > 0)
        if rest:
            hidden[rest[0][1]] = COMPLEMENTARY
    return hidden


def _hide_card(card: dict[str, Any], reason: str = SUPPRESSED) -> None:
    """A restricted result that may not be shown: only its suppression is."""
    keep = {"configuration"}
    for key in list(card):
        if key not in keep:
            card[key] = None
    card["status"] = "suppressed"
    card["suppressed"] = reason
    card["distribution"] = []
    card["categories"] = []


def program(
    report: dict[str, Any], viewer: Viewer, hidden: dict[int, str] | None = None
) -> dict[str, Any]:
    """`hidden`: the restricted courses hidden for this viewer across all their reports
    (`consistent_hidden`)."""
    out = copy.deepcopy(report)
    clo_n: dict[int, dict[int, int]] = out.pop("course_clo_n", {})
    out.pop("pinned", None)
    out.pop("report_revision", None)
    everywhere = hidden or {}
    for plo in out["plos"]:
        restricted = {t["course_id"] for t in plo["trace"] if not viewer.full(t["course_id"])}
        if plo["card"]["contribution"]:
            restricted |= {
                c["course_id"]
                for c in plo["card"]["contribution"]["courses"]
                if not viewer.full(c["course_id"])
            }
        _card(plo["card"], restricted, everywhere)
        hidden_courses = {
            c["course_id"]
            for c in (plo["card"]["contribution"] or {}).get("courses", [])
            if c.get("suppressed")
        }
        nodes = [t for t in plo["trace"] if t["course_id"] in restricted]
        # What the course report hides for this viewer (the same rule, by course).
        course_hidden: dict[int, str] = {}
        for cid in {t["course_id"] for t in nodes}:
            course_hidden.update(hidden_clos(clo_n.get(cid, {})))
        for t in nodes:
            t["sections"] = []
            t["restricted"] = True
            if t["course_id"] in hidden_courses:
                _hide(t, SUPPRESSED if _small(t.get("n")) else COMPLEMENTARY)
            elif t["clo_id"] in course_hidden:
                _hide(t, course_hidden[t["clo_id"]])
        _suppress_set(nodes)
        # A CLO is unknown to the viewer when neither this report nor the course report shows
        # it: hidden by the course rule, or below 5 observations on this PLO's paths.
        small_here = {t["clo_id"] for t in nodes if (t.get("n") or 0) and _small(t.get("n"))}
        unknown = (
            set(course_hidden)
            | small_here
            | {t["clo_id"] for t in nodes if t["course_id"] in hidden_courses}
        )
        _diagnostic(
            plo["card"],
            {t["clo_id"]: t["suppressed"] for t in nodes if t.get("suppressed")},
            unknown,
        )
    units = []
    counts: dict[int, dict[str, Any]] = {}
    for u in out["units"]:
        if viewer.full(u["course_id"]):
            units.append(u)
        else:
            line = counts.setdefault(
                u["course_id"],
                {"course_id": u["course_id"], "withheld": 0, "evidence": 0, "never_imported": 0},
            )
            line[u["state"]] += 1
    out["units"] = units
    out["unit_counts"] = list(counts.values())
    return out


def course(
    report: dict[str, Any], viewer: Viewer, hidden: dict[int, str] | None = None
) -> dict[str, Any]:
    """Course report. Full-detail: everything, with badges. Restricted: course-level
    aggregates; an instructor also sees their own units and anonymized other units."""
    out = copy.deepcopy(report)
    cid = out["course_id"]
    if viewer.full(cid):
        out["viewer"] = "full"
        return out
    own = viewer.own_units
    out["viewer"] = "instructor" if own else "restricted"
    out["units"] = [u for u in out["units"] if u["unit_id"] in own]
    out["withheld"] = [w for w in out["withheld"] if w["unit_id"] in own] + (
        [{"unit_id": None, "label": f"{n} other section(s) withheld"}]
        if (n := sum(1 for w in report["withheld"] if w["unit_id"] not in own))
        else []
    )
    for clo in out["clos"]:
        card = clo["card"]
        others = [u for u in clo["units"] if u["unit_id"] not in own]
        mine = [u for u in clo["units"] if u["unit_id"] in own]
        if own:
            anonymous = []
            for u in sorted(others, key=lambda x: x["n"] or 0):
                anonymous.append({**u, "unit_id": None, "label": "Another section"})
            _suppress(anonymous)
            clo["units"] = mine + anonymous
        else:
            clo["units"] = []
        if card["contribution"]:
            contrib = card["contribution"]
            kept = [r for r in contrib["instruments"] if r["unit_id"] in own]
            dropped = [r for r in contrib["instruments"] if r["unit_id"] not in own]
            contrib["instruments"] = kept
            contrib["instrument_warning_unattributed"] = any(r["warning"] for r in dropped)
            n = sum(r["n"] for r in dropped)
            contrib["course_lines"] = (
                [
                    {
                        "course_id": cid,
                        "course": out["course"],
                        "summary": "Instruments of other sections (detail not available at your"
                        " access level)",
                        "n": n,
                        "share": None,
                        "group_graded": any(r["group_graded"] for r in dropped),
                    }
                ]
                if dropped
                else []
            )
        card["evidence_version_ids"] = None
    # A course hidden in any report this viewer may read is hidden here too (D-129).
    whole = (hidden or {}).get(cid)
    concealed = (
        {c["clo_id"]: SUPPRESSED if _small(c["card"]["n"]) else COMPLEMENTARY for c in out["clos"]}
        if whole
        else hidden_clos({c["clo_id"]: c["card"]["n"] or 0 for c in out["clos"]})
    )
    for clo in out["clos"]:
        if clo["clo_id"] in concealed:
            _hide_card(clo["card"], concealed[clo["clo_id"]])
            clo["units"] = []
    return out
