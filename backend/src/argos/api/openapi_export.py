"""Write the OpenAPI document for the frontend client generator (architecture §5.2).

Usage: python -m argos.api.openapi_export PATH
"""

from __future__ import annotations

import json
import sys
from datetime import timedelta

from sqlalchemy import create_engine

from argos.api import create_app
from argos.config import Settings


def build() -> dict[str, object]:
    settings = Settings(
        env="development",
        database_url="sqlite://",
        secret_key=b"x" * 32,
        throttle_key=b"y" * 32,
        secure_cookies=True,
        session_cookie_name="__Host-argos_session",
        idle_timeout=timedelta(minutes=30),
    )
    app = create_app(settings, engine=create_engine("sqlite://"), run_startup=False)
    return app.extensions["argos_api"].spec.to_dict()  # type: ignore[no-any-return]


def main() -> None:
    path = sys.argv[1] if len(sys.argv) > 1 else "openapi.json"
    with open(path, "w") as f:
        json.dump(build(), f, indent=2, sort_keys=True)
        f.write("\n")


if __name__ == "__main__":
    main()
