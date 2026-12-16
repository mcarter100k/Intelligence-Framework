"""
dollar.py — the dollar desk: the dollar's change against three currencies.

Frozen rule DOLLAR_v1 (docs/specs/information_desks_design.md §5). For each
of three pairs the last completed daily close is compared with the close
five daily closes earlier, signed so that a stronger dollar is positive
(the yen pair as it is, the euro and Australian dollar pairs inverted). The
basket is the plain average of the three, rounded to 2 decimal places (the
figure as it is read) before it is compared. 0.5% or more lower leans up for
gold, 0.5% or more higher leans down, otherwise no view. The direction
follows the widely reported relationship (the dollar moves against gold);
it is an INFORMED PRIOR that nothing here has tested.

THE RULE IS NEVER EDITED. Any change is a new rule id (DOLLAR_v2).

The three pairs are read only as a measure of the dollar. Nothing here
treats a currency as something to trade (owner ruling 2026-12-10: gold only).
"""
from datetime import datetime
from typing import Dict, List

from desks import sources
from desks.report import (DOWN, NO_VIEW, OK, STALE, UP, DeskReport, is_stale,
                          no_data, pt_date, say_day)

DESK = "dollar"
RULE_ID = "DOLLAR_v1"
SOURCE = "OANDA daily candles for three dollar pairs"
STALE_DAYS = 4
THRESHOLD = 0.5             # percent
LOOK_BACK = 5               # daily closes
BARS = 10
# (pair, sign that makes a stronger dollar positive, the currency in words)
PAIRS = (("USD_JPY", +1, "the yen"), ("EUR_USD", -1, "the euro"),
         ("AUD_USD", -1, "the Australian dollar"))


def fetch(now: datetime) -> Dict[str, List[sources.Bar]]:
    return {pair: sources.daily_bars(pair, BARS) for pair, _, _ in PAIRS}


def _moved(change: float) -> str:
    if change > 0:
        return f"up {change:.2f}%"
    if change < 0:
        return f"down {abs(change):.2f}%"
    return "unchanged"


def report(data: Dict[str, List[sources.Bar]], now: datetime) -> DeskReport:
    for pair, _, name in PAIRS:
        if len(data.get(pair) or []) < LOOK_BACK + 1:
            return no_data(DESK, RULE_ID, SOURCE,
                           f"not enough history for the dollar against {name}: "
                           f"six daily closes are needed")
    as_of_day = min(data[pair][-1].closed for pair, _, _ in PAIRS)
    as_of = as_of_day.isoformat()
    if is_stale(as_of_day, pt_date(now), STALE_DAYS):
        return DeskReport(DESK, RULE_ID, STALE, "",
                          f"The newest daily close for the dollar is from {say_day(as_of_day)}.",
                          "", as_of, SOURCE)

    changes = []
    for pair, sign, name in PAIRS:
        bars = data[pair]
        changes.append((name, sign * (bars[-1].close / bars[-1 - LOOK_BACK].close - 1) * 100))
    basket = round(sum(c for _, c in changes) / len(changes), 2)
    each = ", ".join(f"{_moved(round(c, 2))} against {name}" for name, c in changes)
    facts = (f"The dollar was {_moved(basket)} over five daily closes to {say_day(as_of_day)}, "
             f"averaged across three currencies: {each}.")

    if basket <= -THRESHOLD:
        lean, reason = UP, f"The dollar fell {THRESHOLD:.1f}% or more."
    elif basket >= THRESHOLD:
        lean, reason = DOWN, f"The dollar rose {THRESHOLD:.1f}% or more."
    else:
        lean, reason = NO_VIEW, f"The dollar moved less than {THRESHOLD:.1f}% either way."
    return DeskReport(DESK, RULE_ID, OK, lean, facts, reason, as_of, SOURCE)
