"""
news.py — the news desk: the latest US release figures and what is due.

Facts only (rule id NEWS_FACTS_v1): this desk never gives a lean. R57 found
no direction carry-on after releases, and a month holds only a handful of
them, so a rule could not be graded in useful time
(docs/specs/information_desks_design.md §4).

It reads two files other jobs write, and changes neither: the calendar
(calendar_fetch.py, Sundays) and the release record (release_actuals.py).
Both keep times as UTC without a zone, "YYYY-MM-DD HH:MM".

A release record that is empty and one that does not exist are said in
different words (AGENTS.md rule 9).
"""
from datetime import datetime, timedelta, timezone
from typing import Dict, List, Optional
import csv
import os

import display_time
import market_basics
from desks.report import OK, PT, STALE, DeskReport, is_stale, no_data, pt_date

DESK = "news"
RULE_ID = "NEWS_FACTS_v1"
SOURCE = "release_actuals_log.csv and calendar.csv"
CALENDAR = "calendar.csv"
RELEASES = "release_actuals_log.csv"
STALE_DAYS = 7
BRIEFING = (3, 45)          # PT


def read_csv(path: str) -> List[Dict[str, str]]:
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def read_calendar(path: str = CALENDAR):
    """(rows, "") or (None, a sentence saying why it could not be read)."""
    if not os.path.exists(path):
        return None, "the calendar file was not found"
    try:
        return read_csv(path), ""
    except (OSError, ValueError, csv.Error) as e:
        return None, f"the calendar file could not be read: {type(e).__name__}"


def fetch(now: datetime) -> Dict:
    calendar, problem = read_calendar()
    releases = read_csv(RELEASES) if os.path.exists(RELEASES) else None
    return {"calendar": calendar, "calendar_problem": problem, "releases": releases}


def when(text: str) -> Optional[datetime]:
    """A file's UTC time as an aware datetime, or None when it is not one."""
    try:
        return datetime.strptime((text or "").strip(), "%Y-%m-%d %H:%M").replace(tzinfo=timezone.utc)
    except ValueError:
        return None


def next_briefing(now: datetime) -> datetime:
    """3:45 AM PT on the next trading day after today."""
    day = pt_date(now) + timedelta(days=1)
    while not market_basics.is_trading_day(day):
        day += timedelta(days=1)
    return datetime(day.year, day.month, day.day, *BRIEFING, tzinfo=PT)


def events(calendar: List[Dict[str, str]]) -> List[tuple]:
    """(time, row) for every calendar row whose time can be read, in time order."""
    timed = [(when(row.get("time", "")), row) for row in calendar]
    return sorted(((t, row) for t, row in timed if t is not None), key=lambda p: p[0])


def _latest(releases: Optional[List[Dict[str, str]]]):
    """(sentence, date of the release or "")."""
    if releases is None:
        return "The release record does not exist yet, so no figures can be shown.", ""
    got = [(when(r.get("release_time_utc", "")), r) for r in releases if r.get("status") == "GOT IT"]
    got = [(t, r) for t, r in got if t is not None]
    if not got:
        return "No release figures are recorded yet.", ""
    newest = max(t for t, _ in got)
    parts = []
    for t, r in got:
        if t != newest:
            continue
        forecast = (r.get("forecast") or "").strip()
        surprise = (r.get("surprise") or "").strip()
        against = f" against a forecast of {forecast}" if forecast else " with no forecast"
        diff = f" (surprise {surprise})" if surprise else ""
        parts.append(f"{r.get('event', '').strip()} {r.get('actual', '').strip()}{against}{diff}")
    return (f"Latest release figures, from {display_time.to_display(newest, 'day_date')}: "
            + "; ".join(parts) + ".", pt_date(newest).isoformat())


def _due(timed: List[tuple], now: datetime) -> str:
    until = next_briefing(now)
    due = [(t, row) for t, row in timed if now < t <= until]
    if not due:
        return "No high-impact US release is due before the next briefing."
    parts = [f"{(row.get('event') or '').strip()} at {display_time.to_display(t, 'day_time')}"
             for t, row in due]
    return "Due before the next briefing: " + "; ".join(parts) + "."


def report(data: Dict, now: datetime) -> DeskReport:
    calendar = data.get("calendar")
    if calendar is None:
        return no_data(DESK, RULE_ID, SOURCE,
                       data.get("calendar_problem") or "the calendar could not be read")
    timed = events(calendar)
    if not timed:
        return no_data(DESK, RULE_ID, SOURCE, "the calendar holds no events with a readable time")
    latest, as_of = _latest(data.get("releases"))
    newest_event = pt_date(timed[-1][0])
    if is_stale(newest_event, pt_date(now), STALE_DAYS):
        facts = (f"{latest} The calendar's newest event is more than a week old, "
                 f"so releases due are unknown.")
        return DeskReport(DESK, RULE_ID, STALE, "", facts, "", as_of, SOURCE)
    return DeskReport(DESK, RULE_ID, OK, "", f"{latest} {_due(timed, now)}", "", as_of, SOURCE)
