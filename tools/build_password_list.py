"""Rebuild backend/src/argos/identity/data/common_password_sha256_64.bin (AC-02.2).

Usage: python tools/build_password_list.py LIST.txt [LIST.txt ...]

Keeps passwords of 12 or more characters, lower-cases them, and writes the sorted,
de-duplicated 8-byte prefixes of their SHA-256. See the data directory's README for the
sources and their licence. No password ever leaves the machine.
"""

from __future__ import annotations

import hashlib
import sys
from pathlib import Path

OUT = Path(__file__).resolve().parents[1] / "backend/src/argos/identity/data"
MIN_LENGTH = 12


def main(paths: list[str]) -> None:
    prefixes: set[bytes] = set()
    for path in paths:
        with open(path, "rb") as f:
            for raw in f:
                password = raw.rstrip(b"\r\n").decode("utf-8", "ignore").lower()
                if len(password) >= MIN_LENGTH:
                    prefixes.add(hashlib.sha256(password.encode()).digest()[:8])
    (OUT / "common_password_sha256_64.bin").write_bytes(b"".join(sorted(prefixes)))
    print(f"{len(prefixes)} entries")


if __name__ == "__main__":
    main(sys.argv[1:])
