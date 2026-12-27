"""The date in India. A server's own clock is usually UTC, where it is still yesterday until 05:30 IST."""

from __future__ import annotations

import datetime

IST = datetime.timezone(datetime.timedelta(hours=5, minutes=30))


def today_ist(now: datetime.datetime | None = None) -> datetime.date:
    """Today's date in India, whatever zone the machine keeps (``now``: an aware time, for tests)."""
    return (now or datetime.datetime.now(datetime.timezone.utc)).astimezone(IST).date()
