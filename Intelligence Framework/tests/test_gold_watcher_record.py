"""
test_gold_watcher_record.py — GW-1's forward record (plan Task 3): the ledgers, LATE, MISSED, the hash check.

docs/specs/gold_watcher_spec.md §2.1, §2.5, §2.9 items 2-4; pullback_record_spec.md §2.1-2.6.
The candles are Task 1's hand-made setup (tests/test_gold_pullback_rule.py), moved in time where the trend record
or the Fed rate needs a real date. Nothing is fetched: candles are handed in, and every file is in tmp_path.
"""
import csv
import hashlib
import os
import random
from datetime import date, datetime, timedelta, timezone

import pytest

import gold_pullback_rule as R
import gold_watcher as W
import ledger_io
import trend_record as T
from _paths import ROOT
from test_gold_pullback_rule import (ARCHIVE, BREAK_I, H4, NY, Q, RATE, UTC, WARM, above, drift, made_up, made_up_sides,
                                     scenario, session_day, studies, to_bars, to_target, touch, window_at)
from test_gold_watcher_side import closes as rising_closes, rates as bill_rates

KEY = "2007-02-02T06:00Z long"              # Task 1's hand-made buy: the break closes Fri 2 Feb 2007 06:00 UTC
ORDER_T = datetime(2007, 2, 2, 6, tzinfo=UTC)
MIN = timedelta(minutes=1)


def long_side(t):
    return "long"


def fixed_rate(t):
    return RATE


def nothing():
    return {"orders": [], "trades": [], "checks": []}


def step(now, bars, side_at=long_side, rate_at=fixed_rate, written=None):
    return W.record_step(now, bars, side_at, rate_at, written or nothing())


def add(written, got):
    """The ledgers after a step's rows are appended."""
    return {k: written[k] + got[k] for k in ("orders", "trades", "checks")}


def ends(rows):
    return [r for r in rows if r["row"] == W.END]


def after(tt):
    """A moment just after the last candle closed."""
    return tt[-1] + Q + MIN


def shift(bars, days):
    d = timedelta(days=days)
    return {tf: dict(cols, t=[t + d for t in cols["t"]]) for tf, cols in bars.items()}


# The hand-made setup moved by whole weeks, keeping winter time: to Mon 4 Jan 2027 (the order closes Fri 29 Jan
# 2027 06:00 UTC, a January-line order) and to Mon 2 Nov 2026 (order Fri 27 Nov 2026 06:00 UTC, practice time).
TO_2027 = (date(2027, 1, 4) - date(2007, 1, 8)).days
TO_NOV_2026 = (date(2026, 11, 2) - date(2007, 1, 8)).days


# ── pins ─────────────────────────────────────────────────────────────────────

def test_rule_sha_is_the_frozen_rule_files_hash():
    with open(os.path.join(ROOT, "gold_pullback_rule.py"), "rb") as f:
        assert hashlib.sha256(f.read()).hexdigest() == W.RULE_SHA
    assert W.RULE_SHA == "dc73fedfca98fe3bfef8cd01ce035013f33aca5d1ac4dfb05e87cf2a7c770bf2"
    assert W.rule_hash() == W.RULE_SHA


def test_ledger_headers_are_pinned():
    assert W.ORDER_FIELDS == ["rule_id", "key", "side", "swing_t", "swing_px", "break_t", "order_t", "A", "B0", "atr",
                              "entry0", "stop0", "target0", "cancel_by", "written_at", "late", "rule_sha"]
    assert W.TRADE_FIELDS == ["rule_id", "key", "row", "outcome", "decided_t", "B", "entry", "stop", "target", "fill_t",
                              "fill_px", "exit_how", "exit_detail", "exit_t", "exit_px", "gross_r", "cost_r", "r",
                              "fed_rate", "rate_as_of", "random_r", "random_n", "random_seed", "missed_from",
                              "missed_to", "written_at", "late", "rule_sha", "note"]
    assert W.CHECK_FIELDS == ["rule_id", "written_at", "first_candle", "last_order_time", "last_candle_close", "rule_sha"]


def test_practice_and_record_files_never_share_a_name():
    rec, prac = W.FILES[W.RECORD], W.FILES[W.PRACTICE]
    assert rec == {"orders": "pullback_orders.csv", "trades": "pullback_trades.csv", "checks": "pullback_checks.csv"}
    assert prac == {"orders": "practice_orders.csv", "trades": "practice_trades.csv", "checks": "practice_checks.csv"}
    assert not set(rec.values()) & set(prac.values())


def test_the_release_log_name_and_columns_are_release_actuals_own():
    import release_actuals
    assert W.RELEASE_LOG == release_actuals.LEDGER
    assert {"release_time_utc", "release", "event", "status", "actual"} <= set(release_actuals.FIELDS)
    assert release_actuals.EVENTS["Federal Funds Rate"][0] == "FOMC"


# ── the order row, at the break ──────────────────────────────────────────────

def test_the_order_row_is_written_at_the_break_with_the_first_levels():
    bars, fr, x, tt = scenario(lambda x: [])
    got = step(ORDER_T + 5 * MIN, bars)
    assert [r["key"] for r in got["orders"]] == [KEY] and got["trades"] == []
    o = got["orders"][0]
    assert (o["rule_id"], o["side"], o["order_t"], o["break_t"]) == (R.RULE_ID, "long", "2007-02-02T06:00:00Z", "2007-02-02T02:00:00Z")
    assert float(o["A"]) == 1075 and float(o["B0"]) == 1110 and float(o["swing_px"]) == 1106
    assert o["swing_t"] == W.ts(fr["H4"][len(WARM) + 11][0])   # the 4-hour candle with the 1106 high
    assert o["break_t"] == W.ts(fr["H4"][BREAK_I][0])
    for col, hand in (("entry0", "Z"), ("stop0", "stop"), ("target0", "target"), ("atr", "atr")):
        assert float(o[col]) == pytest.approx(x[hand], abs=1e-9), col
    assert o["cancel_by"] == ""                               # 30 candles on are not in the data yet
    assert (o["written_at"], o["late"], o["rule_sha"]) == ("2007-02-02T06:05:00Z", "", W.RULE_SHA)
    assert set(o) == set(W.ORDER_FIELDS)


def test_the_order_row_keeps_the_first_levels_while_the_top_moves():
    """GW-1 §2.9 item 4: the order row is the break's; a new top later is the end row's business."""
    def tail(x):
        hi = x["B0"] + 0.5 * x["u"]
        return [(x["B0"] - 0.2 * x["u"], hi, x["B0"] - 0.3 * x["u"], hi - 0.1 * x["u"])]
    bars, fr, x, tt = scenario(tail)
    o = step(after(tt), bars)["orders"][0]
    assert float(o["B0"]) == 1110 and float(o["entry0"]) == pytest.approx(x["Z"], abs=1e-9)


def test_floats_are_written_so_they_read_back_exactly():
    bars, fr, x, tt = scenario(lambda x: [touch(x), to_target(x)])
    got = step(after(tt), bars)
    rec = got["replay"][0]
    e = ends(got["trades"])[0]
    for col in ("B", "entry", "stop", "target", "fill_px", "exit_px", "gross_r", "cost_r", "r"):
        assert float(e[col]) == rec[col], col


# ── the end row ──────────────────────────────────────────────────────────────

@pytest.mark.parametrize("sell", [False, True])
def test_the_end_row_holds_the_frozen_levels_the_fill_the_exit_and_the_costs(sell):
    bars, fr, x, tt = scenario(lambda x: above(x, 2) + [touch(x)] + drift(x, 2) + [to_target(x)], sell=sell)
    side = "short" if sell else "long"
    rate = W.FedRate([(datetime(2007, 1, 31, 19, tzinfo=UTC), 5.25)])
    got = step(after(tt), bars, side_at=lambda t: side, rate_at=rate)
    rec = got["replay"][0]
    (e,) = ends(got["trades"])
    assert (e["key"], e["outcome"], e["exit_how"], e["exit_detail"]) == (f"2007-02-02T06:00Z {side}", "filled", "target", "target")
    assert (e["fill_t"], e["exit_t"], e["decided_t"]) == (W.ts(tt[2]), W.ts(tt[5] + Q), W.ts(tt[5] + Q))
    for col in ("B", "entry", "stop", "target", "fill_px", "exit_px", "gross_r", "cost_r", "r"):
        assert e[col] == repr(rec[col]), col
    assert float(e["entry"]) == pytest.approx(x["Z"], abs=1e-9) and float(e["r"]) > 3
    assert (e["fed_rate"], e["rate_as_of"]) == ("5.25", "2007-01-31")
    assert e["late"] == "" and set(e) == set(W.TRADE_FIELDS)


def test_rows_still_open_are_not_written_as_ends():
    waiting = scenario(lambda x: above(x, 3))
    holding = scenario(lambda x: [touch(x)] + drift(x, 5))
    for bars, fr, x, tt in (waiting, holding):
        got = step(after(tt), bars)
        assert [r["key"] for r in got["orders"]] == [KEY]
        assert got["trades"] == []
    assert step(after(holding[3]), holding[0])["replay"][0]["outcome"] == "filled"


@pytest.mark.parametrize("tail,outcome", [
    (lambda x: above(x, 30 * 16 + 8), "no pullback in time"),
    (lambda x: above(x) + [(x["B0"] - 0.2 * x["u"], x["target"] + 0.05 * x["u"], x["B0"] - 0.3 * x["u"], x["target"] - 0.05 * x["u"])],
     "left without a pullback"),
    (lambda x: above(x) + [(x["stop"] - 0.2 * x["d"], x["stop"] + 0.1 * x["d"], x["stop"] - 0.3 * x["d"], x["stop"])] + drift(x, 2),
     "opened through stop"),
])
def test_every_way_an_order_ends_without_a_trade_is_an_end_row(tail, outcome):
    bars, fr, x, tt = scenario(tail)
    (e,) = ends(step(after(tt), bars)["trades"])
    assert e["outcome"] == outcome and e["fill_t"] == "" and e["r"] == ""


# ── run twice, one row ───────────────────────────────────────────────────────

def test_run_twice_one_row():
    bars, fr, x, tt = scenario(lambda x: above(x, 2) + [touch(x), to_target(x)])
    first = step(after(tt), bars)
    assert (len(first["orders"]), len(ends(first["trades"])), len(first["checks"])) == (1, 1, 1)
    again = step(after(tt) + 15 * MIN, bars, written=add(nothing(), first))
    assert again["orders"] == [] and again["trades"] == [] and again["checks"] == []
    assert again["disagreements"] == []


def test_the_order_is_written_once_and_its_end_once_across_the_runs_that_follow_it():
    """The job played candle by candle, each run seeing only the candles finished by then."""
    bars, fr, x, tt = scenario(lambda x: above(x, 2) + [touch(x)] + drift(x, 3) + [to_target(x)])
    sess_days = [session_day(t) for t in bars["D"]["t"]]
    q = bars["M15"]["t"]
    written, n_orders, n_ends = nothing(), 0, 0
    for k in range(q.index(ORDER_T), len(q) + 1):            # a run after every candle close from the break on
        now = (q[k - 1] + Q) + MIN
        got = step(now, window_at(bars, sess_days, now), written=written)
        n_orders += len(got["orders"])
        n_ends += len(ends(got["trades"]))
        written = add(written, got)
        assert got["disagreements"] == []
    assert (n_orders, n_ends) == (1, 1)
    assert written["orders"][0]["late"] == "" and ends(written["trades"])[0]["late"] == ""


# ── LATE ─────────────────────────────────────────────────────────────────────

def test_an_order_row_written_more_than_20_minutes_after_its_order_time_is_late():
    bars, fr, x, tt = scenario(lambda x: [])
    on_time = step(ORDER_T + W.LATE_AFTER, bars)["orders"][0]
    late = step(ORDER_T + W.LATE_AFTER + timedelta(seconds=1), bars)["orders"][0]
    assert (on_time["late"], late["late"]) == ("", "LATE")
    assert W.LATE_AFTER == timedelta(minutes=20)


def test_an_end_row_is_late_by_its_own_decision_time_not_the_order_time():
    bars, fr, x, tt = scenario(lambda x: above(x, 2) + [touch(x), to_target(x)])
    decided = tt[-1] + Q
    first = step(ORDER_T + MIN, scenario(lambda x: [])[0])             # the order written on time
    on_time = step(decided + 10 * MIN, bars, written=add(nothing(), first))
    late = step(decided + 3 * timedelta(hours=1), bars, written=add(nothing(), first))
    assert ends(on_time["trades"])[0]["late"] == "" and ends(late["trades"])[0]["late"] == "LATE"
    assert on_time["orders"] == [] and late["orders"] == []
    # the Mac asleep through both: both rows late, both still written
    asleep = step(decided + timedelta(days=2), bars)
    assert asleep["orders"][0]["late"] == "LATE" and ends(asleep["trades"])[0]["late"] == "LATE"


# ── MISSED ───────────────────────────────────────────────────────────────────

def check_row(last_order_time):
    return {"rule_id": R.RULE_ID, "written_at": W.ts(last_order_time), "first_candle": "",
            "last_order_time": W.ts(last_order_time), "last_candle_close": W.ts(last_order_time), "rule_sha": W.RULE_SHA}


def test_a_window_that_starts_after_the_last_check_is_missed_with_its_dates_and_never_back_filled():
    bars, fr, x, tt = scenario(lambda x: above(x, 2))
    first = bars["M15"]["t"][0]
    last_check = first - timedelta(days=3)
    got = step(after(tt), bars, written={"orders": [], "trades": [], "checks": [check_row(last_check)]})
    missed = [r for r in got["trades"] if r["row"] == W.MISSED]
    assert len(missed) == 1
    m = missed[0]
    assert (m["missed_from"], m["missed_to"], m["key"]) == (W.ts(last_check), W.ts(first), f"MISSED {W.ts(last_check)}")
    assert got["missed"] == [m]
    # the order inside the window is still written: MISSED covers only the span before the window
    assert [r["key"] for r in got["orders"]] == [KEY]
    # and the next run neither repeats it nor back-fills it
    again = step(after(tt) + 15 * MIN, bars, written=add({"orders": [], "trades": [], "checks": [check_row(last_check)]}, got))
    assert again["trades"] == [] and again["missed"] == []


def trimmed(bars, n=2 * 96):
    """The 15-minute candles of the first two sessions dropped, as the live window drops them first: the 4-hour
    candles then reach further back than the 15-minute ones."""
    return {**bars, "M15": {c: v[n:] for c, v in bars["M15"].items()}}


def test_a_window_that_still_reaches_the_last_check_is_not_missed():
    bars, fr, x, tt = scenario(lambda x: above(x, 2))
    cut = trimmed(bars)
    first = cut["M15"]["t"][0]
    assert first == datetime(2007, 1, 9, 22, tzinfo=UTC)        # a session open: the 4-hour candle before closes then
    for b, last_check in ((bars, bars["M15"]["t"][0]), (bars, bars["M15"]["t"][0] + timedelta(days=5)),
                          (cut, first), (cut, first - timedelta(minutes=30))):  # 30 min: no 4-hour close between
        got = step(after(tt), b, written={"orders": [], "trades": [], "checks": [check_row(last_check)]})
        assert got["missed"] == [] and not [r for r in got["trades"] if r["row"] == W.MISSED], last_check


def test_one_four_hour_close_between_the_last_check_and_the_window_is_missed():
    bars, fr, x, tt = scenario(lambda x: above(x, 2))
    cut = trimmed(bars)
    first = cut["M15"]["t"][0]
    got = step(after(tt), cut, written={"orders": [], "trades": [], "checks": [check_row(first - timedelta(hours=5))]})
    (m,) = got["missed"]
    assert (m["missed_from"], m["missed_to"]) == (W.ts(first - timedelta(hours=5)), W.ts(first))


def test_an_order_whose_start_fell_out_of_the_window_is_named_in_the_missed_row():
    bars, fr, x, tt = scenario(lambda x: above(x, 2))
    first = bars["M15"]["t"][0]
    old = {k: "" for k in W.ORDER_FIELDS} | {"key": "2006-12-01T06:00Z long", "order_t": "2006-12-01T06:00:00Z", "side": "long"}
    got = step(after(tt), bars, written={"orders": [old], "trades": [], "checks": [check_row(first - timedelta(days=20))]})
    (m,) = got["missed"]
    assert "2006-12-01T06:00Z long" in m["note"]
    assert got["stranded"] == ["2006-12-01T06:00Z long"]


def test_the_first_check_is_written_and_then_only_when_a_new_four_hour_candle_closed():
    bars, fr, x, tt = scenario(lambda x: above(x, 2))
    got = step(after(tt), bars)
    (c,) = got["checks"]
    assert c["last_order_time"] == W.ts(bars["H4"]["t"][-1] + H4) and c["first_candle"] == W.ts(bars["M15"]["t"][0])
    assert step(after(tt), bars, written=add(nothing(), got))["checks"] == []


# ── a revised candle ─────────────────────────────────────────────────────────

def test_a_revised_candle_never_changes_a_written_end_row_the_disagreement_is_returned():
    bars, fr, x, tt = scenario(lambda x: above(x, 2) + [touch(x), to_target(x)])
    first = step(after(tt), bars)
    (e,) = ends(first["trades"])
    # OANDA revises the target candle: it now stops short of the target, and the next candle reaches the stop
    revised, fr2, x2, tt2 = scenario(lambda x: above(x, 2) + [touch(x), (x["Z"], x["target"] - 0.2 * x["u"], x["Z"], x["Z"]),
                                                              (x["Z"], x["Z"], x["stop"] - 0.1 * x["d"], x["stop"])])
    again = step(after(tt2), revised, written=add(nothing(), first))
    assert again["orders"] == [] and ends(again["trades"]) == []
    (d,) = again["disagreements"]
    assert (d["key"], d["row"]) == (KEY, W.END)
    assert d["fields"]["exit_how"] == ("target", "stop")
    assert "r" in d["fields"] and d["fields"]["r"][0] == e["r"]


def test_a_revised_candle_that_changes_an_order_row_is_returned_not_written():
    bars, fr, x, tt = scenario(lambda x: [])
    first = step(ORDER_T + MIN, bars)
    stale = dict(first["orders"][0], B0="1111.0")
    again = step(ORDER_T + 16 * MIN, bars, written={"orders": [stale], "trades": [], "checks": first["checks"]})
    assert again["orders"] == []
    (d,) = again["disagreements"]
    assert (d["key"], d["row"], d["fields"]) == (KEY, "order", {"B0": ("1111.0", "1110.0")})


def test_an_order_that_no_longer_appears_is_a_disagreement():
    bars, fr, x, tt = scenario(lambda x: [])
    ghost = {k: "" for k in W.ORDER_FIELDS} | {"key": "2007-02-01T10:00Z long", "order_t": "2007-02-01T10:00:00Z", "side": "long"}
    got = step(ORDER_T + MIN, bars, written={"orders": [ghost], "trades": [], "checks": []})
    assert [(d["key"], d["row"]) for d in got["disagreements"]] == [("2007-02-01T10:00Z long", "order")]


def test_a_written_end_for_an_order_the_candles_now_say_is_still_open_is_a_disagreement():
    bars, fr, x, tt = scenario(lambda x: above(x, 2) + [touch(x), to_target(x)])
    first = step(after(tt), bars)
    waiting, _, _, tt2 = scenario(lambda x: above(x, 4))
    again = step(after(tt2), waiting, written=add(nothing(), first))
    assert ends(again["trades"]) == [] and [(d["key"], d["row"]) for d in again["disagreements"]] == [(KEY, W.END)]


# ── the side: a missing line waits, a NO DATA line cancels ───────────────────

def jan_order(n):
    """The hand-made buy moved to Fri 29 Jan 2027 06:00 UTC, then n waiting candles (168 reach past Feb's 2:00 PM PT
    entry close, Mon 1 Feb 22:00 UTC; the order would wait until Thu 4 Feb)."""
    bars, fr, x, tt = scenario(lambda x: above(x, n))
    tt = [t + timedelta(days=TO_2027) for t in tt]
    return shift(bars, TO_2027), tt


def line(month, side="long", status="OK"):
    return dict.fromkeys(T.RECORD_FIELDS, "") | {"id": T.ID, "month": T.key(month), "side": side, "size": "0.5", "status": status}


def book(*lines):
    return {tuple(int(v) for v in r["month"].split("-")): r for r in lines}


JAN, FEB, MAR = (2027, 1), (2027, 2), (2027, 3)
JAN_KEY = "2027-01-29T06:00Z long"
FEB_CLOSE = datetime(2027, 2, 1, 22, tzinfo=UTC)


def test_the_hand_made_order_moved_to_january_is_a_january_order():
    bars, tt = jan_order(168)
    side_at = W.side_source(after(tt), book(line(JAN)))
    got = step(after(tt), bars, side_at=side_at)
    assert [r["key"] for r in got["orders"]] == [JAN_KEY]
    assert tt[0] < FEB_CLOSE < tt[-1]


def test_a_missing_line_for_this_month_waits_and_writes_no_end():
    bars, tt = jan_order(168)
    now = after(tt)
    side_at = W.side_source(now, book(line(JAN)))
    assert side_at(FEB_CLOSE) == W.UNKNOWN and side_at(FEB_CLOSE - timedelta(microseconds=1)) == "long"
    got = step(now, bars, side_at=side_at)
    assert ends(got["trades"]) == []
    assert [p["key"] for p in got["pending"]] == [JAN_KEY]
    assert "February 2027" in got["pending"][0]["why"]


def test_a_no_data_line_cancels_the_waiting_order():
    bars, tt = jan_order(168)
    now = after(tt)
    got = step(now, bars, side_at=W.side_source(now, book(line(JAN), line(FEB, "", T.NO_DATA))))
    (e,) = ends(got["trades"])
    assert (e["key"], e["outcome"], e["decided_t"]) == (JAN_KEY, "cancelled", "2027-02-01T22:00:00Z")
    assert got["pending"] == []


def test_a_late_line_with_the_same_side_lets_the_waiting_order_carry_on():
    bars, tt = jan_order(168)
    now = after(tt)
    first = step(now, bars, side_at=W.side_source(now, book(line(JAN))))
    got = step(now + 15 * MIN, bars, side_at=W.side_source(now, book(line(JAN), line(FEB, status=T.LATE))),
               written=add(nothing(), first))
    assert ends(got["trades"]) == [] and got["pending"] == [] and got["disagreements"] == []
    assert got["replay"][0]["outcome"] == "open"


def test_a_late_line_with_the_other_side_ends_the_order_as_side_changed():
    bars, tt = jan_order(168)
    now = after(tt)
    got = step(now, bars, side_at=W.side_source(now, book(line(JAN), line(FEB, "short"))))
    assert ends(got["trades"])[0]["outcome"] == "side changed"


def test_a_month_that_ended_without_a_line_never_gets_one_so_it_cancels():
    bars, tt = jan_order(168)
    in_march = datetime(2027, 3, 2, 12, tzinfo=UTC)
    side_at = W.side_source(in_march, book(line(JAN)))
    assert side_at(FEB_CLOSE) is None
    (e,) = ends(step(in_march, bars, side_at=side_at)["trades"])
    assert e["outcome"] == "cancelled"


def test_a_setup_whose_side_is_not_known_yet_writes_nothing_and_is_listed_as_waiting():
    bars, tt = jan_order(2)
    now = after(tt)
    side_at = W.side_source(now, {})                                   # record time, January has no line yet
    assert W.mode_at(now, {}) == W.RECORD and side_at(tt[0]) == W.UNKNOWN
    got = step(now, bars, side_at=side_at)
    assert got["orders"] == [] and got["trades"] == []
    assert JAN_KEY in [p["key"] for p in got["pending"]]
    # once the line is written (late), the order is written, marked late
    later = now + timedelta(hours=2)
    got = step(later, bars, side_at=W.side_source(later, book(line(JAN, status=T.LATE))))
    assert [(r["key"], r["late"]) for r in got["orders"]] == [(JAN_KEY, "LATE")] and got["pending"] == []


def test_before_the_record_starts_months_have_no_side_in_record_time_and_are_never_unknown():
    side_at = W.side_source(datetime(2027, 1, 20, tzinfo=UTC), book(line(JAN)))
    assert side_at(datetime(2026, 12, 20, tzinfo=UTC)) is None
    assert side_at(datetime(2027, 1, 20, tzinfo=UTC)) == "long"


def test_practice_time_uses_the_trend_records_own_rule_and_never_unknown():
    now = datetime(2026, 12, 18, 20, tzinfo=UTC)
    assert W.mode_at(now, {}) == W.PRACTICE
    side_at = W.side_source(now, {}, rising_closes(), bill_rates())
    assert side_at(now) == "long" and side_at(datetime(2026, 11, 20, tzinfo=UTC)) == "long"
    assert W.mode_at(now, book(line(JAN))) == W.RECORD


# ── the Fed rate (GW-1 §2.9 item 2) ──────────────────────────────────────────

def fomc(t, actual, status="GOT IT"):
    return {"fetched_at_utc": "", "release_time_utc": t, "release": "FOMC", "event": "Federal Funds Rate",
            "period": "", "status": status, "actual": actual}


def test_before_any_fomc_row_the_rate_is_the_tested_files_last_value():
    rate = W.FedRate([])
    for t in (datetime(2026, 9, 17, 12, tzinfo=UTC), datetime(2026, 12, 1, tzinfo=UTC), datetime(2027, 6, 1, tzinfo=UTC)):
        assert rate(t) == 4.00 and rate.as_of(t) == "2026-10-31"
    assert (W.FRED_RATE, W.FRED_FROM, W.FRED_TO) == (4.00, date(2026, 9, 17), date(2026, 10, 31))


def test_before_the_tested_files_last_value_began_there_is_no_rate_not_a_guess():
    with pytest.raises(ValueError):
        W.FedRate([])(datetime(2026, 9, 16, 12, tzinfo=UTC))


def test_the_rate_is_the_newest_fomc_row_released_before_the_moment(tmp_path):
    p = tmp_path / "release_actuals_log.csv"
    import release_actuals
    for r in (fomc("2026-12-09 19:00", "4.25%"), fomc("2027-01-27 19:00", "4.50%"),
              fomc("2027-03-17 18:00", "", "NOT FOUND"), fomc("2027-04-28 18:00", "four%")):
        ledger_io.append_row(str(p), release_actuals.FIELDS, {**dict.fromkeys(release_actuals.FIELDS, ""), **r})
    other = {**dict.fromkeys(release_actuals.FIELDS, ""), "release_time_utc": "2027-01-10 13:30", "release": "CPI",
             "event": "CPI m/m", "status": "GOT IT", "actual": "9.9%"}
    ledger_io.append_row(str(p), release_actuals.FIELDS, other)
    rate = W.FedRate(W.read_fed(str(p)))
    at = lambda s: datetime.fromisoformat(s).replace(tzinfo=UTC)
    assert (rate(at("2026-12-09T18:59")), rate.as_of(at("2026-12-09T18:59"))) == (4.00, "2026-10-31")
    assert rate(at("2026-12-09T19:00")) == 4.00                 # released AT the moment: not before it
    assert (rate(at("2026-12-09T19:01")), rate.as_of(at("2026-12-09T19:01"))) == (4.25, "2026-12-09")
    assert rate(at("2027-01-27T18:59")) == 4.25 and rate(at("2027-01-27T20:00")) == 4.50
    # a NOT FOUND row and an unreadable figure are never guessed: the last known rate carries, with its date
    assert (rate(at("2027-05-01T00:00")), rate.as_of(at("2027-05-01T00:00"))) == (4.50, "2027-01-27")
    assert W.read_fed(str(tmp_path / "absent.csv")) == []


def test_the_pinned_fred_value_is_the_tested_files_last_value():
    p = os.path.join(ARCHIVE, "us_events_2005_2013/raw/fred/fred_DFEDTARU.csv")
    if not os.path.exists(p):
        pytest.skip("the pinned FRED file is not on this machine")
    with open(p, newline="") as f:
        rows = [(date.fromisoformat(r[0]), float(r[1])) for r in csv.reader(f) if r[0] != "observation_date" and r[1] not in ("", ".")]
    assert rows[-1] == (W.FRED_TO, W.FRED_RATE)
    since = max(d for (d, v), (_, before) in zip(rows[1:], rows) if v != before)
    assert since == W.FRED_FROM


# ── random entries (GPF-4 2.9.6, GPF-6 §2.4) ─────────────────────────────────

def test_random_entries_are_written_once_after_480_trading_hours_and_the_trades_exits_are_done():
    short, _, _, tts = scenario(lambda x: [touch(x), to_target(x)] + drift(x, 1800))     # 450 hours: too soon
    got = step(after(tts), short)
    assert [r for r in got["trades"] if r["row"] == W.RANDOM] == [] and got["random_waiting"] == [KEY]
    early, _, _, tte = scenario(lambda x: [touch(x), to_target(x)] + drift(x, 2000))     # 500: the last entries' hold not over
    assert [r for r in step(after(tte), early)["trades"] if r["row"] == W.RANDOM] == []
    bars, fr, x, tt = scenario(lambda x: [touch(x), to_target(x)] + drift(x, 2700))
    got = step(after(tt), bars)
    (rnd,) = [r for r in got["trades"] if r["row"] == W.RANDOM]
    assert rnd["key"] == KEY and int(rnd["random_n"]) == 200 and rnd["random_seed"] == str(W.seed_of(KEY))
    assert float(rnd["random_r"]) < 0                         # flat candles: time exits, paying the costs
    again = step(after(tt) + 15 * MIN, bars, written=add(nothing(), got))
    assert again["trades"] == [] and again["disagreements"] == []


def test_the_seed_is_fixed_per_order_key():
    assert W.seed_of(KEY) == W.seed_of(KEY) == int.from_bytes(hashlib.sha256(KEY.encode()).digest()[:8], "big")
    assert W.seed_of(KEY) != W.seed_of("2007-02-02T06:00Z short")


def test_random_entries_wait_while_the_side_is_unknown():
    bars, fr, x, tt = scenario(lambda x: [touch(x), to_target(x)] + drift(x, 2700))
    unknown_late = lambda t: W.UNKNOWN if t > tt[1000] else "long"
    got = step(after(tt), bars, side_at=unknown_late)
    assert [r for r in got["trades"] if r["row"] == W.RANDOM] == [] and got["random_waiting"] == [KEY]


def gpf4_vs_live(G, ed, trades, rates, sides, rate_at, side_at):
    """For each GPF-4 trade: GPF-4's add_random on that trade alone (seed 7) and the live copy fed random.Random(7)."""
    q, h1 = ed["M15"], [b[0] for b in ed["H1"]]
    out = []
    for t in trades:
        ref = dict(t)
        G.add_random([ref], ed, 1, rates, sides, n=200, seed=7)
        mine = W.random_entries(q, h1, t["side"], t["fi"], t["t_in"], t["entry"], t["risk"], t["target"],
                                side_at, rate_at, random.Random(7))
        if mine is not None:
            out.append((ref["random"], mine[0]))
    return out


def test_the_live_random_entries_are_gpf4s_on_made_up_buys_and_sells():
    G = studies()
    names = {1: "long", -1: "short", 0: None}
    compared = set()
    for seed, d in ((11, 0.02), (12, -0.02)):
        fr = made_up(seed, d)
        sides = made_up_sides(fr)
        trades, _ = G.run_way(fr, 1, [(date(2000, 1, 1), RATE)], sides)
        side_at = (lambda s: lambda t: names[G.side_at(s, t)])(sides)
        pick = [t for t in trades if t["side"] == "long"][:2] + [t for t in trades if t["side"] == "short"][:2]
        pairs = gpf4_vs_live(G, fr, pick, [(date(2000, 1, 1), RATE)], sides, lambda t: RATE, side_at)
        assert len(pairs) == len(pick) >= 2
        for (ref, mine), t in zip(pairs, pick):
            assert ref is not None and mine == ref
            compared.add(t["side"])
    assert compared == {"long", "short"}


def test_the_live_random_entries_are_gpf4s_on_archive_trades():
    G = studies()
    if not os.path.isdir(ARCHIVE) or any(not os.path.exists(os.path.join(ARCHIVE, f)) for f in G.DATA_FILES):
        pytest.skip("~/intel_study_archives (GPF-4's pinned files) is not on this machine")
    data, rates, sides = G.load_bars(ARCHIVE), G.load_rates(ARCHIVE), G.load_sides(ARCHIVE)
    names = {1: "long", -1: "short", 0: None}
    ed = data["USED"]
    trades, _ = G.run_way(ed, 1, rates, sides["USED"])
    pick = [next(t for t in trades if t["side"] == "long"), next(t for t in trades if t["side"] == "short")]
    side_at = lambda t: names[G.side_at(sides["USED"], t)]
    rate_at = lambda t: G.F.rate_on(rates, t.astimezone(NY).date())
    pairs = gpf4_vs_live(G, ed, pick, rates, sides["USED"], rate_at, side_at)
    assert len(pairs) == 2
    for ref, mine in pairs:
        assert ref is not None and mine == ref


# ── run_record: the files, the hash, no candles ──────────────────────────────

def nov_bars(tail):
    bars, fr, x, tt = scenario(tail)
    return shift(bars, TO_NOV_2026), [t + timedelta(days=TO_NOV_2026) for t in tt]


def jan_bars(tail):
    bars, fr, x, tt = scenario(tail)
    return shift(bars, TO_2027), [t + timedelta(days=TO_2027) for t in tt]


def practice_inputs(now):
    return rising_closes(), bill_rates()


def write_book(project, *lines):
    for r in lines:
        ledger_io.append_row(os.path.join(project, T.RECORD), T.RECORD_FIELDS, r)


def read(path):
    if not os.path.exists(path):
        return None
    with open(path, newline="") as f:
        return list(csv.DictReader(f))


def header(path):
    with open(path, newline="") as f:
        return next(csv.reader(f))


def test_practice_rows_go_only_to_the_practice_files(tmp_path):
    bars, tt = nov_bars(lambda x: above(x, 2) + [touch(x), to_target(x)])
    got = W.run_record(after(tt), fetch=lambda: bars, project_dir=str(tmp_path), practice=practice_inputs)
    assert got["ok"] and got["source"] == W.PRACTICE and got["reason"] is None
    assert [r["key"] for r in read(tmp_path / "practice_orders.csv")] == ["2026-11-27T06:00Z long"]
    assert [r["outcome"] for r in read(tmp_path / "practice_trades.csv")] == ["filled"]
    assert len(read(tmp_path / "practice_checks.csv")) == 1
    for name in W.FILES[W.RECORD].values():
        assert not os.path.exists(tmp_path / name), name
    for k, name in W.FILES[W.PRACTICE].items():
        assert header(tmp_path / name) == W.FIELDS[k]
    assert got["written"] == {"orders": 1, "trades": 1, "checks": 1}


def test_record_rows_go_only_to_the_record_files(tmp_path):
    bars, tt = jan_bars(lambda x: above(x, 2) + [touch(x)] + drift(x, 200) + [to_target(x)])
    write_book(str(tmp_path), line(JAN))
    ledger_io.append_row(str(tmp_path / W.RELEASE_LOG), __import__("release_actuals").FIELDS,
                         {**dict.fromkeys(__import__("release_actuals").FIELDS, ""), **fomc("2026-12-09 19:00", "4.25%")})
    got = W.run_record(after(tt), fetch=lambda: bars, project_dir=str(tmp_path), practice=lambda now: pytest.fail("practice asked"))
    assert got["ok"] and got["source"] == W.RECORD
    assert [r["key"] for r in read(tmp_path / "pullback_orders.csv")] == [JAN_KEY]
    (e,) = read(tmp_path / "pullback_trades.csv")
    assert (e["outcome"], e["fed_rate"], e["rate_as_of"]) == ("filled", "4.25", "2026-12-09")
    for name in W.FILES[W.PRACTICE].values():
        assert not os.path.exists(tmp_path / name), name
    for k, name in W.FILES[W.RECORD].items():
        assert header(tmp_path / name) == W.FIELDS[k]
    assert got["counts"]["trades"] == 1 and got["counts"]["orders"] == 1


def test_run_record_twice_one_row(tmp_path):
    bars, tt = jan_bars(lambda x: above(x, 2) + [touch(x), to_target(x)])
    write_book(str(tmp_path), line(JAN))
    for k in range(2):
        got = W.run_record(after(tt) + k * 15 * MIN, fetch=lambda: bars, project_dir=str(tmp_path))
        assert got["ok"]
    assert len(read(tmp_path / "pullback_orders.csv")) == 1
    assert len(read(tmp_path / "pullback_trades.csv")) == 1
    assert len(read(tmp_path / "pullback_checks.csv")) == 1
    assert got["written"] == {"orders": 0, "trades": 0, "checks": 0}


def test_a_changed_rule_file_writes_nothing_and_says_why(tmp_path, monkeypatch):
    changed = tmp_path / "gold_pullback_rule.py"
    with open(os.path.join(ROOT, "gold_pullback_rule.py"), "rb") as f:
        changed.write_bytes(f.read().replace(b"ZONE, HALF = 0.382, 0.5", b"ZONE, HALF = 0.381, 0.5"))
    monkeypatch.setattr(W, "RULE_FILE", str(changed))
    bars, tt = jan_bars(lambda x: above(x, 2))
    write_book(str(tmp_path), line(JAN))
    fetched = []
    got = W.run_record(after(tt), fetch=lambda: fetched.append(1) or bars, project_dir=str(tmp_path))
    assert not got["ok"] and "changed" in got["reason"] and fetched == []
    assert not any(os.path.exists(tmp_path / n) for f in W.FILES.values() for n in f.values())


@pytest.mark.parametrize("fetched", [None, {}, "partial", "raises"])
def test_no_candles_no_write(tmp_path, fetched):
    write_book(str(tmp_path), line(JAN))
    bars, tt = jan_bars(lambda x: above(x, 2))

    def fetch():
        if fetched == "raises":
            raise W.NoBars("gold's 15-minute candles could not be read (request timed out)")
        if fetched == "partial":
            return {**bars, "M15": {"t": [], "O": [], "H": [], "L": [], "C": []}}
        return fetched

    got = W.run_record(after(tt), fetch=fetch, project_dir=str(tmp_path))
    assert not got["ok"] and got["reason"]
    assert not any(os.path.exists(tmp_path / n) for f in W.FILES.values() for n in f.values())
    if fetched == "raises":
        assert "timed out" in got["reason"]


def test_practice_without_its_prices_writes_nothing(tmp_path):
    bars, tt = nov_bars(lambda x: above(x, 2))

    def fails(now):
        raise T.NotReady("gold's prices could not be read [timeout]")

    got = W.run_record(after(tt), fetch=lambda: bars, project_dir=str(tmp_path), practice=fails)
    assert not got["ok"] and "could not be read" in got["reason"]
    assert not any(os.path.exists(tmp_path / n) for f in W.FILES.values() for n in f.values())


def test_a_failed_ledger_write_is_an_error_in_the_summary(tmp_path):
    bars, tt = jan_bars(lambda x: above(x, 2))
    write_book(str(tmp_path), line(JAN))
    os.mkdir(tmp_path / "pullback_orders.csv")                 # a folder where the ledger should be
    got = W.run_record(after(tt), fetch=lambda: bars, project_dir=str(tmp_path))
    assert not got["ok"] and got["errors"]


def test_a_ledger_whose_header_drifted_is_refused_not_appended_to(tmp_path):
    bars, tt = jan_bars(lambda x: above(x, 2))
    write_book(str(tmp_path), line(JAN))
    with open(tmp_path / "pullback_orders.csv", "w", newline="") as f:
        csv.writer(f).writerow(W.ORDER_FIELDS[:-1])
    got = W.run_record(after(tt), fetch=lambda: bars, project_dir=str(tmp_path))
    assert not got["ok"] and got["errors"]
    assert len(read(tmp_path / "pullback_orders.csv")) == 0


def test_the_summary_carries_what_the_page_and_messages_need(tmp_path):
    bars, tt = jan_bars(lambda x: above(x, 2))
    write_book(str(tmp_path), line(JAN))
    got = W.run_record(after(tt), fetch=lambda: bars, project_dir=str(tmp_path))
    for k in ("ok", "reason", "source", "side", "side_reason", "files", "written", "late", "missed", "disagreements",
              "pending", "random_waiting", "stranded", "errors", "replay", "counts"):
        assert k in got, k
    assert got["side"] == "long" and got["replay"][0]["outcome"] == "open"
    assert got["late"] == 1                                    # written long after the made-up order time
    assert got["counts"] == {"orders": 1, "ends": 0, "trades": 0, "late": 1, "missed": 0, "random": 0, "total_r": 0.0}


# ── the live fetch (no network: oanda_feed's getters are replaced) ───────────

def test_fetch_bars_turns_oanda_frames_into_the_rules_candles(monkeypatch):
    import pandas as pd
    import oanda_feed
    idx = pd.to_datetime(["2027-01-04T22:00:00Z", "2027-01-04T22:15:00Z"]).tz_convert("UTC")
    df = pd.DataFrame({"Open": [1.0, 2.0], "High": [3.0, 4.0], "Low": [0.5, 1.5], "Close": [2.0, 3.0], "Volume": [1, 1]}, index=idx)
    asked = []
    for name in ("get_daily_bars", "get_h4_bars", "get_hourly_bars", "get_m15_bars"):
        monkeypatch.setattr(oanda_feed, name, lambda pair="XAU_USD", count=0, timeout=10, _n=name: asked.append((_n, count)) or df)
    got = W.fetch_bars()
    assert set(got) == {"D", "H4", "H1", "M15"} and {c for _, c in asked} == {4999}
    assert got["M15"]["t"] == [datetime(2027, 1, 4, 22, tzinfo=timezone.utc), datetime(2027, 1, 4, 22, 15, tzinfo=timezone.utc)]
    assert got["M15"]["t"][0].utcoffset() == timedelta(0)
    assert (got["M15"]["O"], got["M15"]["H"], got["M15"]["L"], got["M15"]["C"]) == ([1.0, 2.0], [3.0, 4.0], [0.5, 1.5], [2.0, 3.0])
    monkeypatch.setattr(oanda_feed, "get_h4_bars", lambda pair="XAU_USD", count=0, timeout=10: None)
    monkeypatch.setattr(oanda_feed, "last_error", lambda: "request timed out (H4 XAU_USD, 3 attempts)")
    with pytest.raises(W.NoBars, match="timed out"):
        W.fetch_bars()


def test_each_trades_random_entries_use_its_own_keys_seed():
    """On a random walk (where the draw matters): the written average is the one drawn with seed_of(key)."""
    bars = to_bars(made_up(11, 0.02))
    got = step(datetime(2008, 1, 1, tzinfo=UTC), bars)
    rows = [r for r in got["trades"] if r["row"] == W.RANDOM]
    assert len(rows) >= 3
    conv = R.weekend_rule(bars)
    q = list(zip(*(conv["M15"][k] for k in ("t", "O", "H", "L", "C"))))
    recs = {r["key"]: r for r in got["replay"]}
    for row in rows[:3]:
        rec = recs[row["key"]]
        sgn = 1 if rec["side"] == "long" else -1
        args = (q, conv["H1"]["t"], rec["side"], [b[0] for b in q].index(rec["fill_t"]), rec["fill_t"], sgn * rec["fill_px"],
                sgn * (rec["entry"] - rec["stop"]), sgn * rec["target"], long_side, fixed_rate)
        own = W.random_entries(*args, random.Random(W.seed_of(row["key"])))
        other = W.random_entries(*args, random.Random(W.seed_of(row["key"]) + 1))
        assert row["random_r"] == repr(own[0]) and own[0] != other[0]


# ── the sliding window: an order that left the window still holds the slot (final review C1, 18 Dec 2026) ─────
# The live job sees only the last 4,999 candles. The rule takes one order or trade at a time, so an order that began
# before the window can still be holding the slot when the window starts. The first version replayed each window from
# an empty slot: on made-up prices it wrote three orders the rule never took, two of them graded trades. Here the
# real record_step is driven run after run, exactly as the job will, and compared with one replay of every candle.

def _as_read(rows):
    return [{k: "" if v is None else str(v) for k, v in r.items()} for r in rows]


@pytest.fixture(scope="module")
def sliding_runs():
    G = studies()
    names = {1: "long", -1: "short", 0: None}
    out = []
    for seed, d in ((11, 0.02), (12, -0.02), (13, 0.0)):
        fr = made_up(seed, d)
        side_at = (lambda s: lambda t: names[G.side_at(s, t)])(made_up_sides(fr))
        bars = to_bars(fr)
        sess_days = [session_day(t) for t in bars["D"]["t"]]
        q = bars["M15"]["t"]
        runs = [q[i] + Q for i in range(5000, len(q), 32)]          # a run every 8 hours of candles
        written, shown, starts = nothing(), [], []
        for now in runs:
            win = window_at(bars, sess_days, now)
            starts.append(win["M15"]["t"][0])
            got = W.record_step(now, win, side_at, fixed_rate, {k: _as_read(v) for k, v in written.items()})
            written = add(written, got)
            shown.append([r["key"] for r in got["replay"]])
        # the reference: one replay of every candle from the first run's window to the last run
        ref_bars = window_at(bars, sess_days, runs[-1], n=10 ** 9)
        k = ref_bars["M15"]["t"].index(starts[0])
        ref_bars["M15"] = {c: v[k:] for c, v in ref_bars["M15"].items()}
        ref = {r["key"]: r for r in R.replay(ref_bars, side_at, fixed_rate, W.EARLIEST, W.FAR)}
        held = sum(any(r["order_t"] < s < (r["decided_t"] or W.FAR) for r in ref.values()) for s in starts)
        out.append((seed, written, shown, ref, held))
    return out


def test_the_slot_is_held_across_the_window_edge_in_these_runs(sliding_runs):
    # the case under test happens: some run's window starts while an order that began before it holds the slot
    assert sum(held for *_, held in sliding_runs) > 0


def test_a_sliding_window_writes_exactly_the_orders_one_replay_takes(sliding_runs):
    for seed, written, _, ref, _ in sliding_runs:
        assert sorted(r["key"] for r in written["orders"]) == sorted(ref), seed


def test_a_sliding_window_writes_exactly_the_ends_one_replay_gives(sliding_runs):
    for seed, written, _, ref, _ in sliding_runs:
        got = {r["key"]: (r["outcome"], r["r"]) for r in ends(written["trades"])}
        want = {k: (r["outcome"], W._num(r["r"])) for k, r in ref.items() if W.finished(r)}
        assert got == want, seed


def test_the_page_and_messages_never_see_an_order_the_rule_never_took(sliding_runs):
    # the page's stages and the messages are read from each run's replay records
    for seed, _, shown, ref, _ in sliding_runs:
        assert not {k for keys in shown for k in keys} - set(ref), seed


# slot_free_at, by hand: 4-hour candles from T0, 1-hour candles from T0; an order whose break is the 11th 4-hour candle
T0 = datetime(2027, 1, 4, tzinfo=UTC)
H4_TIMES = [T0 + i * H4 for i in range(200)]
H1_TIMES = [T0 + i * timedelta(hours=1) for i in range(1000)]
OLD = {"key": "old", "order_t": W.ts(T0 + 11 * H4)}            # break candle index 10 closes at T0 + 44h


def test_no_order_before_the_window_leaves_the_slot_free():
    assert W.slot_free_at(nothing(), T0 + 44 * timedelta(hours=1), H4_TIMES, H1_TIMES) is None


def test_a_written_end_frees_the_slot_at_that_end():
    end = {"key": "old", "row": W.END, "decided_t": W.ts(T0 + timedelta(hours=70))}
    got = W.slot_free_at({"orders": [OLD], "trades": [end], "checks": []}, T0 + timedelta(hours=60), H4_TIMES, H1_TIMES)
    assert got == T0 + timedelta(hours=70)


def test_an_order_never_ended_holds_the_slot_to_the_latest_it_could_end():
    # deadline: the close of the 30th 4-hour candle after the break, T0 + 4 * 40 + 4 = 164h; filled at the last
    # 15 minutes (the hour opening at 163h), held 120 one-hour candles: out at the close of hour 283, T0 + 284h
    got = W.slot_free_at({"orders": [OLD], "trades": [], "checks": []}, T0 + timedelta(hours=60), H4_TIMES, H1_TIMES)
    assert got == T0 + timedelta(hours=284)


def test_an_order_never_ended_holds_the_slot_while_the_candles_do_not_reach_its_latest_end():
    assert W.slot_free_at({"orders": [OLD], "trades": [], "checks": []}, T0 + timedelta(hours=60), H4_TIMES,
                          H1_TIMES[:283]) == R.NEVER
    assert W.slot_free_at({"orders": [OLD], "trades": [], "checks": []}, T0 + timedelta(hours=60), H4_TIMES[:40],
                          H1_TIMES) == R.NEVER


def test_an_order_inside_the_window_is_left_to_the_replay():
    assert W.slot_free_at({"orders": [OLD], "trades": [], "checks": []}, T0 + 11 * H4, H4_TIMES, H1_TIMES) is None


def test_the_latest_end_among_earlier_orders_holds_the_slot():
    older = {"key": "older", "order_t": W.ts(T0 + 2 * H4)}
    rows = [{"key": "older", "row": W.END, "decided_t": W.ts(T0 + timedelta(hours=300))},
            {"key": "old", "row": W.END, "decided_t": W.ts(T0 + timedelta(hours=70))}]
    got = W.slot_free_at({"orders": [older, OLD], "trades": rows, "checks": []}, T0 + timedelta(hours=60), H4_TIMES,
                         H1_TIMES)
    assert got == T0 + timedelta(hours=300)


def test_a_setup_the_slot_blocks_is_not_listed_as_waiting_for_its_side():
    # as test_a_setup_whose_side_is_not_known_yet_..., but an order that began before the window holds the slot past
    # the January setup: the rule could not take it whatever the side, so nothing waits
    bars, tt = jan_order(2)
    now = after(tt)
    held = {"orders": [{"key": "earlier", "order_t": W.ts(bars["M15"]["t"][0] - timedelta(hours=1))}],
            "trades": [{"key": "earlier", "row": W.END, "decided_t": W.ts(datetime(2027, 1, 29, 7, tzinfo=UTC))}],
            "checks": []}
    got = step(now, bars, side_at=W.side_source(now, {}), written=held)
    assert got["orders"] == [] and JAN_KEY not in [p["key"] for p in got["pending"]]
