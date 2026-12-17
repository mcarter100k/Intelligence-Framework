"""
test_trend_record_wrapper.py — scripts/scheduled_trend_record.sh, EXECUTED under /bin/bash 3.2
(launchd's) with a stub command line; the schedule file; and the real command line's exits.

Rule 12 (AGENTS.md): the trend record sends nothing to the owner, ever (owner, 17 Dec 2026: "no phone
message"). Every test that runs the wrapper also checks that no notification left it.
"""
import os
import plistlib
import re
import shutil
import subprocess
import sys
import textwrap

import pytest

from _paths import ROOT

bash = pytest.mark.skipif(not (os.path.exists("/bin/bash") and os.path.exists("/usr/bin/python3")),
                          reason="needs launchd's /bin/bash and /usr/bin/python3")
LABEL = "com.quis.intelligence.trend-record"
STUB = """
import os, sys
ctl = lambda n, d: open(n).read().strip() if os.path.exists(n) else d
if sys.argv[1] == "due":
    sys.exit(int(ctl("stub_due_rc", "10")))
open("stub_runs", "a").write("run\\n")
print("GOLD'S SLOW TREND: stub page")
sys.exit(int(ctl("stub_run_rc", "0")))
"""
OFF_MAIN = "trend record not run: the live checkout is not on main"


@pytest.fixture
def proj(tmp_path):
    proj = tmp_path / "proj"
    (proj / "logs").mkdir(parents=True)
    shutil.copytree(os.path.join(ROOT, "scripts"), proj / "scripts", ignore=shutil.ignore_patterns("__pycache__", "launchd"))
    (proj / "scripts" / "run_trend_record.py").write_text(textwrap.dedent(STUB))
    _git(proj, "init", "-q", "-b", "main")
    _git(proj, "-c", "user.email=t@t", "-c", "user.name=t", "commit", "-q", "--allow-empty", "-m", "init")
    (tmp_path / "bin").mkdir(), (tmp_path / "home").mkdir()
    stub = tmp_path / "bin" / "osascript"
    stub.write_text(f'#!/bin/bash\nprintf "%s\\n" "$*" >> "{tmp_path / "notifications.txt"}"\n')
    stub.chmod(0o755)
    return proj


def _git(proj, *a):
    subprocess.run(["git", "-C", str(proj), *a], check=True, capture_output=True)


def _run(proj, **extra):
    tmp = proj.parent
    env = {"HOME": str(tmp / "home"), "PATH": f"{tmp / 'bin'}:/usr/bin:/bin", "INTEL_NO_ENV_FILE": "1",
           "INTEL_PROJ": str(proj), "INTEL_NET_WAIT": "0", "INTEL_LIVE_PROJ_PATH": str(proj), "INTEL_LAUNCHD_DISABLED": "", **extra}
    r = subprocess.run(["/bin/bash", str(proj / "scripts" / "scheduled_trend_record.sh")], env=env, capture_output=True, text=True, timeout=60)
    assert r.returncode == 0, r.stderr                                     # exit-0 discipline
    assert not (tmp / "notifications.txt").exists(), "the trend record sent a notification"
    runs = proj / "stub_runs"
    return (len(runs.read_text().splitlines()) if runs.exists() else 0, "".join(p.read_text() for p in (proj / "logs").glob("trend_*.log")))


@bash
def test_nothing_owed_writes_nothing_and_runs_nothing(proj):
    assert _run(proj) == (0, "") and list((proj / "logs").iterdir()) == []


@bash
@pytest.mark.parametrize("rc", ["0", "5"])
def test_an_owed_run_is_logged_with_its_page_and_exit(proj, rc):
    (proj / "stub_due_rc").write_text("0"), (proj / "stub_run_rc").write_text(rc)
    runs, log = _run(proj)
    assert runs == 1 and "===== trend record " in log and "stub page" in log and f"exit {rc}" in log


@bash
@pytest.mark.parametrize("where", [("-b", "other"), ("--detach",)])
def test_off_main_it_does_not_run_and_says_so_once(proj, where):
    (proj / "stub_due_rc").write_text("0")
    _git(proj, "checkout", "-q", *where)
    _run(proj)
    runs, log = _run(proj)
    assert runs == 0 and log.count(OFF_MAIN) == 1


@bash
def test_a_broken_due_check_runs_anyway(proj):
    (proj / "stub_due_rc").write_text("1")
    runs, log = _run(proj)
    assert runs == 1 and "due check failed (exit 1); running anyway" in log


@bash
@pytest.mark.parametrize("up", [False, True])
def test_it_waits_for_the_network(proj, up):
    (proj / "stub_due_rc").write_text("0")
    (proj / "scripts" / "briefing_catchup.py").write_text(f"import sys\nprint('network: stub')\nsys.exit({0 if up else 1})\n")
    runs, log = _run(proj, INTEL_NET_WAIT="1")
    assert runs == int(up) and ("will try again at the next slot" in log) is not up


def test_the_wrapper_has_no_way_to_notify():
    with open(os.path.join(ROOT, "scripts", "scheduled_trend_record.sh")) as f:
        code = "\n".join(l for l in f if not l.lstrip().startswith("#"))
    with open(os.path.join(ROOT, "trend_record.py")) as f, open(os.path.join(ROOT, "scripts", "run_trend_record.py")) as g:
        code += f.read() + g.read()
    assert not re.search(r"notify|live_guard|osascript|terminal-notifier", code)


def test_the_schedule_starts_the_wrapper_every_five_minutes():
    with open(os.path.join(ROOT, "scripts", "launchd", f"{LABEL}.plist"), "rb") as f:
        p = plistlib.load(f)
    assert p["Label"] == LABEL
    assert p["ProgramArguments"] == ["/bin/bash", "/Users/quis/Intelligence Framework/scripts/scheduled_trend_record.sh"]
    assert [s for s in p["StartCalendarInterval"]] == [{"Minute": m} for m in range(0, 60, 5)]
    assert p["EnvironmentVariables"] == {"TZ": "America/Los_Angeles"} and p["RunAtLoad"] is True
    assert p["StandardOutPath"].endswith("logs/launchd_trend_record.out") and p["StandardErrorPath"].endswith("logs/launchd_trend_record.err")


def test_install_says_when_it_runs_and_uninstall_removes_it():
    with open(os.path.join(ROOT, "scripts", "launchd", "install.sh")) as f:
        assert "trend record checks every 5 minutes and writes one line a month from 4:00 AM PT" in f.read()
    with open(os.path.join(ROOT, "scripts", "launchd", "uninstall.sh")) as f:
        assert LABEL in f.read()


# ── the real command line ───────────────────────────────────────────────────

def _cli(command, now, python=sys.executable):
    return subprocess.run([python, os.path.join(ROOT, "scripts", "run_trend_record.py"), command], capture_output=True, text=True,
                          env={"HOME": os.getcwd(), "PATH": "/usr/bin:/bin", "INTEL_NOW": now, "INTEL_LAUNCHD_DISABLED": "", "PYTHONDONTWRITEBYTECODE": "1"})


def test_due_exits_10_until_something_is_owed():
    r = _cli("due", "2026-12-17T12:00:00-08:00")
    assert r.returncode == 10 and "has not started" in r.stdout
    r = _cli("due", "2027-01-04T04:00:00-08:00")
    assert r.returncode == 0 and r.stdout == "due: this month's line\n"


def test_run_before_the_start_writes_nothing():
    r = _cli("run", "2026-12-17T12:00:00-08:00")
    assert r.returncode == 3 and "has not started" in r.stdout and os.listdir(".") == []


@bash
def test_the_heartbeat_lines_need_neither_pandas_nor_requests():
    """The heartbeat may run under the system Python, which has neither."""
    r = _cli("report", "2026-12-20T12:30:00-08:00", "/usr/bin/python3")
    assert r.stdout == "trend record: not installed; the first line is due Mon 04 Jan 2027 4:00 AM PT\n", r.stderr


def test_a_check_that_cannot_run_says_so(monkeypatch):
    sys.path.insert(0, os.path.join(ROOT, "scripts"))
    import run_trend_record
    import trend_record
    monkeypatch.setattr(trend_record, "heartbeat_lines", lambda *a, **k: 1 / 0)
    assert run_trend_record.heartbeat() == ["trend record: TREND CHECK UNAVAILABLE (division by zero)"]
