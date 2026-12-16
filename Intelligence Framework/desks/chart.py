"""
chart.py — the chart desk: gold's 13-week direction.

Frozen rule CHART_v1 (docs/specs/information_desks_design.md §5). Gold's
last completed daily close is compared with its close 65 daily bars
(13 weeks) earlier: above leans up, below leans down, exactly equal is no
view. This is R61's "big trend" definition, written here because the live
path never imports a study. It is an INFORMED PRIOR that nothing has tested
as a next-day direction.

THE RULE IS NEVER EDITED. Any change is a new rule id (CHART_v2).
"""
from datetime import datetime
from typing import List

from desks import sources
from desks.report import (DOWN, NO_VIEW, OK, STALE, UP, DeskReport, is_stale,
                          no_data, pt_date, say_day)

DESK = "chart"
RULE_ID = "CHART_v1"
SOURCE = "OANDA daily gold candles"
STALE_DAYS = 4
LOOK_BACK = 65              # daily bars: 13 weeks
BARS = 70


def fetch(now: datetime) -> List[sources.Bar]:
    return sources.daily_bars("XAU_USD", BARS)


def report(bars: List[sources.Bar], now: datetime) -> DeskReport:
    if len(bars) < LOOK_BACK + 1:
        return no_data(DESK, RULE_ID, SOURCE,
                       f"not enough history: {LOOK_BACK + 1} daily closes are needed "
                       f"and {len(bars)} were read")
    last, back = bars[-1], bars[-1 - LOOK_BACK]
    as_of = last.closed.isoformat()
    if is_stale(last.closed, pt_date(now), STALE_DAYS):
        return DeskReport(DESK, RULE_ID, STALE, "",
                          f"Gold's newest daily close is from {say_day(last.closed)}.",
                          "", as_of, SOURCE)

    facts = (f"Gold closed at ${last.close:,.2f} on {say_day(last.closed)}. "
             f"Thirteen weeks earlier, on {say_day(back.closed)}, it closed at ${back.close:,.2f}.")
    if last.close > back.close:
        lean, reason = UP, "Gold's last daily close is above its close 13 weeks earlier."
    elif last.close < back.close:
        lean, reason = DOWN, "Gold's last daily close is below its close 13 weeks earlier."
    else:
        lean, reason = NO_VIEW, "Gold's last daily close equals its close 13 weeks earlier."
    return DeskReport(DESK, RULE_ID, OK, lean, facts, reason, as_of, SOURCE)
