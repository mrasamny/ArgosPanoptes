"""Sections API (architecture §16: /sections; US-11, AC-01.2, AC-11.1 – AC-11.7).

Lists hold only what the caller may read, decided per section by the policy
(architecture §13: queries are filtered in the same place). Operations on one section or
group resolve its position from the path before the body is parsed.
"""

from __future__ import annotations

from typing import Any

from flask import g
from flask_smorest import Blueprint
from marshmallow import Schema, fields, validate
from sqlalchemy import text

from argos.access import positions
from argos.access.policy import authorize
from argos.api.common import IF_MATCH_PARAM, Created, actor, engine, if_match, request_id
from argos.api.security import requires
from argos.errors import Forbidden, Invalid
from argos.identity import admin as identity_admin
from argos.identity.clock import utcnow
from argos.sections import service as sections

blp = Blueprint("sections", __name__, url_prefix="/api/v1", description="Sections and instructors")


def _section(section_id: int, **_: Any) -> Any:
    with engine().connect() as conn:
        return sections.position(conn, section_id)


def _group(group_id: int, **_: Any) -> Any:
    with engine().connect() as conn:
        return sections.group_position(conn, group_id)


def _course(course_id: int, **_: Any) -> Any:
    with engine().connect() as conn:
        return positions.course(conn, course_id)


def _ctx() -> sections.Context:
    return sections.Context(actor(), request_id())


def _may(action: str, resource: Any) -> bool:
    return resource is not None and bool(authorize(g.principal, action, resource))


def _may_manage_course(course_id: int) -> bool:
    with engine().connect() as conn:
        return _may("section.create", positions.course(conn, course_id))


# --- Schemas ------------------------------------------------------------------------------


class TermArgs(Schema):
    term = fields.Integer(required=True, metadata={"description": "Term or session id"})


class Person(Schema):
    id = fields.Integer(required=True)
    display_name = fields.String(required=True)
    username = fields.String(required=True)


class SectionSchema(Schema):
    id = fields.Integer(required=True)
    course_id = fields.Integer(required=True)
    subject = fields.String(required=True)
    course_number = fields.String(required=True)
    course_title = fields.String(required=True)
    pending_assignment = fields.Boolean(required=True)
    term_id = fields.Integer(required=True)
    term_code = fields.String(required=True)
    section_number = fields.String(required=True, metadata={"description": 'Text: "01" stays "01"'})
    crn = fields.String(allow_none=True, required=True)
    canvas_section_id = fields.String(allow_none=True, required=True)
    section_group_id = fields.Integer(allow_none=True, required=True)
    group_label = fields.String(allow_none=True, required=True)
    reporting_unit_id = fields.Integer(required=True)
    status = fields.String(required=True)
    status_reason = fields.String(allow_none=True, required=True)
    instructors = fields.List(fields.Nested(Person), required=True)
    version = fields.Integer(required=True)
    can_manage = fields.Boolean(required=True)
    can_view_evidence = fields.Boolean(
        required=True, metadata={"description": "The caller may open the section's workspace"}
    )


class SectionCreate(Schema):
    term_id = fields.Integer(required=True)
    section_number = fields.String(required=True, validate=validate.Length(min=1, max=10))
    crn = fields.String(load_default=None, allow_none=True, validate=validate.Length(max=10))
    canvas_section_id = fields.String(
        load_default=None, allow_none=True, validate=validate.Length(max=40)
    )
    instructor_ids = fields.List(
        fields.Integer(), load_default=list, validate=validate.Length(max=10)
    )


class SectionUpdate(Schema):
    section_number = fields.String(validate=validate.Length(min=1, max=10))
    crn = fields.String(allow_none=True, validate=validate.Length(max=10))
    canvas_section_id = fields.String(allow_none=True, validate=validate.Length(max=40))


class InstructorInput(Schema):
    user_id = fields.Integer(required=True)


class RequiredInput(Schema):
    required = fields.Boolean(required=True)
    reason = fields.String(
        load_default=None,
        allow_none=True,
        validate=validate.Length(max=2000),
        metadata={
            "description": "Required when marking not required; do not include student information"
        },
    )


class StatusSchema(Schema):
    status = fields.String(required=True)


class BoundClo(Schema):
    clo_id = fields.Integer(required=True)
    version_id = fields.Integer(required=True)
    version_no = fields.Integer(required=True)
    code = fields.String(required=True)
    description = fields.String(required=True)
    effective_from_code = fields.String(required=True)


class BoundMapping(Schema):
    clo_id = fields.Integer(required=True)
    plo_id = fields.Integer(required=True)
    program_code = fields.String(required=True)
    plo_code = fields.String(required=True)
    version_no = fields.Integer(required=True)
    confirmation = fields.String(required=True)


class BoundVersions(Schema):
    clos = fields.List(fields.Nested(BoundClo), required=True)
    mappings = fields.List(fields.Nested(BoundMapping), required=True)


class GroupMember(Schema):
    id = fields.Integer(required=True)
    section_number = fields.String(required=True)


class GroupSchema(Schema):
    id = fields.Integer(required=True)
    course_id = fields.Integer(required=True)
    subject = fields.String(required=True)
    course_number = fields.String(required=True)
    term_id = fields.Integer(required=True)
    label = fields.String(required=True)
    canvas_course_id = fields.String(allow_none=True, required=True)
    reporting_unit_id = fields.Integer(required=True)
    status = fields.String(required=True)
    status_reason = fields.String(allow_none=True, required=True)
    sections = fields.List(fields.Nested(GroupMember), required=True)
    can_manage = fields.Boolean(required=True)


class GroupCreate(Schema):
    label = fields.String(required=True, validate=validate.Length(min=1, max=100))
    canvas_course_id = fields.String(
        load_default=None, allow_none=True, validate=validate.Length(max=40)
    )
    section_ids = fields.List(
        fields.Integer(), required=True, validate=validate.Length(min=2, max=50)
    )


class ProgressItem(Schema):
    reporting_unit_id = fields.Integer(required=True)
    unit_kind = fields.String(required=True)
    course_id = fields.Integer(required=True)
    subject = fields.String(required=True)
    course_number = fields.String(required=True)
    pending_assignment = fields.Boolean(required=True)
    label = fields.String(required=True)
    section_id = fields.Integer(allow_none=True, required=True)
    section_group_id = fields.Integer(allow_none=True, required=True)
    status = fields.String(required=True)
    full_detail = fields.Boolean(
        dump_default=False,
        metadata={
            "description": "The caller sees the section in full detail (a Director of the"
            " course's responsible program, an Administrator or its instructor; BR-R09)"
        },
    )


class SectionImportRow(Schema):
    subject = fields.String(load_default="", validate=validate.Length(max=40))
    number = fields.String(load_default="", validate=validate.Length(max=40))
    term = fields.String(load_default="", validate=validate.Length(max=40))
    section_number = fields.String(load_default="", validate=validate.Length(max=40))
    crn = fields.String(load_default=None, allow_none=True, validate=validate.Length(max=40))
    canvas_section_id = fields.String(
        load_default=None, allow_none=True, validate=validate.Length(max=80)
    )
    instructors = fields.List(
        fields.String(validate=validate.Length(max=100)),
        load_default=list,
        validate=validate.Length(max=10),
    )


class SectionImportInput(Schema):
    rows = fields.List(
        fields.Nested(SectionImportRow), required=True, validate=validate.Length(min=1, max=1000)
    )


class SectionImportRowResult(Schema):
    row = fields.Integer(required=True)
    created = fields.Boolean(required=True)
    section_id = fields.Integer(allow_none=True, required=True)
    reason = fields.String(allow_none=True, required=True)


class SectionImportResult(Schema):
    created = fields.Integer(required=True)
    rejected = fields.Integer(required=True)
    results = fields.List(fields.Nested(SectionImportRowResult), required=True)


class SearchArgs(Schema):
    q = fields.String(required=True, validate=validate.Length(min=2, max=100))


class InstructorCreate(Schema):
    display_name = fields.String(required=True, validate=validate.Length(min=1, max=200))
    username = fields.String(required=True, validate=validate.Length(min=1, max=100))
    email = fields.String(load_default=None, allow_none=True, validate=validate.Length(max=254))
    section_ids = fields.List(
        fields.Integer(), required=True, validate=validate.Length(min=1, max=20)
    )


class InstructorCreated(Schema):
    id = fields.Integer(required=True)
    username = fields.String(required=True)
    one_time_password = fields.String(required=True, metadata={"description": "Shown once"})


# --- Sections -----------------------------------------------------------------------------


def _rights(position: Any) -> dict[str, bool]:
    return {
        "can_manage": _may("section.manage", position),
        "can_view_evidence": _may("section.evidence.view", position),
    }


def _with_rights(conn: Any, item: dict[str, Any]) -> dict[str, Any]:
    return {**item, **_rights(sections.position(conn, item["id"]))}


@blp.route("/sections", methods=["GET"])
@blp.arguments(TermArgs, location="query")
@blp.response(200, SectionSchema(many=True))
@requires("section.list")
def list_sections(args: dict[str, Any]) -> list[dict[str, Any]]:
    """The term's sections the caller may read (AC-03.1): all for Administrators, those of
    courses in the curricula of programs in scope for Directors and stakeholders, and an
    instructor's own."""
    out = []
    with engine().connect() as conn:
        for item in sections.list_sections(conn, args["term"]):
            position = sections.position(conn, item["id"])
            if _may("section.read", position):
                out.append({**item, **_rights(position)})
    return out


@blp.route("/courses/<int:course_id>/sections", methods=["POST"])
@blp.arguments(SectionCreate)
@blp.response(201, SectionSchema)
@requires("section.create", load=_course)
def create_section(body: dict[str, Any], course_id: int) -> dict[str, Any]:
    """AC-11.1, AC-11.7: a section of the course with its instructors."""
    with engine().begin() as conn:
        section_id = sections.create_section(conn, _ctx(), course_id=course_id, **body)
        return _with_rights(conn, sections.get_section(conn, section_id))


@blp.route("/sections/<int:section_id>", methods=["GET"])
@blp.response(200, SectionSchema)
@requires("section.read", load=_section)
def get_section(section_id: int) -> dict[str, Any]:
    with engine().connect() as conn:
        return _with_rights(conn, sections.get_section(conn, section_id))


@blp.route("/sections/<int:section_id>", methods=["PATCH"])
@blp.arguments(SectionUpdate)
@blp.response(200, SectionSchema)
@blp.doc(parameters=[IF_MATCH_PARAM])
@requires("section.manage", load=_section)
def update_section(body: dict[str, Any], section_id: int) -> dict[str, Any]:
    """Section number, CRN or Canvas ID (AC-11.7), audited."""
    with engine().begin() as conn:
        sections.update_section(conn, _ctx(), section_id, if_match(), body)
        return _with_rights(conn, sections.get_section(conn, section_id))


@blp.route("/sections/<int:section_id>/instructors", methods=["POST"])
@blp.arguments(InstructorInput)
@blp.response(200, SectionSchema)
@requires("section.manage", load=_section)
def assign_instructor(body: dict[str, Any], section_id: int) -> dict[str, Any]:
    """Assign an existing account; it gains access to this section only (AC-11.7)."""
    with engine().begin() as conn:
        sections.assign_instructor(conn, _ctx(), section_id, body["user_id"])
        return _with_rights(conn, sections.get_section(conn, section_id))


@blp.route("/sections/<int:section_id>/instructors/<int:user_id>", methods=["DELETE"])
@blp.response(200, SectionSchema)
@requires("section.manage", load=_section)
def remove_instructor(section_id: int, user_id: int) -> dict[str, Any]:
    with engine().begin() as conn:
        sections.remove_instructor(conn, _ctx(), section_id, user_id)
        return _with_rights(conn, sections.get_section(conn, section_id))


@blp.route("/sections/<int:section_id>/required", methods=["POST"])
@blp.arguments(RequiredInput)
@blp.response(200, StatusSchema)
@requires("section.manage", load=_section)
def set_section_required(body: dict[str, Any], section_id: int) -> dict[str, str]:
    """Mark the section's assessment not required (with a reason), or required again
    (AC-11.4)."""
    with engine().begin() as conn:
        unit = sections.reporting_unit_of(conn, section_id=section_id)
        return {
            "status": sections.set_required(
                conn,
                _ctx(),
                reporting_unit_id=unit,
                required=body["required"],
                reason=body["reason"],
            )
        }


@blp.route("/sections/<int:section_id>/versions", methods=["GET"])
@blp.response(200, BoundVersions)
@requires("section.read", load=_section)
def bound_versions(section_id: int) -> dict[str, Any]:
    """The CLO and CLO→PLO mapping versions in effect at the section's term (AC-11.6)."""
    with engine().connect() as conn:
        return sections.bound_versions(conn, section_id)


@blp.route("/sections/progress", methods=["GET"])
@blp.arguments(TermArgs, location="query")
@blp.response(200, ProgressItem(many=True))
@requires("section.list")
def progress(args: dict[str, Any]) -> list[dict[str, Any]]:
    """Every section and group of the term the caller may read, with its assessment status
    and whether its course is pending assignment (AC-11.5, AC-06.5)."""
    out = []
    with engine().connect() as conn:
        for item in sections.progress(conn, args["term"]):
            position = (
                sections.position(conn, item["section_id"])
                if item["section_id"] is not None
                else sections.group_position(conn, item["section_group_id"])
            )
            if _may("section.read", position):
                out.append({**item, "full_detail": _may("section.evidence.view", position)})
    return out


@blp.route("/sections/import", methods=["POST"])
@blp.arguments(SectionImportInput)
@blp.response(200, SectionImportResult)
@requires("section.import")
def import_sections(body: dict[str, Any]) -> dict[str, Any]:
    """Bulk section import (AC-11.2, AC-11.9): each valid row is created with its instructor
    assignments; each invalid row is reported with its reason. No account is created."""
    results = sections.import_sections(
        engine(), _ctx(), body["rows"], may_manage_course=_may_manage_course
    )
    created = sum(1 for r in results if r.created)
    return {
        "created": created,
        "rejected": len(results) - created,
        "results": [r.__dict__ for r in results],
    }


# --- Groups -------------------------------------------------------------------------------


@blp.route("/section-groups", methods=["GET"])
@blp.arguments(TermArgs, location="query")
@blp.response(200, GroupSchema(many=True))
@requires("section.list")
def list_groups(args: dict[str, Any]) -> list[dict[str, Any]]:
    out = []
    with engine().connect() as conn:
        for item in sections.list_groups(conn, args["term"]):
            position = sections.group_position(conn, item["id"])
            if _may("section.read", position):
                out.append({**item, **_rights(position)})
    return out


@blp.route("/section-groups", methods=["POST"])
@blp.arguments(GroupCreate)
@blp.response(201, Created)
@requires("section.group.create")
def create_group(body: dict[str, Any]) -> dict[str, int]:
    """AC-11.3: group sections of one course and term from a combined Canvas shell."""
    with engine().begin() as conn:
        for section_id in body["section_ids"]:
            if not _may("section.manage", sections.position(conn, section_id)):
                raise Forbidden("You can group only sections you manage.")
        return {"id": sections.create_group(conn, _ctx(), **body)}


@blp.route("/section-groups/<int:group_id>/required", methods=["POST"])
@blp.arguments(RequiredInput)
@blp.response(200, StatusSchema)
@requires("section.manage", load=_group)
def set_group_required(body: dict[str, Any], group_id: int) -> dict[str, str]:
    with engine().begin() as conn:
        unit = sections.reporting_unit_of(conn, group_id=group_id)
        return {
            "status": sections.set_required(
                conn,
                _ctx(),
                reporting_unit_id=unit,
                required=body["required"],
                reason=body["reason"],
            )
        }


# --- Instructor accounts (AC-01.2; UI design §10.1) -------------------------------------------


@blp.route("/instructors", methods=["GET"])
@blp.arguments(SearchArgs, location="query")
@blp.response(200, Person(many=True))
@requires("instructor.search")
def search_instructors(args: dict[str, Any]) -> list[dict[str, Any]]:
    """Active accounts whose name or username contains the text, for assigning to a
    section: name and username only, at most 20."""
    pattern = "%" + args["q"].replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_") + "%"
    with engine().connect() as conn:
        rows = conn.execute(
            text(
                "SELECT id, display_name, username FROM user_account WHERE status = 'active'"
                " AND (display_name LIKE :p OR username LIKE :p) ORDER BY display_name LIMIT 20"
            ),
            {"p": pattern},
        ).all()
    return [dict(r._mapping) for r in rows]


@blp.route("/instructors", methods=["POST"])
@blp.arguments(InstructorCreate)
@blp.response(201, InstructorCreated)
@requires("instructor.create")
def create_instructor(body: dict[str, Any]) -> dict[str, Any]:
    """AC-01.2: the reduced form. An instructor account is created with a one-time password
    (shown once; changed at first sign-in) and assigned to sections the caller manages. It
    has no role: its only access is to those sections. Both actions are audited."""
    section_ids = body["section_ids"]
    if len(set(section_ids)) != len(section_ids):
        raise Invalid("A section is listed more than once.")
    with engine().begin() as conn:
        for section_id in section_ids:
            if not _may("section.manage", sections.position(conn, section_id)):
                raise Forbidden("You can assign an instructor only to sections you manage.")
        user_id, password = identity_admin.create_user(
            conn,
            identity_admin.Context(actor(), request_id(), utcnow()),
            username=body["username"],
            display_name=body["display_name"],
            email=body["email"],
        )
        for section_id in section_ids:
            sections.assign_instructor(conn, _ctx(), section_id, user_id)
    return {"id": user_id, "username": body["username"].strip(), "one_time_password": password}
