"""The policy decision function (ADR-008; architecture §13).

`authorize(principal, action, resource)` is the only place permissions are decided.
Every API operation declares one action; an action with no rule is denied, and an
operation with no declared action fails the startup check and CI (AC-03.4).

The rules implement the rows of the permission matrix (architecture §7) that exist so
far; each increment adds the actions its endpoints need.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from argos.access.model import (
    AssessmentResource,
    CourseReportResource,
    CourseResource,
    Principal,
    ProgramPosition,
    SectionResource,
)
from argos.access.scope import covers, covers_owning_unit

Rule = Callable[[Principal, Any], bool]

_RULES: dict[str, Rule] = {}


@dataclass(frozen=True)
class Decision:
    allowed: bool
    reason: str

    def __bool__(self) -> bool:
        return self.allowed


def rule(action: str) -> Callable[[Rule], Rule]:
    def register(fn: Rule) -> Rule:
        if action in _RULES:
            raise RuntimeError(f"duplicate rule for {action}")
        _RULES[action] = fn
        return fn

    return register


def known_actions() -> frozenset[str]:
    return frozenset(_RULES)


def authorize(principal: Principal | None, action: str, resource: Any = None) -> Decision:
    if principal is None:
        return Decision(False, "not authenticated")
    fn = _RULES.get(action)
    if fn is None:
        return Decision(False, f"no rule for {action}")  # deny by default (AC-03.4)
    # A user who must change their password may do only that (AC-02.6).
    if principal.must_change_password and action not in {
        "session.read",
        "session.change_password",
        "session.sign_out",
    }:
        return Decision(False, "password change required")
    if principal.mfa_pending and action not in {"session.read", "session.sign_out", "session.totp"}:
        return Decision(False, "TOTP required")
    try:
        allowed = bool(fn(principal, resource))
    except Exception:  # a failing rule never grants access
        return Decision(False, "rule error")
    return Decision(allowed, "allowed" if allowed else "denied")


# --- Session (every authenticated user) ----------------------------------------------------


@rule("session.read")
def _session_read(principal: Principal, _resource: Any) -> bool:
    return True


@rule("session.sign_out")
def _session_sign_out(principal: Principal, _resource: Any) -> bool:
    return True


@rule("api.describe")
def _api_describe(principal: Principal, _resource: Any) -> bool:
    return True


@rule("session.totp")
def _session_totp(principal: Principal, _resource: Any) -> bool:
    """Enrol or verify one's own TOTP: local sessions of Administrators (AC-02.4)."""
    return principal.auth_method == "local" and principal.has_role("administrator")


@rule("session.change_password")
def _session_change_password(principal: Principal, _resource: Any) -> bool:
    return principal.auth_method == "local"


# --- Sections (architecture §7: section reports and evidence; AC-03.1) ---------------------


@rule("section.evidence.view")
def _section_evidence_view(principal: Principal, resource: Any) -> bool:
    """Full detail of a section's evidence: Administrator (I), a Director with manage scope
    over the course's responsible program (R), or an instructor of the section (S). A course
    pending assignment has no R (AC-06.5)."""
    if not isinstance(resource, SectionResource):
        return False
    if principal.is_administrator:
        return True
    if principal.user_id in resource.readers:
        return True
    program = resource.responsible_program
    return program is not None and covers(principal, program, "director", "manage")


@rule("unit.evidence.import")
def _unit_evidence_import(principal: Principal, resource: Any) -> bool:
    """Instruments, components and evidence of a reporting unit: its instructors (S), and an
    Administrator, who may correct assessment records (architecture §7, note 1; spec
    §5.2.1). Every write is audited. Directors do not import evidence (they return it)."""
    if not isinstance(resource, SectionResource):
        return False
    return principal.is_administrator or principal.user_id in resource.writers


@rule("unit.mapping.edit")
def _unit_mapping_edit(principal: Principal, resource: Any) -> bool:
    """Component→CLO mappings and the selection mode of a reporting unit's instruments: its
    instructors (S), and an Administrator correcting assessment records (architecture §7,
    "component→CLO mapping" row and note 1). Every write is audited. Directors do not map
    (they may return the assessment for revision)."""
    if not isinstance(resource, SectionResource):
        return False
    return principal.is_administrator or principal.user_id in resource.writers


@rule("assessment.list")
def _assessment_list(principal: Principal, _resource: Any) -> bool:
    """Every signed-in user may list the units they teach; the list holds only those."""
    return True


# --- Administration (architecture §7; US-01, US-04, US-05, US-09, US-34) --------------------
# Administrator rights need an MFA-satisfied session (`Principal.is_administrator`).


def _reader(principal: Principal) -> bool:
    """Directors (manage or read) and stakeholders read reference data: the "r" cells."""
    return principal.is_administrator or any(
        g.role in ("director", "stakeholder") for g in principal.grants
    )


def _administrator(principal: Principal, _resource: Any) -> bool:
    return principal.is_administrator


for _action in (
    "user.read",
    "user.manage",
    "org.manage",
    "term.manage",
    "framework.manage",
    "setting.manage",
    "audit.read",
    "system.status.read",
):
    rule(_action)(_administrator)


@rule("org.read")
def _org_read(principal: Principal, _resource: Any) -> bool:
    return _reader(principal)


@rule("framework.read")
def _framework_read(principal: Principal, _resource: Any) -> bool:
    return _reader(principal)


@rule("setting.read")
def _setting_read(principal: Principal, _resource: Any) -> bool:
    return _reader(principal)


@rule("term.read")
def _term_read(principal: Principal, _resource: Any) -> bool:
    """Terms, sessions and periods are read by every signed-in user, instructors included
    (architecture §7: r in every column)."""
    return True


# --- Curriculum (architecture §7: courses, CLOs, PLOs, targets, mappings; US-06 – US-10) ---


def _program_reader(principal: Principal, program: ProgramPosition) -> bool:
    """The "r" cells are read-only grants of the same scopes (D-034)."""
    return (
        principal.is_administrator
        or covers(principal, program, "director", "read")
        or covers(principal, program, "stakeholder", "read")
    )


@rule("curriculum.read")
def _curriculum_read(principal: Principal, _resource: Any) -> bool:
    """The course list and course pages: Administrators, Directors and stakeholders. Shared
    courses are owned by other units, so a Director reads courses outside their scope
    (UI design §9.3: "owned by Mathematics"). Instructors read their courses from I-4."""
    return _reader(principal)


@rule("program.curriculum.read")
def _program_curriculum_read(principal: Principal, resource: Any) -> bool:
    return isinstance(resource, ProgramPosition) and _program_reader(principal, resource)


@rule("program.curriculum.manage")
def _program_curriculum_manage(principal: Principal, resource: Any) -> bool:
    """PLOs, targets, performance categories, CLO→PLO and PLO→outcome mappings, expected
    evidence, framework adoption and the program's curriculum inclusions: Administrator
    (I) or a Director with manage scope over the program (P)."""
    if not isinstance(resource, ProgramPosition):
        return False
    return principal.is_administrator or covers(principal, resource, "director", "manage")


@rule("course.create")
def _course_create(principal: Principal, _resource: Any) -> bool:
    """Administrators, and Directors with manage scope somewhere: a Director's course must
    be included in a curriculum they manage, checked per program (AC-11.8)."""
    return principal.is_administrator or any(
        g.role == "director" and g.access == "manage" for g in principal.grants
    )


@rule("course.manage")
def _course_manage(principal: Principal, resource: Any) -> bool:
    """A course's attributes: Administrator, or a Director with manage scope over a
    program whose curriculum includes it (P)."""
    if not isinstance(resource, CourseResource):
        return False
    return principal.is_administrator or any(
        covers(principal, p, "director", "manage") for p in resource.curriculum_programs
    )


@rule("course.assign_responsible")
def _course_assign_responsible(principal: Principal, resource: Any) -> bool:
    """Only an Administrator sets or clears the responsible program (AC-06.1)."""
    return principal.is_administrator


@rule("clo.manage")
def _clo_manage(principal: Principal, resource: Any) -> bool:
    """CLOs and CLO targets: Administrator, or a Director with manage scope over the
    course's owning unit (U; AC-08.1), or over a program that unit owns whose curriculum
    includes the course (D-120)."""
    if not isinstance(resource, CourseResource):
        return False
    return principal.is_administrator or covers_owning_unit(principal, resource, "director")


# --- Sections and instructors (architecture §7: sections, groups, instructor assignment,
# "not required"; US-11; AC-01.2) --------------------------------------------------------


def _any_manage_director(principal: Principal) -> bool:
    return any(g.role == "director" and g.access == "manage" for g in principal.grants)


@rule("section.list")
def _section_list(principal: Principal, _resource: Any) -> bool:
    """Every signed-in user may ask for a term's sections; the list holds only the
    sections each may read (`section.read`), as a query predicate (architecture §13)."""
    return True


@rule("section.read")
def _section_read(principal: Principal, resource: Any) -> bool:
    """Administrator (I); a Director or stakeholder with any access over a program whose
    curriculum includes the course (P, r); the section's instructors (S)."""
    if not isinstance(resource, SectionResource):
        return False
    if principal.is_administrator or principal.user_id in resource.readers:
        return True
    programs = resource.curriculum_programs + (
        (resource.responsible_program,) if resource.responsible_program else ()
    )
    return any(
        covers(principal, p, "director", "read") or covers(principal, p, "stakeholder", "read")
        for p in programs
    )


@rule("section.manage")
def _section_manage(principal: Principal, resource: Any) -> bool:
    """Edit a section, its instructors, its group and "not required": Administrator, or a
    Director with manage scope over a program whose curriculum includes the course (P)."""
    if not isinstance(resource, SectionResource):
        return False
    return principal.is_administrator or any(
        covers(principal, p, "director", "manage") for p in resource.curriculum_programs
    )


@rule("section.create")
def _section_create(principal: Principal, resource: Any) -> bool:
    """A section of a course: Administrator, or a Director with manage scope over a program
    whose curriculum includes the course (P)."""
    if not isinstance(resource, CourseResource):
        return False
    return principal.is_administrator or any(
        covers(principal, p, "director", "manage") for p in resource.curriculum_programs
    )


for _action in ("section.import", "section.group.create", "instructor.create", "instructor.search"):
    # Administrators and Directors with manage scope somewhere; each section or course the
    # request names is checked against `section.manage` or `section.create` (AC-01.2, AC-11.2).
    rule(_action)(
        lambda principal, _resource: principal.is_administrator or _any_manage_director(principal)
    )


# --- Reports (architecture §7: section, course and program reports; BR-R09; I-7) ----------


@rule("report.program.view")
def _report_program_view(principal: Principal, resource: Any) -> bool:
    """Program reports: Administrators (I), Directors with manage scope (P) and read-only
    Directors and stakeholders (r, restricted viewers) of the program. Instructors: none."""
    return isinstance(resource, ProgramPosition) and _program_reader(principal, resource)


@rule("report.course.view")
def _report_course_view(principal: Principal, resource: Any) -> bool:
    """Course reports: Administrators; Directors and stakeholders of any program whose
    curriculum includes the course (P or r); the instructors of the course's units in the
    term (S's course: aggregates and anonymized comparisons, AC-29.4)."""
    if not isinstance(resource, CourseReportResource):
        return False
    if principal.is_administrator or principal.user_id in resource.instructor_ids:
        return True
    programs = list(resource.course.curriculum_programs)
    if resource.course.responsible_program is not None:
        programs.append(resource.course.responsible_program)
    return any(_program_reader(principal, p) for p in programs)


@rule("report.course.full")
def _report_course_full(principal: Principal, resource: Any) -> bool:
    """Full detail of a course's results (BR-R09): Administrators, and Directors with manage
    scope over the course's responsible program. None while it is pending assignment."""
    if not isinstance(resource, CourseResource):
        return False
    if principal.is_administrator:
        return True
    program = resource.responsible_program
    return program is not None and covers(principal, program, "director", "manage")


# --- Workflow (architecture §7: submit, return, finalize, reopen, reassign; BR-R15; I-8) ----


def _responsible_director(principal: Principal, section: SectionResource) -> bool:
    """R: a Director with manage scope over the course's responsible program. None while the
    course is pending assignment (AC-06.5)."""
    program = section.responsible_program
    return program is not None and covers(principal, program, "director", "manage")


@rule("assessment.submit")
def _assessment_submit(principal: Principal, resource: Any) -> bool:
    """Submit: the unit's instructors, or the user it was reassigned to (S). Administrators
    and Directors do not submit others' work (AC-27.2)."""
    return isinstance(resource, SectionResource) and principal.user_id in resource.writers


@rule("assessment.return")
def _assessment_return(principal: Principal, resource: Any) -> bool:
    """Return for revision (AC-27.2): a Director of the responsible program (R), or an
    Administrator in the BR-R15 fallback, when no Director other than the submitter can act
    (D-131). Nobody while the course is pending assignment."""
    if not isinstance(resource, AssessmentResource):
        return False
    if resource.section.responsible_program is None:
        return False
    if _responsible_director(principal, resource.section):
        return True
    return principal.is_administrator and not resource.other_directors


@rule("assessment.finalize")
def _assessment_finalize(principal: Principal, resource: Any) -> bool:
    """Finalize (BR-R15; AC-27.3, AC-27.8): a Director of the responsible program who did not
    submit it; an Administrator only when no such Director can act. Nobody while the course
    is pending assignment (AC-06.5)."""
    if not isinstance(resource, AssessmentResource):
        return False
    if resource.section.responsible_program is None:
        return False
    if principal.user_id == resource.submitted_by:
        return False
    if _responsible_director(principal, resource.section):
        return True
    return principal.is_administrator and not resource.other_directors


@rule("assessment.reopen")
def _assessment_reopen(principal: Principal, resource: Any) -> bool:
    """Reopen a finalized assessment: a Director of the responsible program, or an
    Administrator, who may also reopen one whose course has returned to pending (AC-27.4,
    AC-06.5)."""
    if not isinstance(resource, SectionResource):
        return False
    return principal.is_administrator or _responsible_director(principal, resource)


@rule("assessment.reassign")
def _assessment_reassign(principal: Principal, resource: Any) -> bool:
    """Reassign: Administrator (I), or a Director with manage scope over a program whose
    curriculum includes the course (P; AC-27.6)."""
    if not isinstance(resource, SectionResource):
        return False
    return principal.is_administrator or any(
        covers(principal, p, "director", "manage") for p in resource.curriculum_programs
    )


@rule("workflow.tasks")
def _workflow_tasks(principal: Principal, _resource: Any) -> bool:
    """Every signed-in user has a task list; it holds only their own actions (AC-27.7)."""
    return True


@rule("report.program.finalize")
def _report_program_finalize(principal: Principal, resource: Any) -> bool:
    """Finalize a program report: a Director with manage scope over the program (P).
    Administrators read program reports but do not finalize them (architecture §7)."""
    return isinstance(resource, ProgramPosition) and covers(principal, resource, "director")


@rule("assessment.finalize.request")
def _assessment_finalize_request(principal: Principal, resource: Any) -> bool:
    """Ask to finalize: anyone who may read the section. The view then refuses a course
    pending assignment with the reason, for every user (AC-06.5), and applies
    `assessment.finalize` with an explanation (UI design §8.2). A section the caller may not
    read is refused like any other (AC-03.1)."""
    return _section_read(principal, resource) or _section_evidence_view(principal, resource)


@rule("assessment.queue")
def _assessment_queue(principal: Principal, _resource: Any) -> bool:
    """The review queue: every signed-in user may ask; it lists only assessments the caller
    may return or finalize, and an Administrator's fallback cases."""
    return True


# --- Findings and export (US-32, US-33; architecture §7; I-9) --------------------------------


@rule("finding.section.write")
def _finding_section_write(principal: Principal, resource: Any) -> bool:
    """Findings on a section's CLO results: the section's instructors, or the user its
    assessment was reassigned to (S; AC-32.1)."""
    return isinstance(resource, SectionResource) and principal.user_id in resource.readers


@rule("finding.course.write")
def _finding_course_write(principal: Principal, resource: Any) -> bool:
    """Findings on a course's or a CLO's results: a Director with manage scope over a program
    whose curriculum includes the course, or over its responsible program (P; AC-32.1).
    Administrators read findings but do not write them."""
    if not isinstance(resource, CourseResource):
        return False
    programs = list(resource.curriculum_programs)
    if resource.responsible_program is not None:
        programs.append(resource.responsible_program)
    return any(covers(principal, p, "director", "manage") for p in programs)


@rule("finding.program.write")
def _finding_program_write(principal: Principal, resource: Any) -> bool:
    """Findings on a program's or a PLO's results, live or finalized (the period): a Director
    with manage scope over the program (P; AC-32.1)."""
    return isinstance(resource, ProgramPosition) and covers(
        principal, resource, "director", "manage"
    )


@rule("report.program.export")
def _report_program_export(principal: Principal, resource: Any) -> bool:
    """The general export (US-33): whoever may read the program report, with their own
    visibility applied (architecture §7; AC-31.4). Instructors: none."""
    return isinstance(resource, ProgramPosition) and _program_reader(principal, resource)
