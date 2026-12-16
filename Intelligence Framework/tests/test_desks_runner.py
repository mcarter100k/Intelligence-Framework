"""
test_desks_runner.py — running the six desks once a day
(docs/specs/information_desks_design.md §6): six rows per weekday, one desk
failing never stops the others, nothing written when gold is closed, and the
weekly health lines.

Every test patches each desk's fetch; none reaches a source. The ledger and
the page land in the test's own temp folder (conftest).
"""
from datetime import date, datetime, timedelta, timezone
import glob
import os
import re
import subprocess
import sys

import pytest

from _paths import ROOT
import desks.report as R
import desks.sources as S
from desks import runner

MON = datetime(2026, 12, 14, 11, 36, tzinfo=timezone.utc)          # 3:36 AM PT, gold open


def _stub(monkeypatch, failing=()):
    for mod in runner.DESK_MODULES:
        if mod.DESK in failing:
            monkeypatch.setattr(mod, "fetch", lambda now: (_ for _ in ()).throw(RuntimeError("boom")))
        else:
            monkeypatch.setattr(mod, "fetch", lambda now: "data")
            lean = R.UP if mod.DESK in R.LEAN_DESKS else ""
            monkeypatch.setattr(mod, "report", lambda d, now, m=mod, l=lean:
                                R.DeskReport(m.DESK, m.RULE_ID, R.OK, l, "Facts.", "Why.", "2026-12-11", m.SOURCE))
    monkeypatch.setattr(S, "gold_price_now", lambda: 3726.25)


def test_the_six_desks_are_run_in_the_ledgers_order():
    assert tuple(m.DESK for m in runner.DESK_MODULES) == R.DESKS
    assert [m.RULE_ID for m in runner.DESK_MODULES] == [
        "RATES_v1", "DOLLAR_v1", "POSITIONING_v1", "CHART_v1", "NEWS_FACTS_v1", "EVIDENCE_FACTS_v1"]


def test_a_run_writes_six_rows_in_desk_order(tmp_path, monkeypatch):
    _stub(monkeypatch)
    out = []
    assert runner.run_once(MON, out=out.append) == runner.RAN
    rows = R.read_ledger()
    assert [r["desk"] for r in rows] == list(R.DESKS)
    assert {r["run_time_utc"] for r in rows} == {"2026-12-14T11:36:00Z"} and {r["gold_price"] for r in rows} == {"3726.25"}
    assert (tmp_path / "logs" / "desks" / "latest.txt").read_text().strip() == "\n".join(out).strip()
    assert "GOLD INFORMATION DESKS — Mon 14 Dec 2026 3:36 AM PT" in out[0]


def test_one_desk_raising_still_yields_six_rows(monkeypatch):
    _stub(monkeypatch, failing=("dollar",))
    runner.run_once(MON, out=lambda s: None)
    rows = {r["desk"]: r for r in R.read_ledger()}
    assert len(rows) == 6 and rows["dollar"]["status"] == R.NO_DATA and rows["dollar"]["lean"] == ""
    assert "boom" in rows["dollar"]["note"] and rows["rates"]["status"] == R.OK
    assert rows["dollar"]["rule_id"] == "DOLLAR_v1" and rows["dollar"]["source"]


def test_a_desk_whose_rule_raises_is_no_data_too(monkeypatch):
    _stub(monkeypatch)
    def bad(data, now): raise ZeroDivisionError("division by zero")
    monkeypatch.setattr(runner.DESK_MODULES[3], "report", bad)
    reports = runner.collect(MON)
    assert len(reports) == 6 and reports[3].status == R.NO_DATA and "ZeroDivisionError" in reports[3].note


def test_a_source_failure_is_noted_in_its_own_words(monkeypatch):
    _stub(monkeypatch)
    def down(now): raise S.SourceError("the US Treasury did not answer")
    monkeypatch.setattr(runner.DESK_MODULES[0], "fetch", down)
    assert runner.collect(MON)[0].note == "the US Treasury did not answer"


def test_a_second_run_the_same_day_prints_the_page_and_writes_nothing(monkeypatch):
    _stub(monkeypatch)
    runner.run_once(MON, out=lambda s: None)
    out = []
    assert runner.run_once(MON + timedelta(hours=3), out=out.append) == runner.ALREADY
    assert len(R.read_ledger()) == 6 and "3:36 AM PT" in "\n".join(out)


def test_two_overlapping_runs_leave_six_rows(monkeypatch):          # Review Focus 3
    _stub(monkeypatch)
    real = runner.collect
    def racing(now):                       # another run writes while this one is fetching
        reports = real(now)
        R.write_reports(reports, now, 1.0)
        return reports
    monkeypatch.setattr(runner, "collect", racing)
    out = []
    assert runner.run_once(MON, out=out.append) == runner.ALREADY
    assert len(R.read_ledger()) == 6 and "$1.00" in "\n".join(out)


def test_nothing_is_written_when_gold_is_closed(tmp_path, monkeypatch):
    _stub(monkeypatch)
    sat = datetime(2026, 12, 12, 11, 36, tzinfo=timezone.utc)
    out = []
    assert runner.run_once(sat, out=out.append) == runner.CLOSED
    assert not os.path.exists(R.LEDGER) and not (tmp_path / "logs").exists()
    assert out == ["Gold's market is closed: no desk reports today."]


def test_a_sunday_evening_run_writes_nothing_though_the_market_has_reopened(monkeypatch):
    _stub(monkeypatch)
    sun = datetime(2026, 12, 14, 2, 0, tzinfo=timezone.utc)          # Sun 13 Dec 6:00 PM PT
    assert runner.run_once(sun, out=lambda s: None) == runner.CLOSED and not os.path.exists(R.LEDGER)


def test_a_price_that_cannot_be_read_leaves_the_column_empty(monkeypatch):
    _stub(monkeypatch)
    monkeypatch.setattr(S, "gold_price_now", lambda: None)
    runner.run_once(MON, out=lambda s: None)
    assert {r["gold_price"] for r in R.read_ledger()} == {""}


def test_a_price_read_that_raises_still_writes_the_rows(monkeypatch):
    _stub(monkeypatch)
    def boom(): raise RuntimeError("feed broke")
    monkeypatch.setattr(S, "gold_price_now", boom)
    assert runner.run_once(MON, out=lambda s: None) == runner.RAN
    assert len(R.read_ledger()) == 6 and {r["gold_price"] for r in R.read_ledger()} == {""}


def test_a_page_that_cannot_be_written_does_not_lose_the_rows(monkeypatch):
    _stub(monkeypatch)
    def boom(text, path): raise OSError("disk full")
    monkeypatch.setattr(R, "write_page", boom)
    out = []
    assert runner.run_once(MON, out=out.append) == runner.RAN
    assert len(R.read_ledger()) == 6 and any("page not written" in line for line in out)


@pytest.mark.parametrize("when,due", [
    ("2026-12-14T03:34:00-08:00", False), ("2026-12-14T03:35:00-08:00", True),
    ("2026-12-14T13:59:00-08:00", True), ("2026-12-14T14:00:00-08:00", False),
    ("2026-12-12T05:00:00-08:00", False),           # Saturday
    ("2026-12-25T05:00:00-08:00", False)])          # a closed weekday
def test_the_due_window(when, due):
    got = runner.is_due(datetime.fromisoformat(when))
    assert got[0] is due and got[1]


def test_the_due_window_is_in_pt_whatever_zone_the_clock_is_given_in():
    assert runner.is_due(datetime.fromisoformat("2026-12-14T06:35:00-05:00"))[0] is True    # New York
    assert runner.is_due(datetime.fromisoformat("2026-12-14T06:34:00-05:00"))[0] is False


def test_not_due_once_today_has_rows(monkeypatch):
    _stub(monkeypatch)
    runner.run_once(MON, out=lambda s: None)
    assert runner.is_due(MON + timedelta(minutes=5)) == (False, "already ran today")
    assert runner.is_due(MON + timedelta(days=1))[0] is True


def test_the_desks_never_import_a_study_or_the_briefing():
    files = glob.glob(os.path.join(ROOT, "desks", "*.py")) + [os.path.join(ROOT, "scripts", "run_desks.py")]
    assert len(files) >= 10
    for f in files:
        src = open(f).read()
        assert not re.search(r"^\s*(from|import)\s+(studies|study_paths|gold_briefing|gold_levels)\b", src, re.M), f


def test_no_desk_file_writes_a_ledger_by_hand():
    for f in glob.glob(os.path.join(ROOT, "desks", "*.py")):
        if os.path.basename(f) != "report.py":
            assert not re.search(r"open\([^)]*[\"'][wa]\+?[\"']", open(f).read()), f


def _cli(tmp_path, command, when):
    env = dict(os.environ, INTEL_NOW=when, PYTHONDONTWRITEBYTECODE="1")
    return subprocess.run([sys.executable, os.path.join(ROOT, "scripts", "run_desks.py"), command],
                          cwd=str(tmp_path), env=env, capture_output=True, text=True, timeout=120)


def test_the_command_line_exit_codes(tmp_path):
    early = _cli(tmp_path, "due", "2026-12-14T03:34:00-08:00")
    assert early.returncode == 10 and "3:35 AM PT" in early.stdout, early.stderr
    assert _cli(tmp_path, "due", "2026-12-14T03:35:00-08:00").returncode == 0
    closed = _cli(tmp_path, "run", "2026-12-12T05:00:00-08:00")
    assert closed.returncode == 3 and "closed" in closed.stdout, closed.stderr
    assert not (tmp_path / "desk_reports.csv").exists() and not (tmp_path / "logs").exists()


def test_an_unknown_command_is_an_error_not_a_run(tmp_path):
    bad = _cli(tmp_path, "nonsense", "2026-12-14T03:35:00-08:00")
    assert bad.returncode not in (0, 3, 4, 10) and not (tmp_path / "desk_reports.csv").exists()
