"""BRK-1b counts step (docs/specs/gold_breakout_drivers_v2_spec.md §3, §4, §6)."""
import os
import sys
from datetime import date, datetime, timedelta, timezone

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "studies"))
import gold_breakout_drivers_v2_study as S  # noqa: E402

UTC = timezone.utc
T0 = datetime(2024, 3, 4, 22, 0, tzinfo=UTC)


def mk(rows, t0=T0, step=timedelta(hours=4)):
    return [(t0 + i * step, o, h, l, c, True) for i, (o, h, l, c) in enumerate(rows)]


def flat(n, p=100.0):
    return [(p, p + 0.5, p - 0.5, p)] * n


def test_constants_pinned():
    assert S.K == {"D": 3, "H4": 4} and S.FAIL_N == {"D": 3, "H4": 18}
    assert S.TREND_N == {"D": 65, "H4": 390} and (S.QUIET_N, S.BIG_TR, S.DOLLAR, S.YIELD_BP) == (20, 2.0, 0.5, 0.05)
    assert S.DOLLAR_SENS == (0.25, 1.0)
    assert S.LEGS == (("USD_JPY", 1), ("EUR_USD", -1), ("AUD_USD", -1))      # BRK-1b: three pairs
    assert S.STUDY == (date(2006, 3, 19), date(2013, 12, 31)) and S.SEALED == (date(2014, 1, 1), date(2021, 4, 26))


def tent(n, peak_at, peak=103.0):
    """Bars whose highs rise to one swing high at `peak_at` and fall after it, with no ties (the
    markup rule counts equal highs as swings)."""
    rows = []
    for i in range(n):
        h = peak if i == peak_at else 100.0 + 0.01 * (i if i < peak_at else 2 * peak_at - i)
        lo = 99.0 + 0.001 * i
        rows.append((h - 0.3, h, lo, h - 0.3))
    return rows


def _swing_then(after, k=4):
    return mk(tent(20, 10) + list(after))          # swing high 103 at bar 10, confirmed at 14


def test_break_needs_a_close_beyond_not_a_wick():
    b = _swing_then([(100, 104, 99.5, 102.9)] + [(100, 100.5, 99.5, 100)] * 30)
    assert [e for e in S.breaks(b, 4, 18) if e["side"] == "up"] == []
    b = _swing_then([(100, 104, 99.5, 103.1)] + [(103.5, 104, 103.2, 103.5)] * 30)
    ev = [e for e in S.breaks(b, 4, 18) if e["side"] == "up"]
    assert len(ev) == 1 and ev[0]["i"] == 20 and ev[0]["status"] == "held"


def test_one_break_per_level_and_failure_window_edge():
    after = [(100, 104, 99.5, 103.1)] + [(103.5, 104, 103.2, 103.5)] * 17 + [(103, 103.2, 102, 102.5)] \
        + [(103.5, 104, 103.2, 103.5)] * 5
    b = _swing_then(after)
    ev = [e for e in S.breaks(b, 4, 18) if e["side"] == "up"]
    assert len(ev) == 1 and ev[0]["status"] == "failed"            # back inside on bar d + 18
    ev = [e for e in S.breaks(b, 4, 17) if e["side"] == "up"]
    assert ev[0]["status"] == "held"                                # not within d + 17


def test_ungraded_when_the_window_runs_off():
    b = _swing_then([(100, 104, 99.5, 103.1)] + [(103.5, 104, 103.2, 103.5)] * 17)
    assert [e["status"] for e in S.breaks(b, 4, 18) if e["side"] == "up"] == ["ungraded"]


def test_swing_known_only_after_k_bars():
    rows = tent(18, 17)                              # swing at 17 is confirmed at 21
    b = mk(rows + [(100, 100.3 - 0.01 * j, 99.5, 100) for j in range(4)] + [(100, 104, 99.5, 103.1)] + [(103.5, 104, 103.2, 103.5)] * 20)
    ev = [e for e in S.breaks(b, 4, 18) if e["side"] == "up"]
    assert ev and ev[0]["i"] == 22                   # the first bar after confirmation (close of 21)
    b = mk(rows + [(100, 100.3, 99.5, 100)] * 1 + [(100, 104, 99.5, 103.1)] + [(103.5, 104, 103.2, 103.5)] * 20)
    ev = [e for e in S.breaks(b, 4, 18) if e["side"] == "up" and e["level"] == 103.0]
    assert ev == []                                  # bar 19 closes beyond before the swing is confirmed


def test_release_tag_h4_window_and_daylight_saving():
    # 8:30 AM ET in winter = 13:30 UTC, in summer = 12:30 UTC
    rel = [datetime(2024, 1, 5, 13, 30, tzinfo=UTC), datetime(2024, 7, 5, 12, 30, tzinfo=UTC)]
    assert S.release_tag(datetime(2024, 1, 5, 14, 30, tzinfo=UTC), "H4", rel)        # 1 h before the open
    assert not S.release_tag(datetime(2024, 1, 5, 14, 31, tzinfo=UTC), "H4", rel)
    assert S.release_tag(datetime(2024, 1, 5, 9, 31, tzinfo=UTC), "H4", rel)         # inside the bar
    assert not S.release_tag(datetime(2024, 1, 5, 9, 30, tzinfo=UTC), "H4", rel)     # bar ends at 13:30
    assert S.release_tag(datetime(2024, 7, 4, 21, 0, tzinfo=UTC), "D", rel)          # the 5 Jul session
    assert not S.release_tag(datetime(2024, 7, 5, 21, 0, tzinfo=UTC), "D", rel)


def test_load_releases_new_york_time(tmp_path, monkeypatch):
    (tmp_path / "e.csv").write_text("date,event,time_et,scheduled,source_id\n2024-01-05,NFP,08:30,true,x\n"
                                    "2024-07-05,NFP,08:30,true,x\n2024-01-31,FOMC,,true,x\n2024-02-01,X,10:00,false,x\n")
    monkeypatch.setitem(S.RELEASE_FILES, "STUDY", ("archive", "e.csv"))
    assert S.load_releases(str(tmp_path), "STUDY") == [datetime(2024, 1, 5, 13, 30, tzinfo=UTC),
                                                       datetime(2024, 7, 5, 12, 30, tzinfo=UTC)]


def _legs(changes, t0=T0, n=20):
    """Four legs whose last bar (index n) moves by changes[name] with an ATR of 1."""
    out = {}
    for name, _ in S.LEGS:
        rows = [(1.0, 1.5, 0.5, 1.0)] * n + [(1.0, 1.0 + max(0, changes[name]) + 0.5, 1.0 + min(0, changes[name]) - 0.5,
                                              1.0 + changes[name])]
        out[name] = S.leg_index(mk(rows, t0))
    return out


def test_dollar_basket_signs_and_atr_units():
    gold = mk(flat(21))
    up = _legs({"USD_JPY": 1.0, "EUR_USD": -1.0, "AUD_USD": -1.0})
    assert S.dollar_move(20, gold, up) == pytest.approx(1.0)          # all three say the dollar rose 1 ATR
    mixed = _legs({"USD_JPY": 1.0, "EUR_USD": 1.0, "AUD_USD": 0.0})
    assert S.dollar_move(20, gold, mixed) == pytest.approx(0.0)
    one = _legs({"USD_JPY": 0.0, "EUR_USD": 0.0, "AUD_USD": -1.0})    # divided by three, not four
    assert S.dollar_move(20, gold, one) == pytest.approx(1.0 / 3)
    assert S.dollar_tag(-0.5, "up") and not S.dollar_tag(-0.49, "up") and S.dollar_tag(0.5, "down")
    assert S.dollar_tag(None, "up") is None


def test_dollar_missing_bar_is_none():
    gold = mk(flat(21))
    legs = _legs({"USD_JPY": 1.0, "EUR_USD": -1.0, "AUD_USD": -1.0})
    lb, idx, atr = legs["EUR_USD"]
    del idx[gold[20][0]]
    assert S.dollar_move(20, gold, legs) is None


def test_trend_quiet_session_big_and_yield_edges():
    b = mk([(100, 100.5, 99.5, 100 + 0.01 * i) for i in range(70)])
    assert S.trend_tag(65, b, "up", 65) and not S.trend_tag(65, b, "down", 65) and S.trend_tag(64, b, "up", 65) is None
    atr = S.atr_series(b)
    assert S.quiet_ratio(19, b, atr) is None and S.quiet_ratio(30, b, atr) is not None
    assert S.lowest_third_cut([3, 1, 2, None, 4, 5, 6]) == 3
    pt = lambda h: datetime(2024, 1, 10, h, 0, tzinfo=S.PT)               # noqa: E731
    assert [S.session_name(pt(h)) for h in (14, 15, 23, 0, 4, 5, 13)] == [None, "Asia", "Asia", "London", "London",
                                                                         "New York", "New York"]
    bb = mk(flat(20) + [(100, 102.5, 100, 102)])
    a = S.atr_series(bb)
    assert S.big_tag(20, bb, a, False) and not S.big_tag(20, bb, a, True)          # TR 2.5 vs ATR 1
    bb = mk(flat(20) + [(100, 101.9, 100, 101.5)])
    assert not S.big_tag(20, bb, S.atr_series(bb), False)                          # TR 1.9
    days = [date(2010, 1, 4), date(2010, 1, 5), date(2010, 1, 6)]
    ylds = (days, [1.00, None, 0.95])
    assert S.yield_change(date(2010, 1, 6), ylds) == pytest.approx(-0.05)          # skips the holiday
    assert S.yield_change(date(2010, 1, 5), ylds) is None
    assert S.yield_tag(-0.05, "up") and not S.yield_tag(-0.049, "up") and S.yield_tag(0.05, "down")


def test_first_hourly_close_inside_the_bar():
    h1 = mk([(100, 100.5, 99.5, 100)] * 3 + [(100, 104, 99.5, 103.5)] + [(100, 104, 99.5, 103.5)], step=timedelta(hours=1))
    ht = [b[0] for b in h1]
    assert S.first_hourly_close(T0, T0 + timedelta(hours=4), 103.0, "up", h1, ht) == T0 + timedelta(hours=3)
    assert S.first_hourly_close(T0, T0 + timedelta(hours=3), 103.0, "up", h1, ht) is None


def _csv(path, rows):
    with open(path, "w") as fh:
        fh.write("time_utc,o,h,l,c\n")
        for t in rows:
            fh.write(f"{t.isoformat()},1,1,1,1\n")


def test_loader_refuses_sealed_and_skips_outside(tmp_path):
    p = tmp_path / "x.csv"
    _csv(p, [datetime(2005, 6, 1, 12, tzinfo=UTC), datetime(2006, 3, 20, 12, tzinfo=UTC),
             datetime(2013, 12, 31, 12, tzinfo=UTC)])
    bars, before, after = S.load(str(p), S.STUDY)
    assert (len(bars), before, after) == (2, 1, 0)
    _csv(p, [datetime(2014, 1, 2, 12, tzinfo=UTC)])
    with pytest.raises(SystemExit, match="sealed"):
        S.load(str(p), S.STUDY)
    _csv(p, [datetime(2026, 9, 9, 12, tzinfo=UTC), datetime(2026, 9, 10, 12, tzinfo=UTC)])
    bars, before, after = S.load(str(p), S.USED)
    assert (len(bars), before, after) == (1, 0, 1)


def test_swing_not_usable_on_its_confirmation_bar():
    rows = tent(18, 17)                              # swing at 17 is confirmed at the close of 21
    b = mk(rows + [(100, 100.3 - 0.01 * j, 99.5, 100) for j in range(3)] + [(100, 104, 99.5, 103.1)]
           + [(103.5, 104, 103.2, 103.5)] * 20)
    assert [e for e in S.breaks(b, 4, 18) if e["side"] == "up" and e["level"] == 103.0] == []


def test_trend_uses_exactly_n_bars_back():
    closes = [100.0] * 70
    closes[0], closes[1], closes[65] = 99.0, 101.0, 100.0
    b = mk([(c, c + 0.5, c - 0.5, c) for c in closes])
    assert S.trend_tag(65, b, "up", 65) is True       # 100 vs 99, not 101


def test_big_move_uses_the_previous_bar_atr():
    bb = mk(flat(20) + [(100, 102.1, 100, 102)])      # TR 2.1: >= 2 x ATR(prev) 1.0, < 2 x ATR(incl.) 1.08
    assert S.big_tag(20, bb, S.atr_series(bb), False)


def test_quiet_range_excludes_the_break_bar():
    b = mk(flat(25) + [(100, 110, 90, 105)])
    atr = S.atr_series(b)
    assert S.quiet_ratio(25, b, atr) == pytest.approx(1.0 / atr[24])


def test_loader_applies_the_weekend_rule(tmp_path):
    # Fri session 2010-01-08 (opens Thu 17:00 NY = 22:00 UTC), a Saturday-session candle (Fri 22:00 UTC),
    # a Sunday-session candle (Sat 22:00 UTC... Sun 13:00 NY = 18:00 UTC) and Monday 2010-01-11 (Sun 22:00 UTC)
    d = {datetime(2010, 1, 7, 22, tzinfo=UTC): (10, 11, 9, 10.5), datetime(2010, 1, 8, 22, tzinfo=UTC): (10.5, 30, 1, 10.6),
         datetime(2010, 1, 9, 22, tzinfo=UTC): (10.7, 12.5, 10.2, 10.8), datetime(2010, 1, 10, 22, tzinfo=UTC): (11, 12, 10.5, 11.5)}
    h4 = {datetime(2010, 1, 7, 22, tzinfo=UTC): (10, 11, 9, 10.5), datetime(2010, 1, 8, 22, tzinfo=UTC): (10.5, 30, 1, 10.6),
          datetime(2010, 1, 10, 18, tzinfo=UTC): (10.7, 12.5, 10.2, 10.8), datetime(2010, 1, 10, 22, tzinfo=UTC): (11, 12, 10.5, 11.5)}
    for g, rows in (("D", d), ("H4", h4), ("H1", h4)):
        with open(tmp_path / f"XAU_USD_{g}.csv", "w") as fh:
            fh.write("time_utc,o,h,l,c\n")
            for t, (o, h, lo, c) in sorted(rows.items()):
                fh.write(f"{t.isoformat()},{o},{h},{lo},{c}\n")
    out = S.load_instrument(str(tmp_path), "XAU_USD", S.STUDY)
    dd = out["D"][0]
    assert [b[0] for b in dd] == [datetime(2010, 1, 7, 22, tzinfo=UTC), datetime(2010, 1, 10, 22, tzinfo=UTC)]
    assert dd[1][1:5] == (10.7, 12.5, 10.2, 11.5)          # Sunday open, combined high/low, Monday close
    hh = out["H4"][0]
    assert [b[0] for b in hh] == [datetime(2010, 1, 7, 22, tzinfo=UTC), datetime(2010, 1, 10, 22, tzinfo=UTC)]
    assert hh[1][1:5] == (10.7, 12.5, 10.2, 11.5)
    assert all(b[2] != 30 for b in dd + hh)                 # the Saturday-session candle is gone
