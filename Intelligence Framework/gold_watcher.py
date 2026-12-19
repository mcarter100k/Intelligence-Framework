"""
gold_watcher.py — GW-1, the gold watcher (docs/specs/gold_watcher_spec.md).

A 15-minute launchd job that runs the owner's frozen with-trend pullback rule (candidate
GOLD_PULLBACK_TREND_v1, GPF-4 Way 1, docs/specs/pullback_record_spec.md §2) on live OANDA candles, on the
month's trend side only. It writes the forward record, keeps a "where we are" page, and queues each stage
change once as a message; the shell wrapper sends it by iMessage, falling back to a Mac banner. Python here
never sends anything itself.

This file is built in sections (plan Tasks 2-5 and 7):
  - the side: which way the rule may trade at a given moment, from the trend record (trend_record.py,
    protected, only called here), or before its first line a PRACTICE side from the same frozen rule.
  - the record: the frozen rule (gold_pullback_rule.py, pinned by its hash) replayed over the live window,
    and only what is new appended to the order and trade ledgers (pullback_*.csv, or practice_*.csv).
  - the stages and the page (Task 4): each setup's stage read from the replay, and logs/watcher/latest.txt.
  - the message queue (Task 5): each new stage queued once in watcher_messages.csv and written to
    logs/watcher/outbox.txt for the shell wrapper, which reports back through mark_sent.
  - the job (Task 7): when a run is due, one whole run (run_once, for scripts/run_gold_watcher.py), the
    disagreement log (each disagreement once) and the Sunday heartbeat's lines.
"""
import bisect
import csv
import hashlib
import os
import random
import statistics
from contextlib import ExitStack
from datetime import date, datetime, timedelta, timezone

import gold_pullback_rule as R
import ledger_io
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


# ── the record (Task 3) ──────────────────────────────────────────────────────
# pullback_record_spec.md §2.3-2.4 and gold_watcher_spec.md §2.9 items 2-4. Each run replays the frozen rule over
# the window of finished candles and appends only what is not written yet: an order row at the break (A, the first
# top B0, the daily ATR and the levels as they were then), an end row once the order or trade is over (the frozen
# top and the levels used, the fill, the exit, the result), and, once the trade's random entries are all over, a
# row with their average. A row never changes: when a later replay disagrees with a written row (OANDA revised a
# candle), the row stands and the disagreement is returned for the log. Nothing is written when the rule file's
# hash is not RULE_SHA, when the candles could not be read, or when practice could not name its side.

RULE_SHA = "dc73fedfca98fe3bfef8cd01ce035013f33aca5d1ac4dfb05e87cf2a7c770bf2"   # gold_pullback_rule.py, GW-1 Task 1
RULE_FILE = os.path.abspath(R.__file__)

WINDOW = 4999                        # finished candles per timeframe, as oanda_feed serves them (oanda_feed.py:207)
LATE_AFTER = timedelta(minutes=20)   # one 15-minute slot and five minutes for the run itself
UNKNOWN = "unknown"                  # the month's trend line may still be written: nothing is decided on it yet
END, RANDOM, MISSED, LATE = "END", "RANDOM", "MISSED", "LATE"
RANDOM_N, RANDOM_HOURS = 200, 480    # GPF-4 2.9.6: RANDOM_N, WINDOW
EARLIEST, FAR = datetime(1900, 1, 1, tzinfo=timezone.utc), datetime(2100, 1, 1, tzinfo=timezone.utc)
UTC = timezone.utc

ORDER_FIELDS = ["rule_id", "key", "side", "swing_t", "swing_px", "break_t", "order_t", "A", "B0", "atr",
                "entry0", "stop0", "target0", "cancel_by", "written_at", "late", "rule_sha"]
TRADE_FIELDS = ["rule_id", "key", "row", "outcome", "decided_t", "B", "entry", "stop", "target", "fill_t", "fill_px",
                "exit_how", "exit_detail", "exit_t", "exit_px", "gross_r", "cost_r", "r", "fed_rate", "rate_as_of",
                "random_r", "random_n", "random_seed", "missed_from", "missed_to", "written_at", "late", "rule_sha", "note"]
CHECK_FIELDS = ["rule_id", "written_at", "first_candle", "last_order_time", "last_candle_close", "rule_sha"]
FIELDS = {"orders": ORDER_FIELDS, "trades": TRADE_FIELDS, "checks": CHECK_FIELDS}
FILES = {RECORD: {"orders": "pullback_orders.csv", "trades": "pullback_trades.csv", "checks": "pullback_checks.csv"},
         PRACTICE: {"orders": "practice_orders.csv", "trades": "practice_trades.csv", "checks": "practice_checks.csv"}}
LEDGERS = ("orders", "trades", "checks")

# Compared with a written row; the rest (when and by what it was written, and the cancel time, unknown at the break)
# is the writing's own.
ORDER_SAME = ("side", "swing_t", "swing_px", "break_t", "order_t", "A", "B0", "atr", "entry0", "stop0", "target0")
END_SAME = ("outcome", "decided_t", "B", "entry", "stop", "target", "fill_t", "fill_px", "exit_how", "exit_detail",
            "exit_t", "exit_px", "gross_r", "cost_r", "r", "fed_rate", "rate_as_of")
RANDOM_SAME = ("random_r", "random_n", "random_seed")


def rule_hash(path=None):
    with open(path or RULE_FILE, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def ts(t):
    """A moment as the ledgers write it: UTC, to the second (to the microsecond when it has one)."""
    if t is None:
        return ""
    t = t.astimezone(UTC)
    return t.strftime("%Y-%m-%dT%H:%M:%S") + (f".{t.microsecond:06d}" if t.microsecond else "") + "Z"


def _when(s):
    return datetime.fromisoformat(s.replace("Z", "+00:00"))


def _num(v):
    """repr: a float written this way reads back as the same float."""
    return "" if v is None else repr(float(v))


# ── the side, as the record uses it ──────────────────────────────────────────

def _pt_month(t):
    here = t.astimezone(trend_record.PT)
    return here.year, here.month


def mode_at(now, record_rows):
    """RECORD once the trend record has any line or its first month is in force; PRACTICE before (side_in_force)."""
    return RECORD if record_rows or month_in_force(now) >= trend_record.FIRST else PRACTICE


def side_source(now, record_rows, practice_closes=None, practice_rates=None):
    """side_at(t) for the record, seen from `now`: side_in_force's side, or UNKNOWN for a month of the record whose
    line is missing while it can still be written. The trend record writes a month's line only during that month
    (trend_record.line_owed), so a line missing in the month `now` is in may still come, written late, and counts
    when it does (pullback_record_spec.md §2.1); a month that ended without one never gets one, and has no side.
    Only a NO DATA line, a damaged line, or a month over without a line ends a waiting order."""
    this, known = _pt_month(now), {}

    def side_at(t):
        m = month_in_force(t)
        if m not in known:
            if m >= trend_record.FIRST and m not in (record_rows or {}) and m >= this:
                known[m] = UNKNOWN
            else:
                known[m] = side_in_force(t, record_rows, practice_closes, practice_rates)[0]
        return known[m]
    return side_at


# ── the Fed rate (GW-1 §2.9 item 2) ──────────────────────────────────────────
# The tested cost used the Fed's upper target from the pinned FRED file (fred_DFEDTARU.csv, GPF-4's pins). Its last
# value: 4.00 %, held from 17 Sep 2026 to the file's end, 31 Oct 2026. The live module cannot read the archive, so the
# value is kept here; test_the_pinned_fred_value_is_the_tested_files_last_value checks it against the file.
FRED_RATE, FRED_FROM, FRED_TO = 4.00, date(2026, 9, 17), date(2026, 10, 31)
RELEASE_LOG = "release_actuals_log.csv"           # release_actuals.LEDGER, written by release_actuals.py
FED_RELEASE, FED_EVENT, GOT_IT = "FOMC", "Federal Funds Rate", "GOT IT"


def read_fed(path):
    """[(release time, rate %)] of the Fed decisions release_actuals got. A row not GOT IT, or whose figure cannot be
    read, is left out, never guessed: the rate before it carries on."""
    if not os.path.exists(path):
        return []
    out = []
    with open(path, newline="", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            if (r.get("release"), r.get("event"), r.get("status")) != (FED_RELEASE, FED_EVENT, GOT_IT):
                continue
            try:
                when = datetime.strptime(r["release_time_utc"], "%Y-%m-%d %H:%M").replace(tzinfo=UTC)
                rate = float(r["actual"].strip().rstrip("%"))
            except (KeyError, ValueError, AttributeError):
                continue
            out.append((when, rate))
    return sorted(out)


class FedRate:
    """rate_at(t) for the rule: the newest Fed decision released before t; before any, the FRED file's last value.
    as_of(t): the date that rate is from, written beside the trade."""

    def __init__(self, decisions):
        self.decisions = sorted(decisions)
        self.times = [t for t, _ in self.decisions]

    def info(self, t):
        k = bisect.bisect_left(self.times, t) - 1
        if k >= 0:
            when, rate = self.decisions[k]
            return rate, when.date()
        if t.astimezone(R.NY).date() >= FRED_FROM:
            return FRED_RATE, FRED_TO
        raise ValueError(f"no Fed rate known for {t:%d %b %Y}: before the tested file's last value began")

    def __call__(self, t):
        return self.info(t)[0]

    def as_of(self, t):
        return self.info(t)[1].isoformat()


# ── random entries (GPF-4 2.9.6, copied from gold_fib_with_trend_study.add_random) ──

def seed_of(key):
    """The random entries' seed, fixed per order key (the same on every run and every machine)."""
    return int.from_bytes(hashlib.sha256(key.encode()).digest()[:8], "big")


def random_entries(q, h1_times, side, fi, t_in, entry, risk, target, side_at, rate_at, rng, n=RANDOM_N):
    """GPF-4's add_random for one trade: the average R of n entries at random 15-minute closes in the RANDOM_HOURS
    1-hour candles after the fill, while the side was the trade's own, with the trade's stop and target distances,
    exits and costs. Never before the fill (spec 2.9.6). q: real 15-minute rows (t, o, h, l, c); fi: the fill
    candle's index; entry, risk and target in the trade's own space (a sell's prices negated, as GPF-4 keeps them).

    Returns (average R or None, entries counted), or None while it cannot be worked out yet: the 480 hours are not
    over, an entry's hold is not over (GPF-4, at its data's end, dropped such entries; live, they are waited for),
    or the side is not known for part of the span."""
    q_times = [b[0] for b in q]
    bars = q if side == "long" else R.mirror(q)
    k = bisect.bisect_right(h1_times, t_in) - 1 + RANDOM_HOURS
    if k >= len(h1_times):
        return None
    end = h1_times[k] + R.H1BAR
    if q_times[-1] < end - R.Q:
        return None
    span = range(fi + 1, bisect.bisect_right(q_times, end - R.Q))
    sides = [side_at(q_times[i] + R.Q) for i in span]
    if UNKNOWN in sides:
        return None
    pool = [i for i, s in zip(span, sides) if s == side]
    got = []
    for i in pool if n >= len(pool) else rng.sample(pool, n):
        e, ti = bars[i][4], q_times[i] + R.Q
        xi = R.last_bar(i, q_times, h1_times)
        if xi >= len(q):
            return None
        res = R.manage(bars, i, e, e - risk, e + target - entry, xi, False)
        if res:
            fin = R.financing(side, e, ti, q_times[res[0]] + R.Q, rate_at)
            got.append(R.r_value(res[1] - e, R.spread_of(e), fin, risk))
    return (statistics.fmean(got) if got else None), len(got)


# ── one step: the replay against what is written ─────────────────────────────

def _rows(cols):
    return list(zip(cols["t"], cols["O"], cols["H"], cols["L"], cols["C"]))


def finished(rec):
    return rec["outcome"] != "open" and not (rec["outcome"] == "filled" and rec["exit_how"] == "open")


def _order_row(rec, setup, h4):
    row = {"rule_id": rec["rule_id"], "key": rec["key"], "side": rec["side"], "swing_t": "", "swing_px": "",
           "break_t": "", "order_t": ts(rec["order_t"]), "A": _num(rec["A"]), "B0": _num(rec["B0"]),
           "atr": _num(rec["atr"]), "entry0": _num(rec["entry0"]), "stop0": _num(rec["stop0"]),
           "target0": _num(rec["target0"]), "cancel_by": ts(rec["cancel_by"]), "rule_sha": RULE_SHA}
    if setup is not None:
        sgn = 1 if rec["side"] == "long" else -1
        row.update(swing_t=ts(h4[setup["level_i"]][0]), swing_px=_num(sgn * setup["level"]),
                   break_t=ts(h4[setup["break_i"]][0]))
    return row


def _end_row(rec, rate_at):
    row = dict.fromkeys(TRADE_FIELDS, "")
    row.update({"rule_id": rec["rule_id"], "key": rec["key"], "row": END, "outcome": rec["outcome"],
                "decided_t": ts(rec["decided_t"]), "fill_t": ts(rec["fill_t"]), "exit_t": ts(rec["exit_t"]),
                "exit_how": rec["exit_how"] or "", "exit_detail": rec["exit_detail"] or "", "rule_sha": RULE_SHA})
    for col in ("B", "entry", "stop", "target", "fill_px", "exit_px", "gross_r", "cost_r", "r"):
        row[col] = _num(rec[col])
    if rec["fill_t"] is not None:
        row["fed_rate"] = _num(rate_at(rec["fill_t"]))
        as_of = getattr(rate_at, "as_of", None)
        row["rate_as_of"] = as_of(rec["fill_t"]) if as_of else ""
    return row


def _differ(old, new, cols):
    return {c: (old.get(c, ""), new[c]) for c in cols if (old.get(c) or "") != new[c]}


def _month_said(t):
    return trend_record.say(month_in_force(t))


def _latest_end(order_t, h4_times, h1_times):
    """The latest an order whose end was never written can hold the slot: filled in the last 15 minutes before its
    deadline (the close of the 30th 4-hour candle after the break) and held the full 120 one-hour candles. NEVER when
    the candles do not reach that far yet: it may still be open."""
    b = bisect.bisect_left(h4_times, order_t - R.H4BAR) + R.WINDOW_H4
    if b >= len(h4_times):
        return R.NEVER
    k = bisect.bisect_right(h1_times, h4_times[b] + R.H4BAR - R.Q) - 1 + R.HOLD_H1
    return h1_times[k] + R.H1BAR if k < len(h1_times) else R.NEVER


def slot_free_at(written, first, h4_times, h1_times):
    """When the rule's one-at-a-time slot is free again, for a window whose first 15-minute candle opens at `first`:
    the latest end among the written orders that began before it (the written end, or else _latest_end). None when
    no written order began before the window (the first run: the record starts with the window)."""
    ended = {r["key"]: r for r in written.get("trades", []) if r.get("row") == END and r.get("decided_t")}
    free = None
    for o in written.get("orders", []):
        try:
            t = _when(o["order_t"])
        except (KeyError, ValueError):
            continue
        if t >= first:
            continue
        at = _when(ended[o["key"]]["decided_t"]) if o["key"] in ended else _latest_end(t, h4_times, h1_times)
        free = at if free is None else max(free, at)
    return free


def record_step(now, bars, side_at, rate_at, written):
    """What this run adds to the ledgers. Pure: no file, network or clock.

    bars: the rule's candles (gold_pullback_rule.replay); side_at(t): "long", "short", None or UNKNOWN; rate_at(t):
    the Fed rate (%), optionally with .as_of(t); written: {"orders", "trades", "checks": [rows as read back]}.
    Returns {"orders", "trades", "checks": new rows to append, in order; "disagreements": written rows a replay now
    contradicts; "pending": orders and setups waiting for a side; "missed": the MISSED rows among the new trade rows;
    "random_waiting": trades whose random entries are not all over yet; "stranded": written orders that started
    before the window and never ended; "replay": the replay's records (the current state, for the page)}."""
    out = {k: [] for k in ("orders", "trades", "checks", "disagreements", "pending", "missed", "random_waiting", "stranded")}
    out["replay"] = []
    conv = R.weekend_rule(bars)
    q = _rows(conv["M15"])
    if not q:
        return out
    q_times, h1_times, h4, d = [b[0] for b in q], list(conv["H1"]["t"]), _rows(conv["H4"]), _rows(conv["D"])
    first, stamp = q_times[0], ts(now)

    # An order that began before the window can still hold the slot (final review C1): the replay is told there is no
    # side before the slot frees. replay() skips a setup with no side before it looks at the slot, and a skipped setup
    # never moves the slot, so this is the full replay's own state at the window's edge. The frozen rule is unchanged.
    free_at = slot_free_at(written, first, [b[0] for b in h4], h1_times)

    def blocked(t):
        return free_at is not None and t < free_at

    def plain(t):
        s = side_at(t)
        return None if s == UNKNOWN or blocked(t) else s

    def late(t):
        return LATE if now - t > LATE_AFTER else ""

    recs = R.replay(bars, plain, rate_at, EARLIEST, FAR)
    out["replay"] = recs
    setups = {(s["order_t"], s["side"]): s for s in R.build_setups(h4, R.session_table(d))}

    w_orders, w_ends, w_random, w_missed = {}, {}, {}, set()
    for r in written.get("orders", []):
        w_orders.setdefault(r["key"], r)
    for r in written.get("trades", []):
        if r["row"] == END:
            w_ends.setdefault(r["key"], r)
        elif r["row"] == RANDOM:
            w_random.setdefault(r["key"], r)
        elif r["row"] == MISSED:
            w_missed.add(r["missed_from"])

    def disagree(key, row, fields, why):
        out["disagreements"].append({"key": key, "row": row, "fields": fields, "why": why})

    seen = set()
    for rec in recs:
        key = rec["key"]
        seen.add(key)
        orow = _order_row(rec, setups.get((rec["order_t"], rec["side"])), h4)
        if key in w_orders:
            diff = _differ(w_orders[key], orow, ORDER_SAME)
            if diff:
                disagree(key, "order", diff, "the candles now give this order other numbers; the written row stands")
        else:
            out["orders"].append({**orow, "written_at": stamp, "late": late(rec["order_t"])})
        waiting = rec["outcome"] == "cancelled" and side_at(rec["decided_t"]) == UNKNOWN
        if not finished(rec) or waiting:
            if waiting:
                out["pending"].append({"key": key, "since": rec["decided_t"], "why": (
                    f"The order from {to_display(rec['order_t'])} waits: the trend record has no line yet for "
                    f"{_month_said(rec['decided_t'])}, so it is not known whether the order still stands.")})
            if key in w_ends:
                disagree(key, END, {}, "an end is written for an order the candles now say has not ended")
            continue
        erow = _end_row(rec, rate_at)
        if key in w_ends:
            diff = _differ(w_ends[key], erow, END_SAME)
            if diff:
                disagree(key, END, diff, "the candles now end this order differently; the written row stands")
        else:
            out["trades"].append({**erow, "written_at": stamp, "late": late(rec["decided_t"])})
        if rec["outcome"] != "filled":
            continue
        sgn = 1 if rec["side"] == "long" else -1
        fi = bisect.bisect_left(q_times, rec["fill_t"])
        got = random_entries(q, h1_times, rec["side"], fi, rec["fill_t"], sgn * rec["fill_px"],
                             sgn * (rec["entry"] - rec["stop"]), sgn * rec["target"], side_at, rate_at,
                             random.Random(seed_of(key)))
        if got is None:
            if key not in w_random:
                out["random_waiting"].append(key)
            continue
        rrow = {**dict.fromkeys(TRADE_FIELDS, ""), "rule_id": rec["rule_id"], "key": key, "row": RANDOM,
                "random_r": _num(got[0]), "random_n": str(got[1]), "random_seed": str(seed_of(key)), "rule_sha": RULE_SHA}
        if key in w_random:
            diff = _differ(w_random[key], rrow, RANDOM_SAME)
            if diff:
                disagree(key, RANDOM, diff, "the candles now give other random entries; the written row stands")
        else:
            out["trades"].append({**rrow, "written_at": stamp})

    # setups not taken because their month's side is not known yet
    for (order_t, side), s in sorted(setups.items(), key=lambda kv: kv[0][0]):
        if order_t >= first and not blocked(order_t) and s["atr"] is not None and s["A"] is not None \
                and side_at(order_t) == UNKNOWN:
            out["pending"].append({"key": f"{order_t:%Y-%m-%dT%H:%MZ} {side}", "since": order_t, "why": (
                f"A {'buy' if side == 'long' else 'sell'} setup at {to_display(order_t)} waits for the trend "
                f"record's line for {_month_said(order_t)}.")})
    waiting_keys = {p["key"] for p in out["pending"]}
    for key, row in w_orders.items():
        try:
            t = _when(row["order_t"])
        except (KeyError, ValueError):
            continue
        if key not in seen and key not in waiting_keys and t >= first:
            disagree(key, "order", {}, "a written order is no longer found in the candles; the written row stands")

    # MISSED: order times between the last check and the window's first candle were never looked at
    ended = set(w_ends) | {r["key"] for r in out["trades"] if r["row"] == END}
    out["stranded"] = sorted(k for k, r in w_orders.items()
                             if k not in ended and r.get("order_t") and _when(r["order_t"]) < first)
    checks = [_when(r["last_order_time"]) for r in written.get("checks", []) if r.get("last_order_time")]
    last_check = max(checks, default=None)
    closes = [b[0] + R.H4BAR for b in h4]
    if last_check is not None and first > last_check and \
            (not h4 or h4[0][0] > last_check or any(last_check < c < first for c in closes)) and \
            ts(last_check) not in w_missed:
        note = "never looked at; never filled in later"
        if out["stranded"]:
            note += "; orders left without an end: " + ", ".join(out["stranded"])
        m = {**dict.fromkeys(TRADE_FIELDS, ""), "rule_id": R.RULE_ID, "key": f"{MISSED} {ts(last_check)}", "row": MISSED,
             "missed_from": ts(last_check), "missed_to": ts(first), "written_at": stamp, "rule_sha": RULE_SHA, "note": note}
        out["trades"].append(m)
        out["missed"].append(m)
    if closes and (last_check is None or closes[-1] > last_check):
        out["checks"].append({"rule_id": R.RULE_ID, "written_at": stamp, "first_candle": ts(first),
                              "last_order_time": ts(closes[-1]), "last_candle_close": ts(q_times[-1] + R.Q),
                              "rule_sha": RULE_SHA})
    return out


# ── one run: candles in, rows out (the I/O around record_step) ───────────────

class NoBars(Exception):
    """Gold's candles could not be read. The message is plain, for the page."""


_TF_NAMES = {"D": "daily", "H4": "4-hour", "H1": "1-hour", "M15": "15-minute"}


def fetch_bars(count=WINDOW):
    """The last `count` finished mid candles of each timeframe from OANDA, as the rule's candles."""
    import oanda_feed
    out = {}
    for tf, get in (("D", oanda_feed.get_daily_bars), ("H4", oanda_feed.get_h4_bars),
                    ("H1", oanda_feed.get_hourly_bars), ("M15", oanda_feed.get_m15_bars)):
        df = get("XAU_USD", count=count)
        if df is None or len(df) == 0:
            raise NoBars(f"gold's {_TF_NAMES[tf]} candles could not be read ({oanda_feed.last_error() or 'no reason given'})")
        out[tf] = {"t": [ts_.to_pydatetime().astimezone(UTC) for ts_ in df.index],
                   **{k: [float(v) for v in df[col]] for k, col in (("O", "Open"), ("H", "High"), ("L", "Low"), ("C", "Close"))}}
    return out


def _practice_inputs(now):
    return trend_record.gold_closes(), trend_record.bill_rates(month_in_force(now))


def _read(path, fields):
    """The ledger's rows; refused (ValueError) when its header is not the writer's, so no row lands in the wrong column."""
    if not os.path.exists(path) or os.path.getsize(path) == 0:
        return []
    with open(path, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        if list(reader.fieldnames or []) != fields:
            raise ValueError(f"{os.path.basename(path)}'s header is not the watcher's; nothing was added to it")
        return list(reader)


def counts(orders, trades):
    end_rows = [r for r in trades if r["row"] == END]
    filled = [r for r in end_rows if r["outcome"] == "filled"]
    return {"orders": len(orders), "ends": len(end_rows), "trades": len(filled),
            "late": sum(r["late"] == LATE for r in orders + end_rows),
            "missed": sum(r["row"] == MISSED for r in trades), "random": sum(r["row"] == RANDOM for r in trades),
            "total_r": sum(float(r["r"]) for r in filled)}


def _plain(reason):
    said = str(reason).split(" [")[0]
    return said[:1].upper() + said[1:]


def run_record(now, fetch=None, project_dir="", practice=None):
    """One run of the record. Returns a summary for the page and the messages (Tasks 4-5); `ok` is False whenever
    nothing, or not everything, could be written, and `reason` / `errors` say why."""
    out = {"ok": False, "reason": None, "source": None, "side": None, "side_reason": None, "files": None,
           "written": dict.fromkeys(LEDGERS, 0), "late": 0, "missed": [], "disagreements": [], "pending": [],
           "random_waiting": [], "stranded": [], "errors": [], "replay": [], "counts": {}}
    have = rule_hash()
    if have != RULE_SHA:
        out["reason"] = (f"The frozen rule's file has changed (fingerprint {have[:12]}, pinned {RULE_SHA[:12]}), so "
                         f"nothing was written. A changed rule is a new candidate with its own empty record.")
        return out
    here = lambda name: os.path.join(project_dir, name)
    try:
        book = trend_record.read(here(trend_record.RECORD))
    except (OSError, ValueError, KeyError) as e:
        out["reason"] = f"The trend record could not be read ({e}), so nothing was written."
        return out
    source = mode_at(now, book)
    closes = rates = None
    if source == PRACTICE:
        try:
            closes, rates = (practice or _practice_inputs)(now)
        except trend_record.NotReady as e:
            out.update(source=source, reason=f"No practice side: {_plain(e)}. Nothing was written.")
            return out
    side, _, why = side_in_force(now, book, closes, rates)
    files = {k: here(v) for k, v in FILES[source].items()}
    out.update(source=source, side=side, side_reason=why, files=files)
    try:
        bars = (fetch or fetch_bars)()
    except NoBars as e:
        out["reason"] = f"No candles: {e}. Nothing was written; the next run tries again."
        return out
    if not bars or any(not (bars.get(tf) or {}).get("t") for tf in R.TIMEFRAMES):
        out["reason"] = "No candles: gold's candles came back empty. Nothing was written; the next run tries again."
        return out
    side_at = side_source(now, book, closes, rates)
    try:
        with ExitStack() as held:
            for k in LEDGERS:
                held.enter_context(ledger_io.locked(files[k]))
            written = {k: _read(files[k], FIELDS[k]) for k in LEDGERS}
            got = record_step(now, bars, side_at, FedRate(read_fed(here(RELEASE_LOG))), written)
            for k in LEDGERS:
                for row in got[k]:
                    ledger_io.append_row(files[k], FIELDS[k], row)
                    out["written"][k] += 1
                    out["late"] += row.get("late") == LATE
                written[k] += got[k]
    except (OSError, ValueError, KeyError, csv.Error, ledger_io.LedgerLockTimeout) as e:
        out["errors"].append(f"the record could not be written: {e}")
        return out
    out.update({k: got[k] for k in ("missed", "disagreements", "pending", "random_waiting", "stranded", "replay")})
    out["counts"] = counts(written["orders"], written["trades"])
    out["ok"] = True
    return out


# ── stages (Task 4) ──────────────────────────────────────────────────────────
# gold_watcher_spec.md Part 1 (the stages table) and §2.3. A stage is read from the frozen replay's state each run;
# nothing about it is stored except in the message log. NEARING (the latest 15-minute close within a quarter of the
# order's daily range of the current order line) is for the page and the messages only: it never changes the rule.
# The table's stages, and CANCELLED for an order the trend record took down while it waited (the side changed, or the
# record gave no side): the replay has those two endings too, and they are said plainly rather than hidden.

QUIET, FORMING, NEARING, FILLED, SKIPPED = "QUIET", "SETUP FORMING", "NEARING", "FILLED", "SKIPPED"
WON, STOPPED, TIME_UP, MOVED_ON, NO_PULLBACK, CANCELLED = ("WON", "STOPPED", "TIME UP", "MOVED ON WITHOUT US",
                                                           "NO PULLBACK IN TIME", "CANCELLED")
STAGES = (QUIET, FORMING, NEARING, FILLED, SKIPPED, WON, STOPPED, TIME_UP, MOVED_ON, NO_PULLBACK, CANCELLED)
ENDINGS = (SKIPPED, WON, STOPPED, TIME_UP, MOVED_ON, NO_PULLBACK, CANCELLED)
NEAR_ATR = 0.25                       # a choice, not a tested number (spec Part 1): it only decides the heads-up
_EXITS = {"open": FILLED, "target": WON, "stop": STOPPED, "time": TIME_UP}
_UNFILLED = {"left without a pullback": MOVED_ON, "no pullback in time": NO_PULLBACK, "below 1:3": SKIPPED,
             "opened through stop": SKIPPED, "cancelled": CANCELLED, "side changed": CANCELLED}


def near(rec, last_close):
    """The latest 15-minute close is within NEAR_ATR daily ranges of the order's current order line."""
    if last_close is None or rec.get("entry") is None or not rec.get("atr"):
        return False
    return abs(last_close - rec["entry"]) <= NEAR_ATR * rec["atr"]


def stage(rec, last_close=None, pending=False):
    """The stage of one replay record (None: no setup, QUIET). pending: the record's order waits for the trend record's
    line (run_record's "pending"); the replay stopped following it at the month's start, so it stays SETUP FORMING."""
    if rec is None:
        return QUIET
    o = rec["outcome"]
    if pending:
        return FORMING
    if o == "open":
        return NEARING if near(rec, last_close) else FORMING
    if o == "filled":
        if rec.get("exit_how") not in _EXITS:
            raise ValueError(f"a filled trade with an exit not known to the stages: {rec.get('exit_how')!r}")
        return _EXITS[rec["exit_how"]]
    if o not in _UNFILLED:
        raise ValueError(f"an outcome not known to the stages: {o!r}")
    return _UNFILLED[o]


def stages_reached(rec, now, last_close=None, pending=False):
    """[(stage, when)] the record has passed through, in order: SETUP FORMING at the order time, NEARING when it is
    near now (seen at `now`), FILLED at the close of the fill candle, and its ending at its decision time."""
    now_stage = stage(rec, last_close, pending)
    out = [(FORMING, rec["order_t"])]
    if now_stage == NEARING:
        out.append((NEARING, now))
    if rec["outcome"] == "filled" and not pending:
        out.append((FILLED, rec["fill_t"] + R.Q))
    if now_stage in ENDINGS:
        out.append((now_stage, rec["decided_t"]))
    return out


# ── the words: one setup's stage, for the page and the messages ──────────────

NOT_PROVEN = "Not proven: a forward record, not a recommendation."
NOT_ADVICE = "This is a record of a rule, not a recommendation."


def usd(v):
    return f"${v:,.2f}"


def side_words(side):
    return "buy side (trend up)" if side == "long" else "sell side (trend down)"


def _when_said(t):
    return to_display(t, "day_date")


def pays(rec):
    """Reward to risk at the current order line, as the rule's 1:3 test works it out (spread included)."""
    sgn = 1 if rec["side"] == "long" else -1
    z, stop, target = rec["entry"], rec["stop"], rec["target"]
    spread = R.spread_of(z)
    return (sgn * (target - z) - spread) / (sgn * (z - stop) + spread)


def _result(r):
    if r is None:
        return "result not worked out"
    return f"{'a gain' if r >= 0 else 'a loss'} of {abs(r):.2f} times the risk, after costs"


def stage_lines(rec, name, now=None, last_close=None):
    """Plain sentences for one stage of one record."""
    buy = rec["side"] == "long"
    act, way, goes = ("buy", "up", "rising") if buy else ("sell", "down", "falling")
    levels = f"Stop {usd(rec['stop'])}. Target {usd(rec['target'])}."
    if name in (FORMING, NEARING):
        if rec["outcome"] == "open":
            out = [f"Order level: {act} at {usd(rec['entry'])} (moves {way} while gold keeps {goes}).",
                   f"{levels} Pays {pays(rec):.1f} to 1 right now."]
        else:
            out = [f"Order level: {act} at {usd(rec['entry'])}. {levels} Pays {pays(rec):.1f} to 1."]
        if name == FORMING:
            out.insert(0, f"A 4-hour candle closed beyond the last swing {'high' if buy else 'low'}: the setup started "
                          f"{_when_said(rec['order_t'])}.")
        elif last_close is not None:
            out.insert(0, f"Price {usd(last_close)} is {usd(abs(last_close - rec['entry']))} from the order level, within "
                          f"a quarter of a day's usual range ({usd(NEAR_ATR * rec['atr'])}).")
        return out
    t = _when_said(rec["decided_t"]) if rec.get("decided_t") else ""
    if name == FILLED:
        return [f"Filled: {act} at {usd(rec['fill_px'])} by {_when_said(rec['fill_t'] + R.Q)}.",
                f"{levels} Out at the close of the 120th hour if neither is reached."]
    if name == WON:
        return [f"Target reached at {usd(rec['exit_px'])}, {t}: {_result(rec['r'])}."]
    if name == STOPPED:
        gap = " (gold opened past the stop)" if rec.get("exit_detail") == "stop_gap" else ""
        return [f"Stopped at {usd(rec['exit_px'])}{gap}, {t}: {_result(rec['r'])}."]
    if name == TIME_UP:
        return [f"Out at the 120-hour limit at {usd(rec['exit_px'])}, {t}: {_result(rec['r'])}."]
    if name == SKIPPED:
        if rec["outcome"] == "below 1:3":
            return [f"Price reached the order level by {t}, but the trade paid less than 3 to 1 there, so no order."]
        return [f"Price jumped straight through to the stop by {t}, so no fill."]
    if name == MOVED_ON:
        return [f"Price reached the target area by {t} before any pullback: a continuation, not a pullback. No trade."]
    if name == NO_PULLBACK:
        return [f"No pullback to the order level in 30 four-hour candles, by {t}. No trade."]
    if name == CANCELLED:
        if rec["outcome"] == "side changed":
            return [f"The trend record turned to the other side, {t}, so the waiting order was taken down. No trade."]
        return [f"The trend record gave no side, {t}, so the waiting order was taken down. No trade."]
    raise ValueError(f"no words for the stage {name!r}")


# ── the page (Task 4): logs/watcher/latest.txt ───────────────────────────────
# gold_watcher_spec.md §2.3; AGENTS.md rules 4, 8 and 9. Rewritten each run. A run that did not complete never reads
# as a quiet market: it says so first, and shows no counts rather than zeros.

PAGE = os.path.join("logs", "watcher", "latest.txt")
STALE_AFTER_MIN = 30
TOO_FEW = 20
_FILE_WORDS = {"pullback_orders.csv": "the order ledger", "pullback_trades.csv": "the trade ledger",
               "pullback_checks.csv": "the checks ledger", "practice_orders.csv": "the practice order ledger",
               "practice_trades.csv": "the practice trade ledger", "practice_checks.csv": "the practice checks ledger",
               "watcher_messages.csv": "the message log", "trend_record.csv": "the trend record",
               "release_actuals_log.csv": "the release record", "calendar.csv": "the calendar"}


def say_plainly(text):
    """Words from elsewhere (an error, a reason) made safe for the page: known file names said in words, and any
    other internal name's underscores turned to spaces (AGENTS.md rule 4)."""
    import re
    s = str(text)
    for name, words in _FILE_WORDS.items():
        s = re.sub(r"[^\s'\"(]*" + re.escape(name), words, s)
    return re.sub(r"\b([A-Za-z]+)_(?=[A-Za-z0-9])", r"\1 ", s)


def last_swings(bars):
    """The last confirmed 4-bar swing high and low of the 4-hour candles, by the frozen rule's own swing function:
    {"high", "high_t", "low", "low_t"} (a side None when there is none), or None without candles."""
    h4 = (bars or {}).get("H4") or {}
    if not h4.get("t"):
        return None
    hs = R.swing_highs(h4["H"], R.K4)
    ls = R.swing_highs([-x for x in h4["L"]], R.K4)
    return {"high": h4["H"][hs[-1]] if hs else None, "high_t": h4["t"][hs[-1]] if hs else None,
            "low": h4["L"][ls[-1]] if ls else None, "low_t": h4["t"][ls[-1]] if ls else None}


def last_close(bars):
    c = ((bars or {}).get("M15") or {}).get("C") or []
    return c[-1] if c else None


def next_release(now, calendar):
    """One sentence: the next high-impact US release, or which kind of 'none' it is (rule 9)."""
    from desks import news
    from news_gate import covered_through
    rows, problem = calendar if calendar is not None else (None, "the calendar was not read")
    if rows is None:
        return f"The calendar could not be read: {say_plainly(problem)}. The next release is not known."
    timed = news.events(rows)
    if not timed:
        return "The calendar holds no event with a readable time, so the next release is not known."
    ahead = [(t, r) for t, r in timed if t > now]
    if ahead:
        t, r = ahead[0]
        return f"Next high-impact US release: {(r.get('event') or '').strip()}, {to_display(t, 'day_date')}."
    through = covered_through(timed[-1][0].replace(tzinfo=None)).replace(tzinfo=UTC)
    if now > through:
        return (f"The calendar only covers up to {to_display(through, 'day_date')}, so the next release is not known "
                f"(it is fetched on Sundays).")
    return (f"No high-impact US release is left in the calendar, which covers up to "
            f"{to_display(through, 'day_date')}.")


def _current(summary, closes):
    """(the record shown as 'now' or None, the last ended record or None)."""
    recs = summary.get("replay") or []
    pending = {p["key"] for p in summary.get("pending") or []}
    if not recs:
        return None, None
    last = recs[-1]
    if last["key"] in pending or stage(last, closes) not in ENDINGS:
        ended = next((r for r in reversed(recs[:-1]) if r["key"] not in pending), None)
        return last, ended
    return None, last


def render_page(now, summary, bars=None, calendar=None, messages=None, gold_is_open=None):
    """The "where we are" page, as text. summary: run_record's; bars: this run's candles (or None); calendar:
    desks.news.read_calendar's (rows, problem); messages: message_counts' dict (None: the log was not read)."""
    import market_basics
    is_open = market_basics.gold_open(now) if gold_is_open is None else gold_is_open
    if is_open:
        head = [f"Run: {to_display(now)}. The watcher runs every 15 minutes while gold is open and the Mac is awake; if "
                f"this time is more than {STALE_AFTER_MIN} minutes old while gold is open and the Mac is awake, the "
                f"watcher is not running.", "Gold is open now."]
    else:
        # final review I1: with the close checked the job does not run, so this page stays as it is until gold opens
        opens = market_basics._market_status(_now=now).get("next_open_utc")
        when = to_display(datetime.fromisoformat(opens)) if opens else "not known"
        head = [f"Run: {to_display(now)}.",
                "Gold is closed now (the weekend, a holiday, or the daily 5 to 6 PM New York break). The watcher stops "
                f"once the candles up to the close are checked, and runs again when gold opens, {when}; until then "
                "this page stays as it is."]
    lines = ["GOLD WATCHER: where we are"] + head
    ok = bool(summary.get("ok"))
    problems = [say_plainly(summary["reason"])] if summary.get("reason") else []
    problems += [say_plainly(e) for e in summary.get("errors") or []]
    if not ok or problems:
        lines += ["", "THIS RUN DID NOT COMPLETE" if not ok else "PROBLEMS THIS RUN"]
        lines += [f"- {p[:1].upper() + p[1:]}" for p in problems] or ["- No reason was given."]
        if not ok:
            lines.append("- So the stage below is not known this run, and nothing new was written or sent.")

    source, side = summary.get("source"), summary.get("side")
    lines += ["", "THE SIDE"]
    if side in ("long", "short"):
        lines.append(f"{side_words(side)[:1].upper() + side_words(side)[1:]}. Source: {source}.")
    else:
        lines.append(f"No side now, so the rule takes no new orders. Source: {source or 'none'}.")
    if summary.get("side_reason"):
        lines.append(say_plainly(summary["side_reason"]))
    if source == PRACTICE:
        lines.append("PRACTICE: nothing here is graded. Practice orders still open when the graded record starts on "
                     "4 Jan 2027 are left unfinished in the practice files.")

    lines += ["", "PRICE AND THE LAST SWINGS (4-hour candles, 4 on each side)"]
    sw, close = last_swings(bars), last_close(bars)
    if sw is None:
        lines.append("No candles this run, so the swings and the price are not known.")
    else:
        for word in ("high", "low"):
            lines.append(f"Swing {word} {usd(sw[word])} (4-hour candle from {_when_said(sw[word + '_t'])})."
                         if sw[word] is not None else f"No confirmed swing {word} in the candles seen.")
        if close is not None:
            lines.append(f"Last price {usd(close)} (15-minute close at "
                         f"{_when_said(bars['M15']['t'][-1] + R.Q)}).")

    lines += ["", "THE STAGE"]
    if not ok:
        lines.append("Not known this run (see above).")
    else:
        pending = {p["key"]: p for p in summary.get("pending") or []}
        now_rec, ended = _current(summary, close)
        if now_rec is not None:
            name = stage(now_rec, close, now_rec["key"] in pending)
            lines.append(f"Stage now: {name}, {side_words(now_rec['side'])}.")
            lines += stage_lines(now_rec, name, now, close)
            if name == FORMING and now_rec["outcome"] == "open" and close is not None:
                lines.append(f"Price is {usd(abs(close - now_rec['entry']))} from the order level; NEARING is within "
                             f"{usd(NEAR_ATR * now_rec['atr'])} (a quarter of a day's usual range).")
            if now_rec["key"] in pending:
                lines.append(say_plainly(pending[now_rec["key"]]["why"]))
        elif ended is not None:
            lines.append(f"Stage now: QUIET since {_when_said(ended['decided_t'])}: no setup on the trend's side since "
                         f"the last one ended.")
        else:
            first = ((bars or {}).get("M15") or {}).get("t") or []
            since = f", back to {to_display(first[0])}" if first else ""
            lines.append(f"Stage now: QUIET: no setup on the trend's side in the candles seen{since}.")
        if ended is not None:
            name = stage(ended)
            lines.append(f"Last setup: {name}, {side_words(ended['side'])}, started {_when_said(ended['order_t'])}.")
            lines += stage_lines(ended, name)
        others = [p for k, p in pending.items() if now_rec is None or k != now_rec["key"]]
        lines += [say_plainly(p["why"]) for p in others]

    lines += ["", "NEXT BIG US RELEASE", next_release(now, calendar)]

    c = summary.get("counts") or {}
    lines += ["", "THE RECORD" + (" (PRACTICE: not graded)" if source == PRACTICE else "")]
    if not ok or not c:
        lines.append("The record could not be read this run, so no counts are shown (not zero: unknown).")
    else:
        lines += [f"Orders {c['orders']}, trades {c['trades']}, total {c['total_r']:+.2f} R so far (R: results in units "
                  f"of the amount risked on each trade). Too few to mean anything before {TOO_FEW} trades.",
                  f"Written late: {c['late']}. Missed stretches: {c['missed']}.",
                  f"Waiting for the trend record's line: {len(summary.get('pending') or [])}. "
                  f"Disagreements with revised candles: {len(summary.get('disagreements') or [])}. "
                  f"Orders left without an end: {len(summary.get('stranded') or [])}. "
                  f"Trades waiting for their random-entry comparison: {len(summary.get('random_waiting') or [])}."]

    lines += ["", "MESSAGES"]
    if messages is None:
        lines.append("The message log could not be read this run, so the message counts are not known.")
    else:
        lines.append(f"Queued this run: {messages['queued']}. Held for quiet hours: {messages['held']}. "
                     f"Muted, never sent: {messages['muted']}.")
        lines.append(f"Sent by iMessage: {messages['sent']}. Sent as a Mac banner instead (the iMessage failed): "
                     f"{messages['fell_back']}. Queued but never reported sent: {messages['unconfirmed']}.")
    lines += ["", NOT_ADVICE]
    return "\n".join(lines) + "\n"


def _replace(path, text):
    """Write a whole file by a temporary file and a rename, so a reader never sees half of it."""
    folder = os.path.dirname(path)
    if folder:
        os.makedirs(folder, exist_ok=True)
    tmp = os.path.join(folder, f".{os.path.basename(path)}.tmp")
    with open(tmp, "w", encoding="utf-8") as f:
        f.write(text)
    os.replace(tmp, path)


def write_page(text, path=PAGE):
    """The page is a convenience copy, not a ledger: it is replaced each run."""
    _replace(path, text)



# ── the message queue (Task 5) ───────────────────────────────────────────────
# gold_watcher_spec.md §2.4 and §2.9 items 1, 5 and 6; AGENTS.md rule 12. Each run, every stage a setup reached that
# is not in the message log yet is queued once, one message per setup naming its new stages in order. Python never
# sends: it writes logs/watcher/outbox.txt and the shell wrapper sends each block, then reports SENT or FELL BACK with
# mark_sent. watcher_messages.csv is append-only, through ledger_io; a key's status is its latest row.
#   - Quiet hours, 9:00 PM to 4:00 AM PT: a message is HELD, and the first run at or after 4:00 AM PT sends every held
#     message as ONE combined message (its own key, OVERNIGHT <time>).
#   - ALERTS_MUTED present when a message is queued: MUTED, logged and never sent, even after the mute is lifted.
#   - Stages that happened before the watcher's first run (its first check row) are history: on the page, never sent.
#   - A run whose record failed (the rule's hash refused, no candles, a ledger not written) queues nothing; a message
#     log that cannot be written queues nothing, and the error goes on the page.
#   - A stage change is queued at the first run that sees it, even in the daily break or after Friday's close (§2.9
#     item 6); a closed market's unchanged state queues nothing, because nothing in it is new.

MESSAGES_FILE = "watcher_messages.csv"
MESSAGE_FIELDS = ["key", "stage", "due_t", "status", "written_at", "text"]
QUEUED, SENT, FELL_BACK, MUTED, HELD = "QUEUED", "SENT", "FELL BACK", "MUTED", "HELD"
OVERNIGHT = "OVERNIGHT"
OUTBOX = os.path.join("logs", "watcher", "outbox.txt")
BLOCK = "==="                         # an outbox line starting with this heads a message: "=== <key>"
MUTE_FILE = "ALERTS_MUTED"            # scripts/notify.sh's switch (docs/specs/alert_mute_spec.md)
QUIET_FROM, QUIET_TO = 21, 4          # 9:00 PM to 4:00 AM PT
PT_ZONE = trend_record.PT
JOIN = " + "


def is_muted(project_dir=""):
    return os.path.exists(os.path.join(project_dir, MUTE_FILE))


def quiet_hours(now):
    h = now.astimezone(PT_ZONE).hour
    return h >= QUIET_FROM or h < QUIET_TO


def release_at(now):
    """4:00 AM PT ending the quiet hours `now` is in."""
    here = now.astimezone(PT_ZONE)
    day = here.date() + timedelta(days=1 if here.hour >= QUIET_FROM else 0)
    return datetime(day.year, day.month, day.day, QUIET_TO, tzinfo=PT_ZONE)


def watching_since(summary):
    """When the watcher began for this run's source: the first check row's written_at, or None."""
    path = (summary.get("files") or {}).get("checks")
    if not path:
        return None
    try:
        rows = _read(path, CHECK_FIELDS)
    except (OSError, ValueError, csv.Error):
        return None
    got = [_when(r["written_at"]) for r in rows if r.get("written_at")]
    return min(got) if got else None


def _order_key(row):
    return row["key"][:-(len(row["stage"]) + 1)] if row["key"].endswith(" " + row["stage"]) else row["key"]


def logged_stages(log):
    """{(order key, stage)} every stage the log holds, whatever its status: each is handled, never queued again."""
    out = set()
    for r in log:
        if r["stage"] != OVERNIGHT:
            out.update((_order_key(r), s) for s in r["stage"].split(JOIN))
    return out


def changes(now, summary, logged, since, last_close=None):
    """[(record, [(stage, when)])]: each setup's stages that are new (not logged) and not history (at or after
    `since`), in the replay's order."""
    pending = {p["key"] for p in summary.get("pending") or []}
    ended = {k for k, s in logged if s in ENDINGS}      # final review M5: one ending per order, never a second
    out = []
    for rec in summary.get("replay") or []:
        if rec["key"] in ended:
            continue
        reached = stages_reached(rec, now, last_close, rec["key"] in pending)
        new = [(s, t) for s, t in reached if t >= since and (rec["key"], s) not in logged]
        if new:
            out.append((rec, new))
    return out


def message_text(rec, new, source, now, last_close=None):
    """One setup's new stages as one message: the stages named in order, the levels, the times in 12-hour PT, and
    the "Not proven" line last. PRACTICE first when it is practice."""
    names = [s for s, _ in new]
    head = f"GOLD {', then '.join(names)} — {side_words(rec['side'])}"
    lines = [("PRACTICE — " if source == PRACTICE else "") + head]
    for name in names:
        lines += stage_lines(rec, name, now, last_close)
    first = min(t for _, t in new)
    if now - first > LATE_AFTER:
        lines.append(f"Seen late: this began {_when_said(first)}; the watcher saw it {_when_said(now)} "
                     f"(the Mac was asleep or the job did not run).")
    return "\n".join(lines + [NOT_PROVEN])


def combined_text(held):
    """The held messages as one, in the order they were held, each with its first line and details; one "Not proven"
    line at the end. PRACTICE first when any held message is practice."""
    practice = any(r["text"].startswith("PRACTICE — ") for r in held)
    lines = [("PRACTICE — " if practice else "") +
             f"GOLD OVERNIGHT — {len(held)} message{'s' if len(held) != 1 else ''} held during quiet hours "
             f"(9:00 PM to 4:00 AM PT)",
             "Each is as it was when held; the page has the levels now."]
    for k, r in enumerate(held, 1):
        body = [ln for ln in r["text"].split("\n") if ln != NOT_PROVEN]
        lines.append(f"{k}) {body[0]} (held from {_when_said(_when(r['written_at']))})")
        lines += body[1:]
    return "\n".join(lines + [NOT_PROVEN])


def unreleased(log, now):
    """HELD rows due by `now` that no combined message has carried yet. A held row is carried by the first OVERNIGHT
    row written at or after its due time (every held row then due goes into that one message)."""
    carried = [_when(r["written_at"]) for r in log if r["stage"] == OVERNIGHT and r["status"] in (QUEUED, MUTED)]
    out = []
    for r in log:
        if r["status"] != HELD:
            continue
        due = _when(r["due_t"])
        if due <= now and not any(w >= due for w in carried):
            out.append(r)
    return out


def queue_messages(now, summary, sent_log, muted, last_close=None, since=None):
    """Append this run's new messages to the message log (sent_log, a path) and return the rows written. Nothing is
    queued when the run's record did not complete; when the log cannot be written nothing is returned and the error
    is added to summary["errors"] for the page. since: when the watcher began (default: its first check row)."""
    if not summary.get("ok"):
        return []
    if since is None:
        since = watching_since(summary) or now
    stamp, quiet = ts(now), quiet_hours(now)
    try:
        with ledger_io.locked(sent_log):
            log = _read(sent_log, MESSAGE_FIELDS)
            rows = []
            if not quiet:
                held = unreleased(log, now)
                if held:
                    rows.append({"key": f"{OVERNIGHT} {stamp}", "stage": OVERNIGHT, "due_t": stamp,
                                 "status": MUTED if muted else QUEUED, "written_at": stamp, "text": combined_text(held)})
            for rec, new in changes(now, summary, logged_stages(log), since, last_close):
                names = JOIN.join(s for s, _ in new)
                rows.append({"key": f"{rec['key']} {names}", "stage": names,
                             "due_t": ts(release_at(now) if quiet and not muted else now),
                             "status": MUTED if muted else HELD if quiet else QUEUED, "written_at": stamp,
                             "text": message_text(rec, new, summary.get("source"), now, last_close)})
            for row in rows:
                ledger_io.append_row(sent_log, MESSAGE_FIELDS, row)
    except (OSError, ValueError, KeyError, csv.Error, ledger_io.LedgerLockTimeout) as e:
        summary.setdefault("errors", []).append(f"the messages could not be written, so none was sent: {e}")
        return []
    return rows


def outbox(rows, path=OUTBOX):
    """Write the outbox for the shell wrapper: one block per QUEUED message, headed by a line "=== <key>", then its
    text. Replaced every run (empty when nothing is queued), so a message is never in two runs' outboxes. Returns the
    number of messages in it."""
    out = []
    for r in rows:
        if r["status"] != QUEUED:
            continue
        if any(ln.startswith(BLOCK) for ln in r["text"].split("\n")):
            raise ValueError(f"a message line starts with {BLOCK!r}, which would split its block")
        out.append(f"{BLOCK} {r['key']}\n{r['text']}\n")
    _replace(path, "".join(out))
    return len(out)


def mark_sent(key, status, sent_log, now=None):
    """The wrapper's report for one queued message: SENT (iMessage) or FELL BACK (a Mac banner instead). Appended as a
    status row; never an edit. Refused for a key that is not a QUEUED message, or one already reported."""
    if status not in (SENT, FELL_BACK):
        raise ValueError(f"a message is reported SENT or FELL BACK, not {status!r}")
    now = now or datetime.now(UTC)
    with ledger_io.locked(sent_log):
        mine = [r for r in _read(sent_log, MESSAGE_FIELDS) if r["key"] == key]
        if not mine or mine[0]["status"] != QUEUED:
            raise ValueError(f"no queued message has the key {key!r}")
        if any(r["status"] in (SENT, FELL_BACK) for r in mine):
            raise ValueError(f"the message {key!r} was already reported")
        ledger_io.append_row(sent_log, MESSAGE_FIELDS, {"key": key, "stage": mine[0]["stage"], "due_t": mine[0]["due_t"],
                                                        "status": status, "written_at": ts(now), "text": ""})


def message_counts(log, now, queued_now=()):
    """The page's message counts from the log: queued this run, held and not yet carried, muted, sent, fell back, and
    queued earlier but never reported (a wrapper that did not report: said, never hidden)."""
    reported = {r["key"] for r in log if r["status"] in (SENT, FELL_BACK)}
    first = {}
    for r in log:
        first.setdefault(r["key"], r)
    return {"queued": sum(r["status"] == QUEUED for r in queued_now),
            "held": len(unreleased(log, FAR)),
            "muted": sum(r["status"] == MUTED for r in first.values()),
            "sent": sum(r["status"] == SENT for r in log),
            "fell_back": sum(r["status"] == FELL_BACK for r in log),
            "unconfirmed": sum(r["status"] == QUEUED and k not in reported and r["written_at"] != ts(now)
                               for k, r in first.items())}


def read_messages(sent_log):
    """The message log's rows, or None when it cannot be read (the page then says the counts are not known)."""
    try:
        return _read(sent_log, MESSAGE_FIELDS)
    except (OSError, ValueError, csv.Error):
        return None


# ── the job (Task 7): when a run is due, one run, the disagreement log, the heartbeat ──
# gold_watcher_spec.md §2.6 and §2.9 item 6; pullback_record_spec.md §2.3 and §2.6; AGENTS.md rules 8, 9 and 12.
# scripts/run_gold_watcher.py is the command line; scripts/scheduled_gold_watcher.sh runs it every 15 minutes and
# sends the outbox. Every path here is relative: the files land in the working folder (the project folder under
# launchd, a temp folder under scripts/reality_run.py).
#   - Due: whenever gold is open; with gold closed, until the candles up to its last close are checked (the job runs
#     once after each close, so the last candle is graded on time), and whenever held messages are due.
#   - A disagreement (a revised candle against a written row) is logged once in watcher_disagreements.csv: the replay
#     finds it again every run, and the same disagreement is never logged twice.

DISAGREEMENTS_FILE = "watcher_disagreements.csv"
DISAGREE_FIELDS = ["logged_at", "key", "row", "what", "why"]
LAST_RUN = os.path.join("logs", "watcher", "last_run.txt")
RAN, RAN_CLOSED, INCOMPLETE, CRASHED = 0, 3, 4, 5      # run_once's exit codes
COMPLETE_WORD, INCOMPLETE_WORD, CRASHED_WORD = "complete", "did not complete", "stopped on an unexpected error"
SLOT = timedelta(minutes=15)
CLOSE_LOOKBACK = timedelta(days=10)                   # longer than any closure gold has (AF-1's calendar)
GRACE = timedelta(hours=1)                            # the heartbeat lets a just-closed market's run happen first
WEEK = timedelta(days=7)


def _what(fields):
    return "; ".join(f"{c} {old or 'blank'} to {new or 'blank'}" for c, (old, new) in sorted(fields.items()))


def log_disagreements(now, disagreements, path=DISAGREEMENTS_FILE):
    """Append each disagreement not already logged; returns how many were new. The same disagreement (its key, row,
    what differs and why) is logged once, however many runs find it again."""
    if not disagreements:
        return 0
    new = 0
    with ledger_io.locked(path):
        seen = {(r["key"], r["row"], r["what"], r["why"]) for r in _read(path, DISAGREE_FIELDS)}
        for d in disagreements:
            row = {"logged_at": ts(now), "key": d["key"], "row": d["row"], "what": _what(d.get("fields") or {}),
                   "why": d["why"]}
            ident = (row["key"], row["row"], row["what"], row["why"])
            if ident in seen:
                continue
            ledger_io.append_row(path, DISAGREE_FIELDS, row)
            seen.add(ident)
            new += 1
    return new


def last_close_before(now, lookback=CLOSE_LOOKBACK):
    """When gold last closed at or before `now` (market_basics.gold_open: the weekend, a holiday or the daily 5 to
    6 PM New York break), or None when it did not close in the lookback. Closes fall on whole hours."""
    import market_basics
    t = now.astimezone(UTC).replace(second=0, microsecond=0)
    t -= timedelta(minutes=t.minute % 15)
    for _ in range(int(lookback / SLOT)):
        if market_basics.gold_open(t - SLOT) and not market_basics.gold_open(t):
            return t
        t -= SLOT
    return None


def last_checked(project_dir=""):
    """The close of the latest 4-hour candle the record has checked, in either the graded or the practice files, or
    None. A checks file whose header is not the watcher's raises (the caller fails open)."""
    got = []
    for source in (RECORD, PRACTICE):
        for r in _read(os.path.join(project_dir, FILES[source]["checks"]), CHECK_FIELDS):
            if r.get("last_order_time"):
                got.append(_when(r["last_order_time"]))
    return max(got, default=None)


def is_due(now, project_dir=""):
    """(due, why). Gold open: due. Gold closed: due until the candles up to its last close are checked, and when
    messages held for the quiet hours are due."""
    import market_basics
    if market_basics.gold_open(now):
        return True, "due: gold is open"
    closed, checked = last_close_before(now), last_checked(project_dir)
    if closed is not None and (checked is None or checked < closed):
        return True, f"due: gold closed {to_display(closed)} and its candles up to the close are not checked yet"
    if not quiet_hours(now) and unreleased(_read(os.path.join(project_dir, MESSAGES_FILE), MESSAGE_FIELDS), now):
        return True, "due: messages held for the quiet hours are due"
    return False, "not due: gold is closed and its candles up to the close are checked"


def _stamp(now, word, path=LAST_RUN):
    _replace(path, f"{ts(now)} {word}\n")


def last_run(path=LAST_RUN):
    """(when, word) of the job's last run, or None when it has never run here."""
    if not os.path.exists(path):
        return None
    with open(path, encoding="utf-8") as f:
        text = f.read().strip()
    stamp, _, word = text.partition(" ")
    return _when(stamp), word


def _crash_page(now, summary, bars, err):
    reason = (f"The run stopped on an unexpected error ({type(err).__name__}: {err}). What was written before it "
              f"stands; the next run tries again.")
    s = {**(summary or {}), "ok": False, "reason": reason, "errors": []}
    try:
        return render_page(now, s, bars=bars, calendar=None, messages=None)
    except Exception as e2:                                  # the page must still say something
        return (f"GOLD WATCHER: where we are\nRun: {to_display(now)}.\n\nTHIS RUN DID NOT COMPLETE\n- {say_plainly(reason)}\n"
                f"- The page itself could not be drawn ({type(e2).__name__}).\n\n{NOT_ADVICE}\n")


def run_once(now, fetch=None, practice=None, out=print):
    """One run of the job: the record, the disagreement log, the message queue and its outbox, the page. Returns
    RAN (gold open), RAN_CLOSED (gold closed: the after-close run, or held messages), INCOMPLETE (the page says what
    failed) or CRASHED (an unexpected error: the page still says so, and the next run tries again)."""
    import market_basics
    import traceback
    got, summary = {}, None

    def fetch_once():
        got["bars"] = (fetch or fetch_bars)()
        return got["bars"]
    try:
        summary = run_record(now, fetch=fetch_once, practice=practice)
        bars = got.get("bars")
        if summary.get("ok"):
            try:
                log_disagreements(now, summary.get("disagreements"))
            except (OSError, ValueError, KeyError, csv.Error, ledger_io.LedgerLockTimeout) as e:
                summary["errors"].append(f"the disagreements could not be logged: {e}")
        close = last_close(bars)
        queued = queue_messages(now, summary, MESSAGES_FILE, is_muted(), last_close=close)
        n_out = outbox(queued)
        log = read_messages(MESSAGES_FILE)
        from desks import news
        page = render_page(now, summary, bars=bars, calendar=news.read_calendar(),
                           messages=message_counts(log, now, queued) if log is not None else None)
        write_page(page)
    except Exception as e:                                   # loud: the page, the stamp, the day log
        try:
            write_page(_crash_page(now, summary, got.get("bars"), e))
            _stamp(now, CRASHED_WORD)
        except Exception as e2:
            out(f"the page could not be written either: {e2}")
        out(f"gold watcher run {to_display(now)}: {CRASHED_WORD}: {type(e).__name__}: {e}")
        traceback.print_exc()
        return CRASHED
    complete = bool(summary.get("ok")) and not summary.get("errors")
    _stamp(now, COMPLETE_WORD if complete else INCOMPLETE_WORD)
    is_open = market_basics.gold_open(now)
    w = summary.get("written") or {}
    out(f"gold watcher run {to_display(now)}: {COMPLETE_WORD if complete else INCOMPLETE_WORD}; gold is "
        f"{'open' if is_open else 'closed'}")
    for p in ([summary["reason"]] if summary.get("reason") else []) + list(summary.get("errors") or []):
        out(f"- {say_plainly(p)}")
    out(f"side: {summary.get('side') or 'none'} ({summary.get('source') or 'no source'}); written: "
        f"{w.get('orders', 0)} order, {w.get('trades', 0)} trade and {w.get('checks', 0)} check rows; "
        f"messages to send: {n_out}; page: {PAGE}")
    if not complete:
        return INCOMPLETE
    return RAN if is_open else RAN_CLOSED


def _in_week(row, col, since):
    v = row.get(col)
    return bool(v) and _when(v) >= since


def heartbeat_lines(now, installed=True, stopped=False, project_dir=""):
    """The Sunday heartbeat's lines (pullback_record_spec.md §2.6): installed and running, the last run, orders and
    trades this week, LATE and MISSED, disagreements, the messages (FELL BACK and never reported sent) and the
    rule's fingerprint. SHORTFALL is the word the heartbeat treats as NEEDS ATTENTION."""
    head, here = "gold watcher", lambda name: os.path.join(project_dir, name)
    start = trend_record.entry_close(trend_record.FIRST)
    if stopped:
        return [f"{head}: stopped (launchd job disabled); gold is not watched and no record is written"]
    if not installed:
        if now < start:
            return [f"{head}: not installed; the graded record starts {to_display(start)}"]
        return [f"{head}: SHORTFALL — not installed, so gold is not watched and no record is written"]
    lines, since = [], now - WEEK
    last = last_run(here(LAST_RUN))
    if last is None:
        lines.append(f"{head}: SHORTFALL — installed, but it has never run")
    else:
        lines.append(f"{head}: last run {to_display(last[0])}, {last[1]}")
    closed, checked = last_close_before(now - GRACE), last_checked(project_dir)
    if closed is not None and (checked is None or checked < closed):
        lines.append(f"{head}: SHORTFALL — the candles up to gold's close at {to_display(closed)} were not checked "
                     + (f"(checked up to {to_display(checked)})" if checked else "(no candle has been checked yet)"))

    source = mode_at(now, trend_record.read(here(trend_record.RECORD)))
    orders = _read(here(FILES[source]["orders"]), ORDER_FIELDS)
    trades = _read(here(FILES[source]["trades"]), TRADE_FIELDS)
    c = counts(orders, trades)
    o_week = [r for r in orders if _in_week(r, "written_at", since)]
    e_week = [r for r in trades if r["row"] == END and _in_week(r, "written_at", since)]
    m_week = [r for r in trades if r["row"] == MISSED and _in_week(r, "written_at", since)]
    late_week = sum(r["late"] == LATE for r in o_week + e_week)
    filled_week = sum(r["outcome"] == "filled" for r in e_week)
    label = " (PRACTICE, not graded)" if source == PRACTICE else ""
    lines.append(f"{head}{label}: last 7 days {len(o_week)} orders, {filled_week} trades, {late_week} written late, "
                 f"{len(m_week)} missed stretches; in all {c['orders']} orders, {c['trades']} trades, "
                 f"{c['late']} written late, {c['missed']} missed stretches")
    if m_week:
        lines.append(f"{head}: SHORTFALL — {len(m_week)} missed stretch{'es' if len(m_week) != 1 else ''} written this "
                     f"week: the Mac was off longer than the candles the watcher can see, and that time is never "
                     f"filled in")

    dis = _read(here(DISAGREEMENTS_FILE), DISAGREE_FIELDS)
    d_week = sum(_in_week(r, "logged_at", since) for r in dis)
    lines.append(f"{head}: disagreements with revised candles {d_week} in the last 7 days, {len(dis)} in all "
                 f"(the written rows stand)")

    log = _read(here(MESSAGES_FILE), MESSAGE_FIELDS)
    reported, first = {r["key"] for r in log if r["status"] in (SENT, FELL_BACK)}, {}
    for r in log:
        first.setdefault(r["key"], r)
    sent_w = sum(r["status"] == SENT and _in_week(r, "written_at", since) for r in log)
    fell_w = sum(r["status"] == FELL_BACK and _in_week(r, "written_at", since) for r in log)
    muted_w = sum(r["status"] == MUTED and _in_week(r, "written_at", since) for r in first.values())
    never_w = sum(r["status"] == QUEUED and k not in reported and _in_week(r, "written_at", since)
                  and _when(r["written_at"]) < now - GRACE for k, r in first.items())
    lines.append(f"{head} messages, last 7 days: sent by iMessage {sent_w}, FELL BACK to a Mac banner {fell_w}, "
                 f"muted {muted_w}, never reported sent {never_w}")
    if fell_w:
        lines.append(f"{head}: SHORTFALL — {fell_w} message{'s' if fell_w != 1 else ''} FELL BACK to a Mac banner this "
                     f"week: the iMessage failed (the reason is in the watcher's day logs)")
    if never_w:
        lines.append(f"{head}: SHORTFALL — {never_w} message{'s' if never_w != 1 else ''} queued this week but never "
                     f"reported sent (the sending step stopped before it reported)")

    have = rule_hash()
    if have == RULE_SHA:
        lines.append(f"{head}: the frozen rule's file matches its pinned fingerprint {RULE_SHA[:12]}")
    else:
        lines.append(f"{head}: SHORTFALL — the frozen rule's file has changed (fingerprint {have[:12]}, pinned "
                     f"{RULE_SHA[:12]}), so nothing is written")
    return lines
