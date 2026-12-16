"""
rates.py — the rates desk: the US 10-year real interest rate.

Frozen rule RATES_v1 (docs/specs/information_desks_design.md §5). The newest
published 10-year real rate is compared with the rate five published days
earlier, the change rounded to 2 decimal places (the tables print 2).
0.05 points or more lower leans up for gold, 0.05 or more higher
leans down, otherwise no view. The direction follows the widely reported
relationship (real rates move against gold); it is an INFORMED PRIOR that
nothing here has tested.

THE RULE IS NEVER EDITED. Any change is a new rule id (RATES_v2) whose rows
are graded on their own.

"Published days" are rows that carry a figure. A row without one ("N/A",
empty) is skipped at both ends. The 2-year rate is reported as a fact only,
and its absence never costs the lean.
"""
from datetime import datetime
from typing import Dict

from desks import sources
from desks.report import (DOWN, NO_VIEW, OK, STALE, UP, DeskReport, is_stale,
                          no_data, pt_date, say_day)

DESK = "rates"
RULE_ID = "RATES_v1"
SOURCE = "US Treasury daily rate tables"
STALE_DAYS = 4
THRESHOLD = 0.05            # points
LOOK_BACK = 5               # published days
NEW_YEAR_DAYS = 10          # how far into January last year's table may stand in


def _valued(rows):
    return sorted(((d, v) for d, v in rows if v is not None), reverse=True)


def fetch(now: datetime) -> Dict:
    """This year's real-rate table, plus last year's when this year's holds
    fewer than six published days. The 2-year table is extra: if it fails,
    the desk goes on without it."""
    today = pt_date(now)
    year = today.year
    try:
        real = sources.treasury_rates(sources.TREASURY_REAL, "10 YR", year)
    except sources.SourceError:
        # Early January: the new year's table may not exist yet.
        if not (today.month == 1 and today.day <= NEW_YEAR_DAYS):
            raise
        real = []
    if len(_valued(real)) < LOOK_BACK + 1:
        real = real + sources.treasury_rates(sources.TREASURY_REAL, "10 YR", year - 1)
    try:
        two_year = sources.treasury_rates(sources.TREASURY_NOMINAL, "2 Yr", year)
    except sources.SourceError:
        two_year = []
    return {"real": real, "two_year": two_year}


def report(data: Dict, now: datetime) -> DeskReport:
    rows = _valued(data["real"])
    if len(rows) < LOOK_BACK + 1:
        return no_data(DESK, RULE_ID, SOURCE,
                       "fewer than six published days of history, so the rule cannot look")
    (day, newest), (_, earlier) = rows[0], rows[LOOK_BACK]
    as_of = day.isoformat()
    if is_stale(day, pt_date(now), STALE_DAYS):
        return DeskReport(DESK, RULE_ID, STALE, "",
                          f"The newest 10-year real rate is {newest:.2f}%, from {say_day(day)}.",
                          "", as_of, SOURCE)

    change = round(newest - earlier, 2)
    if change < 0:
        moved = f"{abs(change):.2f} lower than"
    elif change > 0:
        moved = f"{change:.2f} higher than"
    else:
        moved = "unchanged from"
    two = _valued(data.get("two_year") or [])
    two_words = (f"The 2-year rate was {two[0][1]:.2f}%." if two
                 else "The 2-year rate is not available today.")
    facts = (f"The 10-year real rate was {newest:.2f}% on {say_day(day)}, {moved} "
             f"five published days earlier ({earlier:.2f}%). {two_words}")

    if change <= -THRESHOLD:
        lean, reason = UP, f"The real rate fell {THRESHOLD:.2f} or more."
    elif change >= THRESHOLD:
        lean, reason = DOWN, f"The real rate rose {THRESHOLD:.2f} or more."
    else:
        lean, reason = NO_VIEW, f"The real rate moved less than {THRESHOLD:.2f} either way."
    return DeskReport(DESK, RULE_ID, OK, lean, facts, reason, as_of, SOURCE)
