"""
test_desk_rules_history.py — the desk-rules history test (DRH-1,
docs/specs/desk_rules_history_spec.md): the sealed years are refused, a
morning sees only what was known by then, a real edge is found and random
leans are not.
"""
import csv
import json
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
    (_one(hi=0.066), True, -0.01, "INCONCLUSIVE"),                 # a pass that fails the repeat is never REFUTED
    (_one(hi=0.066, beat=0.94), True, 0.01, "INCONCLUSIVE"),
    (_one(beat=0.949), True, 0.01, "INCONCLUSIVE"),
    (_one(no_best=-0.001), True, 0.01, "INCONCLUSIVE"),
    (_one(edge=-0.1, hi=-0.02, no_best=-0.05), True, -0.01, "BACKWARDS"),
    (_one(edge=-0.1, hi=-0.02, no_best=-0.05), True, 0.01, "REFUTED"),
    (_one(edge=-0.1, hi=-0.02, no_best=0.001), True, -0.01, "REFUTED"),
    (_one(edge=-0.1, hi=-0.02, no_best=-0.05, beat=0.94), True, -0.01, "REFUTED"),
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
    lucky, leans = np.r_[np.full(5, 10.0), np.full(5, -10.0), np.full(90, -0.1)], np.r_[np.ones(5, int), np.zeros(5, int), np.ones(90, int)]
    assert S.edge(lucky, leans) > 0 > S.without_best(lucky, leans)
    assert S.edge(-lucky, leans) < 0 < S.without_best(-lucky, leans)
    assert S.shifted_share(m, -s, 60)[0] == 1.0                    # below zero, "more extreme" means lower


def test_the_frozen_numbers():
    assert (S.DRAWS, S.SEED, S.ALPHA, S.ATR_N, S.MAX_GAP, S.BEST_OUT, S.SMALL_N) == (10_000, 20261216, 0.05, 14, 4, 5, 20)
    assert S.BLOCK_LEN == {"day": 20, "week": 4} and S.MIN_SHIFT == {"day": 60, "week": 8}
    assert S.RULED_OUT == {"day": 0.07, "week": 0.35}
    assert [(x.first, x.last) for x in S.SPANS.values()] == [
        (date(2006, 6, 1), date(2013, 12, 30)), (date(2021, 4, 28), date(2026, 9, 9)), (date(2026, 9, 10), date(2026, 12, 16))]
    assert set(S.CODE_FILES) == {f"desks/{n}.py" for n in ("rates", "dollar", "positioning", "chart", "report", "sources")} | {
        "studies/shared_tools/history_study_convert.py"}


def test_holm_is_judged_on_stage_1_and_the_repeat_on_stage_2():
    strong, weak = dict(_one(), p=0.001), dict(_one(edge=0.001, hi=0.05), p=0.9)
    one, two = {r: weak for r in S.RULES}, {r: dict(weak) for r in S.RULES}
    one["dollar"], one["chart"], two["chart"], two["rates"] = strong, strong, dict(strong, edge=-0.1), strong
    got = S.judge(one, two)
    assert got["dollar"] == ("SUPPORTED", True) and got["chart"] == ("INCONCLUSIVE", True) and got["rates"] == ("REFUTED", False)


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


def test_a_real_rate_that_rises_with_gold_gives_a_positive_link():
    days, step = _weekdays(date(2012, 12, 31), 400), np.random.default_rng(2).normal(0, 0.01, 400)
    gold = [sources.Bar(d, 1, 1, p) for d, p in zip(days, 1000 * np.exp(np.cumsum(step)))]
    fx = {p: [sources.Bar(d, 1, 1, 1 + 0.001 * (i % 3)) for i, d in enumerate(days)] for p in S.PAIRS[1:]}
    got = S.lead_lag(gold, fx, list(zip(days, np.cumsum(step))), days[0], days[-1])["the real rate"]
    assert got[0][0] > 0.99 and abs(got[1][0]) < 0.2


def test_first_rows_and_agreement():
    m, s = np.array([2.0, 0.0, -2.0, 0.0]), np.array([1, 1, -1, 0])
    a, b = S.first_and_later(m, s)
    assert a == (2.0, 0.0, 2) and (b[0] != b[0] and b[2] == 1)
    assert S.mean_se_n(np.array([1.0, 3.0])) == pytest.approx((2.0, 1.0, 2))
    mk = lambda mv, vs: S.Morning(DAY, 1, 1, mv, {k: (v, "") for k, v in zip(S.RULES, vs)})
    mv, ag = S.agreement([mk(1.0, (1, 1, 1, -1)), mk(-1.0, (-1, -1, 0, -1)), mk(0.0, (1, 1, 0, -1)), mk(None, (1, 1, 1, 1))])
    assert list(mv) == [1.0, -1.0, 0.0] and list(ag) == [1, -1, 0]


def test_the_hit_rate_stands_beside_its_luck():
    m, s = np.array([1.0, 1.0, 1.0, -1.0]), np.array([1, 1, -1, 0])
    assert S.hit_and_chance(m, s) == pytest.approx((2 / 3, (0.75 + 0.75 + 0.25) / 3))


# ── a small made-up archive, end to end ──────────────────────────────────────

NYC = S.NY
WORLD = {"stage 1": (date(2011, 1, 3), date(2013, 12, 20)), "stage 2": (date(2022, 1, 3), date(2024, 12, 20)),
         "stage 2b": (date(2026, 5, 4), date(2026, 12, 16))}


def _session_open(d):
    """A daily bar opens at 5 PM New York on the day before its session."""
    e = d - timedelta(days=1)
    return datetime(e.year, e.month, e.day, 17, tzinfo=NYC).astimezone(timezone.utc)


def _write(path, head, rows):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "a", newline="") as fh:
        w = csv.writer(fh)
        if fh.tell() == 0:
            w.writerow(head)
        w.writerows(rows)


def _archive(root, plant, seed=4):
    """An archive in which gold's next move is `plant[stage]` ATR times the dollar rule's lean,
    worked out here without the study's code. Returns {stage: (moves, leans)} for the dollar."""
    rng, truth = np.random.default_rng(seed), {}
    for name, (lo, hi) in WORLD.items():
        sp = S.SPANS[name]
        days = [lo + timedelta(k) for k in range((hi - lo).days + 1) if (lo + timedelta(k)).weekday() < 5]
        fx = {p: np.exp(np.cumsum(rng.normal(0, 0.004, len(days)))) for p in S.PAIRS[1:]}
        sign = {"USD_JPY": 1, "EUR_USD": -1, "AUD_USD": -1}
        lean = np.zeros(len(days), int)
        for i in range(6, len(days)):                 # morning i knows closes up to day i-1
            b = round(sum(sign[p] * (fx[p][i - 1] / fx[p][i - 6] - 1) for p in fx) / 3 * 100, 2)
            lean[i] = -1 if b >= 0.5 else 1 if b <= -0.5 else 0
        close, half = 1500 + np.cumsum(rng.normal(0, 5, len(days))), rng.uniform(3, 9, len(days))
        price, atr = np.full(len(days), 1500.0), np.zeros(len(days))
        for i in range(14, len(days)):
            atr[i] = 2 * half[i - 14:i].mean()
            if i + 1 < len(days):
                price[i + 1] = price[i] + atr[i] * (plant[name] * lean[i] + rng.normal(0.05, 0.3))
        head = ["time_utc", "o", "h", "l", "c"]
        iso = lambda t: t.isoformat()
        for p in S.PAIRS:
            c, h = (close, half) if p == "XAU_USD" else (fx[p], np.zeros(len(days)))
            rows = [[iso(_session_open(d)), x, x + y, x - y, x] for d, x, y in zip(days, c, h)]
            path = str(root / sp.daily_dir / sp.daily_name.format(p))
            if name == "stage 1":                     # weekend bars, which the approved rule must remove
                sat = [[iso(_session_open(d + timedelta(1))), 9, 9999, 1, 9] for d in days if d.weekday() == 4]
                sun = [[iso(_session_open(d + timedelta(2))), x, x, x, 7] for d, x in zip(days, np.r_[c[1:], c[-1:]])
                       if d.weekday() == 4 and d != days[-1]]
                rows = sorted(rows + sat + sun)
            _write(path, head, rows)
            if name != "stage 2b":
                _write(str(root / sp.daily_dir / f"{p}_H4.csv"), head, rows)
        _write(str(root / sp.m15), head, [[iso(datetime(d.year, d.month, d.day, 3, 15, tzinfo=S.PT).astimezone(timezone.utc)),
                                          x, x, x, x] for d, x in zip(days, price)])
        _write(str(root / sp.yields), ["date", "dfii10"], [[d, round(float(v), 2)] for d, v in
                                                          zip(days, 1 + np.cumsum(rng.normal(0, 0.03, len(days))))])
        _write(str(root / sp.cftc), ["report_date", "long", "short", "open_interest", "published", "published_how"],
               [[d, int(rng.integers(40, 60)) * 1000, 30000, 100000, d + timedelta(3), "usual day"] for d in days if d.weekday() == 1])
        keep = [i for i in range(14, len(days) - 1) if days[i] >= sp.first]
        truth[name] = (np.array([(price[i + 1] - price[i]) / atr[i] for i in keep]), lean[keep], [days[i] for i in keep])
    return truth


@pytest.fixture
def small(monkeypatch):
    monkeypatch.setattr(S, "DRAWS", 500)
    monkeypatch.setattr(S.boot, "__defaults__", (500, S.SEED))


def test_the_replay_matches_an_independent_calculation(tmp_path, small):
    truth = _archive(tmp_path, {"stage 1": 0.2, "stage 2": -0.2, "stage 2b": 0.0})
    loaded = {n: S.load(str(tmp_path), sp) for n, sp in S.SPANS.items()}
    for n, (m, s, days) in truth.items():
        got_days, gm, gs, unit = S.series(loaded[n][0], "dollar")
        assert got_days == days and unit == "day"
        np.testing.assert_allclose(gm, m, atol=1e-6)
        assert list(gs) == list(s)
    gold = loaded["stage 1"][1]
    assert all(b.closed.weekday() < 5 and b.high < 5000 for b in gold) and gold[0].closed == date(2011, 1, 3)
    x = S.measure(loaded["stage 1"][0], "dollar")
    m, s, _ = truth["stage 1"]
    assert x["edge"] == pytest.approx(float(np.sum(s * (m - m.mean())) / np.count_nonzero(s)), abs=1e-6) and x["edge"] > 0.15
    assert (x["lo"], x["hi"]) == pytest.approx(tuple(np.percentile(S.boot(x["m"], x["s"], 20), [2.5, 97.5])))
    assert S.measure(loaded["stage 1"][0], "positioning")["unit"] == "week"


def _text(tmp_path, plant):
    _archive(tmp_path, plant)
    return "\n".join(S.report_lines({n: S.load(str(tmp_path), sp) for n, sp in S.SPANS.items()}, ["head"]))


def test_the_report_supports_a_repeated_edge_only(tmp_path, small):
    both = _text(tmp_path / "a", {"stage 1": 0.2, "stage 2": 0.2, "stage 2b": 0.0})
    one = _text(tmp_path / "b", {"stage 1": 0.2, "stage 2": -0.2, "stage 2b": 0.0})
    back = _text(tmp_path / "c", {"stage 1": -0.2, "stage 2": -0.2, "stage 2b": 0.0})
    assert "| DOLLAR_v1 | **SUPPORTED** |" in both and both.count("**SUPPORTED**") == 1
    assert "| DOLLAR_v1 | **INCONCLUSIVE** |" in one and "| DOLLAR_v1 | **BACKWARDS** |" in back
    assert "| POSITIONING_v1, per week |" in both and "INSUFFICIENT" in both and "nan" not in both.split("## Stage 2b")[0]


# ── the freeze ───────────────────────────────────────────────────────────────

def test_the_full_run_refuses_anything_that_changed_and_runs_once(tmp_path, monkeypatch, small):
    arch, spec = tmp_path / "arch", tmp_path / "spec.md"
    _archive(arch, {"stage 1": 0.2, "stage 2": 0.2, "stage 2b": 0.0})
    spec.write_text("frozen")
    monkeypatch.setattr(S, "SPEC", str(spec))
    monkeypatch.setattr(S, "MARKER", str(tmp_path / "started.json"))
    monkeypatch.setattr(S, "REPORT", str(tmp_path / "result.md"))
    good = {"SPEC_SHA": S.sha(str(spec)), "DATA_SHA": {f: S.sha(str(arch / f)) for f in S.data_files()},
            "CODE_SHA": {f: S.sha(os.path.join(study_paths.PROJECT_ROOT, f)) for f in S.CODE_FILES}}
    for name, says in (("SPEC_SHA", "not frozen"), ("DATA_SHA", "data file differs"), ("CODE_SHA", "rule differs")):
        for k, v in good.items():
            monkeypatch.setattr(S, k, v)
        for bad in (None, "0" * 64 if name == "SPEC_SHA" else dict(good[name], **{next(iter(good[name])): "0" * 64})):
            monkeypatch.setattr(S, name, bad)
            with pytest.raises(SystemExit, match=says):
                S.full(str(arch))
    assert not os.path.exists(S.MARKER) and not os.path.exists(S.REPORT)
    for k, v in good.items():
        monkeypatch.setattr(S, k, v)
    real = S.load
    monkeypatch.setattr(S, "load", lambda *a: os.path.exists(S.MARKER) and real(*a))   # the marker comes first
    S.full(str(arch))
    assert "**SUPPORTED**" in open(S.REPORT).read() and json.load(open(S.MARKER))["code"] == good["CODE_SHA"]
    for gone in (S.REPORT, None):
        with pytest.raises(SystemExit, match="runs once"):
            S.full(str(arch))
        if gone:
            os.remove(gone)


def test_the_marker_and_the_result_have_one_fixed_place_outside_the_project():
    for p in (S.MARKER, S.REPORT):
        assert os.path.isabs(p) and not p.startswith(study_paths.PROJECT_ROOT)


def test_the_freeze_matches_the_spec_and_the_live_rules():
    """Red here means the spec or a live rule changed after DRH-1 was frozen: the result no longer
    describes the rule that runs. A changed rule needs a new id (design §5); never re-pin this one."""
    assert S.sha(S.SPEC) == S.SPEC_SHA
    for r in S.RULES:
        assert S.sha(os.path.join(study_paths.PROJECT_ROOT, "desks", r + ".py")) == S.CODE_SHA[f"desks/{r}.py"]
    assert sorted(S.CODE_SHA) == sorted(S.CODE_FILES)
    assert sorted(S.DATA_SHA) == S.data_files()
