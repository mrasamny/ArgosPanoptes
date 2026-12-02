"""Request and response schemas (marshmallow; the OpenAPI document is generated from them)."""

from __future__ import annotations

from marshmallow import Schema, fields, validate


class LoginRequest(Schema):
    username = fields.String(required=True, validate=validate.Length(min=1, max=100))
    # The password is never logged or echoed; length is bounded to limit hashing cost.
    password = fields.String(
        required=True, load_only=True, validate=validate.Length(min=1, max=1024)
    )


class PasswordChangeRequest(Schema):
    current_password = fields.String(
        required=True, load_only=True, validate=validate.Length(min=1, max=1024)
    )
    new_password = fields.String(
        required=True, load_only=True, validate=validate.Length(min=1, max=1024)
    )


class UserSummary(Schema):
    id = fields.Integer(required=True)
    username = fields.String(required=True)
    display_name = fields.String(required=True)


class RoleGrantSchema(Schema):
    role = fields.String(required=True)
    access = fields.String(required=True)
    scope_type = fields.String(required=True)
    org_unit_id = fields.Integer(allow_none=True)
    program_id = fields.Integer(allow_none=True)


class SessionResponse(Schema):
    user = fields.Nested(UserSummary, required=True)
    auth_method = fields.String(required=True)
    mfa_satisfied = fields.Boolean(required=True)
    must_change_password = fields.Boolean(required=True)
    roles = fields.List(fields.Nested(RoleGrantSchema), required=True)
    is_instructor = fields.Boolean(required=True)
    navigation = fields.List(
        fields.String(), required=True, metadata={"description": "Header areas the user may open"}
    )
    csrf_token = fields.String(required=True)
    idle_timeout_seconds = fields.Integer(required=True)
    absolute_expires_at = fields.DateTime(required=True)
    idle_expires_at = fields.DateTime(
        required=True,
        metadata={"description": "When the session ends unless it is used again (server time)"},
    )


class HealthResponse(Schema):
    status = fields.String(required=True)
    database = fields.String(required=True)
    purge_guard = fields.String(required=True)
