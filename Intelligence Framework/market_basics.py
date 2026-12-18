"""
market_basics.py — the price helpers the gold path shares.

Moved here verbatim on 2026-12-10 (owner ruling: gold only) from the
modules that held them before; behaviour is unchanged, and tests pin it.

  true_ranges         daily true ranges (gold_levels, gold_briefing, desks)
  simple_atr          THE "ATR" the owner reads: mean of the last 14 completed
                      true ranges (BRIEFING, desks, the tested setups)
  wilder_atr_series   Wilder-smoothed ATR series, for gold_levels' range widths
                      only (old name compute_atr_series kept for the studies)
  _detect_structure   higher-highs / lower-lows swing structure (studies)
  is_trading_day      gold's one trading calendar
  gold_open           is gold quoting now: the one answer
  _market_status      gold_open plus when gold next opens (BRIEFING, desks)
AF-1 (docs/specs/one_source_fixes_spec.md, 17 Dec 2026) put each of these
questions in one place.
  _detect_engulfing   two-candle engulfing pattern (studies only)
"""
from __future__ import annotations

import math
from typing import List, Dict

_ATR_PERIOD = 14


def true_ranges(highs: List[float], lows: List[float], closes: List[float]) -> list:
    """True range of each bar against the previous close; index 0 is None."""
    return [None] + [max(highs[i] - lows[i], abs(highs[i] - closes[i - 1]), abs(lows[i] - closes[i - 1]))
                     for i in range(1, len(closes))]


def simple_atr(trs: list, end: int, period: int = _ATR_PERIOD) -> float:
    """The simple ATR: the mean of trs[end - period:end], the `period` bars
    completed before index `end` (trs from true_ranges)."""
    import statistics
    return statistics.fmean(trs[end - period:end])


def wilder_atr_series(
    highs: List[float],
    lows: List[float],
    closes: List[float],
    period: int = _ATR_PERIOD,
) -> List[float]:
    n = len(closes)
    tr_list = [
        max(
            highs[i] - lows[i],
            abs(highs[i]  - closes[i - 1]),
            abs(lows[i]   - closes[i - 1]),
        )
        for i in range(1, n)
    ]
    atr = sum(tr_list[:period]) / period
    result = [atr]
    for tr in tr_list[period:]:
        atr = (atr * (period - 1) + tr) / period
        result.append(atr)
    return result


compute_atr_series = wilder_atr_series      # the old name; studies import it


def _detect_structure(
    highs: List[float],
    lows: List[float],
    closes: List[float],
    n: int = 3,
) -> Dict:
    """
    Is price making higher highs and lows (UPTREND), lower ones
    (DOWNTREND), or neither (TRANSITIONAL)?

    A swing high is a bar whose high is the highest of the n bars on each
    side (ties count), confirmed once a later close falls below it. Swing
    lows mirror that. UPTREND = the latest swing high AND low are both above
    the previous ones; DOWNTREND = both below.

    Fallbacks: with fewer than 2 confirmed swings on EITHER side, the first
    half of the bars is compared with the second half (pivot_count then
    reads 2, but these are not real swings). Under 18 bars: first close vs
    last close (slope_fallback=True).

    Returns dict with:
      structure        : "UPTREND" | "DOWNTREND" | "TRANSITIONAL"
      confirmed_highs  : list of confirmed swing high prices (last 5)
      confirmed_lows   : list of confirmed swing low prices (last 5)
      latest_sh        : most recent confirmed swing high price or None
      latest_sl        : most recent confirmed swing low price or None
      prior_sh         : second most recent confirmed swing high or None
      prior_sl         : second most recent confirmed swing low or None
      hh               : bool — latest swing high > prior swing high
      hl               : bool — latest swing low > prior swing low
      lh               : bool — latest swing high < prior swing high
      ll               : bool — latest swing low < prior swing low
      pivot_count_high : int — number of confirmed swing highs found
      pivot_count_low  : int — number of confirmed swing lows found
      slope_fallback   : bool — True only on the under-18-bar path
      slope_direction  : 1 or -1 — slope direction used if fallback triggered
    """
    if not closes:
        return {
            "structure": "TRANSITIONAL", "confirmed_highs": [], "confirmed_lows": [],
            "latest_sh": None, "latest_sl": None, "prior_sh": None, "prior_sl": None,
            "hh": False, "hl": False, "lh": False, "ll": False,
            "pivot_count_high": 0, "pivot_count_low": 0,
            "slope_fallback": True, "slope_direction": 0,
        }

    # Sanitize: remove bars where any value is NaN
    # Keeps highs/lows/closes synchronized — same indices dropped from all three
    clean = [
        (h, l, c) for h, l, c in zip(highs, lows, closes)
        if not (math.isnan(h) or math.isnan(l) or math.isnan(c))
    ]
    if not clean:
        return {
            "structure": "TRANSITIONAL", "confirmed_highs": [],
            "confirmed_lows": [], "latest_sh": None, "latest_sl": None,
            "prior_sh": None, "prior_sl": None, "hh": False, "hl": False,
            "lh": False, "ll": False, "pivot_count_high": 0,
            "pivot_count_low": 0, "slope_fallback": True, "slope_direction": 0,
        }
    highs  = [x[0] for x in clean]
    lows   = [x[1] for x in clean]
    closes = [x[2] for x in clean]

    length   = len(closes)
    MIN_BARS = n * 6  # 18 for n=3 — minimum for structural comparison

    # ── Standard pivot detection ───────────────────────────────────────────────
    pivot_highs = []
    pivot_lows  = []

    for i in range(n, length - n):
        if highs[i] == max(highs[i - n : i + n + 1]):
            pivot_highs.append((i, highs[i]))
        if lows[i] == min(lows[i - n : i + n + 1]):
            pivot_lows.append((i, lows[i]))

    confirmed_highs = []
    for idx, price in pivot_highs:
        if any(closes[j] < price for j in range(idx + 1, length)):
            confirmed_highs.append(price)

    confirmed_lows = []
    for idx, price in pivot_lows:
        if any(closes[j] > price for j in range(idx + 1, length)):
            confirmed_lows.append(price)

    confirmed_highs = confirmed_highs[-5:]
    confirmed_lows  = confirmed_lows[-5:]

    # ── Structure determination ────────────────────────────────────────────────
    slope_fallback  = False
    slope_direction = 0

    if len(confirmed_highs) >= 2 and len(confirmed_lows) >= 2:
        # Primary: sufficient confirmed pivots available
        latest_sh = confirmed_highs[-1]
        prior_sh  = confirmed_highs[-2]
        latest_sl = confirmed_lows[-1]
        prior_sl  = confirmed_lows[-2]

    elif length >= MIN_BARS:
        # Secondary: first-half / second-half partition comparison.
        # Handles monotonic data (no local maxima/minima) and low-pivot
        # sequences while still producing meaningful HH/HL/LH/LL flags.
        mid = length // 2
        early_max_h  = max(highs[:mid])
        recent_max_h = max(highs[mid:])
        early_min_l  = min(lows[:mid])
        recent_min_l = min(lows[mid:])

        confirmed_highs = [early_max_h, recent_max_h]
        confirmed_lows  = [early_min_l,  recent_min_l]
        latest_sh = recent_max_h
        prior_sh  = early_max_h
        latest_sl = recent_min_l
        prior_sl  = early_min_l

    else:
        # Insufficient data — slope fallback (safe for any sequence length >= 1)
        slope_fallback  = True
        slope_direction = 1 if closes[-1] > closes[0] else -1
        latest_sh = confirmed_highs[-1] if confirmed_highs else None
        prior_sh  = confirmed_highs[-2] if len(confirmed_highs) >= 2 else None
        latest_sl = confirmed_lows[-1]  if confirmed_lows else None
        prior_sl  = confirmed_lows[-2]  if len(confirmed_lows) >= 2 else None

    hh = (latest_sh is not None and prior_sh is not None and latest_sh > prior_sh)
    hl = (latest_sl is not None and prior_sl is not None and latest_sl > prior_sl)
    lh = (latest_sh is not None and prior_sh is not None and latest_sh < prior_sh)
    ll = (latest_sl is not None and prior_sl is not None and latest_sl < prior_sl)

    if slope_fallback:
        structure = "UPTREND" if slope_direction > 0 else "DOWNTREND"
    elif hh and hl:
        structure = "UPTREND"
    elif lh and ll:
        structure = "DOWNTREND"
    else:
        structure = "TRANSITIONAL"

    return {
        "structure":        structure,
        "confirmed_highs":  confirmed_highs,
        "confirmed_lows":   confirmed_lows,
        "latest_sh":        latest_sh,
        "latest_sl":        latest_sl,
        "prior_sh":         prior_sh,
        "prior_sl":         prior_sl,
        "hh":               hh,
        "hl":               hl,
        "lh":               lh,
        "ll":               ll,
        "pivot_count_high": len(confirmed_highs),
        "pivot_count_low":  len(confirmed_lows),
        "slope_fallback":   slope_fallback,
        "slope_direction":  slope_direction,
    }


GOLD_REOPEN_NY_HOUR = 18          # gold opens Sunday, and after each daily break, at 6:00 PM New York


def _easter(year):
    """Easter Sunday (Gregorian)."""
    from datetime import date
    a, b, c = year % 19, year // 100, year % 100
    h = (19 * a + b - b // 4 - (b - (b + 8) // 25 + 1) // 3 + 15) % 30
    k = (32 + 2 * (b % 4) + 2 * (c // 4) - h - c % 4) % 7
    m = h + k - 7 * ((a + 11 * h + 22 * k) // 451) + 114
    return date(year, m // 31, m % 31 + 1)


def is_trading_day(d) -> bool:
    """Gold's ONE trading calendar (AF-1). A trading day is a weekday that is
    not Good Friday, not Christmas as observed (Sat -> Fri 24, Sun -> Mon 26)
    and not New Year's Day as observed (Sun -> Mon 2; a Saturday New Year's
    closes no Friday). Seen in OANDA's 5-minute gold candles 2021-2026
    (foundation/market_data_facts.md); in 2013 gold did trade on Good Friday."""
    from datetime import timedelta
    if d.weekday() >= 5:
        return False
    md = (d.month, d.day)
    if md in ((12, 25), (1, 1)):
        return False
    if d.weekday() == 4 and md == (12, 24):          # Christmas on a Saturday
        return False
    if d.weekday() == 0 and md in ((12, 26), (1, 2)):  # Christmas / New Year's on a Sunday
        return False
    return d != _easter(d.year) - timedelta(days=2)


def gold_open(now) -> bool:
    """Is gold quoting at `now` (an aware datetime)? The trading date (New
    York time + 7 hours) is a trading day, and it is not the 5-6 PM New York
    daily break, which also covers Sunday 5-6 PM before gold's 6 PM open."""
    from datetime import timedelta
    from zoneinfo import ZoneInfo
    t = now.astimezone(ZoneInfo("America/New_York"))
    return is_trading_day((t + timedelta(hours=7)).date()) and t.hour != 17


def _market_status(*, _now=None) -> dict:
    """
    Is gold open, and if not, when does it next open? (AF-1; was the FX
    week's 5 PM open, docs/specs/data_at_source_spec.md P2)

    The FX trading day D runs from 17:00 America/New_York on D-1 to 17:00 on
    D, so trading date = (New York local time + 7h).date(). The market is
    CLOSED when the trading date is a Saturday or Sunday, or Dec 25 / Jan 1
    (the only weekdays missing from OANDA's D1 bars in the 2023-2026 census,
    foundation/market_data_facts.md). New York time makes this correct on
    both sides of daylight saving: the old version hard-coded 21:00 UTC,
    which is an hour wrong from the first Sunday of November to March.

    Returns {"open": bool, "next_open_utc": iso str or "", "note": str}.
    _now: optional aware datetime for testing; defaults to now (UTC).
    """
    from datetime import date, datetime, timezone, timedelta
    from zoneinfo import ZoneInfo
    ny = ZoneInfo("America/New_York")
    now = _now if _now is not None else datetime.now(timezone.utc)

    def _trading_date(t):
        return (t.astimezone(ny) + timedelta(hours=7)).date()

    def _closed(d: date) -> bool:
        return not is_trading_day(d)

    if gold_open(now):
        return {"open": True, "next_open_utc": "", "note": ""}
    d = _trading_date(now)                             # in the daily break: today's 6 PM session
    while _closed(d):
        d += timedelta(days=1)
    prev = d - timedelta(days=1)                       # opens 6 PM NY the day before
    next_open = datetime(prev.year, prev.month, prev.day, GOLD_REOPEN_NY_HOUR, 0,
                         tzinfo=ny).astimezone(timezone.utc)
    from display_time import to_display
    return {"open": False,
            "next_open_utc": next_open.strftime("%Y-%m-%dT%H:%M:%SZ"),
            "note": ("Market closed — analysis based on last "
                     "close. Next open " +
                     to_display(next_open, style="day_time") + ".")}


def _detect_engulfing(
    highs:  List[float],
    lows:   List[float],
    opens:  List[float],
    closes: List[float],
) -> dict:
    """
    Detect engulfing candle on the most recent two candles (array-based API).
    Returns {"detected": bool, "direction": "LONG"|"SHORT"|"", "pattern": str}.

    # INFORMED PRIOR — engulfing trigger is a precise entry
    # definition, not a validated edge. Outcome logger records
    # trigger usage for future validation.
    """
    if min(len(highs), len(lows), len(opens), len(closes)) < 2:
        return {"detected": False, "direction": "", "pattern": ""}

    prev_body_high = max(opens[-2], closes[-2])
    prev_body_low  = min(opens[-2], closes[-2])

    # Bullish engulfing: current bullish body engulfs previous body entirely
    if (closes[-1] > opens[-1]
            and closes[-1] >= prev_body_high
            and opens[-1]  <= prev_body_low):
        return {"detected": True, "direction": "LONG",
                "pattern": "Bullish engulfing"}

    # Bearish engulfing: current bearish body engulfs previous body entirely
    if (closes[-1] < opens[-1]
            and opens[-1]  >= prev_body_high
            and closes[-1] <= prev_body_low):
        return {"detected": True, "direction": "SHORT",
                "pattern": "Bearish engulfing"}

    return {"detected": False, "direction": "", "pattern": ""}
