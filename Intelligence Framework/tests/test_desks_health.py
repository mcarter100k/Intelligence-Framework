"""
test_desks_health.py — the desks' lines in the Sunday heartbeat
(docs/specs/information_desks_design.md §6, "Health").

A ledger full of NO DATA rows is still a freshly written file, so freshness
alone cannot see a failing desk. These lines count, for the past week, the
weekdays with no run and the rows that were NO DATA or STALE, per desk. A
desk that failed on two or more days reads SHORTFALL, which the heartbeat
treats as NEEDS ATTENTION. "No view" is a desk that looked: never a failure.
"""
from datetime import date, datetime, timedelta, timezone
import os
import subprocess
import sys

import pytest

from _paths import ROOT
import desks.report as R
from desks import health

sys.path.insert(0, os.path.join(ROOT, "scripts"))
import run_count          # noqa: E402
import run_desks          # noqa: E402

SUN = datetime(2026, 12, 13, 20, 30, tzinfo=timezone.utc)          # Sun 13 Dec 12:30 PM PT
WEEK = [date(2026, 12, 7) + timedelta(days=i) for i in range(5)]    # Mon 7 – Fri 11 Dec
RULES = {"rates": "RATES_v1", "dollar": "DOLLAR_v1", "positioning": "POSITIONING_v1",
         "chart": "CHART_v1", "news": "NEWS_FACTS_v1", "evidence": "EVIDENCE_FACTS_v1"}


def _reports(statuses, lean=R.UP):
    out = []
    for desk in R.DESKS:
        status = statuses.get(desk, R.OK)
        if status == R.NO_DATA:
            out.append(R.no_data(desk, RULES[desk], "s", "request timed out"))
        elif status == R.STALE:
            out.append(R.DeskReport(desk, RULES[desk], R.STALE, "", "Old.", "", "2026-12-01", "s"))
        else:
            out.append(R.DeskReport(desk, RULES[desk], R.OK, lean if desk in R.LEAN_DESKS else "",
                                    "Facts.", "Why.", "2026-12-11", "s"))
    return out


def _week(plan, lean=R.UP):
    """Write one run per day in `plan` ({day: {desk: status}}), at 3:36 AM PT."""
    for day in sorted(plan):
        when = datetime(day.year, day.month, day.day, 3, 36, tzinfo=R.PT)
        assert R.write_reports(_reports(plan[day], lean), when, 3700.0) is True


def test_a_clean_week_has_no_shortfall():
    _week({d: {} for d in WEEK})
    lines = health.heartbeat_lines(SUN)
    assert len(lines) == 1 and "SHORTFALL" not in lines[0]
    assert lines[0].startswith("desks (last 7d): ")
    for day in ("Mon 7 Dec", "Tue 8 Dec", "Wed 9 Dec", "Thu 10 Dec", "Fri 11 Dec"):
        assert f"{day} all six OK" in lines[0]


def test_one_bad_day_is_shown_but_is_not_a_shortfall():
    _week({d: ({"positioning": R.NO_DATA} if d == WEEK[1] else {}) for d in WEEK})
    lines = health.heartbeat_lines(SUN)
    assert len(lines) == 1 and "Tue 8 Dec positioning NO DATA" in lines[0]


def _attention():
    """The heartbeat's own NEEDS ATTENTION pattern, read from the script."""
    import re
    src = open(os.path.join(ROOT, "scripts", "weekly_heartbeat.sh")).read()
    return re.compile(src.split("ATTN='")[1].split("'")[0])


@pytest.mark.parametrize("status", [R.NO_DATA, R.STALE])
def test_one_bad_day_of_either_kind_does_not_make_the_heartbeat_need_attention(status):
    """Review finding 1: the day line said "STALE", a word the heartbeat
    treats as NEEDS ATTENTION, so one stale day alarmed and one NO DATA day
    did not. Only a SHORTFALL line (two or more days) may alarm."""
    _week({d: ({"positioning": status} if d == WEEK[1] else {}) for d in WEEK})
    lines = health.heartbeat_lines(SUN)
    assert len(lines) == 1 and "Tue 8 Dec positioning" in lines[0]
    assert not _attention().search("\n".join(lines)), lines


def test_two_bad_days_do_make_the_heartbeat_need_attention():
    plan = {d: {} for d in WEEK}
    plan[WEEK[1]] = plan[WEEK[3]] = {"positioning": R.STALE}
    _week(plan)
    assert _attention().search("\n".join(health.heartbeat_lines(SUN)))


def test_no_healthy_or_expected_state_line_reads_as_needing_attention():
    _week({d: {} for d in WEEK})
    for lines in (health.heartbeat_lines(SUN), health.heartbeat_lines(SUN, installed=False),
                  health.heartbeat_lines(SUN, stopped=True)):
        assert not _attention().search("\n".join(lines)), lines


def test_a_desk_failing_on_two_days_is_a_shortfall():
    plan = {d: {} for d in WEEK}
    plan[WEEK[1]] = {"positioning": R.NO_DATA}
    plan[WEEK[3]] = {"positioning": R.STALE}
    _week(plan)
    lines = health.heartbeat_lines(SUN)
    assert lines[1:] == ["desks: SHORTFALL — positioning failed on 2 of 5 days (no run 0, no data 1, stale 1)"]
    assert "Thu 10 Dec positioning too old" in lines[0]


def test_two_desks_failing_get_a_line_each():
    plan = {d: {} for d in WEEK}
    plan[WEEK[0]] = {"rates": R.NO_DATA, "chart": R.NO_DATA}
    plan[WEEK[1]] = {"rates": R.NO_DATA}
    plan[WEEK[2]] = {"chart": R.STALE}
    _week(plan)
    lines = health.heartbeat_lines(SUN)
    assert "desks: SHORTFALL — rates failed on 2 of 5 days (no run 0, no data 2, stale 0)" in lines
    assert "desks: SHORTFALL — chart failed on 2 of 5 days (no run 0, no data 1, stale 1)" in lines
    assert len(lines) == 3


def test_a_missed_day_counts_against_every_desk():
    _week({d: {} for d in WEEK if d not in (WEEK[2], WEEK[3])})
    lines = health.heartbeat_lines(SUN)
    assert "Wed 9 Dec no run" in lines[0] and "Thu 10 Dec no run" in lines[0]
    shortfalls = [l for l in lines if "SHORTFALL" in l]
    assert shortfalls == ["desks: SHORTFALL — all six desks failed on 2 of 5 days "
                          "(Wed 9 Dec, Thu 10 Dec; no run 2, no data 0, stale 0)"]


def test_one_missed_day_alone_is_not_a_shortfall():
    _week({d: {} for d in WEEK if d != WEEK[2]})
    lines = health.heartbeat_lines(SUN)
    assert len(lines) == 1 and "Wed 9 Dec no run" in lines[0]


def test_a_missed_day_plus_a_failed_day_is_a_shortfall_for_that_desk_only():
    plan = {d: {} for d in WEEK if d != WEEK[2]}
    plan[WEEK[4]] = {"dollar": R.NO_DATA}
    _week(plan)
    shortfalls = [l for l in health.heartbeat_lines(SUN) if "SHORTFALL" in l]
    assert shortfalls == ["desks: SHORTFALL — dollar failed on 2 of 5 days (no run 1, no data 1, stale 0)"]


def test_no_view_is_not_a_failure():
    _week({d: {} for d in WEEK}, lean=R.NO_VIEW)
    lines = health.heartbeat_lines(SUN)
    assert len(lines) == 1 and "all six OK" in lines[0]


def test_days_before_the_first_record_are_not_judged():
    _week({d: {} for d in WEEK[3:]})                     # the first rows are Thursday's
    lines = health.heartbeat_lines(SUN)
    assert len(lines) == 1 and "Mon 7 Dec" not in lines[0] and "Thu 10 Dec all six OK" in lines[0]


def test_closed_days_are_not_judged():
    days = [date(2026, 12, 21) + timedelta(days=i) for i in range(4)]      # Mon 21 – Thu 24 Dec
    _week({d: {} for d in days})
    lines = health.heartbeat_lines(datetime(2026, 12, 27, 20, 30, tzinfo=timezone.utc))
    assert len(lines) == 1 and "Fri 25 Dec" not in lines[0] and lines[0].count("all six OK") == 4


def test_today_is_not_judged():
    _week({d: {} for d in WEEK})
    monday_early = datetime(2026, 12, 14, 11, 0, tzinfo=timezone.utc)      # Mon 3:00 AM PT, before the run
    lines = health.heartbeat_lines(monday_early)
    assert len(lines) == 1 and "Mon 14 Dec" not in lines[0]


def test_a_week_with_no_trading_day_since_the_first_record_says_so():
    when = datetime(2026, 12, 11, 3, 36, tzinfo=R.PT)
    R.write_reports(_reports({}), when, 3700.0)
    lines = health.heartbeat_lines(datetime(2026, 12, 11, 20, 30, tzinfo=timezone.utc))   # the same Friday
    assert lines == ["desks (last 7d): no trading day since the first record"]


def test_not_installed_expects_nothing():
    lines = health.heartbeat_lines(SUN, installed=False)
    assert lines == ["desks (last 7d): not installed; no runs expected"]


def test_a_stopped_job_expects_nothing():
    lines = health.heartbeat_lines(SUN, stopped=True)
    assert lines == ["desks (last 7d): stopped (launchd job disabled); no runs expected"]


def test_installed_with_no_record_is_a_shortfall():
    lines = health.heartbeat_lines(SUN)
    assert lines == ["desks (last 7d): no desk report at all",
                     "desks: SHORTFALL — no desk report has ever been written"]


def test_rows_with_unreadable_times_do_not_count_as_a_record(tmp_path):
    import ledger_io
    ledger_io.append_row(R.LEDGER, R.FIELDS, dict.fromkeys(R.FIELDS, "") | {"run_time_utc": "garbage"})
    assert "SHORTFALL — no desk report has ever been written" in health.heartbeat_lines(SUN)[1]


# ── scripts/run_desks.py: the lookups and the never-raise wrapper ───────────

def _agents(tmp_path, monkeypatch, installed=True, disabled=""):
    agents = tmp_path / "agents"
    agents.mkdir()
    if installed:
        (agents / f"{run_desks.LABEL}.plist").write_text("")
    monkeypatch.setattr(run_count, "agents_dir", lambda: str(agents))
    monkeypatch.setenv("INTEL_LAUNCHD_DISABLED", disabled)


def test_the_label_is_the_plists():
    assert run_desks.LABEL == "com.quis.intelligence.desks"
    assert os.path.exists(os.path.join(ROOT, "scripts", "launchd", f"{run_desks.LABEL}.plist"))


def test_the_heartbeat_reads_the_ledger_when_the_job_is_installed(tmp_path, monkeypatch):
    _agents(tmp_path, monkeypatch)
    _week({d: {} for d in WEEK})
    lines = run_desks.heartbeat(SUN)
    assert len(lines) == 1 and "Fri 11 Dec all six OK" in lines[0]


def test_the_heartbeat_expects_nothing_when_the_job_is_not_installed(tmp_path, monkeypatch):
    _agents(tmp_path, monkeypatch, installed=False)
    assert run_desks.heartbeat(SUN) == ["desks (last 7d): not installed; no runs expected"]


def test_the_heartbeat_expects_nothing_when_the_job_is_stopped(tmp_path, monkeypatch):
    _agents(tmp_path, monkeypatch, disabled=run_desks.LABEL)
    assert "stopped" in run_desks.heartbeat(SUN)[0]


def test_a_broken_check_reads_unavailable_not_healthy(tmp_path, monkeypatch):
    _agents(tmp_path, monkeypatch)
    def boom(*a, **k): raise RuntimeError("ledger unreadable")
    monkeypatch.setattr(health, "heartbeat_lines", boom)
    assert run_desks.heartbeat(SUN) == ["desks: DESK CHECK UNAVAILABLE (ledger unreadable)"]


def test_the_heartbeat_script_reads_the_desk_lines():
    src = open(os.path.join(ROOT, "scripts", "weekly_heartbeat.sh")).read()
    assert "run_desks.heartbeat()" in src and "DESK CHECK UNAVAILABLE" in src.split("ATTN=")[1].splitlines()[0]


def test_the_health_check_needs_nothing_the_system_python_lacks():
    """The heartbeat can run under a Python with no pandas and no requests
    (the tests' /usr/bin/python3 has neither). The health lines must not pull
    in the sources."""
    code = ("import sys; sys.path.insert(0, 'scripts'); import run_desks; "
            "assert 'desks.sources' not in sys.modules and 'pandas' not in sys.modules "
            "and 'requests' not in sys.modules; print('light')")
    r = subprocess.run([sys.executable, "-c", code], cwd=ROOT, capture_output=True, text=True,
                       env=dict(os.environ, PYTHONDONTWRITEBYTECODE="1"))
    assert r.stdout.strip() == "light", r.stderr


def test_the_report_command_prints_the_lines(tmp_path):
    env = dict(os.environ, INTEL_NOW="2026-12-13T12:30:00-08:00", PYTHONDONTWRITEBYTECODE="1",
               HOME=str(tmp_path), INTEL_LAUNCHD_DISABLED="")
    r = subprocess.run([sys.executable, os.path.join(ROOT, "scripts", "run_desks.py"), "report"],
                       cwd=str(tmp_path), env=env, capture_output=True, text=True, timeout=60)
    assert r.returncode == 0 and r.stdout.strip() == "desks (last 7d): not installed; no runs expected", r.stderr
