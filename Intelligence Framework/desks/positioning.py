"""
positioning.py — the positioning desk: futures traders' net position in gold.

Frozen rule POSITIONING_v1 (docs/specs/information_desks_design.md §5).
From the CFTC's Disaggregated report, futures only, COMEX gold: the
managed-money net long (long minus short) as a share of open interest, in
the newest report against the report about a week before it. The CFTC went
from one report a week to two on 2026-12-16, so "the report before" would be
two or five days back; the earlier report closest to seven days before the
newest is used, and it must be 5 to 9 days before (amended that day, before
the first row was written; design §5). The change is rounded to 2
decimal places (the figure as it is read) before it is compared. A rise of 1.0 point or more
leans up for gold, a fall of 1.0 point or more leans down, otherwise no view.

The rule leans WITH the traders (longs rising = up). The opposite reading
(crowded longs = down) is as common; one had to be picked, and grading will
show if it is backwards (design §10.3). It is an INFORMED PRIOR.

THE RULE IS NEVER EDITED. Any change is a new rule id (POSITIONING_v2).

The report changes at most twice a week, so this desk's daily leans repeat.
Grading must count it by week, not by day (design §5).
"""
from datetime import datetime
from typing import List, Optional

from desks import sources
from desks.report import (DOWN, NO_VIEW, OK, STALE, UP, DeskReport, is_stale,
                          no_data, pt_date, say_day)

DESK = "positioning"
RULE_ID = "POSITIONING_v1"
SOURCE = "CFTC Disaggregated report, futures only, COMEX gold"
STALE_DAYS = 10
THRESHOLD = 1.0             # points of open interest
WEEK_DAYS = 7               # the earlier report aimed for
MIN_GAP, MAX_GAP = 5, 9     # how many days before the newest it may be


def fetch(now: datetime) -> List[sources.Week]:
    return sources.cftc_gold()


def _share(week: sources.Week) -> float:
    return (week.long - week.short) / week.open_interest * 100


def _week_before(weeks: List[sources.Week]) -> Optional[sources.Week]:
    """From reports sorted newest first: the earlier one closest to seven days
    before the newest (the later one on a tie), or None when none is 5 to 9
    days before it."""
    newest = weeks[0].report_date
    in_reach = [w for w in weeks[1:]
                if MIN_GAP <= (newest - w.report_date).days <= MAX_GAP]
    if not in_reach:
        return None
    return min(in_reach, key=lambda w: (abs((newest - w.report_date).days - WEEK_DAYS),
                                        (newest - w.report_date).days))


def report(weeks: List[sources.Week], now: datetime) -> DeskReport:
    weeks = sorted(weeks, key=lambda w: w.report_date, reverse=True)
    if len(weeks) < 2:
        return no_data(DESK, RULE_ID, SOURCE,
                       "fewer than two reports, so there is no week to compare with")
    new, old = weeks[0], _week_before(weeks)
    if old is None:
        return no_data(DESK, RULE_ID, SOURCE,
                       f"no report from about a week before the newest one "
                       f"({say_day(new.report_date)}), so there is no week to compare with")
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
             f"the report for {say_day(old.report_date)} ({share_old:.2f}%).")

    if change >= THRESHOLD:
        lean, reason = UP, f"The net long share rose {THRESHOLD:.1f} point or more in about a week."
    elif change <= -THRESHOLD:
        lean, reason = DOWN, f"The net long share fell {THRESHOLD:.1f} point or more in about a week."
    else:
        lean, reason = NO_VIEW, f"The net long share moved less than {THRESHOLD:.1f} point in about a week."
    return DeskReport(DESK, RULE_ID, OK, lean, facts, reason, as_of, SOURCE)
