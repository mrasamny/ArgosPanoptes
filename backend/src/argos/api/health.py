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
    """Liveness, database reachability, and whether users are admitted (the restore gate,
    architecture §9.1). Reveals no data."""
    result = check(current_app.config["ARGOS_ENGINE"])
    admitted = bool(current_app.config["ARGOS_GATE"].open)
    ok = result["purge_guard"] == "ok" and admitted
    return {"status": "ok" if ok else "alert", "users_admitted": admitted, **result}
