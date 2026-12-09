"""GRW-1 counts step (docs/specs/gold_release_window_spec.md §2, §3, §7)."""
import os
import sys
from datetime import date, datetime, timedelta, timezone

import pytest

STUDIES = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "studies")
sys.path.insert(0, STUDIES)
import gold_release_window_study as W  # noqa: E402

UTC = timezone.utc


def test_constants_pinned():
    assert (W.BASE_DAYS, W.BASE_RANGE, W.BASE_MIN, W.MIN_N) == (10, 15, 5, 20)
    assert W.FOMC_OK == {"SOURCED", "DERIVED", "SOURCED_SECONDARY", "POSTED_TIME"}
    assert W.SPANS["STUDY"] == (date(2006, 3, 21), date(2013, 12, 30))


def test_release_time_follows_daylight_saving():
    assert W.release_utc(date(2024, 7, 5), "08:30") == datetime(2024, 7, 5, 12, 30, tzinfo=UTC)
    assert W.release_utc(date(2024, 1, 5), "08:30") == datetime(2024, 1, 5, 13, 30, tzinfo=UTC)
    assert W.release_utc(date(2024, 3, 20), "14:00") == datetime(2024, 3, 20, 18, 0, tzinfo=UTC)


def test_study_fomc_uses_only_meetings_with_a_usable_time():
    ev = W.events_study()
    fomc = [t for e, t in ev if e == "FOMC"]
    assert len(fomc) == 19
    assert {e for e, _ in ev} == {"NFP", "CPI", "FOMC"}
    assert all(W.SPANS["STUDY"][0] <= t.date() <= W.SPANS["STUDY"][1] for _, t in ev)


def _weekday_bars(start, n_days, hhmm=(12, 30)):
    out, d = set(), start
    while len(out) < n_days:
        if d.weekday() < 5:
            out.add(datetime(d.year, d.month, d.day, *hhmm, tzinfo=UTC))
        d += timedelta(days=1)
    return out


def test_baseline_takes_the_nearest_ten_non_release_days():
    times = _weekday_bars(date(2024, 6, 3), 40)          # summer: 12:30 UTC = 8:30 ET
    by_clock = W.dates_by_clock(times)
    t = datetime(2024, 7, 5, 12, 30, tzinfo=UTC)
    events = {date(2024, 7, 5), date(2024, 7, 3)}
    got = W.baseline_days(t, by_clock, events)
    assert len(got) == 10
    assert date(2024, 7, 3) not in got and date(2024, 7, 5) not in got
    assert date(2024, 7, 8) in got and date(2024, 7, 2) in got


def test_baseline_ignores_days_without_a_bar_at_that_clock():
    times = _weekday_bars(date(2024, 6, 3), 40) - {datetime(2024, 7, 8, 12, 30, tzinfo=UTC)}
    got = W.baseline_days(datetime(2024, 7, 5, 12, 30, tzinfo=UTC), W.dates_by_clock(times), {date(2024, 7, 5)})
    assert date(2024, 7, 8) not in got


def test_counts_mark_missing_release_bars_and_thin_baselines():
    times = _weekday_bars(date(2024, 6, 3), 8)
    evs = [("NFP", datetime(2024, 6, 7, 12, 30, tzinfo=UTC)),       # bar present, 7 baseline days
           ("CPI", datetime(2024, 6, 12, 13, 0, tzinfo=UTC))]       # no bar at 13:00
    rows, overlap = W.count_span("X", evs, times)
    assert rows["NFP"]["release_bar"] == 1 and rows["NFP"]["usable"] == 1
    assert rows["CPI"]["no_release_bar"] == 1 and rows["CPI"]["usable"] == 0
    times4 = _weekday_bars(date(2024, 6, 3), 5)                      # 4 baseline days < 5
    rows, _ = W.count_span("X", evs[:1], times4)
    assert rows["NFP"]["usable"] == 0


def test_same_day_releases_are_listed():
    t = datetime(2024, 6, 12, 12, 30, tzinfo=UTC)
    _, overlap = W.count_span("X", [("CPI", t), ("FOMC", t + timedelta(hours=5, minutes=30))], {t})
    assert overlap == [date(2024, 6, 12)]


def test_2026_check_fails_on_a_planted_difference(tmp_path):
    good = tmp_path / "new.csv"
    ref = tmp_path / "ref.csv"
    ref.write_text("date,event,time_et,source\n2026-01-09,NFP,08:30,x\n")
    good.write_text("date,event,time_et,scheduled,source_id\n2025-12-05,NFP,08:30,true,y\n2026-01-09,NFP,08:30,true,y\n")
    assert W.check_2026(str(good), str(ref)) == (1, [])
    bad = tmp_path / "bad.csv"
    bad.write_text("date,event,time_et,scheduled,source_id\n2026-01-09,NFP,08:31,true,y\n")
    with pytest.raises(SystemExit, match="differ"):
        W.check_2026(str(bad), str(ref))


def test_exactly_five_normal_days_is_usable():
    t = datetime(2024, 6, 7, 12, 30, tzinfo=UTC)
    rows, _ = W.count_span("X", [("NFP", t)], _weekday_bars(date(2024, 6, 3), 6))   # 5 others
    assert rows["NFP"]["usable"] == 1


def test_2026_check_lists_rows_after_the_price_span_and_still_fails_inside_it(tmp_path):
    ref = tmp_path / "ref.csv"
    ref.write_text("date,event,time_et,source\n2026-01-09,NFP,08:30,x\n2026-11-06,NFP,08:30,x\n")
    new = tmp_path / "new.csv"
    new.write_text("date,event,time_et,scheduled,source_id\n2026-01-09,NFP,08:30,true,y\n")
    assert W.check_2026(str(new), str(ref)) == (1, [("2026-11-06", "NFP", "08:30")])
    ref.write_text("date,event,time_et,source\n2026-01-09,NFP,08:30,x\n2026-09-04,NFP,08:30,x\n")
    with pytest.raises(SystemExit, match="inside the price span"):
        W.check_2026(str(new), str(ref))


# ---- review rev 1 (M1, M3, M6, LOW) ----

def _weekdays(start, n):
    out, d = [], start
    while len(out) < n:
        if d.weekday() < 5:
            out.append(d)
        d += timedelta(days=1)
    return out


def test_good_friday_dates():
    for d in (date(2007, 4, 6), date(2010, 4, 2), date(2012, 4, 6), date(2023, 4, 7), date(2026, 4, 3)):
        assert W.good_friday(d.year) == d


def test_good_friday_releases_are_excluded_and_counted():
    t = datetime(2010, 4, 2, 12, 30, tzinfo=UTC)                      # bar present on Good Friday
    rows, _ = W.count_span("X", [("NFP", t)], _weekday_bars(date(2010, 3, 22), 15))
    assert rows["NFP"]["good_friday"] == 1 and rows["NFP"]["release_bar"] == 0 and rows["NFP"]["usable"] == 0


def test_baseline_excludes_every_table_date_not_only_the_releases_used():
    t = datetime(2024, 6, 7, 12, 30, tzinfo=UTC)
    times = _weekday_bars(date(2024, 6, 3), 6)                        # exactly 5 other days
    other = {date(2024, 6, 7): {"NFP"}, date(2024, 6, 4): {"FOMC"}}   # an untimed meeting on 4 Jun
    rows, _ = W.count_span("X", [("NFP", t)], times, table=other)
    assert rows["NFP"]["usable"] == 0                                  # 4 days left < 5


def test_study_table_holds_unscheduled_and_untimed_rows():
    tab = W.table_events("STUDY")
    for d in (date(2008, 1, 22), date(2007, 8, 17), date(2008, 10, 8), date(2006, 3, 28)):
        assert "FOMC" in tab[d]
    assert {"CPI", "FOMC"} <= tab[date(2008, 9, 16)]


def test_early_close_days_are_kept_out_of_baselines():
    t = datetime(2024, 6, 7, 12, 30, tzinfo=UTC)
    times = _weekday_bars(date(2024, 6, 3), 6)
    rows, _ = W.count_span("X", [("NFP", t)], times, exclude={date(2024, 6, 4)})
    assert rows["NFP"]["usable"] == 0
    full = {datetime(2024, 6, 3, 20, 55, tzinfo=UTC)}                 # Mon last bar 4:55 PM ET
    early = {datetime(2024, 6, 4, 18, 25, tzinfo=UTC)}                # Tue last bar 2:25 PM ET
    weekend = {datetime(2024, 6, 8, 12, 0, tzinfo=UTC)}               # Sat
    assert W.early_close_dates(full | early | weekend) == {date(2024, 6, 4)}


def test_used_events_keep_only_scheduled_rows_inside_the_span(tmp_path):
    p = tmp_path / "e.csv"
    p.write_text("date,event,time_et,scheduled,source_id\n"
                 "2021-04-02,NFP,08:30,true,x\n2021-05-07,NFP,08:30,true,x\n"
                 "2021-05-12,CPI,08:30,false,x\n2026-09-11,CPI,08:30,true,x\n")
    assert W.events_used(str(p)) == [("NFP", datetime(2021, 5, 7, 12, 30, tzinfo=UTC))]


def test_baseline_stays_within_fifteen_trading_days():
    days = _weekdays(date(2024, 1, 1), 61)
    d0 = days[30]
    events = {d0} | {days[30 + k] for k in range(-12, 13)}            # +-1..12 all hold releases
    times = {datetime.combine(d, datetime.min.time(), tzinfo=W.NY).replace(hour=8, minute=30).astimezone(UTC)
             for d in days}
    t = datetime.combine(d0, datetime.min.time(), tzinfo=W.NY).replace(hour=8, minute=30).astimezone(UTC)
    got = W.baseline_days(t, W.dates_by_clock(times), events)
    assert sorted(got) == sorted(days[30 + k] for k in (-15, -14, -13, 13, 14, 15))


def test_baseline_tie_breaks_to_the_earlier_day():
    days = _weekdays(date(2024, 1, 1), 61)
    d0 = days[30]
    events = {d0, days[35]} | {days[30 + k] for k in (-4, -3, -2, -1, 1, 2, 3, 4)}
    times = {datetime.combine(d, datetime.min.time(), tzinfo=W.NY).replace(hour=8, minute=30).astimezone(UTC)
             for d in days}
    t = datetime.combine(d0, datetime.min.time(), tzinfo=W.NY).replace(hour=8, minute=30).astimezone(UTC)
    got = W.baseline_days(t, W.dates_by_clock(times), events)
    assert days[20] in got and days[40] not in got                     # -10 kept, +10 dropped


def test_missing_horizon_window_and_atr_history_are_counted():
    t = datetime(2024, 6, 7, 12, 30, tzinfo=UTC)
    times = _weekday_bars(date(2024, 6, 3), 6)
    times |= {t + k * W.STEP for k in range(-12, 36)} - {t + 2 * W.STEP}  # window, minus the +15 bar
    times.add(datetime(2024, 6, 7, 19, 55, tzinfo=UTC))                     # 3:55 PM ET bar present
    sessions = sorted({W.session_of(x) for x in times})
    rows, _ = W.count_span("X", [("NFP", t)], times, sessions=sessions)
    c = rows["NFP"]
    assert c["usable"] == 1 and c["missing_h2"] == 1 and c["missing_h0"] == 0 and c["missing_h11"] == 0
    assert c["missing_1pm"] == 0 and c["window_incomplete"] == 1 and c["atr_short"] == 1


def test_2026_check_lists_duplicate_differences(tmp_path):
    ref = tmp_path / "ref.csv"
    ref.write_text("date,event,time_et,source\n2026-01-09,NFP,08:30,x\n")
    new = tmp_path / "new.csv"
    new.write_text("date,event,time_et,scheduled,source_id\n2026-01-09,NFP,08:30,true,y\n2026-01-09,NFP,08:30,true,y\n")
    with pytest.raises(SystemExit, match=r"new table only \[\('2026-01-09'"):
        W.check_2026(str(new), str(ref))


def test_2026_check_does_not_list_post_span_rows_found_in_both_files(tmp_path):
    ref = tmp_path / "ref.csv"
    ref.write_text("date,event,time_et,source\n2026-01-09,NFP,08:30,x\n2026-11-06,NFP,08:30,x\n")
    new = tmp_path / "new.csv"
    new.write_text("date,event,time_et,scheduled,source_id\n2026-01-09,NFP,08:30,true,y\n2026-11-06,NFP,08:30,true,y\n")
    assert W.check_2026(str(new), str(ref)) == (1, [])


def test_window_runs_from_bar_minus_12_to_bar_plus_35_inclusive():
    t = datetime(2024, 6, 7, 12, 30, tzinfo=UTC)
    base = _weekday_bars(date(2024, 6, 3), 6) | {datetime(2024, 6, 7, 19, 55, tzinfo=UTC)}
    full = base | {t + k * W.STEP for k in range(-12, 36)}
    for gone, expect in ((None, 0), (35, 1), (-12, 1), (36, 0), (-13, 0)):
        times = full - ({t + gone * W.STEP} if gone is not None else set())
        times |= {t + 36 * W.STEP, t - 13 * W.STEP} - ({t + gone * W.STEP} if gone in (36, -13) else set())
        rows, _ = W.count_span("X", [("NFP", t)], times)
        assert rows["NFP"]["window_incomplete"] == expect, gone


# ---------------------------------------------------------------- full step (spec §3, §7, §10)
import random  # noqa: E402

import numpy as np  # noqa: E402


def _synthetic(seed, start, days, clock="08:30", spike=(), sd=1.0, release_days=(), first_sd=None, disp=0.5,
               step_sd=None):
    """Bars at offsets -13..+35 around `clock` ET on every weekday (no others needed). Ranges are lognormal
    (dispersion `disp`); release days get range x3 at the offsets in `spike`; closes follow a random walk
    whose bar-0 return has SD `first_sd` on release days."""
    rng = random.Random(seed)
    bars, p, d = {}, 2000.0, start
    rel = set(release_days)
    while len(bars) < days * 50:
        if d.weekday() < 5:
            t0 = W.release_utc(d, clock)
            for k in range(-13, 36):
                t = t0 + k * W.STEP
                r = sd * np.exp(rng.gauss(0, disp)) * (3.0 if d in rel and k in spike else 1.0)
                step = rng.gauss(0, (first_sd if (first_sd and d in rel and k == 0) else (step_sd or sd)))
                o, c = p, p + step
                bars[t] = (o, max(o, c) + r / 2, min(o, c) - r / 2, c)
                p = c
            bars[W.release_utc(d, "16:55")] = (p, p, p, p)              # a full day, not an early close
        d += timedelta(days=1)
    return bars


def _span(bars, evs, name="USED", spreads=None):
    table = defaultdict(set)
    for ev, t in evs:
        table[t.astimezone(W.NY).date()].add(ev)
    return W.Span(name, bars, evs, dict(table), spreads)


from collections import Counter, defaultdict  # noqa: E402


def _fridays(start, n):
    out, d = [], start
    while len(out) < n:
        if d.weekday() == 4:
            out.append(d)
        d += timedelta(days=7 if out else 1)
    return out


def test_ratio_arithmetic_and_a_zero_median():
    t = datetime(2024, 6, 7, 12, 30, tzinfo=UTC)
    base = [date(2024, 6, 3) + timedelta(days=k) for k in range(4)] + [date(2024, 5, 31)]
    bars = {t: (0, 2.0, 0.0, 0)}
    for d in base:
        bars[W._same_clock(d, t)] = (0, 1.0, 0.0, 0)
    assert W.ratio_profile(t, base, bars, offsets=[0]) == [2.0]
    for d in base:
        bars[W._same_clock(d, t)] = (0, 1.0, 1.0, 0)                  # zero ranges
    st = Counter()
    assert np.isnan(W.ratio_profile(t, base, bars, offsets=[0], stats=st)[0]) and st["zero_median"] == 1
    del bars[W._same_clock(base[0], t)]
    assert np.isnan(W.ratio_profile(t, base[:4] + [], bars, offsets=[0])[0])   # 3 baseline bars < 5


def _cell(seed, spike=(0, 1, 2), stray=None, n=40, draws=200):
    W.NULL_DRAWS = draws
    fr = _fridays(date(2022, 1, 3), n)
    sp_off = set(spike)
    bars = _synthetic(seed, date(2022, 1, 3), 420, spike=sp_off | ({stray} if stray is not None else set()),
                      release_days=fr)
    evs = [("NFP", W.release_utc(d, "08:30")) for d in fr]
    sp = _span(bars, evs)
    return sp, sp.releases


def test_positive_control_window_is_exactly_the_planted_spike_and_a_stray_is_isolated(monkeypatch):
    monkeypatch.setattr(W, "B_RESAMPLES", 200)
    sp, rels = _cell(1)
    p = W.q1_profile(sp, rels, draws=200, boots=200)
    assert p["window"] == (0, 2, False), p["window"]
    sp, rels = _cell(2, stray=-11)
    p = W.q1_profile(sp, rels, draws=200, boots=200)
    assert p["window"] == (0, 2, False) and p["isolated"] == [-11], (p["window"], p["isolated"])


def test_window_rule():
    assert W.window_of([0, 1, 2, 7]) == (0, 2, False)
    assert W.window_of([-2, -1, 1, 2]) == (-2, 2, True)                # gap at bar 0
    assert W.window_of([3, 4]) is None and W.window_of([]) is None
    assert W.window_of([-12, 0, 1]) == (0, 1, False)


def test_null_control_averaged_profile_is_flat_and_rarely_finds_a_window(monkeypatch):
    # Low-dispersion ranges, so the finite pool's own noise sits well inside the 0.95-1.05 band.
    found = 0
    for seed in range(20):
        fr = _fridays(date(2022, 1, 3), 40)
        bars = _synthetic(100 + seed, date(2022, 1, 3), 1300, release_days=fr, disp=0.15, step_sd=0.02)
        sp = _span(bars, [("NFP", W.release_utc(d, "08:30")) for d in fr])
        p = W.q1_profile(sp, sp.releases, seed=seed, draws=200, boots=100)
        if seed == 0:
            assert 0.95 <= p["null_min"] and p["null_max"] <= 1.05, (p["null_min"], p["null_max"])
        found += p["window"] is not None or bool(p["elevated"])
    assert found <= 2, found


def test_q4_controls_on_a_walk_with_an_inflated_first_bar():
    fr = [d for d in (date(2021, 6, 1) + timedelta(days=k) for k in range(2600)) if d.weekday() < 5][::3][:500]
    bars = _synthetic(5, date(2021, 6, 1), 2600 * 5 // 7, release_days=fr, first_sd=3.0)
    sp = _span(bars, [("NFP", W.release_utc(d, "08:30")) for d in fr])
    sp.atr = {W.session_of(r["t"]): 1.0 for r in sp.releases}
    q = [x for x in W.q4_direction(sp, sp.releases, shuffles=500) if x["e"] == 0 and x["h"] == "+60"][0]
    rho = np.sqrt(9 / (9 + 11))
    expect = 0.5 + np.arcsin(rho) / np.pi                               # about 0.73
    assert abs(q["match"] - 0.5) < 0.07, q
    assert abs(q["overlap"] - expect) < 0.07 and abs(q["overlap_null"][0] - expect) < 0.05, (q, expect)
    assert abs(q["shuffle"][0] - 0.5) < 0.05


def test_study_span_computes_q1_only():
    sp, rels = _cell(3, n=25)
    sp.name = "STUDY"
    for f in (W.q2_spread, W.q3_sizes, W.q4_direction):
        with pytest.raises(SystemExit, match="only Q1"):
            f(sp, rels)
    lines, _ = W.q1_lines("2006-2013 NFP", sp, rels, False)
    text = "\n".join(lines)
    assert "ATR" not in text and "$" not in text and "move" not in text


def test_session_atr_uses_only_completed_sessions():
    bars, t = {}, datetime(2024, 3, 4, 13, 0, tzinfo=UTC)
    for k in range(17):
        bars[t + timedelta(days=k)] = (2000.0, 2000.0 + k + 1, 2000.0, 2000.0)
    sess = [W.session_of(x) for x in sorted(bars)]
    atr = W.session_atr(bars)
    assert atr[sess[14]] is None and atr[sess[15]] == pytest.approx(sum(range(2, 16)) / 14)
    bars[t + timedelta(days=15)] = (2000.0, 2600.0, 2000.0, 2000.0)
    assert W.session_atr(bars)[sess[15]] == pytest.approx(sum(range(2, 16)) / 14)


def test_no_statistic_reads_past_plus_35_or_the_1pm_bar():
    sp, rels = _cell(4, n=25)
    r = rels[0]
    base_ratio = list(r["ratio"])
    q_before = W.q4_direction(sp, rels, shuffles=50)
    t36 = r["t"] + 36 * W.STEP
    sp.bars[t36] = (0.0, 99999.0, 0.0, 99999.0)                       # planted bar after +35
    again = W.ratio_profile(r["t"], r["base"], sp.bars)
    assert np.allclose(again, base_ratio, equal_nan=True)
    assert W.q4_direction(sp, rels, shuffles=50) == q_before
    t35 = r["t"] + 35 * W.STEP
    sp.bars[t35] = (0.0, 99999.0, 0.0, 99999.0)                       # +35 itself is read
    assert not np.allclose(W.ratio_profile(r["t"], r["base"], sp.bars), base_ratio, equal_nan=True)


def test_window_holds_rule():
    offs = list(range(-12, 36))
    def prof(rows, elevated, window):
        return {"offsets": offs, "R": np.array(rows, dtype=float), "elevated": elevated, "window": window}
    hot = [[2.0 if 0 <= k <= 2 else 1.0 for k in offs]] * 20
    assert W.window_holds((0, 2), prof(hot, [0, 1, 2], (0, 2, False)))[0] is True
    cold = [[1.2 if 0 <= k <= 2 else 1.0 for k in offs]] * 20
    assert W.window_holds((0, 2), prof(cold, [], None))[0] is False          # no longer elevated
    assert W.window_holds((0, 2), prof(hot, [0, 1, 2, 4], (0, 2, False)))[0] is False   # too short (edge +4)
    assert W.window_holds((0, 2), prof(hot, [0, 1, 2, 6], (0, 2, False)))[0] is True    # +6 is beyond the edge
    assert W.window_holds(None, prof(cold, [], None))[0] is True
    assert W.window_holds(None, prof(hot, [0, 1, 2], (0, 2, False)))[0] is False


def test_forward_loader_refuses_the_boundary_session(tmp_path):
    p = tmp_path / "f.csv"
    p.write_text(f"time_utc,o,h,l,c\n{W.FWD_START.isoformat()},1,1,1,1\n")
    assert len(W.load_bars(str(p), "FORWARD")) == 1
    p.write_text(f"time_utc,o,h,l,c\n{(W.FWD_START - W.STEP).isoformat()},1,1,1,1\n")
    with pytest.raises(SystemExit, match="outside the FORWARD span"):
        W.load_bars(str(p), "FORWARD")


def test_used_and_study_loaders_refuse_the_sealed_block(tmp_path):
    p = tmp_path / "s.csv"
    p.write_text("time_utc,o,h,l,c\n2014-01-02T14:00:00+00:00,1,1,1,1\n")
    with pytest.raises(SystemExit, match="outside the STUDY span"):
        W.load_bars(str(p), "STUDY")
    p.write_text("time_utc,o,h,l,c\n2021-04-20T14:00:00+00:00,1,1,1,1\n")
    with pytest.raises(SystemExit, match="outside the USED span"):
        W.load_bars(str(p), "USED")
    p.write_text("time_utc,o,h,l,c\n2013-06-03T14:00:00+00:00,1,1,1,1\n")
    assert len(W.load_bars(str(p), "STUDY")) == 1


def test_full_refuses_while_unfrozen_and_runs_once(tmp_path, monkeypatch):
    monkeypatch.setattr(W, "SPEC_SHA", None)
    with pytest.raises(SystemExit, match="not frozen"):
        W.full("a", "b", "c", str(tmp_path / "r.md"))
    monkeypatch.setattr(W, "SPEC_SHA", "0" * 64)
    with pytest.raises(SystemExit, match="not frozen"):
        W.full("a", "b", "c", str(tmp_path / "r.md"))
    (tmp_path / "r.md").write_text("done")
    monkeypatch.setattr(W, "SPEC_SHA", W.sha(W.SPEC))
    with pytest.raises(SystemExit, match="runs once"):
        W.full("a", "b", "c", str(tmp_path / "r.md"))


def test_forward_reads_its_window_waits_for_20_and_runs_once(tmp_path, monkeypatch):
    monkeypatch.setattr(W, "SPEC_SHA", W.sha(W.SPEC))
    res = tmp_path / "used.md"
    res.write_text("FORWARD WINDOW: cell=NFP window=-1..4\nFORWARD WINDOW: cell=830 window=none\n")
    assert W.forward_window(str(res), "NFP") == (-1, 4) and W.forward_window(str(res), "830") is None
    bars = tmp_path / "f.csv"
    bars.write_text(f"time_utc,o,h,l,c\n{W.FWD_START.isoformat()},1,1,1,1\n")
    ev = tmp_path / "e.csv"
    ev.write_text("date,event,time_et,scheduled,source_id\n2026-10-02,NFP,08:30,true,x\n")
    ba = tmp_path / "ba.csv"
    ba.write_text(f"time_utc,bid_c,ask_c\n{W.FWD_START.isoformat()},1,1.3\n")
    with pytest.raises(SystemExit, match="not yet: 0 usable forward NFP releases of the 20"):
        W.forward("NFP", str(bars), str(ba), str(ev), str(res), str(tmp_path / "fw.md"))
    (tmp_path / "fw.md").write_text("done")
    with pytest.raises(SystemExit, match="runs once"):
        W.forward("NFP", str(bars), str(ba), str(ev), str(res), str(tmp_path / "fw.md"))


def test_forward_events_start_after_the_boundary_session(tmp_path):
    ev = tmp_path / "e.csv"
    ev.write_text("date,event,time_et,scheduled,source_id\n2026-09-10,CPI,08:30,true,x\n2026-10-02,NFP,08:30,true,x\n")
    assert [e for e, _ in W.events_table(str(ev), W.FWD_START)] == ["NFP"]


def test_progress_reads_no_price(tmp_path, monkeypatch, capsys):
    def boom(*a, **k):
        raise AssertionError("progress read a price")
    monkeypatch.setattr(W, "load_bars", boom)
    monkeypatch.setattr(W, "ratio_profile", boom)
    bars = tmp_path / "f.csv"
    bars.write_text(f"time_utc,o,h,l,c\n{W.FWD_START.isoformat()},1,1,1,1\n")
    ev = tmp_path / "e.csv"
    ev.write_text("date,event,time_et,scheduled,source_id\n2026-10-02,NFP,08:30,true,x\n")
    W.progress(str(bars), str(ev))
    assert "usable NFP 0" in capsys.readouterr().out


# ---- mutant survivors, 9 Dec 2026
class _FakeSpan:
    name = "USED"

    def __init__(self, closes, atr):
        self._c, self.atr = closes, atr

    def close(self, t):
        return self._c.get(t)


def _q4_span(pairs):
    """Releases with a chosen first move E (bar 0) and later move L (to +60), on consecutive weekdays."""
    closes, rels, atr, d = {}, [], {}, date(2022, 3, 1)
    for E, L in pairs:
        while d.weekday() >= 5:
            d += timedelta(days=1)
        t = W.release_utc(d, "08:30")
        closes[t - W.STEP] = 100.0
        closes[t] = 100.0 + E
        closes[t + 11 * W.STEP] = 100.0 + E + L
        closes[t + 23 * W.STEP] = 100.0 + E + L
        closes[datetime.combine(d, W.CLOSE_1PM_PT, tzinfo=W.NY).astimezone(UTC)] = 100.0 + E + L
        rels.append({"t": t, "date": d})
        atr[W.session_of(t)] = 1.0
        d += timedelta(days=1)
    return _FakeSpan(closes, atr), rels


def test_q4_shuffle_breaks_a_planted_continuation():
    rng = random.Random(4)
    pairs = [(e, 2 * e) for e in (rng.choice((-1.0, 1.0)) for _ in range(200))]
    sp, rels = _q4_span(pairs)
    q = [x for x in W.q4_direction(sp, rels, shuffles=300) if x["e"] == 0 and x["h"] == "+60"][0]
    assert q["match"] == 1.0 and abs(q["shuffle"][0] - 0.5) < 0.06, q


def test_q4_zero_moves_never_match():
    sp, rels = _q4_span([(0.0, 0.0)] * 10 + [(1.0, 1.0)] * 10)
    q = [x for x in W.q4_direction(sp, rels, shuffles=50) if x["e"] == 0 and x["h"] == "+60"][0]
    assert q["match"] == 0.5 and q["overlap"] == 0.5


def test_ratio_uses_the_median_of_the_baseline():
    t = datetime(2024, 6, 7, 12, 30, tzinfo=UTC)
    base = [date(2024, 6, 3) + timedelta(days=k) for k in range(4)] + [date(2024, 5, 31)]
    bars = {t: (0, 2.0, 0.0, 0)}
    for d, r in zip(base, (1.0, 1.0, 1.0, 1.0, 10.0)):
        bars[W._same_clock(d, t)] = (0, r, 0.0, 0)
    assert W.ratio_profile(t, base, bars, offsets=[0]) == [2.0]


def test_elevated_needs_1_5_and_the_ceiling():
    offs = [0, 1, 2, 3]
    med = np.array([1.5, 1.6, 1.49, 2.0])
    assert W.elevated_offsets(offs, med, 1.4) == [0, 1, 3]
    assert W.elevated_offsets(offs, med, 1.7) == [3]
    assert W.elevated_offsets(offs, med, 1.6) == [3]                    # equal to the ceiling is not above it


def test_pool_holds_only_the_same_weekday_and_no_table_days_or_early_closes():
    fr = _fridays(date(2022, 1, 3), 30)
    bars = _synthetic(6, date(2022, 1, 3), 300, release_days=fr)
    evs = [("NFP", W.release_utc(d, "08:30")) for d in fr]
    sp = _span(bars, evs)
    extra = date(2022, 9, 2)                                             # a Friday marked as an untimed event
    sp.no_base.add(extra)
    sp.pool(evs[0][1])
    dates = sp.pool_dates[(W.release_utc(fr[0], "08:30").astimezone(W.NY).time(), 4)]
    assert dates and all(d.weekday() == 4 for d in dates)
    assert not set(dates) & (set(fr) | {extra})


def test_window_holds_needs_1_5_not_1_25():
    offs = list(range(-12, 36))
    warm = [[1.4 if 0 <= k <= 2 else 1.0 for k in offs]] * 20
    prof = {"offsets": offs, "R": np.array(warm, dtype=float), "elevated": [], "window": None}
    assert W.window_holds((0, 2), prof)[0] is False


def test_forward_start_is_pinned():
    assert W.FWD_START == datetime(2026, 9, 10, 22, 0, tzinfo=UTC)


def test_pinned_spec_hash_matches_the_frozen_spec():
    assert W.SPEC_SHA is not None and W.sha(W.SPEC) == W.SPEC_SHA
