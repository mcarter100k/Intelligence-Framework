"""
test_gold_slow_trend.py — the slow-trend test (GST-1, docs/specs/gold_slow_trend_spec.md): the
monthly rule, its costs, every check behind the verdict, the sealed years refused, and one run only.
"""
import csv
import json
import os
import subprocess
import sys
from datetime import date, timedelta

import numpy as np
import pytest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "studies", "shared_tools"))
import study_paths  # noqa: E402
import gold_slow_trend_study as G  # noqa: E402
import desk_rules_history_study as H  # noqa: E402


def weekdays(first, last):
    d = first
    while d <= last:
        if d.weekday() < 5:
            yield d
        d += timedelta(days=1)


def walk(first, last, drift=0.0, seed=1, sd=0.01, start=300.0):
    rng, p, out = np.random.default_rng(seed), start, []
    for d in weekdays(first, last):
        p *= float(np.exp(drift + rng.normal(0, sd)))
        out.append((d, p))
    return out


def flat_bills(pct=0.0):
    return {(y, m): pct for y in range(1975, 2027) for m in range(1, 13)}


PX = walk(date(1975, 1, 2), date(1980, 12, 31))


# ── The rule ─────────────────────────────────────────────────────────────────

def test_stepping_months_crosses_years():
    assert G.step((1976, 1), -12) == (1975, 1) and G.step((1976, 12), 1) == (1977, 1) and G.step((1976, 1), -1) == (1975, 12)


def test_direction_is_gold_against_twelve_months_of_bills():
    ends = {(1975, 1): 100.0, (1976, 1): 105.0}
    assert G.direction(ends, flat_bills(0.0), (1976, 1)) == 1
    assert G.direction(ends, flat_bills(0.004), (1976, 1)) == 1              # bills made 4.91%
    assert G.direction(ends, flat_bills(0.0042), (1976, 1)) == -1            # 5.16%
    b = flat_bills(0.0); b[(1975, 1)] = 1.0                                  # the month before the window
    assert G.direction(ends, b, (1976, 1)) == 1
    b = flat_bills(0.0); b[(1976, 1)] = 0.06                                 # the window's last month
    assert G.direction(ends, b, (1976, 1)) == -1
    b = flat_bills(0.0); b[(1975, 2)] = 0.06                                 # its first
    assert G.direction(ends, b, (1976, 1)) == -1


def test_direction_is_unknown_without_the_price_a_year_before():
    assert G.direction({(1976, 1): 105.0}, flat_bills(), (1976, 1)) == 0


def test_a_month_is_decided_entered_and_left_on_the_right_days():
    rows = G.months(PX, G.month_ends(PX), {**flat_bills(0.001), (1976, 2): 0.005})
    p = dict(PX)
    r = rows[0]
    assert (r.signal, r.enter, r.leave) == (date(1976, 1, 30), date(1976, 2, 2), date(1976, 3, 1))
    assert r.gold == pytest.approx(p[r.leave] / p[r.enter] - 1 - 0.005) and r.bill == 0.005
    assert all(a.leave == b.enter for a, b in zip(rows, rows[1:]))           # no gap and no overlap
    assert rows[-1].leave == date(1980, 12, 1)                               # December's exit would be in 1981


def test_size_aims_for_ten_percent_a_year_and_is_capped():
    rows = G.months(PX, G.month_ends(PX), flat_bills())
    i = [d for d, _ in PX].index(rows[5].signal)
    v = np.log([p for _, p in PX[i - 60:i + 1]])
    assert rows[5].size == pytest.approx(0.10 / (np.diff(v).std(ddof=1) * 252 ** 0.5))
    calm = walk(date(1975, 1, 2), date(1977, 12, 31), sd=0.001)
    assert {r.size for r in G.months(calm, G.month_ends(calm), flat_bills())} == {1.5}


def test_nothing_after_the_decision_changes_the_decision():
    rows = G.months(PX, G.month_ends(PX), flat_bills())
    cut = rows[20].signal
    other = [(d, p if d <= cut else p * 3) for d, p in PX]
    for a, b in zip(rows[:21], G.months(other, G.month_ends(other), flat_bills())):
        assert (a.side, a.size) == (b.side, b.size)


def test_a_hole_in_the_prices_is_refused():
    px = [(d, p) for d, p in PX if not date(1977, 3, 1) <= d <= date(1977, 3, 10)]
    with pytest.raises(SystemExit, match="gap"):
        G.months(px, G.month_ends(px), flat_bills())


def test_costs_by_hand():
    x = G.net(np.array([1., 1., -1., 0.]), np.array([1., 0.5, 0.5, 0.5]), np.array([.02, .02, .02, .02]))
    m = 0.01 / 12
    assert x == pytest.approx([.02 - m - .0005, .01 - m / 2 - .00025, -.01 - m / 2 - .0005, -.00025])


# ── The checks ───────────────────────────────────────────────────────────────

def test_sharpe_and_resampling():
    x = np.random.default_rng(3).normal(0.01, 0.03, 360)
    assert G.sharpe(x) == pytest.approx(x.mean() / x.std(ddof=1) * 12 ** 0.5)
    m, s = G.boot(x, 4000)
    assert m.mean() == pytest.approx(x.mean(), abs=2e-4) and m.std() == pytest.approx(0.03 / 360 ** 0.5, rel=0.15)
    assert np.median(s) == pytest.approx(G.sharpe(x), abs=0.05)
    runs = np.repeat(np.random.default_rng(4).normal(0, 0.03, 30), 12)       # years that move together: a wider range
    assert G.boot(runs, 4000)[0].std() > 2 * runs.std() / 360 ** 0.5


def test_the_real_order_is_compared_with_every_shift_of_a_year_or_more():
    side = np.where(np.arange(120) // 10 % 2, 1., -1.)
    side[50:75] = 1.
    share, n = G.shifted_share(side, np.ones(120), side * 0.02)
    assert (share, n) == (1.0, 96)
    assert G.shifted_share(side, np.ones(120), -side * 0.02)[0] == 0.0


GOOD = dict(mean=.004, p=.01, hi=.8, early=.004, late=.004, no_best=.001, beat=.97, light=.002)


@pytest.mark.parametrize("change,want", [
    ({}, "SUPPORTED"), (dict(p=.05, beat=.95), "SUPPORTED"), (dict(p=.051), "INCONCLUSIVE"), (dict(early=-.001), "INCONCLUSIVE"),
    (dict(late=-.001), "INCONCLUSIVE"), (dict(no_best=-.001), "INCONCLUSIVE"), (dict(beat=.949), "INCONCLUSIVE"),
    (dict(light=-.001), "INCONCLUSIVE"), (dict(mean=-.004, p=.9, hi=.19), "REFUTED"), (dict(mean=-.004, p=.9, hi=.2), "INCONCLUSIVE")])
def test_verdicts(change, want):
    assert G.verdict({**GOOD, **change}) == want


def test_checks_reads_each_number_from_the_right_place():
    n = 60
    side, size = np.where(np.arange(n) // 7 % 2, 1., -1.), np.full(n, 0.5)
    gold = np.random.default_rng(5).normal(0, .04, n)
    first = np.arange(n) < 20
    x = G.net(side, size, gold)
    c = G.checks(side, size, gold, first, np.array([.01, .03]))
    assert (c["n"], c["light"]) == (n, pytest.approx(.02))
    assert (c["early"], c["late"]) == (pytest.approx(x[:20].mean()), pytest.approx(x[20:].mean()))
    assert c["no_best"] == pytest.approx(sorted(x)[:-12] and np.mean(sorted(x)[:-12]))
    assert c["lo"] < c["sharpe"] < c["hi"] and c["beat"] == G.shifted_share(side, size, gold)[0]
    assert (c["lo"], c["hi"]) == tuple(pytest.approx(np.percentile(G.boot(x)[1], q)) for q in (5, 95))
    assert c["p"] == pytest.approx((np.count_nonzero(G.boot(x)[0] <= 0) + 1) / 10_001)


def test_worst_drop_and_stretches():
    assert G.worst_drop(np.array([.1, -.5, .2, .9, -.1])) == (pytest.approx(-.5), 2)
    assert G.worst_drop(np.array([-.1, -.1]))[0] == pytest.approx(-.19)      # a loss from the first month counts
    s = G.stretches(np.array([1., 1., -1., 0., 1.]), np.array([.01, .02, -.01, 0., .04]))
    assert s == pytest.approx([.03 / G.ONE_RISK, -.01 / G.ONE_RISK, .04 / G.ONE_RISK])


# ── Files, the sealed years, one run ─────────────────────────────────────────

def test_prices_after_2005_are_refused_in_the_old_file(tmp_path):
    f = tmp_path / "g.csv"
    f.write_text("date,price,from\n2005-12-30,500,USD\n")
    assert G.read_old(f) == [(date(2005, 12, 30), 500.0)]
    f.write_text("date,price,from\n2005-12-30,500,USD\n2006-01-02,500,USD\n")
    with pytest.raises(SystemExit, match="refusing"):
        G.read_old(f)


def test_two_files_must_agree_where_they_overlap():
    d = [date(2026, 9, k) for k in (7, 8, 9)]
    assert G.joined([(d[0], 1.), (d[1], 2.)], [(d[1], 2.), (d[2], 3.)]) == [(d[0], 1.), (d[1], 2.), (d[2], 3.)]
    with pytest.raises(SystemExit, match="disagree"):
        G.joined([(d[0], 1.), (d[1], 2.)], [(d[1], 2.1), (d[2], 3.)])


def write(path, head, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(head)
        w.writerows(rows)


@pytest.fixture
def archive(tmp_path, monkeypatch):
    """Made-up gold for all three spans, in the real files' layout."""
    a = tmp_path / "archive"
    write(a / G.OLD, ("date", "price", "from"), [(d, p, "USD") for d, p in walk(date(1975, 1, 2), date(2005, 12, 30))])
    write(a / G.BILLS, ("month", "percent"), [(f"{y}{m:02}", 0.3) for y in range(1975, 2027) for m in range(1, 13)])
    ours = {"stage 1": walk(date(2006, 3, 20), date(2013, 12, 30), seed=2), "stage 2": walk(date(2021, 4, 27), date(2026, 9, 9), seed=3)}
    ours["stage 2b"] = [(d, p) for d, p in ours["stage 2"] if d >= date(2026, 5, 1)] + \
        walk(date(2026, 9, 10), date(2026, 12, 15), seed=4, start=ours["stage 2"][-1][1])
    monkeypatch.setattr(H, "read_daily", lambda _, span, pair: [H.sources.Bar(d, p, p, p) for d, p in ours[span.name]])
    return a, ours


def test_the_three_spans_hold_the_months_they_should(archive):
    spans, bills = G.load(str(archive[0]))
    rows = {n: G.months(px, ends, bills) for n, (px, ends) in spans.items()}
    assert [(r[0].enter, r[-1].leave, len(r)) for r in rows.values()] == [
        (date(1976, 2, 2), date(2005, 12, 1), 358), (date(2006, 7, 3), date(2013, 12, 2), 89), (date(2022, 5, 2), date(2026, 12, 1), 55)]
    assert [r.enter for r in rows["B1"] if r.side == 0] == [date(2007, 2, 1), date(2007, 3, 1)]     # no gold for Jan-Feb 2006


@pytest.mark.parametrize("day,ok", [(date(2013, 12, 30), True), (date(2013, 12, 31), False), (date(2021, 4, 26), False), (date(2021, 4, 27), True)])
def test_a_sealed_price_is_refused(archive, day, ok):
    a, ours = archive
    key = "stage 1" if day.year == 2013 else "stage 2"
    ours[key] = sorted({**dict(ours[key]), day: 1500.0}.items())
    if ok:
        G.load(str(a))
    else:
        with pytest.raises(SystemExit, match="sealed"):
            G.load(str(a))


def test_the_counts_show_no_result(archive, capsys):
    G.counts(str(archive[0]))
    out = capsys.readouterr().out
    assert "358 months" in out and "%" not in out and "harpe" not in out


def test_the_run_refuses_anything_that_changed_and_happens_once(archive, tmp_path, monkeypatch, capsys):
    a = str(archive[0])
    for f in G.DATA_FILES:
        if not os.path.exists(os.path.join(a, f)):
            write(archive[0] / f, ("x",), [])
    monkeypatch.setattr(G, "MARKER", str(tmp_path / "started.json"))
    monkeypatch.setattr(G, "REPORT", str(tmp_path / "result.md"))
    monkeypatch.setattr(G, "DRAWS", 200)
    right = dict(SPEC_SHA=H.sha(G.SPEC), DATA_SHA={f: H.sha(os.path.join(a, f)) for f in G.DATA_FILES},
                 CODE_SHA={f: H.sha(os.path.join(study_paths.PROJECT_ROOT, f)) for f in G.CODE_FILES})
    for name, wrong in (("SPEC_SHA", None), ("SPEC_SHA", "0" * 64), ("DATA_SHA", None), ("CODE_SHA", None),
                        ("DATA_SHA", {**right["DATA_SHA"], G.OLD: "0"}), ("CODE_SHA", {**right["CODE_SHA"], G.CODE_FILES[0]: "0"})):
        for k, v in {**right, name: wrong}.items():
            monkeypatch.setattr(G, k, v)
        with pytest.raises(SystemExit, match="refusing"):
            G.full(a)
        assert not os.path.exists(G.MARKER)                                  # nothing was started
    for k, v in right.items():
        monkeypatch.setattr(G, k, v)
    G.full(a)
    text = open(G.REPORT).read()
    assert text.count("## Verdict: ") == 1 and "Span B, second part" in text and "nan" not in text
    assert json.load(open(G.MARKER))["spec"] == right["SPEC_SHA"]
    for gone in (G.REPORT, None):                                            # the marker alone still blocks a second run
        with pytest.raises(SystemExit, match="runs once"):
            G.full(a)
        if gone:
            os.remove(gone)


def test_the_report_gives_span_b_and_the_halves_their_own_months(archive):
    spans, bills = G.load(str(archive[0]))
    text = "\n".join(G.report_lines(spans, bills, []))
    rows = {n: G.months(px, ends, bills) for n, (px, ends) in spans.items()}
    x = {n: G.net(*G.arrays(r)) for n, r in rows.items()}
    light = np.concatenate([x["B1"], x["B2"]])
    early = np.array([r.enter <= date(1990, 12, 31) for r in rows["A"]])
    assert f"{light.mean() * 12:+.2%} a year over 144 months" in text
    assert f"{x['A'][early].mean() * 12:+.2%} a year to 1990, {x['A'][~early].mean() * 12:+.2%} after" in text


def test_each_line_of_the_comparison_is_what_it_says():
    d = date(2000, 1, 3)
    rows = [G.Month(d, d, d, s, 0.5, g, 0.004) for s, g in ((1, .04), (1, -.01), (-1, .03), (-1, -.05), (1, .02), (1, -.02))]
    side, size, gold = G.arrays(rows)
    text = "\n".join(G.described("Made up", rows))
    cells = {r.split("|")[1].strip(): r.split("|")[2].strip() for r in text.splitlines() if r.startswith("|")}
    for name, pos in (("**The rule, long and short**", side * size), ("Long or cash", (side > 0) * size), ("Always long, same sizing", size),
                      ("Always long, one times the account", np.ones(6))):
        x = pos * gold - np.abs(pos) * .01 / 12 - .0005 * np.abs(np.diff(pos, prepend=0))
        assert cells[name] == f"{x.mean() * 12:+.1%}", name
    x = G.net(side, size, gold)
    unpaid = np.where(side < 0, x - .5 * .004, x)
    assert cells["The rule, if shorts are paid no interest"] == f"{unpaid.mean() * 12:+.1%}" != cells["**The rule, long and short**"]
    assert f"- Long months: 4, average {x[side > 0].mean():+.2%}" in text and f"- Short months: 2, average {x[side < 0].mean():+.2%}" in text
    by_markup = [G.sharpe(side * size * gold - size * k / 12 - .0005 * np.abs(np.diff(side * size, prepend=0))) for k in (0, .01, .025)]
    assert "0.0% {:+.2f}, 1.0% {:+.2f}, 2.5% {:+.2f}".format(*by_markup) in text and len({round(v, 2) for v in by_markup}) == 3


def test_the_marker_and_the_result_have_one_fixed_place_outside_the_project():
    assert G.MARKER.startswith(os.path.expanduser("~/intel_study_archives/gold_slow_trend/"))
    assert os.path.dirname(G.REPORT) == os.path.dirname(G.MARKER)


def test_every_project_file_the_run_loads_is_pinned():
    code = ("import sys, os; sys.path.insert(0, sys.argv[1]); import gold_slow_trend_study as G; r = G.study_paths.PROJECT_ROOT + os.sep; "
            "print(*sorted(os.path.realpath(m.__file__)[len(os.path.realpath(r)) + 1:] for m in list(sys.modules.values()) "
            "if getattr(m, '__file__', None) and os.path.realpath(m.__file__).startswith(os.path.realpath(r) + os.sep) and 'venv' not in m.__file__))")
    out = subprocess.run([sys.executable, "-B", "-c", code, os.path.dirname(G.__file__)], capture_output=True, text=True, check=True).stdout.split()
    assert sorted(set(out) - {"studies/rule_screens/gold_slow_trend_study.py"}) == sorted(G.CODE_FILES)


def test_the_freeze_matches_the_spec():
    """Red here means the spec changed after GST-1 was frozen. Never re-pin it: a change is a new study."""
    assert H.sha(G.SPEC) == G.SPEC_SHA
    assert sorted(G.DATA_SHA) == sorted(G.DATA_FILES) and sorted(G.CODE_SHA) == sorted(G.CODE_FILES)
