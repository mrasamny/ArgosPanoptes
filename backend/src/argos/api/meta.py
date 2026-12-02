"""The OpenAPI document, published to authenticated users only (architecture §16)."""

from __future__ import annotations

from typing import Any

from flask import current_app
from flask_smorest import Blueprint

from argos.api.security import requires

blp = Blueprint("meta", __name__, url_prefix="/api/v1", description="API description")


@blp.route("/openapi.json", methods=["GET"])
@requires("api.describe")
def openapi() -> dict[str, Any]:
    """The OpenAPI 3.1 document of this API."""
    return current_app.extensions["argos_api"].spec.to_dict()  # type: ignore[no-any-return]
