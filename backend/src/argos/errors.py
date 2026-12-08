"""Errors raised by services and mapped to problem details by the API (ADR-011)."""

from __future__ import annotations


class ServiceError(Exception):
    status = 400

    def __init__(self, detail: str, *, code: str | None = None) -> None:
        super().__init__(detail)
        self.detail = detail
        self.code = code
        """A stable machine-readable reason, for the client to choose a dialog."""


class NotFound(ServiceError):
    """The resource does not exist. The API answers 403 or 404 as its policy requires."""

    status = 404


class Invalid(ServiceError):
    """The request breaks a rule of the data (422)."""

    status = 422


class Duplicate(ServiceError):
    """A unique value is already taken (409)."""

    status = 409


class VersionConflict(ServiceError):
    """The resource changed since the client read it (If-Match; 412)."""

    status = 412

    def __init__(self, detail: str = "This record was changed by someone else. Reload it.") -> None:
        super().__init__(detail)


class PreconditionRequired(ServiceError):
    """An update was sent without If-Match (428)."""

    status = 428

    def __init__(self, detail: str = "Send the record's version in If-Match.") -> None:
        super().__init__(detail)


class Forbidden(ServiceError):
    """The policy refused part of a request that names several resources, such as a course
    included in a program outside the user's scope (403)."""

    status = 403


class Conflict(ServiceError):
    """The request needs a decision first, or conflicts with the record's state (409)."""

    status = 409
