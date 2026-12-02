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

from argos.access.model import Principal, SectionResource
from argos.access.scope import covers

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
    if principal.user_id in resource.instructor_ids:
        return True
    program = resource.responsible_program
    return program is not None and covers(principal, program, "director", "manage")
