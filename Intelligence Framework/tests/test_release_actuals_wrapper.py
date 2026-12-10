"""
test_release_actuals_wrapper.py — scripts/scheduled_release_actuals.sh,
EXECUTED under /bin/bash 3.2 (launchd's), with a stub release_actuals.py.

Rule 12 (AGENTS.md): whether each notification should reach the owner.
- Nothing due: nothing written, nothing sent (the usual minute).
- A finished release: exactly the stub's notifications, as NUMBERS.
- Muted: NUMBERS is still sent (ruling D3), and the log says so.
- A failed run: logged every time, notified once a day, never once a minute.
"""
import os
import shutil
import subprocess
import textwrap

import pytest

from _paths import ROOT as _ROOT

pytestmark = pytest.mark.skipif(
    not (os.path.exists("/bin/bash") and os.path.exists("/usr/bin/python3")),
    reason="needs launchd's /bin/bash and /usr/bin/python3")

STUB = """
import os, sys
cmd = sys.argv[1]
ctl = lambda n, d="": open(n).read().strip() if os.path.exists(n) else d
if cmd == "due":
    if ctl("stub_due_crash"):
        sys.stderr.write("Traceback (most recent call last):\\nValueError: boom\\n"); sys.exit(1)
    sys.exit(int(ctl("stub_due_rc", "10")))
out = sys.argv[sys.argv.index("--notify-out") + 1]
with open("stub_runs", "a") as f:
    f.write("run\\n")
print("GOT IT CPI 2026-12-10 13:30 UTC on attempt 1, 45 s after release")
with open(out, "w") as f:
    f.write(ctl("stub_notes"))
sys.exit(int(ctl("stub_run_rc", "0")))
"""


def _project(tmp_path):
    proj = tmp_path / "proj"
    (proj / "logs").mkdir(parents=True)
    shutil.copytree(os.path.join(_ROOT, "scripts"), proj / "scripts",
                    ignore=shutil.ignore_patterns("__pycache__", "launchd"))
    for name in ("ledger_io.py", "display_time.py"):
        shutil.copy(os.path.join(_ROOT, name), proj / name)
    (proj / "release_actuals.py").write_text(textwrap.dedent(STUB))
    git = lambda *a: subprocess.run(["git", "-C", str(proj), *a], check=True,
                                    capture_output=True)
    git("init", "-q", "-b", "main")
    git("-c", "user.email=t@t", "-c", "user.name=t", "commit", "-q",
        "--allow-empty", "-m", "init")
    stub = tmp_path / "bin"
    stub.mkdir()
    (stub / "osascript").write_text(
        f'#!/bin/bash\nprintf "%s\\n" "$*" >> "{tmp_path / "notifications.txt"}"\n')
    (stub / "osascript").chmod(0o755)
    (tmp_path / "home").mkdir()
    return proj


def _run(tmp_path, proj):
    env = {"HOME": str(tmp_path / "home"), "PATH": f"{tmp_path / 'bin'}:/usr/bin:/bin",
           "INTEL_NO_ENV_FILE": "1", "INTEL_PROJ": str(proj),
           "INTEL_LIVE_PROJ_PATH": str(proj), "INTEL_LAUNCHD_DISABLED": ""}
    r = subprocess.run(["/bin/bash", str(proj / "scripts" / "scheduled_release_actuals.sh")],
                       env=env, capture_output=True, text=True, timeout=60)
    assert r.returncode == 0, r.stderr                   # exit-0 discipline


def _sent(tmp_path):
    p = tmp_path / "notifications.txt"
    return [l for l in (p.read_text().splitlines() if p.exists() else []) if l.strip()]


def _log(proj):
    return "".join(p.read_text() for p in (proj / "logs").glob("release_actuals_*.log"))


def test_nothing_due_writes_and_sends_nothing(tmp_path):
    proj = _project(tmp_path)
    _run(tmp_path, proj)
    assert _sent(tmp_path) == [] and _log(proj) == ""
    assert not (proj / "stub_runs").exists()


def test_a_finished_release_sends_each_note_once_as_numbers(tmp_path):
    proj = _project(tmp_path)
    (proj / "stub_due_rc").write_text("0")
    (proj / "stub_notes").write_text("US CPI (November): as expected. core prices +0.2%\n"
                                     "Fed rate decision: as expected.\n")
    _run(tmp_path, proj)
    sent = _sent(tmp_path)
    assert len(sent) == 2 and all('subtitle "NUMBERS"' in s for s in sent)
    assert "US CPI (November): as expected." in sent[0]
    assert "GOT IT CPI" in _log(proj) and "exit 0" in _log(proj)


def test_numbers_are_sent_while_muted(tmp_path):
    proj = _project(tmp_path)
    (proj / "ALERTS_MUTED").write_text("")
    (proj / "stub_due_rc").write_text("0")
    (proj / "stub_notes").write_text("US CPI (November): as expected.\n")
    _run(tmp_path, proj)
    assert len(_sent(tmp_path)) == 1
    assert "SENT WHILE MUTED (exempt category) NUMBERS" in _log(proj)


def test_control_another_category_is_still_muted(tmp_path):
    """Positive control for the exemption test: the mute still holds for a
    non-exempt category in the same project."""
    proj = _project(tmp_path)
    (proj / "ALERTS_MUTED").write_text("")
    subprocess.run(["/bin/bash", "-c", f'PROJ="{proj}"; . "{proj}/scripts/notify.sh"; '
                    f'notify DIGEST "x" "logs/d.log"'],
                   env={"PATH": f"{tmp_path / 'bin'}:/usr/bin:/bin", "HOME": str(tmp_path / "home"),
                        "INTEL_LIVE_PROJ_PATH": str(proj)}, check=True)
    assert _sent(tmp_path) == []


def test_waiting_runs_log_but_send_nothing(tmp_path):
    proj = _project(tmp_path)
    (proj / "stub_due_rc").write_text("0")
    _run(tmp_path, proj)
    assert _sent(tmp_path) == [] and "exit 0" in _log(proj)


def test_a_failing_job_is_logged_every_run_and_sent_once_a_day(tmp_path):
    proj = _project(tmp_path)
    (proj / "stub_due_crash").write_text("1")
    for _ in range(3):
        _run(tmp_path, proj)
    sent = _sent(tmp_path)
    assert len(sent) == 1 and "RELEASE NUMBERS JOB FAILED (exit 1)" in sent[0]
    assert _log(proj).count("exit 1") == 3


def test_a_failed_run_after_due_is_also_reported(tmp_path):
    proj = _project(tmp_path)
    (proj / "stub_due_rc").write_text("0")
    (proj / "stub_run_rc").write_text("1")
    _run(tmp_path, proj)
    assert len(_sent(tmp_path)) == 1 and "JOB FAILED" in _sent(tmp_path)[0]
