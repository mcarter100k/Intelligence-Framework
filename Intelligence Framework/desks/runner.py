"""
runner.py — runs the six desks once a day and writes their reports.

One set of six rows per PT weekday that gold is open
(docs/specs/information_desks_design.md §6). A desk that fails gets its own
NO DATA row and the others go on. A second run the same day prints the page
and writes nothing. Nothing here sends a notification.

scripts/run_desks.py is the command line; scripts/scheduled_desks.sh starts
it from launchd every 5 minutes and it runs once.
"""
from datetime import datetime
from typing import Callable, List, Tuple

import market_basics
from desks import chart, dollar, evidence, news, positioning, rates
from desks import report as R
from desks import sources
from desks.report import LEDGER, PAGE, PT, DeskReport

DESK_MODULES = (rates, dollar, positioning, chart, news, evidence)
DUE, CUTOFF = (3, 35), (14, 0)                # PT: ten minutes before the briefing; gold's session close
RAN, CLOSED, ALREADY = 0, 3, 4                # run_once's return codes


def open_for_the_desks(now: datetime) -> bool:
    """Gold is trading AND today is a PT trading day. The second half keeps a
    run by hand on a Sunday evening, when the market has reopened, from
    writing a set of rows for a day that is not a weekday."""
    return (bool(market_basics._market_status(_now=now)["open"])
            and market_basics.is_trading_day(R.pt_date(now)))


def is_due(now: datetime, ledger: str = LEDGER) -> Tuple[bool, str]:
    """(due, why). Due from 3:35 AM to 2:00 PM PT on a day gold is open,
    until that day has its rows."""
    if not open_for_the_desks(now):
        return False, "gold's market is closed today"
    clock = now.astimezone(PT)
    if (clock.hour, clock.minute) < DUE:
        return False, "not due before 3:35 AM PT"
    if (clock.hour, clock.minute) >= CUTOFF:
        return False, "not due after 2:00 PM PT"
    if R.rows_for(R.read_ledger(ledger), R.pt_date(now)):
        return False, "already ran today"
    return True, "due"


def collect(now: datetime) -> List[DeskReport]:
    """Every desk's report, always six, in the ledger's order. A desk that
    raises, in its fetch or in its rule, becomes that desk's NO DATA row."""
    reports = []
    for mod in DESK_MODULES:
        try:
            reports.append(mod.report(mod.fetch(now), now))
        except sources.SourceError as e:
            reports.append(R.no_data(mod.DESK, mod.RULE_ID, mod.SOURCE, str(e)))
        except Exception as e:
            reports.append(R.no_data(mod.DESK, mod.RULE_ID, mod.SOURCE, f"{type(e).__name__}: {e}"))
    return reports


def _show_today(now: datetime, ledger: str, out: Callable[[str], None]) -> None:
    out(R.render_page(R.rows_for(R.read_ledger(ledger), R.pt_date(now))))


def run_once(now: datetime, ledger: str = LEDGER, page: str = PAGE,
             out: Callable[[str], None] = print) -> int:
    if not open_for_the_desks(now):
        out("Gold's market is closed: no desk reports today.")
        return CLOSED
    if R.rows_for(R.read_ledger(ledger), R.pt_date(now)):
        _show_today(now, ledger, out)
        return ALREADY
    reports = collect(now)
    try:
        price = sources.gold_price_now()
    except Exception:
        price = None
    if not R.write_reports(reports, now, price, ledger):
        _show_today(now, ledger, out)          # another run wrote first
        return ALREADY
    text = R.render_page(R.rows_for(R.read_ledger(ledger), R.pt_date(now)))
    try:
        R.write_page(text, page)
    except Exception as e:                      # the rows are the evidence; the page is a copy
        out(f"page not written: {type(e).__name__}: {e}")
    out(text)
    return RAN
