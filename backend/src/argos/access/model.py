"""Who is asking, and where a resource sits in the organization (architecture §7, §13)."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Literal

Role = Literal["administrator", "director", "stakeholder"]
Access = Literal["manage", "read"]
ScopeType = Literal["institution", "org_unit", "program"]


@dataclass(frozen=True)
class RoleGrant:
    role: Role
    access: Access
    scope_type: ScopeType
    org_unit_id: int | None = None
    program_id: int | None = None


@dataclass(frozen=True)
class Principal:
    """An authenticated user for one request. Roles are read at access time (AC-03.5)."""

    user_id: int
    auth_method: Literal["local", "oidc"]
    mfa_satisfied: bool
    must_change_password: bool
    grants: tuple[RoleGrant, ...] = ()

    @property
    def mfa_pending(self) -> bool:
        """A local session of an Administrator that has not yet proved TOTP: it may only
        enrol or verify TOTP, read itself and sign out (AC-02.4)."""
        return (
            self.auth_method == "local"
            and not self.mfa_satisfied
            and self.has_role("administrator")
        )

    def has_role(self, role: Role) -> bool:
        return any(g.role == role for g in self.grants)

    @property
    def is_administrator(self) -> bool:
        """Administrator rights apply only to a session that satisfied MFA: TOTP for a local
        sign-in (AC-02.4), the amr/acr claim for OIDC (AC-02.12)."""
        return self.mfa_satisfied and self.has_role("administrator")


@dataclass(frozen=True)
class ProgramPosition:
    """A program and the organizational units above it (its department and college)."""

    program_id: int
    unit_ids: frozenset[int]


@dataclass(frozen=True)
class SectionResource:
    """A section's position, resolved at access time by the sections module."""

    section_id: int
    course_id: int
    instructor_ids: frozenset[int]
    responsible_program: ProgramPosition | None  # None: course pending assignment (AC-06.5)
    curriculum_programs: tuple[ProgramPosition, ...] = field(default_factory=tuple)
    assignee_id: int | None = None
    """The user the assessment was reassigned to (AC-27.6), or None."""

    @property
    def writers(self) -> frozenset[int]:
        """Who works on and submits the assessment (S): after a reassignment, the assignee
        alone ("the assessment then becomes theirs to submit"); otherwise the instructors."""
        return frozenset({self.assignee_id}) if self.assignee_id else self.instructor_ids

    @property
    def readers(self) -> frozenset[int]:
        """Who reads the assessment as its instructor: the instructors and the assignee."""
        return self.instructor_ids | ({self.assignee_id} if self.assignee_id else set())


@dataclass(frozen=True)
class CourseResource:
    """A course's position, resolved at access time (architecture §7 "P", "U" and "R").

    - `owning_units`: the course's owning unit and the college above it;
    - `unit_program_ids`: programs owned by the course's owning unit; a Director of one of
      them maintains the course's CLOs when the course is in that program's curriculum
      (US-08, AC-08.1; D-120);
    - `curriculum_programs`: programs whose curriculum currently includes the course;
    - `responsible_program`: None while the course is pending assignment (AC-06.5).
    """

    course_id: int
    owning_units: frozenset[int]
    unit_program_ids: frozenset[int]
    curriculum_programs: tuple[ProgramPosition, ...]
    responsible_program: ProgramPosition | None


@dataclass(frozen=True)
class CourseReportResource:
    """A course's report for a term (architecture §7, "Course reports" row): the course's
    position, and the instructors of its units in the term (S: their course's aggregates)."""

    course: CourseResource
    instructor_ids: frozenset[int]


@dataclass(frozen=True)
class AssessmentResource:
    """A unit's current assessment cycle, for the workflow rules (BR-R15; AC-27.3, AC-27.8).

    - `submitted_by`: who submitted the current cycle, if anyone;
    - `other_directors`: whether a Director with manage scope over the responsible program,
      other than the submitter, holds an active account and so can finalize. When none can
      (the role is vacant, or the only one submitted it), an Administrator finalizes.
    """

    section: SectionResource
    submitted_by: int | None
    other_directors: bool
