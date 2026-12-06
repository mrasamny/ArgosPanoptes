"""Users, role assignments, identity links and per-user sign-in controls (architecture §16:
Administration; US-01; UI design §10.2). Administrator only."""

from __future__ import annotations

from typing import Any

from flask.typing import ResponseReturnValue
from flask_smorest import Blueprint
from marshmallow import Schema, fields, validate

from argos.access import assignments
from argos.api.common import (
    IF_MATCH_PARAM,
    PageArgs,
    actor,
    engine,
    if_match,
    page,
    request_id,
)
from argos.api.security import requires
from argos.identity import admin
from argos.identity.clock import utcnow

blp = Blueprint("users", __name__, url_prefix="/api/v1/users", description="Users and roles")


class RoleAssignmentSchema(Schema):
    id = fields.Integer(required=True)
    role = fields.String(required=True)
    access = fields.String(required=True)
    scope_type = fields.String(required=True)
    org_unit_id = fields.Integer(allow_none=True)
    program_id = fields.Integer(allow_none=True)
    scope_code = fields.String(allow_none=True)
    scope_name = fields.String(allow_none=True)
    granted_at = fields.DateTime(required=True)


class UserItem(Schema):
    id = fields.Integer(required=True)
    username = fields.String(required=True)
    display_name = fields.String(required=True)
    email = fields.String(allow_none=True)
    status = fields.String(required=True)
    local_login_enabled = fields.Boolean(required=True)
    oidc_login_enabled = fields.Boolean(required=True)
    is_break_glass = fields.Boolean(required=True)
    section_count = fields.Integer(
        required=True, metadata={"description": "Sections the user teaches (Instructor access)"}
    )
    roles = fields.List(fields.Nested(RoleAssignmentSchema), required=True)
    version = fields.Integer(required=True)


class UserPage(Schema):
    items = fields.List(fields.Nested(UserItem), required=True)
    total = fields.Integer(required=True)
    limit = fields.Integer(required=True)
    offset = fields.Integer(required=True)


class IdentitySchema(Schema):
    id = fields.Integer(required=True)
    issuer = fields.String(required=True)
    subject = fields.String(required=True)
    link_method = fields.String(required=True)
    linked_at = fields.DateTime(required=True)


class UserDetail(UserItem):
    identities = fields.List(fields.Nested(IdentitySchema), required=True)
    has_local_password = fields.Boolean(required=True)
    must_change_password = fields.Boolean(required=True)
    totp_enrolled = fields.Boolean(required=True)


class UserCreated(UserDetail):
    one_time_password = fields.String(
        required=True, metadata={"description": "Shown once; the user must change it"}
    )


class OneTimePassword(Schema):
    one_time_password = fields.String(required=True)


class UserListArgs(PageArgs):
    search = fields.String(load_default=None, validate=validate.Length(max=100))
    status = fields.String(load_default=None, validate=validate.OneOf(["active", "deactivated"]))


class UserCreate(Schema):
    username = fields.String(required=True, validate=validate.Length(min=1, max=100))
    display_name = fields.String(required=True, validate=validate.Length(min=1, max=200))
    email = fields.String(load_default=None, allow_none=True, validate=validate.Length(max=254))


class UserUpdate(Schema):
    username = fields.String(validate=validate.Length(min=1, max=100))
    display_name = fields.String(validate=validate.Length(min=1, max=200))
    email = fields.String(allow_none=True, validate=validate.Length(max=254))


class SignInMethodUpdate(Schema):
    method = fields.String(required=True, validate=validate.OneOf(["local", "oidc"]))
    enabled = fields.Boolean(required=True)


class SessionsEnded(Schema):
    sessions_ended = fields.Integer(required=True)


class RoleCreate(Schema):
    role = fields.String(required=True, validate=validate.OneOf(assignments.ROLES))
    access = fields.String(required=True, validate=validate.OneOf(assignments.ACCESS))
    scope_type = fields.String(required=True, validate=validate.OneOf(assignments.SCOPES))
    org_unit_id = fields.Integer(load_default=None, allow_none=True)
    program_id = fields.Integer(load_default=None, allow_none=True)


class IdentityCreate(Schema):
    issuer = fields.String(required=True, validate=validate.Length(min=1, max=255))
    subject = fields.String(required=True, validate=validate.Length(min=1, max=255))


def _ctx() -> admin.Context:
    return admin.Context(actor(), request_id(), utcnow())


def _item(conn: Any, row: admin.UserRow) -> dict[str, Any]:
    return {
        **row.__dict__,
        "version": row.row_version,
        "roles": assignments.list_for_user(conn, row.id),
    }


def _detail(user_id: int) -> dict[str, Any]:
    with engine().connect() as conn:
        row = admin.get_user(conn, user_id)
        return {
            **_item(conn, row),
            "identities": admin.identities(conn, user_id),
            **admin.credentials(conn, user_id),
        }


@blp.route("", methods=["GET"])
@blp.arguments(UserListArgs, location="query")
@blp.response(200, UserPage)
@requires("user.read")
def list_users(args: dict[str, Any]) -> dict[str, Any]:
    """Users, searchable by name, username or email (US-01)."""
    with engine().connect() as conn:
        rows, total = admin.list_users(
            conn,
            search=args["search"],
            status=args["status"],
            limit=args["limit"],
            offset=args["offset"],
        )
        items = [_item(conn, r) for r in rows]
    return page(items, total, args["limit"], args["offset"])


@blp.route("", methods=["POST"])
@blp.arguments(UserCreate)
@blp.response(201, UserCreated)
@requires("user.manage")
def create_user(body: dict[str, Any]) -> dict[str, Any]:
    """Create a staff account with a one-time password (AC-01.1; no self-registration,
    AC-01.5). The password is shown once and must be changed at first sign-in."""
    with engine().begin() as conn:
        user_id, password = admin.create_user(
            conn,
            _ctx(),
            username=body["username"],
            display_name=body["display_name"],
            email=body["email"],
        )
    return {**_detail(user_id), "one_time_password": password}


@blp.route("/<int:user_id>", methods=["GET"])
@blp.response(200, UserDetail)
@requires("user.read")
def get_user(user_id: int) -> dict[str, Any]:
    return _detail(user_id)


@blp.route("/<int:user_id>", methods=["PATCH"])
@blp.arguments(UserUpdate)
@blp.response(200, UserDetail)
@blp.doc(parameters=[IF_MATCH_PARAM])
@requires("user.manage")
def update_user(body: dict[str, Any], user_id: int) -> dict[str, Any]:
    """Change details; audited with previous and new values (AC-01.6)."""
    with engine().begin() as conn:
        admin.update_user(conn, _ctx(), user_id, if_match(), body)
    return _detail(user_id)


@blp.route("/<int:user_id>/deactivate", methods=["POST"])
@blp.response(200, SessionsEnded)
@blp.doc(parameters=[IF_MATCH_PARAM])
@requires("user.manage")
def deactivate(user_id: int) -> dict[str, int]:
    """Deactivate: every session ends and both sign-in methods are refused (AC-01.4)."""
    with engine().begin() as conn:
        ended = admin.set_status(conn, _ctx(), user_id, if_match(), active=False)
    return {"sessions_ended": ended}


@blp.route("/<int:user_id>/reactivate", methods=["POST"])
@blp.response(200, SessionsEnded)
@blp.doc(parameters=[IF_MATCH_PARAM])
@requires("user.manage")
def reactivate(user_id: int) -> dict[str, int]:
    with engine().begin() as conn:
        admin.set_status(conn, _ctx(), user_id, if_match(), active=True)
    return {"sessions_ended": 0}


@blp.route("/<int:user_id>/sign-in-methods", methods=["POST"])
@blp.arguments(SignInMethodUpdate)
@blp.response(200, SessionsEnded)
@blp.doc(parameters=[IF_MATCH_PARAM])
@requires("user.manage")
def set_sign_in_method(body: dict[str, Any], user_id: int) -> dict[str, int]:
    """Enable or disable local or OIDC sign-in for this user. Disabling ends only that
    method's sessions (AC-02.9, AC-02.10)."""
    with engine().begin() as conn:
        ended = admin.set_sign_in_method(
            conn, _ctx(), user_id, if_match(), body["method"], body["enabled"]
        )
    return {"sessions_ended": ended}


@blp.route("/<int:user_id>/password-reset", methods=["POST"])
@blp.response(200, OneTimePassword)
@requires("user.manage")
def reset_password(user_id: int) -> dict[str, str]:
    """Issue a one-time password; the user must set a new one at next sign-in (AC-02.6)."""
    with engine().begin() as conn:
        password = admin.reset_password(conn, _ctx(), user_id)
    return {"one_time_password": password}


@blp.route("/<int:user_id>/totp-reset", methods=["POST"])
@blp.response(204)
@requires("user.manage")
def reset_totp(user_id: int) -> ResponseReturnValue:
    """Remove the user's TOTP so they enrol again at next sign-in."""
    with engine().begin() as conn:
        admin.reset_totp(conn, _ctx(), user_id)
    return "", 204


@blp.route("/<int:user_id>/roles", methods=["POST"])
@blp.arguments(RoleCreate)
@blp.response(201, UserDetail)
@requires("user.manage")
def add_role(body: dict[str, Any], user_id: int) -> dict[str, Any]:
    """Assign a role over a scope (AC-01.1). It applies to the user's next request."""
    with engine().begin() as conn:
        assignments.add(
            conn, actor=actor(), request_id=request_id(), now=utcnow(), user_id=user_id, **body
        )
    return _detail(user_id)


@blp.route("/<int:user_id>/roles/<int:assignment_id>", methods=["DELETE"])
@blp.response(200, UserDetail)
@requires("user.manage")
def remove_role(user_id: int, assignment_id: int) -> dict[str, Any]:
    with engine().begin() as conn:
        assignments.remove(
            conn,
            actor=actor(),
            request_id=request_id(),
            user_id=user_id,
            assignment_id=assignment_id,
        )
    return _detail(user_id)


@blp.route("/<int:user_id>/identities", methods=["POST"])
@blp.arguments(IdentityCreate)
@blp.response(201, UserDetail)
@requires("user.manage")
def link_identity(body: dict[str, Any], user_id: int) -> dict[str, Any]:
    """Link an external identity (issuer and subject) to this user (AC-02.11)."""
    with engine().begin() as conn:
        admin.link_identity(conn, _ctx(), user_id, body["issuer"], body["subject"])
    return _detail(user_id)


@blp.route("/<int:user_id>/identities/<int:identity_id>", methods=["DELETE"])
@blp.response(200, UserDetail)
@requires("user.manage")
def unlink_identity(user_id: int, identity_id: int) -> dict[str, Any]:
    """Unlink an identity; it is denied afterwards (AC-02.11)."""
    with engine().begin() as conn:
        admin.unlink_identity(conn, _ctx(), user_id, identity_id)
    return _detail(user_id)
