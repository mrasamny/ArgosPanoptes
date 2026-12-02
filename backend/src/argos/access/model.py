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

    def has_role(self, role: Role) -> bool:
        return any(g.role == role for g in self.grants)

    @property
    def is_administrator(self) -> bool:
        """Administrator rights apply only to a session that satisfied MFA (AC-02.4,
        AC-02.12). Until TOTP and the OIDC claim check arrive (I-2), no session does, so
        Administrator actions fail closed."""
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
