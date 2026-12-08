"""The built single-page application, served by the application container (architecture
§17.1: "gunicorn and Flask, also serving the built single-page app"). In development Vite
serves it instead. Every client route answers with `index.html`; `/api/` never falls through
to it."""

from __future__ import annotations

from pathlib import Path

from flask import Flask, Response, abort, send_from_directory


def install(app: Flask, root: Path) -> None:
    index = root / "index.html"
    if not index.is_file():
        raise RuntimeError(f"ARGOS_SPA_DIR has no index.html: {root}")

    @app.get("/", defaults={"path": ""})
    @app.get("/<path:path>")
    def _spa(path: str) -> Response:
        if path.startswith("api/"):
            abort(404)
        candidate = (root / path).resolve()
        if path and candidate.is_file() and candidate.is_relative_to(root.resolve()):
            response = send_from_directory(root, path)
            if path.startswith("assets/"):
                # Vite names assets by content hash.
                response.headers["Cache-Control"] = "public, max-age=31536000, immutable"
            return response
        response = send_from_directory(root, "index.html")
        response.headers["Cache-Control"] = "no-cache"
        return response
