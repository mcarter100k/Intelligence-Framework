"""gold_session_data.py — the study-day helpers the gold session runner reads
through (gold_session_runner.py; docs/specs/gold_session_study_spec.md).

A study day D runs [D-1 21:00Z, D 21:00Z); its expected hours are the H1 slots
inside the weekly market window, Sun 17:00 -> Fri 17:00 New York.
gold_session_study.configure() removes gold's 17:00 New York break hour from
expected_hours and sets the day window. Moved verbatim on 2026-12-10 from the
retired session-movement study's Phase 1 helpers; pure helpers plus the CSV
loader and hash. No network.
"""
import csv
import hashlib
from datetime import date, datetime, timedelta, timezone
from zoneinfo import ZoneInfo

UTC = timezone.utc
NY = ZoneInfo("America/New_York")
PAIRS = ("XAU_USD",)
PIP = {"XAU_USD": 1.0}                  # one unit = one US dollar
DAY_START_UTC = 21                      # study day D = [D-1 21:00Z, D 21:00Z)
STUDY_FIRST_DAY = date(2021, 4, 27)     # the USED span (gold_session_study_spec §2)
STUDY_LAST_DAY = date(2026, 9, 9)


def market_open(t):
    """True if the H1 slot opening at t is inside the weekly market window
    Sun 17:00 New York -> Fri 17:00 New York."""
    tn = t.astimezone(NY)
    wd, hr = tn.weekday(), tn.hour
    if wd == 5:
        return False
    if wd == 6:
        return hr >= 17
    if wd == 4:
        return hr < 17
    return True


def study_day(t):
    """Study day label: the UTC date of (t + 3 h), so the day runs 21:00Z->21:00Z."""
    return (t.astimezone(UTC) + timedelta(hours=24 - DAY_START_UTC)).date()


def expected_hours(day):
    """UTC open times of every H1 slot of study day `day` inside the market window."""
    start = datetime(day.year, day.month, day.day, tzinfo=UTC) - timedelta(hours=24 - DAY_START_UTC)
    return [start + timedelta(hours=k) for k in range(24)
            if market_open(start + timedelta(hours=k))]


def sha(path):
    with open(path, "rb") as fh:
        return hashlib.sha256(fh.read()).hexdigest()


def load(path):
    rows = {}
    with open(path, newline="") as fh:
        for r in csv.DictReader(fh):
            rows[datetime.fromisoformat(r["time_utc"])] = (float(r["o"]), float(r["h"]),
                                                          float(r["l"]), float(r["c"]))
    return rows
