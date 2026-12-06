"""Search the development database, the captured backend log and new temporary files for a
seeded value, after an end-to-end privacy case (plan §10.2a; AC-13.12, NFR-TST-002).

Usage (development stack only):
    python tools/privacy_search.py VALUE [--since EPOCH_SECONDS] [--log PATH]

The database is searched through a logical dump of every table, written to a temporary file
by this harness and removed afterwards (the backup container arrives in I-10, which repeats
the search against a real backup). Prints one line per hit and exits 1 when anything is
found, 0 otherwise. Synthetic data only.
"""

from __future__ import annotations

import json
import os
import sys
import tempfile

from sqlalchemy import create_engine, text

from argos.config import database_url


def _arg(name: str) -> str | None:
    return sys.argv[sys.argv.index(name) + 1] if name in sys.argv else None


def main() -> None:
    if os.environ.get("ARGOS_ENV") not in {"development", "test"}:
        sys.exit("refusing to run outside development or test")
    needle = sys.argv[1]
    since = float(_arg("--since") or 0)
    log = _arg("--log")
    hits: list[str] = []
    engine = create_engine(database_url("app"))
    with (
        engine.connect() as conn,
        tempfile.NamedTemporaryFile("w+", suffix=".dump", delete=False, encoding="utf-8") as dump,
    ):
        for table, kind in conn.execute(text("SHOW FULL TABLES")).all():
            if kind != "BASE TABLE":
                continue
            for row in conn.execute(text(f"SELECT * FROM `{table}`")).all():  # noqa: S608
                dump.write(f"{table}\t{json.dumps([str(v) for v in row])}\n")
        path = dump.name
    engine.dispose()
    try:
        with open(path, encoding="utf-8") as f:
            hits += [f"database:{line.split(chr(9), 1)[0]}" for line in f if needle in line]
    finally:
        os.unlink(path)
    if log and os.path.exists(log):
        with open(log, encoding="utf-8", errors="replace") as f:
            hits += [f"log:{log}" for line in f if needle in line]
    for entry in os.scandir(tempfile.gettempdir()):
        try:
            if entry.is_file(follow_symlinks=False) and entry.stat().st_mtime >= since:
                with open(entry.path, "rb") as f:
                    if needle.encode() in f.read(10_000_000):
                        hits.append(f"temp:{entry.path}")
        except OSError:
            continue
    for hit in hits:
        print(hit)
    print(f"searched database, {'log' if log and os.path.exists(log) else 'no log'}, temp files")
    sys.exit(1 if hits else 0)


if __name__ == "__main__":
    main()
