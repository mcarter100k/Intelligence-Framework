"""gold_pullback_rule.py — the frozen with-trend pullback rule, candidate GOLD_PULLBACK_TREND_v1.

R64's Way 1 (GPF-4, docs/specs/gold_fib_with_trend_spec.md §2.1-2.2 and 2.9, frozen 0f6a7e2), the rule the gold
watcher records forward (GW-1 docs/specs/gold_watcher_spec.md §2.1-2.2; GPF-6 pullback_record_spec.md §2.1-2.2).
Every number is GPF-4's, unchanged:
  - the setup (GPF-1 §3.1-3.4): a strict 4-bar swing high on 4-hour candles, a 4-hour close above it; the move's
    bottom A is the lowest low from the last 4-bar swing low before that swing high; the top B runs on 15-minute
    highs until the touch, then freezes
  - an order resting at 38.2% for 30 four-hour candles; stop 0.05 daily ATR beyond 50%; target 0.02 ATR before
    -0.27; the 1:3 test at a spread of 0.02% of price; out at the close of the 120th 1-hour candle after the entry hour
  - a simple 14-day daily ATR (market_basics.simple_atr); the overnight charge as GPF-4 (longs Fed + 2.5%, shorts 2.5%)
  - taken only on the side in force at the order time; a waiting order is cancelled when the side changes; a
    trade is kept; one order or trade at a time
A SELL runs the BUY code on mirrored prices, as GPF-4 does.

Copied, not re-derived, from GPF-4's runner and the frozen runners it imports (gold_fib_with_trend_study.py: place,
last_bar, run_way way 1; gold_pullback_fib_study.py: build_setups, levels, target_of, wait_touch;
gold_fib_retest_study.py: mirror, session_table, atr_before, swing_highs, find_setups, manage, financing, r_value;
gold_rule_costs.py: held_nights; history_study_convert.py: the weekend rule). The test
tests/test_gold_pullback_rule.py proves the copy gives GPF-4's 316 trades, trade for trade, in 4,999-candle windows.

Pure functions: no file, network or clock, and never an import from studies/. The side and the Fed rate are
handed in. FROZEN: this file is pinned by sha256 in the watcher; any change is a new candidate id and a fresh ledger.
"""
import bisect
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

from market_basics import simple_atr, true_ranges

RULE_ID = "GOLD_PULLBACK_TREND_v1"

UTC, NY = timezone.utc, ZoneInfo("America/New_York")
TIMEFRAMES = ("D", "H4", "H1", "M15")

ZONE, HALF = 0.382, 0.5       # GPF-1 §3.3 order line and the stop's Fibonacci line
STOP_BUF_ATR = 0.05           # G3: stop 0.05 daily ATR beyond the 50% line
TP_OFF_ATR = 0.02             # G4: target 0.02 daily ATR before the -0.27 line
TP1 = 0.27                    # the target's extension beyond B, in units of (B - A)
MIN_RR = 3.0                  # the owner's 1:3 rule
K4 = 4                        # swing k on 4-hour candles
WINDOW_H4 = 30                # 4-hour candles the order waits
HOLD_H1 = 120                 # 1-hour candles held after the entry hour (GPF-4 HOLD[1])
ATR_N = 14                    # sessions in the daily ATR
SPREAD_PCT = 0.0002           # of price, round trip (GPF-4 2.2)
MARKUP = 2.5                  # overnight charge markup, % a year
Q, H1BAR, H4BAR = timedelta(minutes=15), timedelta(hours=1), timedelta(hours=4)
NEVER = datetime.max.replace(tzinfo=UTC)
SAT, SUN = 5, 6
_US = timedelta(microseconds=1)


# ── the weekend rule (history_study_convert.py; a no-op on live candles) ──────

def session_day(t):
    return (t.astimezone(NY) + timedelta(hours=7)).date()


def _by_session(bars):
    out = {}
    for t in sorted(bars):
        out.setdefault(session_day(t), []).append(t)
    return out


def _combine(times, bars, keep_close_of):
    first = min(times)
    return (bars[first][0],
            max(bars[t][1] for t in times),
            min(bars[t][2] for t in times),
            bars[keep_close_of][3])


def _convert(d1, h4):
    """Saturday-session candles dropped; Sunday-session candles folded into the next weekday session holding both
    a daily and a `h4` candle. Returns (d1_out, h4_out)."""
    d1s, h4s = _by_session(d1), _by_session(h4)
    weekday_targets = sorted(d for d in set(d1s) & set(h4s) if d.weekday() < SAT)
    d1_out, h4_out = dict(d1), dict(h4)
    for day in sorted(set(d1s) | set(h4s)):
        if day.weekday() == SAT:
            for t in d1s.get(day, []):
                del d1_out[t]
            for t in h4s.get(day, []):
                del h4_out[t]
        elif day.weekday() == SUN:
            target = next((d for d in weekday_targets if d > day), None)
            if target is None:
                raise ValueError(f"Sunday session {day} has no later weekday session to fold into")
            sun_d1, sun_h4 = d1s.get(day, []), h4s.get(day, [])
            if sun_d1:
                tgt = d1s[target][0]
                d1_out[tgt] = _combine(sun_d1 + [tgt], d1, keep_close_of=tgt)
                for t in sun_d1:
                    del d1_out[t]
            if sun_h4:
                tgt = h4s[target][0]
                h4_out[tgt] = _combine(sun_h4 + [tgt], h4, keep_close_of=tgt)
                for t in sun_h4:
                    del h4_out[t]
    return d1_out, h4_out


def in_weekend_session(t):
    """True for a candle in a Saturday or Sunday session (opened Friday 17:00 to Sunday 17:00 New York). The UTC
    test first is only a quick pass: every such candle opens Friday 21:00 UTC or later, Saturday, or Sunday."""
    w = t.weekday()
    return (w >= 5 or (w == 4 and t.hour >= 21)) and session_day(t).weekday() >= SAT


def weekend_rule(bars):
    """The approved weekend rule on Bars, as GPF-4 loads its candles: each intraday timeframe converted together with
    the daily candles, the daily candles taken from the 4-hour conversion. Candles in time order, as served; with no
    candle in a Saturday or Sunday session (always so for live OANDA candles) the conversion changes nothing, and
    the candles are returned as they are."""
    if not any(in_weekend_session(t) for tf in TIMEFRAMES for t in bars[tf]["t"]):
        return bars
    raw = {tf: {t: (o, h, l, c) for t, o, h, l, c in zip(*(bars[tf][k] for k in ("t", "O", "H", "L", "C")))} for tf in TIMEFRAMES}
    conv = {tf: _convert(raw["D"], raw[tf]) for tf in ("H4", "H1", "M15")}
    rows = {"D": conv["H4"][0], **{tf: conv[tf][1] for tf in conv}}
    out = {}
    for tf in TIMEFRAMES:
        items = sorted(rows[tf].items())
        out[tf] = {"t": [t for t, _ in items], **{k: [v[j] for _, v in items] for j, k in enumerate(("O", "H", "L", "C"))}}
    return out


# ── candles, sessions and the daily ATR (FRT-1) ───────────────────────────────

def mirror(bars):
    """Every price negated, high and low swapped: a SELL becomes a BUY."""
    return [(t, -o, -l, -h, -c) for t, o, h, l, c in bars]


def session_table(dbars):
    """(session days, closes, true ranges with TR[0] None) of the daily candles."""
    days = [session_day(b[0]) for b in dbars]
    closes = [b[4] for b in dbars]
    return days, closes, true_ranges([b[2] for b in dbars], [b[3] for b in dbars], closes)


def atr_before(sess, sday):
    """Simple mean true range of the ATR_N sessions completed before sday."""
    days, _, trs = sess
    k = bisect.bisect_left(days, sday)
    return simple_atr(trs, k, ATR_N) if k - ATR_N >= 1 else None


# ── structure (FRT-1 §3.1-3.2, GPF-1 §3.2-3.3), long space ────────────────────

def swing_highs(H, k):
    """Indices i whose high is strictly above the k highs on each side. Swing i is known only from the close of bar i + k."""
    return [i for i in range(k, len(H) - k)
            if all(H[i] > H[j] for j in range(i - k, i + k + 1) if j != i)]


def find_setups(bars, k):
    """Breaks of the latest confirmed swing high, long space: level, level_i, break_i, B0 (the break bar's high)."""
    H = [b[2] for b in bars]
    L = [b[3] for b in bars]
    Cl = [b[4] for b in bars]
    hs = swing_highs(H, k)
    out = []
    p, level_i, broken = 0, None, True
    for j in range(len(bars)):
        while p < len(hs) and hs[p] + k < j:          # confirmed before bar j
            level_i, broken = hs[p], False
            p += 1
        if level_i is None or broken or Cl[j] <= H[level_i]:
            continue
        broken = True
        out.append({"level": H[level_i], "level_i": level_i, "break_i": j,
                    "A": min(L[level_i:j + 1]), "B0": H[j]})
    return out


def build_setups(h4, sess):
    """Every 4-hour break of both sides (long space per side) with A at the bottom of the move, order time, ATR and
    touch deadline; sorted by order time, long first on a tie."""
    out = []
    for side, bars in (("long", h4), ("short", mirror(h4))):
        L = [b[3] for b in bars]
        lows = swing_highs([-x for x in L], K4)
        for s in find_setups(bars, K4):
            k = bisect.bisect_left(lows, s["level_i"]) - 1
            s["A"] = min(L[lows[k]:s["break_i"] + 1]) if k >= 0 else None
            s["side"] = side
            s["order_t"] = bars[s["break_i"]][0] + H4BAR
            s["atr"] = atr_before(sess, session_day(s["order_t"]))
            d = s["break_i"] + WINDOW_H4
            s["touch_deadline"] = bars[d][0] + H4BAR if d < len(bars) else NEVER
            out.append(s)
    out.sort(key=lambda s: (s["order_t"], s["side"]))
    return out


def levels(A, B, atr):
    """(order line Z, stop, target, stretch) from A and B."""
    span = B - A
    return (B - ZONE * span, B - HALF * span - STOP_BUF_ATR * atr,
            B + TP1 * span - TP_OFF_ATR * atr, B + 0.618 * span - TP_OFF_ATR * atr)


def target_of(A, B, atr):
    return B + TP1 * (B - A) - TP_OFF_ATR * atr


# ── the pullback, the fill and the exit (GPF-1 §3.4-3.6, GPF-4), long space ──

def wait_touch(q, start, s):
    """From the order time: the first bar reaching Z from the running B (B frozen from the bars before it), or dying.
    Returns (status, index, B)."""
    A, B, atr = s["A"], s["B0"], s["atr"]
    for i in range(start, len(q)):
        t, o, h, lo, c = q[i]
        if t >= s["touch_deadline"]:
            return "cancel_window", i, B
        if lo <= B - ZONE * (B - A):
            return "touch", i, B
        if h >= target_of(A, B, atr):
            return "cancel_tp", i, B
        B = max(B, h)
    return "end_of_data", len(q), B


def spread_of(px):
    return SPREAD_PCT * abs(px)


def place(bar, lv, spread):
    """The order resting at 38.2%, filled on the touch bar. Returns (status, entry, stop, target, risk)."""
    Z, stop, target, _ = lv
    if (target - Z - spread) / (Z - stop + spread) < MIN_RR:
        return ("below 1:3",)
    if bar[1] <= stop:
        return ("gap through the stop",)
    return "entered", min(bar[1], Z), stop, target, Z - stop


def last_bar(i, q_times, h1_times):
    """Index of the bar whose close ends the trade at the latest. Past the end of the data: len(q_times)."""
    k = bisect.bisect_right(h1_times, q_times[i]) - 1 + HOLD_H1
    return bisect.bisect_right(q_times, h1_times[k] + H1BAR - Q) - 1 if k < len(h1_times) else len(q_times)


def manage(q, fi, entry, stop, target, xi, on_bar, level=None):
    """Exit after an entry at bar fi (on_bar: inside bar fi, so bar fi is checked too). xi = the time-exit bar.
    Returns (exit index, exit price, how) or None if the data ends first."""
    if on_bar:
        t, o, h, lo, c = q[fi]
        if lo <= stop:
            return fi, stop, "stop"
        if o <= level and h >= target:
            return fi, target, "target"
        if fi >= xi:
            return fi, c, "time"
    for j in range(fi + 1, len(q)):
        t, o, h, lo, c = q[j]
        if o <= stop:
            return j, o, "stop_gap"
        if lo <= stop:
            return j, stop, "stop"
        if o >= target:
            return j, o, "target_gap"
        if h >= target:
            return j, target, "target"
        if j >= xi:
            return j, c, "time"
    return None


# ── costs ────────────────────────────────────────────────────────────────────

def held_nights(entry_time, exit_time):
    """Each weekday 17:00 New York rollover strictly after the entry and strictly before the exit counts 1;
    Wednesday's counts 3."""
    if exit_time <= entry_time:
        return 0
    nights = 0
    t0, t1 = entry_time.astimezone(NY), exit_time.astimezone(NY)
    day = t0.date()
    while True:
        roll = datetime(day.year, day.month, day.day, 17, 0, tzinfo=NY)
        if roll >= t1:
            break
        if roll > t0 and roll.weekday() < 5:
            nights += 3 if roll.weekday() == 2 else 1
        day += timedelta(days=1)
    return nights


def financing(side, entry_px, t_in, t_out, rate_at):
    """rate_at(t_in): the Fed rate (%) in force on t_in's New York date."""
    n = held_nights(t_in, t_out)
    if n == 0:
        return 0.0
    pct = (rate_at(t_in) + MARKUP) if side == "long" else MARKUP
    return abs(entry_px) * pct / 100 / 365 * n


def r_value(gross, spread, fin, risk):
    """R on the PLANNED risk: position size is fixed when the order is set."""
    return (gross - spread - fin) / risk


# ── the side ─────────────────────────────────────────────────────────────────

def side_change(side_at, side, after, until):
    """The first moment in (after, until] at which side_at(t) is no longer `side`, or NEVER. The side changes at most
    once in that span (a monthly side, a span of days), so the moment is found exactly, to the microsecond."""
    if until <= after or side_at(until) == side:
        return NEVER
    lo, hi = after, until
    while hi - lo > _US:
        mid = lo + (hi - lo) // 2
        lo, hi = (lo, mid) if side_at(mid) != side else (mid, hi)
    return hi


# ── the replay ───────────────────────────────────────────────────────────────

def _rows(cols):
    return list(zip(cols["t"], cols["O"], cols["H"], cols["L"], cols["C"]))


def _real(sgn, v):
    return None if v is None else sgn * v


def replay(bars, side_at, rate_at, start, end):
    """Every Way 1 setup whose order time is in [start, end), in order, one at a time, as dicts (see the record below).

    bars: {"D", "H4", "H1", "M15": {"t": [aware UTC open times], "O", "H", "L", "C": [floats]}}, finished candles only.
    side_at(t): "long", "short" or None, the side in force at t. rate_at(t): the Fed rate (%) on t's New York date.
    Every setup in the candles is replayed for the one-at-a-time rule; only those in [start, end) are returned.

    outcome: "filled", "no pullback in time", "left without a pullback", "below 1:3", "opened through stop",
    "side changed" (the side turned to the other side while the order waited), "cancelled" (the side became unknown
    while it waited), or "open" (still waiting: B, entry, stop and target are the current ones). A filled trade still
    held has exit_how "open". Prices are real prices for both sides."""
    bars = weekend_rule(bars)
    q, h4, h1, d = (_rows(bars[tf]) for tf in ("M15", "H4", "H1", "D"))
    if not q:
        return []
    q_times, h1_times = [b[0] for b in q], [b[0] for b in h1]
    spaces = {"long": q, "short": mirror(q)}
    out, busy = [], None
    for s in build_setups(h4, session_table(d)):
        if s["atr"] is None or s["A"] is None or s["order_t"] < q_times[0]:
            continue
        own = s["side"]
        if side_at(s["order_t"]) != own:
            continue
        if busy is not None and s["order_t"] < busy:
            continue
        change = side_change(side_at, own, s["order_t"], min(s["touch_deadline"], q_times[-1]))
        wait = dict(s, touch_deadline=min(s["touch_deadline"], change))
        sp, sgn = spaces[own], 1 if own == "long" else -1
        A, atr = s["A"], s["atr"]
        lv0 = levels(A, s["B0"], atr)
        rec = {"key": f"{s['order_t']:%Y-%m-%dT%H:%MZ} {own}", "rule_id": RULE_ID, "side": own,
               "A": sgn * A, "B0": sgn * s["B0"], "atr": atr,
               "entry0": sgn * lv0[0], "stop0": sgn * lv0[1], "target0": sgn * lv0[2],
               "order_t": s["order_t"], "cancel_by": None if s["touch_deadline"] == NEVER else s["touch_deadline"],
               "outcome": "open", "decided_t": None, "B": None, "entry": None, "stop": None, "target": None,
               "fill_t": None, "fill_px": None, "exit_how": None, "exit_detail": None, "exit_t": None, "exit_px": None,
               "gross_r": None, "cost_r": None, "r": None}
        out.append(rec)
        got, i, B = wait_touch(sp, bisect.bisect_left(q_times, s["order_t"]), wait)
        lv = levels(A, B, atr)
        rec.update(B=sgn * B, entry=sgn * lv[0], stop=sgn * lv[1], target=sgn * lv[2])
        if got != "touch":
            if got == "cancel_window":
                if change < s["touch_deadline"]:
                    rec["outcome"] = "cancelled" if side_at(change) is None else "side changed"
                else:
                    rec["outcome"] = "no pullback in time"
                rec["decided_t"] = wait["touch_deadline"]
                busy = wait["touch_deadline"]
            elif got == "cancel_tp":
                rec.update(outcome="left without a pullback", decided_t=q_times[i] + Q)
                busy = q_times[i] + Q
            else:
                busy = NEVER
            continue
        status, *fill = place(sp[i], lv, spread_of(lv[0]))
        if status != "entered":
            rec.update(outcome="opened through stop" if status == "gap through the stop" else status, decided_t=q_times[i] + Q)
            busy = q_times[i] + Q
            continue
        entry, stop, target, risk = fill
        rec.update(outcome="filled", fill_t=q_times[i], fill_px=sgn * entry, exit_how="open")
        xi = last_bar(i, q_times, h1_times)
        res = manage(sp, i, entry, stop, target, xi, True, lv[0])
        if res is None:
            busy = NEVER
            continue
        ei, px, how = res
        t_out = q_times[ei] + Q
        gross, spread = px - entry, spread_of(entry)
        fin = financing(own, entry, q_times[i], t_out, rate_at)
        rec.update(exit_how=how.replace("_gap", ""), exit_detail=how, exit_t=t_out, exit_px=sgn * px, decided_t=t_out,
                   gross_r=gross / risk, cost_r=(spread + fin) / risk, r=r_value(gross, spread, fin, risk))
        busy = t_out
    return [r for r in out if start <= r["order_t"] < end]
