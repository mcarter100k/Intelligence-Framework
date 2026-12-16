"""
health.py — the desks' lines in the Sunday heartbeat.

A ledger full of NO DATA rows is still a freshly written file, so file
freshness cannot see a failing desk. This counts, for the last seven days,
the trading days with no run and the rows that were NO DATA or STALE, per
desk (docs/specs/information_desks_design.md §6, "Health"). A desk that
failed on two or more days reads SHORTFALL, which the heartbeat treats as
NEEDS ATTENTION. A lean of "no view" is a desk that looked: never a failure.
One bad day is shown and is not an alarm, so the day line uses no word the
heartbeat's attention pattern matches.

This module reads the ledger and nothing else. It imports no source, so the
heartbeat can run it under a Python that has neither pandas nor requests.
"""
from datetime import datetime, timedelta
from typing import List

import market_basics
from desks import report as R
from desks.report import DESKS, LEDGER, NO_DATA, STALE

LOOKBACK_DAYS = 7
NO_RUN = "no run"
KINDS = (NO_RUN, "no data", "stale")


def _counts(kinds: List[str]) -> str:
    return ", ".join(f"{kind} {kinds.count(kind)}" for kind in KINDS)


def heartbeat_lines(now: datetime, ledger: str = LEDGER,
                    installed: bool = True, stopped: bool = False) -> List[str]:
    head = f"desks (last {LOOKBACK_DAYS}d)"
    if not installed:
        return [f"{head}: not installed; no runs expected"]
    if stopped:
        return [f"{head}: stopped (launchd job disabled); no runs expected"]

    dated = []
    for row in R.read_ledger(ledger):
        when = R.row_time(row)
        if when is not None:
            dated.append((R.pt_date(when), row))
    if not dated:
        return [f"{head}: no desk report at all",
                "desks: SHORTFALL — no desk report has ever been written"]

    today, first = R.pt_date(now), min(day for day, _ in dated)
    days = [today - timedelta(days=back) for back in range(LOOKBACK_DAYS, 0, -1)]
    days = [day for day in days if market_basics.is_trading_day(day) and day >= first]
    if not days:
        return [f"{head}: no trading day since the first record"]

    failed = {desk: [] for desk in DESKS}           # desk -> [(day, kind)]
    parts = []
    for day in days:
        rows = {row.get("desk"): row for when, row in dated if when == day}
        if not rows:
            for desk in DESKS:
                failed[desk].append((day, NO_RUN))
            parts.append(f"{R.say_day(day)} no run")
            continue
        bad = []
        for desk in DESKS:
            status = rows[desk].get("status") if desk in rows else None
            if status is None:
                failed[desk].append((day, NO_RUN))
                bad.append(f"{desk} no report")
            elif status == NO_DATA:
                failed[desk].append((day, "no data"))
                bad.append(f"{desk} NO DATA")
            elif status == STALE:
                failed[desk].append((day, "stale"))
                # Not the word STALE: the heartbeat treats that word as NEEDS
                # ATTENTION, and one bad day is not one (only a SHORTFALL is).
                bad.append(f"{desk} too old")
        parts.append(f"{R.say_day(day)} " + (", ".join(bad) if bad else "all six OK"))

    lines = [f"{head}: " + "; ".join(parts)]
    short = [desk for desk in DESKS if len(failed[desk]) >= 2]
    if len(short) == len(DESKS) and all(failed[desk] == failed[DESKS[0]] for desk in DESKS):
        fails = failed[DESKS[0]]
        lines.append(f"desks: SHORTFALL — all six desks failed on {len(fails)} of {len(days)} days "
                     f"({', '.join(R.say_day(day) for day, _ in fails)}; "
                     f"{_counts([kind for _, kind in fails])})")
    else:
        for desk in short:
            fails = failed[desk]
            lines.append(f"desks: SHORTFALL — {desk} failed on {len(fails)} of {len(days)} days "
                         f"({_counts([kind for _, kind in fails])})")
    return lines
