"""The Flask application factory: the only place HTTP is handled (architecture §5.1)."""

from __future__ import annotations

from flask import Flask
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
    org,
    reference,
    reports,
    sections,
    security,
    terms,
    users,
    workflow,
)
from argos.api import logging as api_logging
from argos.config import Settings, load_settings
from argos.db import make_engine
from argos.ops import startup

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
    api_logging.install(app)
    security.install(app)
    api = Api(app)
    for blueprint in BLUEPRINTS:
        api.register_blueprint(blueprint)
    app.extensions["argos_api"] = api
    errors.register(app)  # after Api, so problem details replace its default errors
    security.check_declarations(app)
    if run_startup:
        startup.run(app.config["ARGOS_ENGINE"], settings.idle_timeout)
    return app
