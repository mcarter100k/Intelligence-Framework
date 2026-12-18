"""
gold_watcher.py — GW-1, the gold watcher (docs/specs/gold_watcher_spec.md).

A 15-minute launchd job that runs the owner's frozen with-trend pullback rule (candidate
GOLD_PULLBACK_TREND_v1, GPF-4 Way 1, docs/specs/pullback_record_spec.md §2) on live OANDA candles, on the
month's trend side only. It writes the forward record, keeps a "where we are" page, and queues each stage
change once as a message; the shell wrapper sends it by iMessage, falling back to a Mac banner. Python here
never sends anything itself.

This file is built in sections (plan Tasks 2-5). So far:
  - the side: which way the rule may trade at a given moment, from the trend record (trend_record.py,
    protected, only called here), or before its first line a PRACTICE side from the same frozen rule.
"""
from datetime import datetime

import trend_record
from display_time import to_display


# ── the side (Task 2) ────────────────────────────────────────────────────────
# pullback_record_spec.md §2.1 "The side": the trend record's line for the month, in force from that month's
# entry close (trend_record.entry_close: 2:00 PM PT on its first day of trading, 9:00 AM on Labor Day). Until
# then the month before's line is in force. A line with a side counts, written late or not; a NO DATA month,
# a damaged line or a missing line means no side. The watcher never works out a graded side itself.
# gold_watcher_spec.md §2.5: before the record's first line exists, and only then, a PRACTICE side comes from
# trend_record.decide, the record's own frozen rule, called unchanged with prices handed in. It writes nothing.

RECORD, PRACTICE, NONE = "RECORD", "PRACTICE", "NONE"
SIDES = (trend_record.LONG, trend_record.SHORT)
COUNTED = (trend_record.OK, trend_record.LATE)


def month_in_force(t):
    """The month whose line sets the side at `t`: t's own month (PT) from its entry close on, else the one before."""
    if not isinstance(t, datetime) or t.tzinfo is None:
        raise ValueError("the side needs a time with its zone")
    here = t.astimezone(trend_record.PT)
    month = (here.year, here.month)
    return month if t >= trend_record.entry_close(month) else trend_record.step(month, -1)


def _since(month):
    return to_display(trend_record.entry_close(month))


def _from_record(month, record_rows):
    name = trend_record.say(month)
    row = record_rows.get(month)
    if row is None:
        return None, NONE, f"No side for {name}: the trend record has no line for it, so no new orders."
    status, side = row.get("status", ""), row.get("side", "")
    if status == trend_record.NO_DATA:
        return None, NONE, (f"No side for {name}: the trend record could not read its figures that month, "
                            f"so no new orders.")
    if status not in COUNTED or side not in SIDES:
        return None, NONE, f"No side for {name}: the trend record's line for it is damaged, so no new orders."
    late = " It was written late, which keeps it out of the trend record's count, but its side still holds." \
        if status == trend_record.LATE else ""
    return side, RECORD, f"The trend record says {side} for {name}, in force since {_since(month)}.{late}"


def _practice(month, closes, rates):
    name = trend_record.say(month)
    first = to_display(trend_record.due_at(trend_record.FIRST))
    if not closes or not rates:
        return None, NONE, (f"No side yet: gold's daily prices or the Treasury bill rates were not read, so there "
                            f"is no practice side for {name}. The trend record's first line is due {first}.")
    try:
        side = trend_record.decide(closes, rates, month)["side"]
    except trend_record.NotReady as e:
        said = str(e).split(" [")[0]
        return None, NONE, f"No side yet: {said}. The trend record's first line is due {first}."
    return side, PRACTICE, (f"Practice only: the trend record's own rule says {side} for {name}. Nothing is graded "
                            f"before its first line, due {first}.")


def side_in_force(t, record_rows, practice_closes=None, practice_rates=None):
    """(side, source, reason) at `t`, a time with its zone.

    side is "long", "short" or None; source is RECORD, PRACTICE or NONE; reason is a plain sentence for the page.
    `record_rows` is the trend record as trend_record.read gives it: {(year, month): row}.
    `practice_closes` and `practice_rates` are what trend_record.gold_closes() and trend_record.bill_rates(month)
    give. They are used only while the record has no line at all and its first month is not yet in force.
    """
    month = month_in_force(t)
    if record_rows or month >= trend_record.FIRST:
        return _from_record(month, record_rows or {})
    return _practice(month, practice_closes, practice_rates)
