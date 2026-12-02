"""Health check (architecture §17.4)."""

from __future__ import annotations

from typing import Any

from flask import current_app
from flask_smorest import Blueprint

from argos.api.schemas import HealthResponse
from argos.api.security import public
from argos.ops.startup import health as check

blp = Blueprint("health", __name__, url_prefix="/api/v1", description="Health")


@blp.route("/health", methods=["GET"])
@blp.response(200, HealthResponse)
@public
def health() -> dict[str, Any]:
    """Liveness and database reachability. Reveals no data."""
    result = check(current_app.config["ARGOS_ENGINE"])
    return {"status": "ok" if result["purge_guard"] == "ok" else "alert", **result}
