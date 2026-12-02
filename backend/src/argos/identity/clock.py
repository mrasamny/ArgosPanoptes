"""UTC time as naive datetimes, matching DATETIME(6) columns stored in UTC (database design §3)."""

from __future__ import annotations

from datetime import UTC, datetime


def utcnow() -> datetime:
    return datetime.now(UTC).replace(tzinfo=None)
