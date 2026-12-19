"""
test_wrapper_behavior.py — the scheduled wrappers, EXECUTED, not text-matched.

Each test builds a throwaway project from this repo's real scripts/, stubs
the Python targets, and runs the real wrapper under /bin/bash 3.2 (the interpreter launchd uses) with
/usr/bin/python3 on PATH (launchd's). Notifications go to a stub osascript
that records its arguments; HOME is fake so no real notifier is ever used.

Why: the old tests only checked that certain strings appeared in the wrapper
source. They stayed green while weekly_heartbeat.sh could not even be parsed,
and none of them could see the Phase 2 defects (docs/specs/visible_failures_spec.md
D1-D5), each of which was pinned by running the real script.

What is here: the weekly heartbeat, and the shared helpers the gold BRIEFING
tests (test_gold_briefing.py, test_briefing_view.py) use to run their wrapper.
"""
from _paths import ROOT
import json
import re
import os
import shutil
import subprocess
import sys
import textwrap
import time

import pytest

from _paths import ROOT as _ROOT
pytestmark = pytest.mark.skipif(
    not (os.path.exists("/bin/bash") and os.path.exists("/usr/bin/python3")),
    reason="needs launchd's /bin/bash and /usr/bin/python3")


def _project(tmp_path):
    proj = tmp_path / "proj"
    (proj / "logs").mkdir(parents=True)
    shutil.copytree(os.path.join(_ROOT, "scripts"), proj / "scripts",
                    ignore=shutil.ignore_patterns("__pycache__", "launchd"))
    # scripts/notification_ledger.py imports the root-level ledger_io
    # (docs/specs/safe_ledger_writes_spec.md)
    shutil.copy(os.path.join(_ROOT, "ledger_io.py"), proj / "ledger_io.py")
    shutil.copy(os.path.join(_ROOT, "display_time.py"), proj / "display_time.py")
    # the heartbeat's desk lines read the desk ledger (desks/health.py)
    shutil.copy(os.path.join(_ROOT, "market_basics.py"), proj / "market_basics.py")
    shutil.copytree(os.path.join(_ROOT, "desks"), proj / "desks",
                    ignore=shutil.ignore_patterns("__pycache__"))
    shutil.copy(os.path.join(_ROOT, "trend_record.py"), proj / "trend_record.py")   # its heartbeat lines
    for name in ("gold_watcher.py", "gold_pullback_rule.py"):                         # the gold watcher's lines
        shutil.copy(os.path.join(_ROOT, name), proj / name)
    (proj / "calendar.csv").write_text("time,currency,event,actual,forecast,previous,impact\n")
    (proj / "calendar_fetch.py").write_text("print('calendar ok')\n")
    git = lambda *a: subprocess.run(["git", "-C", str(proj), *a], check=True,
                                    capture_output=True)
    git("init", "-q", "-b", "main")
    git("-c", "user.email=t@t", "-c", "user.name=t", "commit", "-q",
        "--allow-empty", "-m", "init")
    stub = tmp_path / "bin"
    stub.mkdir()
    notes = tmp_path / "notifications.txt"
    (stub / "osascript").write_text(
        f'#!/bin/bash\nprintf "%s\\n" "$*" >> "{notes}"\n')
    (stub / "osascript").chmod(0o755)
    return proj


def _run(tmp_path, proj, wrapper, *args, disabled="", env=None):
    home = tmp_path / "home"
    home.mkdir(exist_ok=True)
    # INTEL_LAUNCHD_DISABLED stands in for launchd's disabled list (run_count),
    # so a wrapper under test never reads this machine's real launchd state
    # (2026-11-17: some real jobs were disabled by owner ruling M1).
    # INTEL_LIVE_PROJ_PATH: these tests model the live system, so the temp
    # project stands in for the live checkout (no TEST COPY mark;
    # live_guard_tiers_spec.md). Tests of the mark override it.
    env = {"HOME": str(home), "PATH": f"{tmp_path / 'bin'}:/usr/bin:/bin",
           "INTEL_NO_ENV_FILE": "1", "INTEL_PROJ": str(proj),
           "INTEL_LIVE_PROJ_PATH": str(proj),
           "INTEL_LAUNCHD_DISABLED": disabled, **(env or {})}
    r = subprocess.run(["/bin/bash", str(proj / "scripts" / wrapper), *args],
                       env=env, capture_output=True, text=True, timeout=60)
    assert r.returncode == 0, r.stderr           # exit-0 discipline, always


def _log(proj, kind):
    return "".join(p.read_text() for p in (proj / "logs").glob(f"{kind}_*.log"))


def _notes(tmp_path):
    p = tmp_path / "notifications.txt"
    return p.read_text() if p.exists() else ""


def _ledger(proj):
    import csv
    p = proj / "notification_log.csv"
    if not p.exists():
        return None, []
    with open(p, newline="", encoding="utf-8") as f:
        rows = list(csv.reader(f))
    return rows[0], [dict(zip(rows[0], r)) for r in rows[1:]]


# ── the weekly heartbeat (docs/specs/heartbeat_spec.md) ──────────────────────

def _write_week_of_briefings(proj):
    """One sent BRIEFING at 3:46 AM PT each of the last 8 days, so the
    installed BRIEFING plist reads as on time (spec §14.3)."""
    from datetime import datetime, timedelta, timezone
    from zoneinfo import ZoneInfo
    pt, now = ZoneInfo("America/Los_Angeles"), datetime.now(timezone.utc)
    for back in range(8, -1, -1):
        day = (now.astimezone(pt) - timedelta(days=back)).date()
        t = datetime(day.year, day.month, day.day, 3, 46, tzinfo=pt).astimezone(timezone.utc)
        if t <= now:
            with open(proj / "logs" / f"briefing_{day.isoformat()}.log", "a") as f:
                f.write(f"===== briefing {t:%Y-%m-%d %H:%M:%S} UTC =====\nGOLD BRIEFING\nexit 0\n\n")


def _write_week_of_desks(proj, statuses=None):
    """Six desk rows at 3:36 AM PT on each trading day of the last 8 days,
    written by the desks' own writer, so the installed desks job reads as
    healthy (information_desks_design.md §6). `statuses` ({desk: status})
    makes a desk fail every day."""
    from datetime import datetime, timedelta, timezone
    from zoneinfo import ZoneInfo
    import market_basics
    import desks.report as R
    rules = {"rates": "RATES_v1", "dollar": "DOLLAR_v1", "positioning": "POSITIONING_v1",
             "chart": "CHART_v1", "news": "NEWS_FACTS_v1", "evidence": "EVIDENCE_FACTS_v1"}
    reports = []
    for desk in R.DESKS:
        if (statuses or {}).get(desk) == R.NO_DATA:
            reports.append(R.no_data(desk, rules[desk], "s", "request timed out"))
        else:
            reports.append(R.DeskReport(desk, rules[desk], R.OK, R.UP if desk in R.LEAN_DESKS else "",
                                        "Facts.", "Why.", "2026-12-11", "s"))
    pt, now = ZoneInfo("America/Los_Angeles"), datetime.now(timezone.utc)
    for back in range(8, -1, -1):
        day = (now.astimezone(pt) - timedelta(days=back)).date()
        t = datetime(day.year, day.month, day.day, 3, 36, tzinfo=pt)
        if t <= now and market_basics.is_trading_day(day):
            R.write_reports(reports, t, 3700.0, str(proj / "desk_reports.csv"))


def _write_trend_record(proj, now=None):
    """Every line and result owed by now, so the installed trend-record job
    reads as healthy whatever month the tests run in (trend_record_spec.md)."""
    from datetime import datetime, timezone
    import trend_record as T
    now = now or datetime.now(timezone.utc)
    month = T.FIRST
    while now >= T.due_at(month):
        T._append(str(proj / T.RECORD), T.RECORD_FIELDS, month, {"status": T.OK, "side": T.LONG}, T.due_at(month))
        if now >= T.result_due(month):
            T._append(str(proj / T.RESULTS), T.RESULT_FIELDS, month, dict.fromkeys(T.RESULT_FIELDS[-3:], "0.01"), T.result_due(month))
        month = T.step(month, 1)


def _write_watcher(proj, now=None):
    """A gold watcher that last ran, complete, after gold's last close and checked the candles up to it, by its
    own writers, so the installed watcher reads as healthy (gold_watcher_spec.md)."""
    from datetime import datetime, timezone
    import gold_watcher as W
    import ledger_io
    import trend_record as T
    now = now or datetime.now(timezone.utc)
    closed = W.last_close_before(now)
    W._stamp(closed, W.COMPLETE_WORD, path=str(proj / W.LAST_RUN))
    source = W.mode_at(now, T.read(str(proj / T.RECORD)))
    ledger_io.append_row(str(proj / W.FILES[source]["checks"]), W.CHECK_FIELDS, {
        "rule_id": "GOLD_PULLBACK_TREND_v1", "written_at": W.ts(closed), "first_candle": W.ts(closed),
        "last_order_time": W.ts(closed), "last_candle_close": W.ts(closed), "rule_sha": W.RULE_SHA})


def _install_schedule(tmp_path):
    agents = tmp_path / "home" / "Library" / "LaunchAgents"
    agents.mkdir(parents=True, exist_ok=True)
    for p in os.listdir(os.path.join(_ROOT, "scripts", "launchd")):
        if p.endswith(".plist"):
            shutil.copy(os.path.join(_ROOT, "scripts", "launchd", p), agents / p)


def _install_skills(tmp_path, proj):
    """The heartbeat hashes installed skills against a fresh build of
    foundation/ (docs/specs/skill_freshness_spec.md): give the project its
    source and the fake HOME a matching install."""
    shutil.copytree(os.path.join(_ROOT, "foundation"), proj / "foundation",
                    ignore=shutil.ignore_patterns("__pycache__"))
    dest = tmp_path / "home" / ".claude" / "skills"
    subprocess.run(["/bin/bash", str(proj / "foundation" / "build_skill.sh"), str(dest)],
                   check=True, capture_output=True)
    return dest


def _heartbeat_project(tmp_path):
    proj = _project(tmp_path)
    _install_skills(tmp_path, proj)
    _install_schedule(tmp_path)
    _write_week_of_briefings(proj)
    _write_week_of_desks(proj)
    _write_trend_record(proj)
    _write_watcher(proj)
    return proj


def test_d3_the_heartbeat_row_carries_no_pairs(tmp_path):
    proj = _heartbeat_project(tmp_path)
    _run(tmp_path, proj, "weekly_heartbeat.sh")
    rows = _ledger(proj)[1]
    assert [(r["category"], r["pairs"], r["decision_state"]) for r in rows] == [("HEARTBEAT", "", "")]


def test_f9_heartbeat_always_notifies_and_reports_healthy(tmp_path):
    proj = _heartbeat_project(tmp_path)
    _run(tmp_path, proj, "weekly_heartbeat.sh")
    notes = _notes(tmp_path)
    assert 'subtitle "HEARTBEAT"' in notes and "healthy |" in notes
    assert "NEEDS ATTENTION" not in notes


# ── the gold BRIEFING in the heartbeat (spec §14.3) ─────────────────────────

def test_missed_briefings_make_the_heartbeat_need_attention(tmp_path):
    """The 29 Nov 2026 shape: BRIEFINGs missing while everything else ran,
    and the heartbeat used to read "healthy"."""
    proj = _project(tmp_path)
    _install_schedule(tmp_path)
    _run(tmp_path, proj, "weekly_heartbeat.sh")
    log = _log(proj, "heartbeat")
    assert "briefing: SHORTFALL" in log, log
    assert "NEEDS ATTENTION | briefing: SHORTFALL" in _notes(tmp_path)


def test_a_broken_briefing_check_makes_the_heartbeat_need_attention(tmp_path):
    proj = _heartbeat_project(tmp_path)
    with open(proj / "logs" / "briefing_2026-01-01.log", "a") as f:
        f.write("===== briefing 2026-01-01 03:46:00 XYZ =====\nexit 0\n\n")
    _run(tmp_path, proj, "weekly_heartbeat.sh")
    assert "BRIEFING CHECK UNAVAILABLE" in _log(proj, "heartbeat")
    assert "NEEDS ATTENTION | briefing: BRIEFING CHECK UNAVAILABLE" in _notes(tmp_path)


# ── U1: installed skills vs their source (docs/specs/skill_freshness_spec.md;
# AGENTS rule 12: whether it should reach the owner) ────────────────────────

def test_u1_skills_in_step_keep_the_heartbeat_healthy(tmp_path):
    proj = _heartbeat_project(tmp_path)
    _run(tmp_path, proj, "weekly_heartbeat.sh")
    log = _log(proj, "heartbeat")
    assert "skills: trading-foundation in step with source" in log, log
    assert "skills: evidence-validation in step with source" in log, log
    assert "healthy |" in _notes(tmp_path)


def test_u1_an_installed_skill_edited_by_hand_needs_attention(tmp_path):
    proj = _heartbeat_project(tmp_path)
    skill = tmp_path / "home" / ".claude" / "skills" / "trading-foundation" / "SKILL.md"
    skill.write_text(skill.read_text().replace("description: ", "description: Edited. ", 1))
    _run(tmp_path, proj, "weekly_heartbeat.sh")
    notes, log = _notes(tmp_path), _log(proj, "heartbeat")
    assert "skills: SKILL DRIFT trading-foundation: changed SKILL.md" in log, log
    assert "NEEDS ATTENTION" in notes and "SKILL DRIFT" in notes, notes


def test_u1_no_skill_source_is_unavailable_and_needs_attention(tmp_path):
    proj = _heartbeat_project(tmp_path)
    shutil.rmtree(proj / "foundation")
    _run(tmp_path, proj, "weekly_heartbeat.sh")
    notes = _notes(tmp_path)
    assert "SKILL CHECK UNAVAILABLE" in _log(proj, "heartbeat")
    assert "NEEDS ATTENTION" in notes and "SKILL CHECK UNAVAILABLE" in notes, notes


# ── V1: the heartbeat reaches the owner while muted (alert_mute_spec.md
# amendment 2026-11-30; AGENTS rule 12) ─────────────────────────────────────

def test_v1_a_healthy_heartbeat_is_delivered_while_muted(tmp_path):
    proj = _heartbeat_project(tmp_path)
    (proj / "ALERTS_MUTED").write_text("")
    _run(tmp_path, proj, "weekly_heartbeat.sh")
    notes = _notes(tmp_path)
    assert 'subtitle "HEARTBEAT"' in notes and "healthy |" in notes, notes
    assert "SENT WHILE MUTED (exempt category) HEARTBEAT" in _log(proj, "heartbeat")


def test_v1_a_needs_attention_heartbeat_is_delivered_while_muted(tmp_path):
    proj = _heartbeat_project(tmp_path)
    (proj / "ALERTS_MUTED").write_text("")
    skill = tmp_path / "home" / ".claude" / "skills" / "evidence-validation" / "SKILL.md"
    skill.write_text(skill.read_text() + "\nedited\n")
    _run(tmp_path, proj, "weekly_heartbeat.sh")
    notes = _notes(tmp_path)
    assert "NEEDS ATTENTION" in notes and "SKILL DRIFT" in notes, notes


def test_v1_other_categories_stay_muted(tmp_path):
    proj = _heartbeat_project(tmp_path)
    (proj / "ALERTS_MUTED").write_text("")
    script = f'PROJ="{proj}"; . "{proj}/scripts/notify.sh"; notify "ALERT" "alert text" "logs/x.log"'
    env = {"HOME": str(tmp_path / "home"), "PATH": f"{tmp_path / 'bin'}:/usr/bin:/bin"}
    subprocess.run(["/bin/bash", "-c", script], env=env, check=True, timeout=60)
    assert "alert text" not in _notes(tmp_path)
    assert "MUTED (not sent" in (proj / "logs" / "x.log").read_text()


# ── Y2/Y3: the heartbeat's live-checkout line, and test-copy marking ────────

def test_y2_the_heartbeat_reports_the_live_checkout_on_main(tmp_path):
    proj = _heartbeat_project(tmp_path)
    _run(tmp_path, proj, "weekly_heartbeat.sh")
    assert re.search(r"live checkout: on main at [0-9a-f]{7}", _log(proj, "heartbeat"))
    assert "healthy |" in _notes(tmp_path)


def test_y2_a_heartbeat_off_main_needs_attention(tmp_path):
    proj = _heartbeat_project(tmp_path)
    subprocess.run(["git", "-C", str(proj), "checkout", "-q", "-b", "feat/x"], check=True)
    _run(tmp_path, proj, "weekly_heartbeat.sh")
    notes = _notes(tmp_path)
    assert "live checkout: LIVE BRANCH, on branch feat/x" in _log(proj, "heartbeat")
    assert "NEEDS ATTENTION" in notes and 'subtitle "LIVE BRANCH"' in notes


def test_y2_a_live_checkout_without_git_is_guard_blind(tmp_path):
    proj = _heartbeat_project(tmp_path)
    shutil.rmtree(proj / ".git")
    _run(tmp_path, proj, "weekly_heartbeat.sh")
    log, notes = _log(proj, "heartbeat"), _notes(tmp_path)
    assert "live checkout: GUARD BLIND (git unavailable" in log
    assert "##ALERT## GUARD BLIND" in log and "NEEDS ATTENTION" in notes


def test_y3_a_test_copy_heartbeat_is_marked_and_not_an_alert(tmp_path):
    """The I35 shape: the real heartbeat on a copy with no .git."""
    proj = _heartbeat_project(tmp_path)
    shutil.rmtree(proj / ".git")
    _run(tmp_path, proj, "weekly_heartbeat.sh", env={"INTEL_LIVE_PROJ_PATH": "/the/live/checkout"})
    log, notes = _log(proj, "heartbeat"), _notes(tmp_path)
    assert "live checkout: not a git checkout (a test copy)" in log
    assert "##ALERT##" not in log and "LIVE BRANCH" not in notes and "GUARD BLIND" not in notes
    assert 'with title "Intelligence Framework · TEST COPY"' in notes
    assert "TEST COPY, not the live system · " in notes


# ── gold only (owner ruling 2026-12-10) ─────────────────────────────────────

def test_the_heartbeat_reports_only_the_gold_jobs(tmp_path):
    """No line for a removed job: nothing reads NO LOG, a run count, a health
    state or a tally, and a healthy week stays healthy, summarised by the
    gold BRIEFING."""
    proj = _heartbeat_project(tmp_path)
    _run(tmp_path, proj, "weekly_heartbeat.sh")
    log, notes = _log(proj, "heartbeat"), _notes(tmp_path)
    for gone in ("NO LOG", "brief ", "health:", "runs:"):
        assert gone not in log, (gone, log)
    assert re.search(r"^briefing \(last \d+d\): ", log, re.M), log
    assert "healthy | briefing" in notes, notes


def test_a_stale_calendar_still_makes_the_heartbeat_need_attention(tmp_path):
    """Positive control for the trimmed attention pattern: the calendar job's
    output going stale (192h cadence) is still an alarm."""
    proj = _heartbeat_project(tmp_path)
    old = time.time() - 10 * 86400
    os.utime(proj / "calendar.csv", (old, old))
    _run(tmp_path, proj, "weekly_heartbeat.sh")
    assert "STALE: calendar.csv" in _log(proj, "heartbeat")
    assert "NEEDS ATTENTION | " in _notes(tmp_path)


# ── the information desks in the heartbeat (information_desks_design.md §6) ──

def test_a_healthy_week_of_desk_reports_keeps_the_heartbeat_healthy(tmp_path):
    proj = _heartbeat_project(tmp_path)
    _run(tmp_path, proj, "weekly_heartbeat.sh")
    log, notes = _log(proj, "heartbeat"), _notes(tmp_path)
    assert re.search(r"^desks \(last 7d\): .*all six OK", log, re.M), log
    assert "fresh: desk_reports.csv" in log and "DESK CHECK UNAVAILABLE" not in log
    assert "healthy |" in notes and "NEEDS ATTENTION" not in notes


def test_a_desk_failing_all_week_makes_the_heartbeat_need_attention(tmp_path):
    """The file is fresh (written every day), so only the desk lines can see it."""
    proj = _heartbeat_project(tmp_path)
    os.remove(proj / "desk_reports.csv")
    _write_week_of_desks(proj, {"rates": "NO DATA"})
    _run(tmp_path, proj, "weekly_heartbeat.sh")
    log, notes = _log(proj, "heartbeat"), _notes(tmp_path)
    assert "fresh: desk_reports.csv" in log
    assert re.search(r"^desks: SHORTFALL — rates failed on \d of \d days", log, re.M), log
    assert "NEEDS ATTENTION | desks: SHORTFALL" in notes


def test_no_desk_ledger_with_the_job_installed_needs_attention(tmp_path):
    proj = _heartbeat_project(tmp_path)
    os.remove(proj / "desk_reports.csv")
    _run(tmp_path, proj, "weekly_heartbeat.sh")
    log = _log(proj, "heartbeat")
    assert "STALE: desk_reports.csv — MISSING" in log
    assert "desks: SHORTFALL — no desk report has ever been written" in log
    assert "NEEDS ATTENTION" in _notes(tmp_path)


def test_a_broken_desk_check_makes_the_heartbeat_need_attention(tmp_path):
    proj = _heartbeat_project(tmp_path)
    (proj / "scripts" / "run_desks.py").write_text("raise RuntimeError('boom')\n")
    _run(tmp_path, proj, "weekly_heartbeat.sh")
    assert "desks: DESK CHECK UNAVAILABLE (boom)" in _log(proj, "heartbeat")
    assert "NEEDS ATTENTION" in _notes(tmp_path)


# ── the monthly trend record in the heartbeat (trend_record_spec.md) ─────────

def test_the_heartbeat_reports_the_trend_record(tmp_path):
    proj = _heartbeat_project(tmp_path)
    _run(tmp_path, proj, "weekly_heartbeat.sh")
    log = _log(proj, "heartbeat")
    assert re.search(r"^trend record: (not started; the first line is due Mon 04 Jan 2027|\w+ 20\d\d written, OK)", log, re.M), log
    assert "healthy |" in _notes(tmp_path)


def test_the_healthy_trend_record_these_tests_write_stays_healthy_later(tmp_path):
    """The helper writes what is owed at the time of the run. Without this, the
    healthy-heartbeat tests would start failing on 4 Jan 2027."""
    from datetime import datetime, timezone
    import trend_record as T
    later = datetime(2027, 5, 9, 19, 30, tzinfo=timezone.utc)
    _write_trend_record(tmp_path, later)
    assert T.heartbeat_lines(later, record=str(tmp_path / T.RECORD), results=str(tmp_path / T.RESULTS)) == [
        "trend record: May 2027 written, OK; 4 months finished"]


def test_a_broken_trend_check_makes_the_heartbeat_need_attention(tmp_path):
    proj = _heartbeat_project(tmp_path)
    (proj / "scripts" / "run_trend_record.py").write_text("raise RuntimeError('boom')\n")
    _run(tmp_path, proj, "weekly_heartbeat.sh")
    assert "trend record: TREND CHECK UNAVAILABLE (boom)" in _log(proj, "heartbeat")
    assert "NEEDS ATTENTION | trend record: TREND CHECK UNAVAILABLE" in _notes(tmp_path)


# ── the gold watcher in the heartbeat (gold_watcher_spec.md; pullback_record_spec.md §2.6) ──

def test_the_heartbeat_reports_the_gold_watcher(tmp_path):
    proj = _heartbeat_project(tmp_path)
    _run(tmp_path, proj, "weekly_heartbeat.sh")
    log = _log(proj, "heartbeat")
    assert re.search(r"^gold watcher: last run .*, complete$", log, re.M), log
    assert re.search(r"^gold watcher messages, last 7 days: sent by iMessage 0, FELL BACK to a Mac banner 0", log, re.M)
    assert "healthy |" in _notes(tmp_path)


def test_a_watcher_message_that_fell_back_makes_the_heartbeat_need_attention(tmp_path):
    from datetime import datetime, timezone
    import gold_watcher as W
    import ledger_io
    proj = _heartbeat_project(tmp_path)
    t = W.ts(datetime.now(timezone.utc))
    for status in (W.QUEUED, W.FELL_BACK):
        ledger_io.append_row(str(proj / W.MESSAGES_FILE), W.MESSAGE_FIELDS,
                             {"key": "k", "stage": "WON", "due_t": t, "status": status, "written_at": t, "text": "x"})
    _run(tmp_path, proj, "weekly_heartbeat.sh")
    assert "gold watcher: SHORTFALL — 1 message FELL BACK to a Mac banner this week" in _log(proj, "heartbeat")
    assert "NEEDS ATTENTION" in _notes(tmp_path)


def test_a_broken_watcher_check_makes_the_heartbeat_need_attention(tmp_path):
    proj = _heartbeat_project(tmp_path)
    (proj / "scripts" / "run_gold_watcher.py").write_text("raise RuntimeError('boom')\n")
    _run(tmp_path, proj, "weekly_heartbeat.sh")
    assert "gold watcher: WATCHER CHECK UNAVAILABLE (boom)" in _log(proj, "heartbeat")
    assert "NEEDS ATTENTION | gold watcher: WATCHER CHECK UNAVAILABLE" in _notes(tmp_path)


def test_the_healthy_watcher_these_tests_write_stays_healthy_later(tmp_path):
    """The helper writes the state for the time of the run, practice or graded. Without this, the healthy-heartbeat
    tests could start failing on 4 Jan 2027."""
    from datetime import datetime, timezone
    import gold_watcher as W
    later = datetime(2027, 5, 9, 19, 30, tzinfo=timezone.utc)
    _write_trend_record(tmp_path, later)
    _write_watcher(tmp_path, later)
    got = W.heartbeat_lines(later, project_dir=str(tmp_path))
    assert not any("SHORTFALL" in ln for ln in got), got
    assert (tmp_path / "pullback_checks.csv").exists()
