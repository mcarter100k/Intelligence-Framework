"""
test_gold_pullback_tf.py — studies/pullbacks_and_fibs/gold_pullback_tf_study.py
(docs/specs/gold_pullback_tf_spec.md §8). Synthetic bars only.
"""
import os
import random
import sys
from datetime import datetime, timedelta, timezone

import pytest

_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
from _paths import use_studies  # noqa: E402
use_studies()  # every study folder on the import path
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


def test_files_map_each_era_and_timeframe_to_its_own_file():
    assert {k: v[:2] for k, v in T.FILES.items()} == {
        ("STUDY", "M5"): ("sub_study", "XAU_USD_M5_STUDY.csv"),
        ("STUDY", "M30"): ("sub_study", "XAU_USD_M30_STUDY.csv"),
        ("STUDY", "M15"): ("m15_study", "XAU_USD_M15_STUDY.csv"),
        ("USED", "M5"): ("sub_used", "XAU_USD_M5_USED.csv"),
        ("USED", "M30"): ("sub_used", "XAU_USD_M30_USED.csv"),
        ("USED", "M15"): ("sub_used", "XAU_USD_M15_USED.csv")}
    assert T.FILES[("STUDY", "M5")][2] == "6270f137e750085205a01922229f5a5d63e26da45e8a57155059f0a108daa17b"
    assert T.FILES[("STUDY", "M30")][2] == "359d1c6a1622482540f4c65338275a7a2a2e7f192e0b4eb22d50f8eb9c00dfc1"
    assert T.FILES[("STUDY", "M15")][2] == G.M15["STUDY"][1] and T.FILES[("USED", "M15")][2] == G.M15["USED"][1]
    assert T.FILES[("USED", "M5")][2].startswith("92c3957a") and T.FILES[("USED", "M30")][2].startswith("3f8636bc")


def test_load_all_refuses_a_file_of_the_wrong_timeframe(monkeypatch):
    e = era(rw(4 * 24 * 12, 9, 15))
    bars = {"M5": rw(300, 1, 5), "M15": e["M15"], "M30": rw(300, 2, 30)}
    monkeypatch.setattr(F, "load_all", lambda arch: {k: {x: e[k] for x in F.ERAS} for k in ("H4", "H1", "D")})
    monkeypatch.setattr(G, "load_m15", lambda path, want, era_: bars[os.path.basename(path).split("_")[2]])
    dirs = {"sub_study": "a", "m15_study": "b", "sub_used": "c"}
    out = T.load_all("x", dirs)                                  # right spacing: loads
    assert out["STUDY"]["M5"]["M15"] is bars["M5"] and out["USED"]["H1"]["M15"] is e["H1"]
    good = dict(bars)
    for tf, wrong in (("M5", "M30"), ("M15", "M5"), ("M30", "M15")):   # one file of the wrong timeframe at a time
        bars.update(good)
        bars[tf] = good[wrong] if wrong != "M15" else e["M15"]
        with pytest.raises(SystemExit, match=f"STUDY {tf}: commonest bar gap"):
            T.load_all("x", dirs)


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
            pairs, why, split = T.paired(ed, trades, RATES)
            assert len(pairs) + sum(why.values()) == len(trades) and sum(split.values()) == len(pairs)
            for t, r in pairs:
                det = T.l_on_setup(ed, setups[t["key"]], RATES)[2]
                assert det["ti"] == t["ti"]                     # the same touch bar as the signal's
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
    pairs, why, split = T.paired(ed, trades, RATES)
    assert pairs == [] and why == {"below_1to3": len(trades)} and not split


def test_exit_split_names():
    assert T.split_name("target_gap", "target") == "both target"
    assert T.split_name("stop", "stop_gap") == "both stopped"
    assert T.split_name("time", "time") == "both timed out"
    assert T.split_name("target", "stop") == T.split_name("time", "target") == "differ"


def test_timeframe_switches_leave_the_15_minute_cells_unchanged():
    """GPF-2's 15-minute row must be GPF-1's: switching to 5, 30 and 60 minutes
    and back reproduces every 15-minute trade exactly."""
    eds = [era(rw(70 * 96, s, 15, vol=0.6, drift=d)) for s, d in ((11, 0.02), (12, -0.02))]
    def run():
        return [(c, t["key"], t["fi"], t["ei"], t["t_in"], t["t_out"], t["r"], t["r_control"])
                for ed in eds for c in ("A", "C", "L") for t in G.run_cell(ed, c, RATES)[0]]
    base = run()
    assert len(base) >= 5
    for m in (5, 30, 60):
        T.use_tf(m)
        assert run() != base                                     # control: the switch does change the reading
        T.use_tf(T.minutes_of(T.REF_TF))
        assert run() == base


@pytest.mark.parametrize("mode", ["counts", "full"])
def test_bar_length_restored_after_a_failed_run(mode, monkeypatch, tmp_path):
    ed = {"M15": [], "H1": [], "H4": [], "D": []}
    monkeypatch.setattr(T, "load_all", lambda arch, dirs: {e: {tf: ed for tf in ("M5", "M15", "M30", "H1")} for e in F.ERAS})
    monkeypatch.setattr(F, "load_rates", lambda fred: RATES)
    monkeypatch.setattr(F, "load_events", lambda: [])
    monkeypatch.setattr(T, "SPEC_SHA", F.sha(T.SPEC))
    seen = []
    def boom(*a, **k):
        seen.append(G.Q)
        raise RuntimeError("planted")
    monkeypatch.setattr(G, "run_cell", boom)
    with pytest.raises(RuntimeError, match="planted"):
        T.counts("x", {}, "x") if mode == "counts" else T.full("x", {}, "x", str(tmp_path / "r.md"))
    assert seen == [timedelta(minutes=5)]                         # it failed while on 5-minute bars
    assert G.Q == timedelta(minutes=15) and not (tmp_path / "r.md").exists()


@pytest.mark.parametrize("minutes,n", [(60, 210 * 24), (5, 40 * 288)])
def test_one_hour_and_five_minute_cells_end_to_end(minutes, n):
    T.use_tf(minutes)
    got = 0
    for sd, d in ((21, 0.05), (22, -0.05), (23, 0.0)):
        ed = era(rw(n, sd, minutes, vol=0.5 * (minutes / 15) ** 0.5, drift=d * (minutes / 15)))
        qt = [b[0] for b in ed["M15"]]
        for cell in ("A", "C"):
            trades = G.run_cell(ed, cell, RATES)[0]
            for t in trades:
                assert t["t_in"] == qt[t["fi"]] + timedelta(minutes=minutes)
                assert t["t_out"] == qt[t["ei"]] + timedelta(minutes=minutes)
            pairs, why, split = T.paired(ed, trades, RATES)
            assert len(pairs) + sum(why.values()) == len(trades) and sum(split.values()) == len(pairs)
            got += len(pairs)
    assert got >= 3


def test_report_labels(eras30):
    by_tf = {tf: eras30[0] for tf in ("M5", "M15", "M30", "H1")}
    study = "\n".join(T.report_era(by_tf, "STUDY", RATES, []))
    used = "\n".join(T.report_era(by_tf, "USED", RATES, []))
    import re
    assert sorted(re.findall(r"VERDICT (\w+-\w)", study)) == sorted(
        f"{tf}-{c}" for tf in ("M5", "M30", "H1") for c in ("A", "C"))
    assert "VERDICT" not in used and "(learning only, no verdict)" in used and "(verdict data)" in study
    assert "### M15 (reference: R53's data, no verdict)" in study
    assert study.count("exits on the pairs: both target") == 8 and study.count("unpaired (") == 8
    assert G.Q == timedelta(minutes=60)                           # left on the last timeframe; full() resets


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


def test_pinned_spec_hash_matches_the_frozen_spec():
    assert T.SPEC_SHA is not None and F.sha(T.SPEC) == T.SPEC_SHA


def test_full_refuses_if_spec_bytes_differ(tmp_path, monkeypatch):
    monkeypatch.setattr(T, "SPEC_SHA", "0" * 64)
    with pytest.raises(SystemExit, match="not frozen"):
        T.full("x", {}, "x", str(tmp_path / "r.md"))


def test_full_runs_once(tmp_path):
    r = tmp_path / "r.md"
    r.write_text("done")
    with pytest.raises(SystemExit, match="runs once"):
        T.full("x", {}, "x", str(r))
