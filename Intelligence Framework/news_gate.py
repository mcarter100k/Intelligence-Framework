"""
news_gate.py
────────────
The calendar's coverage rule, shared by the calendar fetch and the gold
week-ahead plan.

Until 2026-12-10 this module was the GBP/AUD and GBP/JPY pre-news
stand-down gate (docs/specs/news_gate_spec.md, team approved 2026-07-29):
check_news_gate, gate_reason and the US-events context line for the GBP
brief. Their only callers were removed with the GBP framework (owner
ruling, validation_log 2026-12-10), so they were removed too; dead code is
deleted, not allowlisted. What remains is covered_through: the feed is
ForexFactory's Sun–Sat week (US Eastern), so a calendar covers through
23:59 ET on the Saturday of its newest event's week — a last-week file is
stale on Monday even though its newest event is under 7 days old
(docs/specs/decision_logic_spec.md D5).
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
