"""
news_gate.py
────────────
The calendar's coverage rule, used by the gold week-ahead plan
(scripts/week_ahead.py).

covered_through: the feed is ForexFactory's Sun–Sat week (US Eastern), so a
calendar covers through 23:59 ET on the Saturday of its newest event's
week — a last-week file is stale on Monday even though its newest event is
under 7 days old.
"""
from __future__ import annotations

from datetime import datetime, timezone, timedelta
from zoneinfo import ZoneInfo

_FEED_TZ = ZoneInfo("America/New_York")   # ForexFactory's week is Sun–Sat ET


def covered_through(newest_event_utc: datetime) -> datetime:
    """The end of the calendar's coverage, naive UTC: 23:59:59 US Eastern on
    the Saturday of the ForexFactory week holding its newest event."""
    et = newest_event_utc.replace(tzinfo=timezone.utc).astimezone(_FEED_TZ)
    sat = et.date() + timedelta(days=(5 - et.weekday()) % 7)
    end = datetime(sat.year, sat.month, sat.day, 23, 59, 59, tzinfo=_FEED_TZ)
    return end.astimezone(timezone.utc).replace(tzinfo=None)
