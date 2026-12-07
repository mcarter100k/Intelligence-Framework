"""
test_gold_pullback_tf.py — studies/gold_pullback_tf_study.py
(docs/specs/gold_pullback_tf_spec.md §8). Synthetic bars only.
"""
import os
import random
import sys
from datetime import datetime, timedelta, timezone

import pytest

_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(_ROOT, "studies"))
sys.path.insert(0, os.path.join(_ROOT, "foundation", "tools"))
import gold_pullback_tf_study as T  # noqa: E402
import history_study_convert as C  # noqa: E402

G, F = T.G, T.F
UTC = timezone.utc
T0 = datetime(2007, 3, 5, 22, 0, tzinfo=UTC)
RATES = [(datetime(2000, 1, 1).date(), 5.0)]


@pytest.fixture(autouse=True)
def restore_bar_length():
    """GPF-1's runner must be back on 15-minute bars after every test."""
    yield
    G.Q = timedelta(minutes=15)


def rw(n, seed, minutes, px=1000.0, vol=0.8, drift=0.0):
    rng = random.Random(seed)
    out, c = [], px
    step = timedelta(minutes=minutes)
    for i in range(n):
        o = c
        c = o + drift + rng.gauss(0, vol)
        out.append((T0 + i * step, o, max(o, c) + abs(rng.gauss(0, vol / 2)), min(o, c) - abs(rng.gauss(0, vol / 2)), c))
    return out


def agg(bars, key):
    groups = {}
    for b in bars:
        groups.setdefault(key(b[0]), []).append(b)
    return [(g[0][0], g[0][1], max(x[2] for x in g), min(x[3] for x in g), g[-1][4])
            for g in (groups[k] for k in sorted(groups))]


def era(q):
    return {"M15": q, "H1": agg(q, lambda t: t.replace(minute=0)),
            "H4": agg(q, lambda t: T0 + ((t - T0) // timedelta(hours=4)) * timedelta(hours=4)),
            "D": agg(q, C.session_day)}


@pytest.fixture(scope="module")
def eras30():
    return [era(rw(70 * 48, s, 30, vol=1.1, drift=d)) for s, d in ((1, 0.03), (2, -0.03), (3, 0.0))]


def test_constants_pinned():
    assert T.ALPHA6 == pytest.approx(0.008512, abs=1e-6)
    assert (T.CONF_UPPER, T.REFUTE_LINE, T.MIN_N) == (0.90, 0.05, 20)
    assert T.TFS == {"M5": 5, "M30": 30, "H1": 60} and T.SIGNALS == ("A", "C")
    assert [T.minutes_of(x) for x in ("M5", "M15", "M30", "H1")] == [5, 15, 30, 60]


def test_file_pins_match_the_spec():
    spec = open(T.SPEC).read()
    for (e, tf), (_, _, want) in T.FILES.items():
        if (e, tf) != ("STUDY", "M15") and (e, tf) != ("USED", "M15"):
            assert want[:8] in spec, (e, tf)


def test_use_tf_switches_gpf1_bar_length():
    T.use_tf(30)
    assert G.Q == timedelta(minutes=30)
    T.use_tf(T.minutes_of("H1"))
    assert G.Q == timedelta(hours=1)


def test_one_hour_time_exit_is_120_bars():
    h1 = rw(200, 4, 60)
    times = [b[0] for b in h1]
    T.use_tf(T.minutes_of("H1"))
    assert G.time_exit_index(times, times, 5) == 125
    assert G.time_exit_index(times, times, 90) == len(times)


def test_thirty_minute_trades_sit_on_the_30_minute_grid(eras30):
    T.use_tf(30)
    n = 0
    for ed in eras30:
        qt = [b[0] for b in ed["M15"]]
        for cell in ("A", "C"):
            for t in G.run_cell(ed, cell, RATES)[0]:
                assert t["t_in"] == qt[t["fi"]] + timedelta(minutes=30)
                assert t["t_out"] == qt[t["ei"]] + timedelta(minutes=30)
                assert t["entry"] == pytest.approx((ed["M15"] if t["side"] == "long" else F.mirror(ed["M15"]))[t["fi"]][4])
                n += 1
    assert n >= 5


def test_paired_waiting_order_equals_gpf1_l_when_its_slot_was_free(eras30):
    T.use_tf(30)
    checked = 0
    for ed in eras30:
        own = {t["key"]: t for t in G.run_cell(ed, "L", RATES)[0]}
        sess = F.session_table(ed["D"])
        setups = {(s["side"], s["order_t"]): s for s in G.build_setups(ed["H4"], sess)}
        for cell in ("A", "C"):
            trades, _ = G.run_cell(ed, cell, RATES)
            pairs, why = T.paired(ed, trades, RATES)
            assert len(pairs) + sum(why.values()) == len(trades)
            for t, r in pairs:
                if t["key"] in own:
                    o = own[t["key"]]
                    st, r2, det = T.l_on_setup(ed, setups[t["key"]], RATES)
                    assert r == pytest.approx(o["r"]) == pytest.approx(r2)
                    assert (det["ei"], det["t_out"], det["how"]) == (o["ei"], o["t_out"], o["how"])
                    assert det["exit"] == pytest.approx(o["exit"]) and det["entry"] == pytest.approx(o["entry"])
                    checked += 1
    assert checked >= 5


def test_waiting_order_stopped_on_its_fill_bar():
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import test_gold_pullback_fib as P
    T.use_tf(15)
    ed = P.crafted([(117.0, 121.0, 60.0, 108.0)] + P.RISE)    # the touch bar also trades through the stop
    sess = F.session_table(ed["D"])
    s = [x for x in G.build_setups(ed["H4"], sess) if x["side"] == "long" and x["A"] is not None][0]
    st, r, det = T.l_on_setup(ed, s, RATES)
    assert st == "entered" and det["ei"] == det["ti"] and det["how"] == "stop" and r < -0.9


def test_unpaired_setups_are_counted(eras30, monkeypatch):
    T.use_tf(30)
    ed = eras30[0]
    trades, _ = G.run_cell(ed, "A", RATES)
    assert trades
    monkeypatch.setattr(T, "l_on_setup", lambda ed, s, rates: ("below_1to3", None, {}))
    pairs, why = T.paired(ed, trades, RATES)
    assert pairs == [] and why == {"below_1to3": len(trades)}


def test_diffs_sign():
    assert T.diffs([({"r": 2.0}, -1.0), ({"r": -1.0}, 3.0)]) == [3.0, -4.0]


def test_diff_stats_and_verdict_rules():
    assert T.verdict(T.diff_stats([0.5] * 19)) == "INSUFFICIENT"
    rng = random.Random(1)
    up = [0.6 + rng.gauss(0, 0.5) for _ in range(60)]
    assert T.verdict(T.diff_stats(up)) == "SUPPORTED"
    down = [-0.4 + rng.gauss(0, 0.5) for _ in range(60)]
    assert T.verdict(T.diff_stats(down)) == "REFUTED"
    mid = [1.0, -0.8] * 20                              # mean +0.1R, wide
    assert T.verdict(T.diff_stats(mid)) == "INCONCLUSIVE"
    assert T.verdict({"n": 30, "lower": 0.1, "no_best": -0.1, "upper": 1.0}) == "INCONCLUSIVE"
    assert T.verdict({"n": 30, "lower": -0.1, "no_best": 0.2, "upper": 0.049}) == "REFUTED"
    assert T.verdict({"n": 30, "lower": -0.1, "no_best": 0.2, "upper": 0.051}) == "INCONCLUSIVE"


def test_lower_bound_uses_the_six_cell_alpha():
    rng = random.Random(3)
    d = [0.15 + rng.gauss(0, 1.0) for _ in range(80)]
    s = T.diff_stats(d)
    want = F.bootstrap_lower_bound(d, conf=1 - T.ALPHA6, iters=F.RESAMPLES, seed=F.SEED)
    assert s["lower"] == pytest.approx(want)
    assert s["upper"] == pytest.approx(F.bootstrap_upper_bound(d, conf=0.90, iters=F.RESAMPLES, seed=F.SEED))


def test_full_refuses_while_unfrozen(tmp_path, monkeypatch):
    monkeypatch.setattr(T, "SPEC_SHA", None)
    with pytest.raises(SystemExit, match="not frozen"):
        T.full("x", {}, "x", str(tmp_path / "r.md"))


def test_full_runs_once(tmp_path):
    r = tmp_path / "r.md"
    r.write_text("done")
    with pytest.raises(SystemExit, match="runs once"):
        T.full("x", {}, "x", str(r))
