"""
test_desk_rules_history.py — the desk-rules history test (DRH-1,
docs/specs/desk_rules_history_spec.md): the sealed years are refused, a
morning sees only what was known by then, a real edge is found and random
leans are not.
"""
import os
import sys
from datetime import date, datetime, timedelta, timezone

import numpy as np
import pytest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "studies", "shared_tools"))
import study_paths  # noqa: E402,F401
import desk_rules_history_study as S  # noqa: E402
from desks import sources  # noqa: E402


# ── the seal ─────────────────────────────────────────────────────────────────

def _file(tmp_path, text):
    p = tmp_path / "f.csv"
    p.write_text(text)
    return str(p)


@pytest.mark.parametrize("stamp,ok", [("2013-12-30T21:45:00+00:00", True), ("2013-12-30T22:00:00+00:00", False),
                                      ("2017-05-05T10:00:00+00:00", False), ("2021-04-26T20:45:00+00:00", False),
                                      ("2021-04-26T21:00:00+00:00", True)])
def test_a_sealed_bar_is_refused(tmp_path, stamp, ok):
    p = _file(tmp_path, f"time_utc,o,h,l,c\n{stamp},1,2,0,1\n")
    if ok:
        assert len(S.read_bars(p)) == 1
    else:
        with pytest.raises(SystemExit, match="sealed"):
            S.read_bars(p)


def test_a_sealed_rate_or_report_is_refused_and_the_buffer_day_dropped(tmp_path):
    assert S.read_yields(_file(tmp_path, "date,dfii10\n2013-12-30,0.7\n2013-12-31,0.8\n2013-12-27,\n")) == [(date(2013, 12, 30), 0.7)]
    with pytest.raises(SystemExit, match="sealed"):
        S.read_yields(_file(tmp_path, "date,dfii10\n2014-01-02,0.7\n"))
    head = "report_date,long,short,open_interest,published,published_how\n"
    with pytest.raises(SystemExit, match="sealed"):
        S.read_cftc(_file(tmp_path, head + "2021-04-20,3,1,10,2021-04-23,usual day\n"))
    assert len(S.read_cftc(_file(tmp_path, head + "2021-04-27,3,1,10,2021-04-30,usual day\n"))) == 1


def test_no_span_reaches_into_the_sealed_years():
    for s in S.SPANS.values():
        assert s.last < S.BLOCK[0] or s.first > S.BLOCK[1]
    assert S.BLOCK == (date(2013, 12, 31), date(2021, 4, 26))


# ── what a morning may see ───────────────────────────────────────────────────

DAY = date(2012, 5, 16)        # a Wednesday


def _weekdays(last, n):
    out, d = [], last
    while len(out) < n:
        if d.weekday() < 5:
            out.append(d)
        d -= timedelta(days=1)
    return out[::-1]


def _bars(last, n, closes):
    return [sources.Bar(d, c + 1, c - 1, c) for d, c in zip(_weekdays(last, n), closes)]


def _inputs(after=0.0):
    """Flat history up to the day before DAY; everything dated DAY or later is changed by `after`."""
    n = 90
    days = _weekdays(DAY + timedelta(days=7), n)
    val = lambda base, k: [base + (k * after if d >= DAY else 0) for d in days]
    gold = [sources.Bar(d, c + 1, c - 1, c) for d, c in zip(days, val(1600.0, 50))]
    fx = {p: [sources.Bar(d, c, c, c) for d, c in zip(days, val(1.0, 0.2))] for p in S.PAIRS[1:]}
    ylds = list(zip(days, val(1.0, 1)))
    cftc = [(date(2012, 5, 4), sources.Week(date(2012, 5, 1), 50, 30, 100)),
            (date(2012, 5, 11), sources.Week(date(2012, 5, 8), 50, 30, 100)),
            (DAY, sources.Week(date(2012, 5, 15), 50 + int(40 * after), 30, 100))]
    return gold, fx, ylds, cftc


def test_nothing_dated_or_published_on_the_morning_is_seen():
    base = S.leans_on(DAY, *_inputs(0.0))
    assert {k: v[1] for k, v in base.items()} == dict.fromkeys(S.RULES, "no view")
    assert S.leans_on(DAY, *_inputs(1.0)) == base
    assert S.leans_on(DAY, *_inputs(-1.0)) == base


def test_the_next_morning_does_see_it():
    later = S.leans_on(DAY + timedelta(days=1), *_inputs(1.0))
    assert later["rates"] == (-1, "down") and later["chart"] == (1, "up") and later["positioning"] == (1, "up")


def test_the_live_rules_are_called_not_copied(monkeypatch):
    seen = []
    real = S.rates.report
    monkeypatch.setattr(S.rates, "report", lambda data, now: seen.append(now) or real(data, now))
    S.leans_on(DAY, *_inputs())
    assert len(seen) == 1 and seen[0].astimezone(S.PT).strftime("%Y-%m-%d %H:%M") == "2012-05-16 03:35"


def test_the_price_is_the_330_am_pacific_close_winter_and_summer():
    utc = timezone.utc
    m15 = {datetime(2012, 1, 11, 11, 15, tzinfo=utc): (1, 1, 1, 10.0), datetime(2012, 1, 11, 11, 30, tzinfo=utc): (1, 1, 1, 99.0),
           datetime(2012, 7, 11, 10, 15, tzinfo=utc): (1, 1, 1, 20.0), datetime(2012, 7, 11, 11, 15, tzinfo=utc): (1, 1, 1, 99.0),
           datetime(2012, 7, 14, 10, 15, tzinfo=utc): (1, 1, 1, 99.0)}
    assert S.price_mornings(m15, date(2012, 1, 1), date(2012, 12, 31)) == [(date(2012, 1, 11), 10.0), (date(2012, 7, 11), 20.0)]


def _m15(prices):
    return {datetime(d.year, d.month, d.day, 3, 15, tzinfo=S.PT).astimezone(timezone.utc): (p, p, p, p) for d, p in prices}


def test_the_move_is_to_the_next_morning_in_atr_and_stops_at_a_long_gap():
    gold, fx, ylds, cftc = _inputs()
    ms = S.build(_m15([(date(2012, 5, 10), 1600.0), (date(2012, 5, 11), 1604.0), (date(2012, 5, 14), 1603.0),
                       (date(2012, 5, 21), 1650.0)]), gold, fx, ylds, cftc, date(2012, 5, 1), date(2012, 5, 31))
    assert [m.move for m in ms] == [2.0, -0.5, None, None]         # every bar is 2 wide, so ATR is 2


def test_positioning_is_judged_from_one_weeks_first_morning_to_the_next():
    mk = lambda d, p, v: S.Morning(d, p, 2.0, 0.0, {"positioning": (v, "")})
    ms = [mk(date(2012, 5, 8), 100.0, 1), mk(date(2012, 5, 9), 150.0, -1), mk(date(2012, 5, 14), 104.0, -1),
          mk(date(2012, 5, 28), 90.0, 1)]
    assert S.by_week(ms) == [(date(2012, 5, 8), 2.0, 1)]


# ── the edge and the verdict ─────────────────────────────────────────────────

def test_the_edge_takes_out_golds_own_rise():
    m = np.array([1.0, 1.0, 1.0, 1.0])
    assert S.edge(m, np.array([1, 1, 0, 1])) == 0.0
    assert S.edge(np.array([1.0, -1.0, 1.0, -1.0]), np.array([1, -1, 0, 1])) == pytest.approx(1 / 3)


def test_holm_steps_down_and_stops():
    assert S.holm({"a": 0.012, "b": 0.016, "c": 0.024, "d": 0.9}) == {"a": True, "b": True, "c": True, "d": False}
    assert S.holm({"a": 0.013, "b": 0.013, "c": 0.013, "d": 0.013}) == dict.fromkeys("abcd", False)


def _one(**k):
    return dict(dict(edge=0.1, beat=0.99, no_best=0.05, hi=0.2, unit="day"), **k)


@pytest.mark.parametrize("one,holm_pass,two,want", [
    (_one(), True, 0.01, "SUPPORTED"),
    (_one(), False, 0.01, "INCONCLUSIVE"),
    (_one(), True, -0.01, "INCONCLUSIVE"),
    (_one(beat=0.949), True, 0.01, "INCONCLUSIVE"),
    (_one(no_best=-0.001), True, 0.01, "INCONCLUSIVE"),
    (_one(edge=-0.1, hi=-0.02), True, 0.01, "BACKWARDS"),
    (_one(edge=-0.01, hi=0.069), False, 0.01, "REFUTED"),
    (_one(edge=-0.01, hi=0.07), False, 0.01, "INCONCLUSIVE"),
    (_one(edge=-0.01, hi=0.34, unit="week"), False, 0.01, "REFUTED"),
    (_one(edge=-0.01, hi=0.35, unit="week"), False, 0.01, "INCONCLUSIVE")])
def test_the_verdicts(one, holm_pass, two, want):
    assert S.verdict(one, holm_pass, two) == want


def _world(rng, planted, n=1900):
    """Leans that persist like the real ones, and next moves that follow them by `planted` ATR."""
    s = np.repeat(rng.integers(-1, 2, n // 3 + 1), 3)[:n]
    return rng.normal(0.03, 0.72, n) + planted * s, s


def _passes(m, s, draws=400):
    return S.edge(m, s) > 0 and S.two_sided_p(S.boot(m, s, 20, draws)) <= 0.05 / 4 and \
        S.shifted_share(m, s, 60)[0] >= 0.95 and S.without_best(m, s) > 0


def test_a_planted_edge_is_found_and_random_leans_are_not():
    rng = np.random.default_rng(7)
    found = sum(_passes(*_world(rng, 0.15)) for _ in range(20))
    false = sum(_passes(*_world(rng, 0.0)) for _ in range(60))
    assert found >= 18 and false <= 3


def test_the_resampled_range_has_the_right_width():
    m, s = _world(np.random.default_rng(3), 0.0)
    b = S.boot(m, s, 20, 4000)
    want = m.std() / np.count_nonzero(s) ** 0.5
    assert len(b) == 4000 and 0.85 * want < b.std() < 1.15 * want
    assert np.array_equal(b, S.boot(m, s, 20, 4000))


def test_golds_own_rise_is_taken_out_of_every_resample():
    """A rule that always says up, in a market that always rises, has no edge in any resample."""
    m = np.random.default_rng(1).normal(2.0, 0.7, 1900)
    assert np.abs(S.boot(m, np.ones(1900, int), 20, 500)).max() < 1e-9


def test_the_p_value_counts_both_sides():
    draws = np.r_[np.full(2, -1.0), np.full(97, 1.0)]
    assert S.two_sided_p(draws) == S.two_sided_p(-draws) == pytest.approx(2 * 3 / 100)
    assert S.two_sided_p(np.r_[np.full(50, -1.0), np.full(50, 1.0)]) == 1.0


def test_shifted_copies_and_best_rows():
    m, s = _world(np.random.default_rng(5), 0.3)
    share, n = S.shifted_share(m, s, 60)
    assert share == 1.0 and n == len(m) - 119
    c = np.zeros(20)
    c[:5] = 100.0
    assert S.without_best(c, np.ones(20, int)) == pytest.approx(-25.0)


# ── the diagnosis ────────────────────────────────────────────────────────────

def test_lead_and_same_day_are_told_apart():
    rng = np.random.default_rng(11)
    days = _weekdays(date(2012, 12, 31), 600)
    step = rng.normal(0, 0.01, 600)
    path = np.exp(np.cumsum(step))
    fx = {"USD_JPY": [sources.Bar(d, 1, 1, p) for d, p in zip(days, path)],
          "EUR_USD": [sources.Bar(d, 1, 1, 1 / p) for d, p in zip(days, path)],
          "AUD_USD": [sources.Bar(d, 1, 1, 1 / p) for d, p in zip(days, path)]}
    same = [sources.Bar(d, 1, 1, 1000 / p) for d, p in zip(days, path)]
    ahead = [sources.Bar(d, 1, 1, 1000 / p) for d, p in zip(days, np.r_[1.0, path[:-1]])]
    ylds = [(d, float(i)) for i, d in enumerate(days)]
    ylds[5] = (days[5], 99.0)
    a = S.lead_lag(same, fx, ylds, days[0], days[-1])["the dollar"]
    b = S.lead_lag(ahead, fx, ylds, days[0], days[-1])["the dollar"]
    assert a[0][0] < -0.99 and abs(a[1][0]) < 0.15
    assert b[1][0] < -0.99 and abs(b[0][0]) < 0.15 and b[2][0] < -0.3


def test_first_rows_and_agreement():
    m, s = np.array([2.0, 0.0, -2.0, 0.0]), np.array([1, 1, -1, 0])
    assert S.first_and_later(m, s) == ((2.0, 2), (0.0, 1))
    mk = lambda mv, vs: S.Morning(DAY, 1, 1, mv, {k: (v, "") for k, v in zip(S.RULES, vs)})
    e, n, hit = S.agreement([mk(1.0, (1, 1, 1, -1)), mk(-1.0, (-1, -1, 0, -1)), mk(0.0, (1, 1, 0, -1))])
    assert (e, n, hit) == (1.0, 2, 1.0)


# ── the freeze ───────────────────────────────────────────────────────────────

def test_the_full_run_refuses_a_changed_spec_changed_data_or_a_second_run(tmp_path, monkeypatch):
    spec = tmp_path / "spec.md"
    spec.write_text("frozen")
    monkeypatch.setattr(S, "SPEC", str(spec))
    monkeypatch.setattr(S, "SPEC_SHA", "0" * 64)
    with pytest.raises(SystemExit, match="not frozen"):
        S.full(str(tmp_path), str(tmp_path / "r.md"))
    monkeypatch.setattr(S, "SPEC_SHA", S.sha(str(spec)))
    (tmp_path / "old.md").write_text("x")
    with pytest.raises(SystemExit, match="runs once"):
        S.full(str(tmp_path), str(tmp_path / "old.md"))
    (tmp_path / "d.csv").write_text("x")
    monkeypatch.setattr(S, "data_files", lambda: ["d.csv"])
    monkeypatch.setattr(S, "DATA_SHA", {"d.csv": "1" * 64})
    with pytest.raises(SystemExit, match="data file differs"):
        S.full(str(tmp_path), str(tmp_path / "r.md"))
    assert not (tmp_path / "r.md").exists()
