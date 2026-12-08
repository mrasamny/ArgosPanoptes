"""The Flask application factory: the only place HTTP is handled (architecture §5.1)."""

from __future__ import annotations

import os
from pathlib import Path

from flask import Flask, Response, request
from flask_smorest import Api
from sqlalchemy import Engine

from argos.api import (
    auth,
    curriculum,
    errors,
    evidence,
    findings,
    health,
    mapping,
    meta,
    operations,
    org,
    reference,
    reports,
    sections,
    security,
    spa,
    terms,
    users,
    workflow,
)
from argos.api import logging as api_logging
from argos.api.errors import problem
from argos.config import Settings, load_settings
from argos.db import make_engine
from argos.ops import protocol as ops_protocol
from argos.ops import startup

OPEN_WHILE_CLOSED = ("/api/v1/health",)
"""What answers while users are not admitted (the restore gate, architecture §9.1)."""

BLUEPRINTS = (
    health.blp,
    auth.blp,
    meta.blp,
    users.blp,
    org.blp,
    terms.blp,
    reference.blp,
    curriculum.blp,
    sections.blp,
    evidence.blp,
    mapping.blp,
    reports.blp,
    workflow.blp,
    findings.blp,
    operations.blp,
)

API_DESCRIPTION = (
    "Argos Program Assessment API. JSON over HTTPS, same-origin. Errors are RFC 9457 problem"
    " details. State-changing requests need the session's CSRF token in the X-CSRF-Token"
    " header. No endpoint accepts a file upload (ADR-003)."
)


def create_app(
    settings: Settings | None = None, engine: Engine | None = None, run_startup: bool = True
) -> Flask:
    settings = settings or load_settings()
    app = Flask("argos")
    app.config.update(
        ARGOS_SETTINGS=settings,
        ARGOS_ENGINE=engine or make_engine(settings.database_url),
        SECRET_KEY=settings.secret_key,
        MAX_CONTENT_LENGTH=2 * 1024 * 1024,
        JSON_SORT_KEYS=False,
        API_TITLE="Argos Program Assessment API",
        API_VERSION="v1",
        OPENAPI_VERSION="3.1.0",
        OPENAPI_URL_PREFIX=None,  # published only through the authenticated /openapi.json
        API_SPEC_OPTIONS={"info": {"description": API_DESCRIPTION}},
    )
    protocol = ops_protocol.from_settings(settings.ops)
    app.config["ARGOS_PROTOCOL"] = protocol
    app.config["ARGOS_GATE"] = startup.Gate(True)
    api_logging.install(app)

    @app.before_request
    def _gate() -> Response | None:
        # Fail closed: until replay has checked the ledger, no user is admitted (AC-35.2).
        gate = app.config["ARGOS_GATE"]
        if gate.open or request.path in OPEN_WHILE_CLOSED:
            return None
        return problem(503, startup.CLOSED_MESSAGE)

    security.install(app)
    api = Api(app)
    for blueprint in BLUEPRINTS:
        api.register_blueprint(blueprint)
    app.extensions["argos_api"] = api
    errors.register(app)  # after Api, so problem details replace its default errors
    security.check_declarations(app)
    spa_dir = os.environ.get("ARGOS_SPA_DIR", "")
    if spa_dir:
        spa.install(app, Path(spa_dir))
    if run_startup:
        app.config["ARGOS_GATE"] = startup.run(
            app.config["ARGOS_ENGINE"], settings.idle_timeout, protocol
        )
        # gunicorn runs the factory once, before forking (--preload): no pooled connection
        # may be shared with the workers.
        app.config["ARGOS_ENGINE"].dispose()
    return app
