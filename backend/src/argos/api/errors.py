"""RFC 9457 problem details for every error (ADR-011). A 403 never discloses whether a
resource exists; error bodies never echo request bodies."""

from __future__ import annotations

from http import HTTPStatus
from typing import Any

from flask import Flask, Response, g, json
from werkzeug.exceptions import HTTPException

from argos.errors import ServiceError


def problem(status: int, detail: str | None = None, **extra: Any) -> Response:
    body: dict[str, Any] = {
        "type": "about:blank",
        "title": HTTPStatus(status).phrase,
        "status": status,
    }
    if detail:
        body["detail"] = detail
    request_id = getattr(g, "request_id", None)
    if request_id:
        body["instance"] = f"urn:argos:request:{request_id}"
    body.update(extra)
    return Response(json.dumps(body), status=status, mimetype="application/problem+json")


class ApiError(Exception):
    def __init__(self, status: int, detail: str | None = None, **extra: Any) -> None:
        super().__init__(detail)
        self.status = status
        self.detail = detail
        self.extra = extra


def register(app: Flask) -> None:
    @app.errorhandler(ApiError)
    def _api_error(err: ApiError) -> Response:
        return problem(err.status, err.detail, **err.extra)

    @app.errorhandler(ServiceError)
    def _service_error(err: ServiceError) -> Response:
        return problem(err.status, err.detail)

    @app.errorhandler(HTTPException)
    def _http_error(err: HTTPException) -> Response:
        status = err.code or 500
        extra: dict[str, Any] = {}
        data = getattr(err, "data", None)  # flask-smorest validation errors (422)
        if isinstance(data, dict) and "messages" in data:
            extra["errors"] = data["messages"]
        detail = None if status >= 500 else err.description
        return problem(status, detail, **extra)

    @app.errorhandler(Exception)
    def _unexpected(err: Exception) -> Response:
        app.logger.exception(
            "unhandled error", extra={"request_id": getattr(g, "request_id", None)}
        )
        return problem(500, "An unexpected error occurred. It has been logged.")
