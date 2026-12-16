"""
positioning.py — the positioning desk: futures traders' net position in gold.

Frozen rule POSITIONING_v1 (docs/specs/information_desks_design.md §5).
From the CFTC's weekly Disaggregated report, futures only, COMEX gold: the
managed-money net long (long minus short) as a share of open interest, in
the newest report against the report before. The change is rounded to 2
decimal places (the figure as it is read) before it is compared. A rise of 1.0 point or more
leans up for gold, a fall of 1.0 point or more leans down, otherwise no view.

The rule leans WITH the traders (longs rising = up). The opposite reading
(crowded longs = down) is as common; one had to be picked, and grading will
show if it is backwards (design §10.3). It is an INFORMED PRIOR.

THE RULE IS NEVER EDITED. Any change is a new rule id (POSITIONING_v2).

The report changes once a week, so this desk's daily leans repeat. Grading
must count it by week, not by day (design §5).
"""
from datetime import datetime
from typing import List

from desks import sources
from desks.report import (DOWN, NO_VIEW, OK, STALE, UP, DeskReport, is_stale,
                          no_data, pt_date, say_day)

DESK = "positioning"
RULE_ID = "POSITIONING_v1"
SOURCE = "CFTC Disaggregated report, futures only, COMEX gold"
STALE_DAYS = 10
THRESHOLD = 1.0             # points of open interest


def fetch(now: datetime) -> List[sources.Week]:
    return sources.cftc_gold()


def _share(week: sources.Week) -> float:
    return (week.long - week.short) / week.open_interest * 100


def report(weeks: List[sources.Week], now: datetime) -> DeskReport:
    weeks = sorted(weeks, key=lambda w: w.report_date, reverse=True)
    if len(weeks) < 2:
        return no_data(DESK, RULE_ID, SOURCE,
                       "fewer than two weekly reports, so there is no week to compare with")
    new, old = weeks[0], weeks[1]
    if new.open_interest <= 0 or old.open_interest <= 0:
        return no_data(DESK, RULE_ID, SOURCE,
                       "a report shows no open contracts, so the share cannot be worked out")
    as_of = new.report_date.isoformat()
    share_new, share_old = _share(new), _share(old)
    if is_stale(new.report_date, pt_date(now), STALE_DAYS):
        return DeskReport(DESK, RULE_ID, STALE, "",
                          f"The newest weekly report is for {say_day(new.report_date)}.",
                          "", as_of, SOURCE)

    change = round(share_new - share_old, 2)
    if change > 0:
        moved = f"{change:.2f} points higher than"
    elif change < 0:
        moved = f"{abs(change):.2f} points lower than"
    else:
        moved = "unchanged from"
    facts = (f"Money managers' net long position in gold futures was {share_new:.2f}% of all "
             f"open contracts in the report for {say_day(new.report_date)}, {moved} "
             f"the report before ({share_old:.2f}%).")

    if change >= THRESHOLD:
        lean, reason = UP, f"The net long share rose {THRESHOLD:.1f} point or more in a week."
    elif change <= -THRESHOLD:
        lean, reason = DOWN, f"The net long share fell {THRESHOLD:.1f} point or more in a week."
    else:
        lean, reason = NO_VIEW, f"The net long share moved less than {THRESHOLD:.1f} point in a week."
    return DeskReport(DESK, RULE_ID, OK, lean, facts, reason, as_of, SOURCE)
