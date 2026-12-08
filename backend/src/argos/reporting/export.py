"""The general export (US-33; R-06; architecture §11 step 3).

A package for one program and period: a Markdown report and five CSV files (PLO results,
course-level CLO results, contributions, pooled distributions, findings), in one ZIP.

It is built only from the program report **as the requester receives it**: the model after the
visibility filter, serialized by the API schema. So it can contain nothing the report screen
does not show the same person (AC-31.4; UI design §13): suppressed courses stay suppressed,
and a restricted course appears only as a course line, without sections or instruments.

Labels (AC-33.2, AC-31.4) are in every file: in the Markdown header, and as the first two
columns of every CSV row, so a file read on its own still says what it is.

Every CSV cell that begins with `=`, `+`, `-`, `@`, a tab or a carriage return is prefixed
with an apostrophe, so no spreadsheet runs it as a formula (AC-33.3). This includes a
negative number such as a diagnostic difference, which then reads as text; the AC makes no
exception and a value such as `-1+2` would otherwise run.
"""

from __future__ import annotations

import csv
import io
import zipfile
from collections.abc import Iterable
from datetime import datetime
from typing import Any

FORMULA_START = ("=", "+", "-", "@", "\t", "\r")
RESTRICTED_LABEL = "Contains small-population detail — restricted distribution"
PRELIMINARY_LABEL = (
    "PRELIMINARY: includes evidence not yet finalized. These results are not official."
)

METHODOLOGY = (
    "Scores are normalized to a 0–5 scale (raw score ÷ maximum × 5; rubrics with a nonzero"
    " minimum use min–max; capped at 5 and floored at 0). Official attainment of an outcome is"
    " the observation-weighted mean of the distinct eligible evidence mapped to it (ΣT/ΣN):"
    " each observation, one score on one assessed component, is counted once however many"
    " mapping paths reach it, and the mean equals the mean of the outcome's pooled"
    " distribution. The diagnostic gives each assessed CLO equal weight; it is shown for"
    " comparison and is not the official result."
)

ELIGIBILITY = (
    "Official results use only sections whose assessment is finalized; preliminary results"
    " also use evidence not yet finalized. Missing submissions without a numeric score, excused"
    " and ungraded records, and withdrawn students where identifiable are excluded; an actual"
    " zero counts. Sections with fewer than 5 students are withheld: their evidence is not"
    " used, and they are counted in coverage. Results with fewer than 5 observations are shown"
    " only to viewers entitled to full detail; others see them suppressed, together with any"
    " result from which they could be derived."
)


# --- Cells ------------------------------------------------------------------------------------


def neutralize(value: Any) -> str:
    """A CSV cell that cannot run as a spreadsheet formula (AC-33.3)."""
    if value is None:
        return ""
    if isinstance(value, bool):
        return "yes" if value else "no"
    s = str(value)
    return "'" + s if s.startswith(FORMULA_START) else s


def _csv(head: list[str], rows: Iterable[list[Any]], labels: list[str]) -> bytes:
    buffer = io.StringIO()
    writer = csv.writer(buffer, lineterminator="\r\n")
    writer.writerow(["report_status", "distribution", *head])
    for row in rows:
        writer.writerow([neutralize(v) for v in [*labels, *row]])
    # A byte-order mark, so spreadsheets read "≥" and "—" as UTF-8.
    return buffer.getvalue().encode("utf-8-sig")


# --- What the report contains -----------------------------------------------------------------


def small_population(node: Any) -> bool:
    """Whether the filtered report shows any small-population detail (AC-31.4): a result
    with fewer than 5 observations that this viewer is entitled to see."""
    if isinstance(node, dict):
        return node.get("small_population") is True or any(
            small_population(v) for v in node.values()
        )
    if isinstance(node, list):
        return any(small_population(v) for v in node)
    return False


def _value(node: dict[str, Any]) -> str:
    """A result in words: the display value, or why there is none."""
    if node.get("attainment_display") is not None:
        return str(node["attainment_display"])
    if node.get("suppressed"):
        return str(node["suppressed"])
    return {
        "not_assessed": "Not assessed",
        "insufficient_evidence": "Insufficient evidence",
    }.get(str(node.get("status")), "No result")


def _met(flag: Any) -> str:
    return "met" if flag else "below target"


def indicators(card: dict[str, Any]) -> list[str]:
    """The rule-based indicators of a result, as the result card states them (AC-32.3)."""
    out: list[str] = []
    c = card.get("contribution")
    if c:
        for i in c["instruments"]:
            if i["warning"]:
                out.append(
                    f"Instrument share ≥ {c['instrument_threshold']}% ({i['name']}, {i['share']})"
                )
            if i["group_graded"]:
                out.append(
                    f"Group-graded: {i['name']} counts one observation per student as recorded"
                )
        if c.get("instrument_warning_unattributed"):
            out.append(f"An instrument contributes ≥ {c['instrument_threshold']}% of observations")
        for line in c.get("course_lines") or []:
            if line["group_graded"]:
                out.append(f"{line['course']}: includes group-graded evidence")
        for co in c["courses"]:
            if co["warning"] and co.get("share"):
                out.append(
                    f"Course share ≥ {c['course_threshold']}% ({co['course']}, {co['share']})"
                )
    d = card.get("diagnostic")
    if d and d.get("flagged"):
        out.append(
            f"Diagnostic differs from official attainment by at least {d['difference_threshold']}"
        )
    return out


# --- Markdown ---------------------------------------------------------------------------------


def _md(value: Any) -> str:
    """Text for a Markdown line or table cell: one line, no table breaks."""
    return " ".join(str(value if value is not None else "").split()).replace("|", "\\|")


def _quote(body: str) -> list[str]:
    """Free text as a block quote, so it cannot become a heading or a table."""
    return [f"> {line}" if line.strip() else ">" for line in body.splitlines()] or [">"]


def _table(head: list[str], rows: list[list[Any]]) -> list[str]:
    if not rows:
        return []
    return [
        "| " + " | ".join(head) + " |",
        "|" + "---|" * len(head),
        *("| " + " | ".join(_md(v) for v in row) + " |" for row in rows),
        "",
    ]


def _date(value: Any) -> str:
    if isinstance(value, datetime):
        return value.strftime("%Y-%m-%d %H:%M UTC")
    return str(value) if value is not None else ""


def link_text(f: dict[str, Any]) -> str:
    """What a finding is linked to, in words (AC-32.2)."""
    link = f["link"]
    if link.get("snapshot_id"):
        when = _date(link["snapshot_finalized_at"])
        return f"finalized report of {when} ({link.get('period') or ''})"
    scope = (
        f"{link.get('term') or ''}{' including its sessions' if link.get('with_sessions') else ''}"
    )
    when = _date(link["as_of"])
    if link["result_status"] == "finalized":
        return (
            f"official results for {scope}, as finalized up to {when}"
            f" (revision {link['as_of_revision_no']})"
        )
    return f"preliminary results for {scope} as of {when} (revision {link['as_of_revision_no']})"


def _findings_md(found: list[dict[str, Any]]) -> list[str]:
    lines: list[str] = []
    for f in found:
        lines.append(
            f"**{_md(f['subject'])}** · {_md(f['author'])} · {_date(f['created_at'])}"
            f" · linked to {_md(link_text(f))}"
        )
        if f["needs_review"]:
            lines.append("")
            lines.append(
                "*Needs its author's review after a correction under the small-population rule.*"
            )
        lines.append("")
        lines.extend(_quote(f["body"]))
        lines.append("")
    return lines


def _contribution_md(card: dict[str, Any]) -> list[str]:
    c = card.get("contribution")
    if not c:
        return []
    lines = ["Contribution by course:", ""]
    lines += _table(
        ["Course", "Observations", "Share", "Note"],
        [
            [
                co["course"],
                co["n"] if co["n"] is not None else "—",
                co.get("share") or "—",
                co.get("suppressed") or "",
            ]
            for co in c["courses"]
        ],
    )
    if c["instruments"]:
        lines += ["Contribution by instrument:", ""]
        lines += _table(
            [
                "Instrument",
                "Course",
                "Section",
                "Selection mode",
                "Components",
                "Observations",
                "Share",
            ],
            [
                [
                    i["name"],
                    i["course"],
                    i["unit"],
                    "questions or criteria" if i["selection_mode"] == "items" else "total",
                    i["components"],
                    i["n"],
                    i.get("share") or "—",
                ]
                for i in c["instruments"]
            ],
        )
    if c.get("course_lines"):
        lines += [
            "Courses shown at course level only (section and instrument detail is not"
            " available at your access level):",
            "",
        ]
        lines += _table(
            ["Course", "Summary", "Observations", "Share"],
            [
                [
                    x["course"],
                    x["summary"],
                    x["n"] if x["n"] is not None else "—",
                    x.get("share") or "—",
                ]
                for x in c["course_lines"]
            ],
        )
    return lines


def markdown(report: dict[str, Any], meta: dict[str, Any], found: list[dict[str, Any]]) -> str:
    """The Markdown report with the R-06 contents."""
    lines: list[str] = [
        f"# Program assessment report — {_md(report['program'])} {_md(report['program_name'])}",
        "",
    ]
    if meta["preliminary"]:
        lines += [f"**{PRELIMINARY_LABEL}**", ""]
    if meta["small_population"]:
        lines += [f"**{RESTRICTED_LABEL}**", ""]
    source = (
        f"Finalized report of {_date(meta['finalized_at'])},"
        f" finalized by {_md(meta['finalized_by'])}"
        + (" (reissued under the small-population rule)" if meta.get("reissued") else "")
        if not meta["preliminary"]
        else "Preliminary results (not finalized)"
    )
    lines += [
        f"- Program: {_md(report['program'])} — {_md(report['program_name'])}",
        f"- Period: {_md(meta['period'])} (terms: {_md(', '.join(meta['terms']))})",
        f"- Report: {source}",
        f"- Generated: {_date(meta['generated_at'])}",
        f"- Methodology: {_md(report['methodology_version'])}",
        "- Counts are observations (scores), not students. Attainment is on a 0–5 scale.",
        "",
        "## Methodology",
        "",
        METHODOLOGY,
        "",
        "## Eligibility and exclusions",
        "",
        ELIGIBILITY,
        "",
        "## Summary",
        "",
    ]
    lines += _table(
        [
            "PLO",
            "Attainment (of 5)",
            "Observations",
            "Mean target",
            "% of observations ≥ threshold",
            "Percentage target",
        ],
        [
            [
                p["code"],
                _value(p["card"]),
                p["card"]["n"] if p["card"]["n"] is not None else "—",
                f"{t['mean_target']} ({_met(t['mean_met'])})"
                if (t := p["card"]["targets"])
                else "—",
                f"{t['at_or_above_share']} ≥ {t['observation_threshold']}" if t else "—",
                f"{t['percentage_target']}% ({_met(t['percentage_met'])})" if t else "—",
            ]
            for p in report["plos"]
        ],
    )
    by_plo: dict[int, list[dict[str, Any]]] = {}
    for f in found:
        if f["level"] == "plo" and f["plo_id"] is not None:
            by_plo.setdefault(int(f["plo_id"]), []).append(f)
    for p in report["plos"]:
        card = p["card"]
        t, cov, d = card["targets"], card["coverage"], card["diagnostic"]
        lines += [f"## {_md(p['code'])} — {_md(p['title'])}", ""]
        if p["outcome_codes"]:
            lines.append(f"- Framework outcomes: {_md(', '.join(p['outcome_codes']))}")
        if t:
            lines.append(
                f"- Targets: mean {t['mean_target']} ({_met(t['mean_met'])});"
                f" {t['percentage_target']}% of"
                f" observations ≥ {t['observation_threshold']}"
                f" ({_met(t['percentage_met'])}, {t['at_or_above_share']})"
            )
        status = "Official" if not meta["preliminary"] else "Preliminary"
        exact = (
            f" (exact {card['attainment']})"
            if card.get("attainment") and card.get("attainment_display")
            else ""
        )
        lines.append(
            f"- {status} attainment: {_md(_value(card))}"
            f"{' of 5' if card.get('attainment_display') else ''}{exact}"
            + (
                " — incomplete coverage: not every mapped or expected CLO has evidence"
                if card.get("status") == "incomplete_coverage"
                else ""
            )
        )
        lines.append(
            f"- Observations: {card['n'] if card['n'] is not None else '—'}; datasets:"
            f" {card['datasets'] if card['datasets'] is not None else '—'};"
            f" sections: {p['sections']}"
            + (
                f"; withheld sections (fewer than 5 students): {p['withheld_sections']}"
                if p["withheld_sections"]
                else ""
            )
        )
        if cov:
            expected = (
                f"; {cov['expected_assessed']} of {cov['expected']} expected CLOs assessed"
                if cov.get("expected") is not None
                else ""
            )
            lines.append(
                f"- Coverage: {cov['assessed']} of {cov['mapped']} mapped CLOs assessed{expected}"
            )
        if d and d.get("value_display"):
            lines.append(
                f"- Diagnostic (equal-weighted CLOs): {d['value_display']};"
                " difference from official"
                f" attainment {d['difference_display']}"
            )
        elif d and d.get("suppressed"):
            lines.append(f"- Diagnostic (equal-weighted CLOs): {_md(d['suppressed'])}")
        if card["contribution"] and card["contribution"].get("dichotomous_share"):
            lines.append(
                "- Share of observations from pass/fail (dichotomous) data:"
                f" {card['contribution']['dichotomous_share']}"
            )
        lines.append("")
        if p["trace"]:
            lines += ["Contributing courses and CLOs (course-level CLO attainment):", ""]
            lines += _table(
                ["Course", "CLO", "Attainment (of 5)", "Observations", "Notes"],
                [
                    [
                        t_["course"],
                        t_["code"],
                        _value(t_),
                        t_["n"] if t_.get("n") is not None and not t_.get("suppressed") else "—",
                        "; ".join(
                            x
                            for x in [
                                "small population" if t_.get("small_population") else "",
                                f"shared: also used by {', '.join(t_['shared_with'])}"
                                if t_["shared_with"]
                                else "",
                                f"combines {t_['definitions']} versions of this CLO"
                                if (t_.get("definitions") or 1) > 1
                                else "",
                            ]
                            if x
                        ),
                    ]
                    for t_ in p["trace"]
                ],
            )
        lines += _contribution_md(card)
        marks = indicators(card)
        lines += ["Indicators (rule-based, not findings):", ""]
        lines += [f"- ⚑ {_md(i)}" for i in marks] or ["- None"]
        lines.append("")
        if by_plo.get(int(p["plo_id"])):
            lines += [f"Findings on {_md(p['code'])}:", ""]
            lines += _findings_md(by_plo[int(p["plo_id"])])
    shared = [c for c in report["contributing_courses"] if c["shared_with"]]
    lines += ["## Shared courses", ""]
    lines += [
        f"- {_md(c['course'])}: also in {_md(', '.join(c['shared_with']))}" for c in shared
    ] or ["- None"]
    lines += [
        "",
        _md(report["caution"]),
        "",
        "## Statistical limitations",
        "",
        _md(report["limitations"]),
        "",
    ]
    lines += ["## Findings", ""]
    program_level = [f for f in found if f["level"] == "program"]
    course_level = [f for f in found if f["level"] in ("course", "clo")]
    lines += ["### Program", ""] + (_findings_md(program_level) or ["None recorded.", ""])
    lines += ["### Courses and CLOs", ""]
    lines += (
        [
            "Findings written on the same official course results this report contains.",
            "",
        ]
        if not meta["preliminary"]
        else ["Findings written on the preliminary course results of this period.", ""]
    )
    lines += _findings_md(course_level) or ["None recorded.", ""]
    lines += ["PLO findings are listed with each PLO above.", ""]
    return "\n".join(lines)


# --- CSV files --------------------------------------------------------------------------------


def _plo_rows(report: dict[str, Any]) -> list[list[Any]]:
    rows = []
    for p in report["plos"]:
        c = p["card"]
        t, cov, d = c["targets"] or {}, c["coverage"] or {}, c["diagnostic"] or {}
        rows.append(
            [
                p["code"],
                p["title"],
                ", ".join(p["outcome_codes"]),
                c["status"],
                c.get("suppressed") or "",
                c["attainment_display"],
                c["attainment"] if c["attainment_display"] is not None else None,
                c["n"],
                c["datasets"],
                p["sections"],
                p["withheld_sections"],
                t.get("mean_target"),
                t.get("mean_met") if t else None,
                t.get("observation_threshold"),
                t.get("at_or_above_share"),
                t.get("percentage_target"),
                t.get("percentage_met") if t else None,
                cov.get("assessed"),
                cov.get("mapped"),
                cov.get("expected_assessed"),
                cov.get("expected"),
                d.get("value_display"),
                d.get("difference_display"),
                (c["contribution"] or {}).get("dichotomous_share"),
                "; ".join(indicators(c)),
            ]
        )
    return rows


PLO_HEAD = [
    "plo", "title", "framework_outcomes", "status", "suppressed", "attainment",
    "attainment_exact", "observations", "datasets", "sections", "withheld_sections",
    "mean_target", "mean_target_met", "observation_threshold", "share_at_or_above_threshold",
    "percentage_target", "percentage_target_met", "clos_assessed", "clos_mapped",
    "expected_clos_assessed", "expected_clos", "diagnostic", "diagnostic_difference",
    "dichotomous_share", "indicators",
]  # fmt: skip


def _clo_rows(report: dict[str, Any]) -> list[list[Any]]:
    return [
        [
            p["code"],
            t["course"],
            t["code"],
            t["status"],
            t.get("suppressed") or "",
            t["attainment_display"],
            t["attainment"] if t["attainment_display"] is not None else None,
            t["n"] if not t.get("suppressed") else None,
            t.get("small_population"),
            ", ".join(t["shared_with"]),
            t.get("definitions") or 1,
        ]
        for p in report["plos"]
        for t in p["trace"]
    ]


CLO_HEAD = [
    "plo", "course", "clo", "status", "suppressed", "attainment", "attainment_exact",
    "observations", "small_population", "shared_with", "clo_definition_versions",
]  # fmt: skip


def _contribution_rows(report: dict[str, Any]) -> list[list[Any]]:
    rows: list[list[Any]] = []
    for p in report["plos"]:
        c = p["card"]["contribution"]
        if not c:
            continue
        for co in c["courses"]:
            rows.append(
                [
                    p["code"],
                    "course",
                    co["course"],
                    "",
                    "",
                    "",
                    "",
                    co["n"],
                    co.get("share"),
                    co["warning"],
                    "",
                    co.get("suppressed") or "",
                ]
            )
        for i in c["instruments"]:
            rows.append(
                [
                    p["code"],
                    "instrument",
                    i["course"],
                    i["unit"],
                    i["name"],
                    i["selection_mode"],
                    i["components"],
                    i["n"],
                    i.get("share"),
                    i["warning"],
                    i["group_graded"],
                    "",
                ]
            )
        for x in c.get("course_lines") or []:
            rows.append(
                [
                    p["code"],
                    "course_summary",
                    x["course"],
                    "",
                    "",
                    "",
                    "",
                    x["n"],
                    x.get("share"),
                    "",
                    x["group_graded"],
                    x["summary"],
                ]
            )
    return rows


CONTRIBUTION_HEAD = [
    "plo", "kind", "course", "section", "instrument", "selection_mode", "components",
    "observations", "share", "share_warning", "group_graded", "note",
]  # fmt: skip


def _distribution_rows(report: dict[str, Any]) -> list[list[Any]]:
    return [
        [p["code"], v["value"], v["count"]]
        for p in report["plos"]
        for v in p["card"]["distribution"]
    ]


def _finding_rows(found: list[dict[str, Any]]) -> list[list[Any]]:
    return [
        [
            f["level"],
            f["subject"],
            link_text(f),
            f["link"]["result_status"],
            f["author"],
            _date(f["created_at"]),
            _date(f["updated_at"]),
            f["needs_review"],
            f["body"],
        ]
        for f in found
    ]


FINDING_HEAD = [
    "level", "about", "linked_to", "result_status", "author", "written", "updated",
    "needs_review", "text",
]  # fmt: skip


# --- The package ------------------------------------------------------------------------------


def package(
    report: dict[str, Any], meta: dict[str, Any], found: list[dict[str, Any]]
) -> dict[str, bytes]:
    """The files of the export package (AC-33.1), by name."""
    labels = [
        "Preliminary" if meta["preliminary"] else "Finalized",
        RESTRICTED_LABEL if meta["small_population"] else "",
    ]
    return {
        "report.md": markdown(report, meta, found).encode("utf-8"),
        "plo_results.csv": _csv(PLO_HEAD, _plo_rows(report), labels),
        "course_clo_results.csv": _csv(CLO_HEAD, _clo_rows(report), labels),
        "contributions.csv": _csv(CONTRIBUTION_HEAD, _contribution_rows(report), labels),
        "distributions.csv": _csv(
            ["plo", "normalized_value", "frequency"], _distribution_rows(report), labels
        ),
        "findings.csv": _csv(FINDING_HEAD, _finding_rows(found), labels),
    }


def zipped(files: dict[str, bytes], folder: str) -> bytes:
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as z:
        for name, content in files.items():
            z.writestr(f"{folder}/{name}", content)
    return buffer.getvalue()
