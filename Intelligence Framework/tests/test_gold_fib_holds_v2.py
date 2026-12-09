"""GFH-2 loading and run-once guards (docs/specs/gold_fib_holds_v2_spec.md §2, §4)."""
import os
import sys
from datetime import date, datetime, timezone

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "studies"))
import gold_fib_holds_v2_study as V  # noqa: E402

UTC = timezone.utc
THU = datetime(2010, 1, 7, 22, tzinfo=UTC)       # the Friday 2010-01-08 session
SAT_S = datetime(2010, 1, 8, 22, tzinfo=UTC)     # a Saturday-session candle (after Friday's close)
SUN_S = datetime(2010, 1, 10, 18, tzinfo=UTC)    # a Sunday-session candle (Sunday 1 PM New York)
MON = datetime(2010, 1, 10, 22, tzinfo=UTC)      # the Monday 2010-01-11 session


def write(path, rows):
    with open(path, "w") as fh:
        fh.write("time_utc,o,h,l,c\n")
        for t, (o, h, lo, c) in sorted(rows.items()):
            fh.write(f"{t.isoformat()},{o},{h},{lo},{c}\n")


def archive(tmp_path, with_weekend=True):
    d = {THU: (10, 11, 9, 10.5), MON: (11, 12, 10.5, 11.5)}
    x = {THU: (10, 11, 9, 10.5), MON: (11, 12, 10.5, 11.5)}
    if with_weekend:
        d[SAT_S] = (10.5, 30, 1, 10.6)
        x[SAT_S] = (10.5, 30, 1, 10.6)
        x[SUN_S] = (10.7, 12.5, 10.2, 10.8)
    files = {}
    for tf in ("D", "H4", "H1", "M15", "M5"):
        name = f"{tf}.csv"
        write(tmp_path / name, d if tf == "D" else x)
        files[tf] = name
    return files


def test_weekend_rule_drops_saturday_and_folds_sunday(tmp_path, monkeypatch):
    monkeypatch.setitem(V.G.FILES, "STUDY", archive(tmp_path))
    data = V.span_data(str(tmp_path), "STUDY", V.G.STUDY)
    for tf in ("H4", "H1", "M15", "M5"):
        assert [b[0] for b in data[tf]] == [THU, MON], tf
        assert data[tf][1][1:] == (10700, 12500, 10200, 11500)      # Sunday open, combined high/low, Monday close
    assert [b[0] for b in data["D"]] == [THU, MON]
    assert all(b[2] != 30_000 for tf in data for b in data[tf])     # the Saturday-session candle is gone
    assert data["W"] == V.G.weekly(data["D"])


def test_no_weekend_candles_pass_through_unchanged(tmp_path, monkeypatch):
    monkeypatch.setitem(V.G.FILES, "STUDY", archive(tmp_path, with_weekend=False))
    data = V.span_data(str(tmp_path), "STUDY", V.G.STUDY)
    for tf in ("D", "H4", "H1", "M15", "M5"):
        assert data[tf] == [(THU, 10000, 11000, 9000, 10500), (MON, 11000, 12000, 10500, 11500)]


def test_sealed_bar_refused_and_span_edges(tmp_path):
    write(tmp_path / "s.csv", {datetime(2014, 1, 2, 22, tzinfo=UTC): (1, 1, 1, 1)})
    with pytest.raises(SystemExit, match="sealed"):
        V.read_raw(str(tmp_path / "s.csv"))
    rows = {datetime(2026, 9, 9, 14, tzinfo=UTC): (1, 2, 0, 1), datetime(2026, 9, 10, 14, tzinfo=UTC): (1, 1, 1, 1)}
    bars, skipped = V.cut(rows, V.G.USED)
    assert len(bars) == 1 and skipped == 1
    with pytest.raises(SystemExit, match="before the span"):
        V.cut({datetime(2021, 4, 26, 14, tzinfo=UTC): (1, 1, 1, 1)}, (date(2021, 4, 27), date(2026, 9, 9)))


def test_runs_once_and_only_frozen(tmp_path, monkeypatch):
    rep = tmp_path / "r.md"
    monkeypatch.setattr(V, "SPEC_SHA", None)
    with pytest.raises(SystemExit, match="not frozen"):
        V.full(str(tmp_path), str(rep))
    monkeypatch.setattr(V, "SPEC_SHA", "0" * 64)
    with pytest.raises(SystemExit, match="not frozen"):
        V.full(str(tmp_path), str(rep))
    monkeypatch.setattr(V, "SPEC_SHA", V.sha(V.SPEC))
    monkeypatch.setattr(V, "GFH1_RUNNER_SHA", "0" * 64)
    with pytest.raises(SystemExit, match="not the frozen one"):
        V.full(str(tmp_path), str(rep))
    rep.write_text("x")
    with pytest.raises(SystemExit, match="runs once"):
        V.full(str(tmp_path), str(rep))


def test_pinned_gfh1_runner_is_the_file_on_disk():
    assert V.sha(V.G.__file__) == V.GFH1_RUNNER_SHA and V.G.SPEC_SHA == V.GFH1_SPEC_SHA
