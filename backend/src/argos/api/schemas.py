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


class TotpRequest(Schema):
    code = fields.String(required=True, load_only=True, validate=validate.Length(min=6, max=8))


class TotpEnrolment(Schema):
    secret = fields.String(required=True, metadata={"description": "Base32; shown once"})
    otpauth_uri = fields.String(required=True, metadata={"description": "For a QR code"})


class SignInMethods(Schema):
    local = fields.Boolean(
        required=True,
        metadata={"description": "False: only the break-glass Administrator signs in locally"},
    )
    oidc = fields.Boolean(required=True)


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
    totp_required = fields.String(
        required=True,
        allow_none=True,
        metadata={"description": "'enrol' or 'verify' until a local Administrator proves TOTP"},
    )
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
    users_admitted = fields.Boolean(required=True)
