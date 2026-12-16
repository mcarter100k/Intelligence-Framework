"""
test_desks_wrapper.py — scripts/scheduled_desks.sh, EXECUTED under /bin/bash
3.2 (launchd's), with a stub run_desks.py, and the launchd schedule file.

Rule 12 (AGENTS.md): the desks send nothing to the owner, ever. Every test
that runs the wrapper also checks that no notification left it.
- Not due: nothing written, nothing run (the usual 5-minute slot).
- Due: the desks run once and the page is logged with its exit code.
- Off main: the desks do not run, and the log says so once a day.
- No network: no run; the next slot tries again.
- A broken due check never silences the desks: they run anyway.
"""
import os
import plistlib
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
ctl = lambda n, d="": open(n).read().strip() if os.path.exists(n) else d
if sys.argv[1] == "due":
    sys.exit(int(ctl("stub_due_rc", "10")))
open("stub_runs", "a").write("run\\n")
print("GOLD INFORMATION DESKS — stub page")
sys.exit(int(ctl("stub_run_rc", "0")))
"""
NO_NET = 'import sys\nprint("network: host NOT reachable after 1s")\nsys.exit(1)\n'
OFF_MAIN = "desks not run: the live checkout is not on main"


def _project(tmp_path):
    proj = tmp_path / "proj"
    (proj / "logs").mkdir(parents=True)
    shutil.copytree(os.path.join(_ROOT, "scripts"), proj / "scripts",
                    ignore=shutil.ignore_patterns("__pycache__", "launchd"))
    (proj / "scripts" / "run_desks.py").write_text(textwrap.dedent(STUB))
    git = lambda *a: subprocess.run(["git", "-C", str(proj), *a], check=True, capture_output=True)
    git("init", "-q", "-b", "main")
    git("-c", "user.email=t@t", "-c", "user.name=t", "commit", "-q", "--allow-empty", "-m", "init")
    stub = tmp_path / "bin"
    stub.mkdir()
    (stub / "osascript").write_text(
        f'#!/bin/bash\nprintf "%s\\n" "$*" >> "{tmp_path / "notifications.txt"}"\n')
    (stub / "osascript").chmod(0o755)
    (tmp_path / "home").mkdir()
    return proj


def _run(tmp_path, proj, **extra):
    env = {"HOME": str(tmp_path / "home"), "PATH": f"{tmp_path / 'bin'}:/usr/bin:/bin",
           "INTEL_NO_ENV_FILE": "1", "INTEL_PROJ": str(proj), "INTEL_NET_WAIT": "0",
           "INTEL_LIVE_PROJ_PATH": str(proj), "INTEL_LAUNCHD_DISABLED": ""}
    env.update(extra)
    r = subprocess.run(["/bin/bash", str(proj / "scripts" / "scheduled_desks.sh")],
                       env=env, capture_output=True, text=True, timeout=60)
    assert r.returncode == 0, r.stderr                   # exit-0 discipline
    sent = tmp_path / "notifications.txt"
    assert not sent.exists() or sent.read_text().strip() == "", "the desks wrapper sent a notification"


def _log(proj):
    return "".join(p.read_text() for p in (proj / "logs").glob("desks_*.log"))


def _runs(proj):
    p = proj / "stub_runs"
    return len(p.read_text().splitlines()) if p.exists() else 0


def test_not_due_writes_nothing_and_runs_nothing(tmp_path):
    proj = _project(tmp_path)
    _run(tmp_path, proj)                                 # stub default: due exits 10
    assert _runs(proj) == 0 and list((proj / "logs").iterdir()) == []


def test_a_due_run_is_logged_with_its_page_and_exit(tmp_path):
    proj = _project(tmp_path)
    (proj / "stub_due_rc").write_text("0")
    _run(tmp_path, proj)
    log = _log(proj)
    assert _runs(proj) == 1
    assert "===== desks " in log and "stub page" in log and "exit 0" in log


def test_the_wrapper_never_notifies(tmp_path):
    proj = _project(tmp_path)
    (proj / "stub_due_rc").write_text("0")
    _run(tmp_path, proj)                                 # _run asserts no notification
    (proj / "stub_run_rc").write_text("1")
    _run(tmp_path, proj)
    assert _runs(proj) == 2 and "exit 1" in _log(proj)
    src = (proj / "scripts" / "scheduled_desks.sh").read_text()
    code = "\n".join(l for l in src.splitlines() if not l.lstrip().startswith("#"))
    assert "notify" not in code and "live_guard" not in code and "osascript" not in code


def test_off_main_the_desks_do_not_run_and_say_so_once(tmp_path):
    proj = _project(tmp_path)
    (proj / "stub_due_rc").write_text("0")
    subprocess.run(["git", "-C", str(proj), "checkout", "-q", "-b", "other"], check=True)
    _run(tmp_path, proj)
    _run(tmp_path, proj)
    assert _runs(proj) == 0 and _log(proj).count(OFF_MAIN) == 1


def test_a_detached_checkout_is_not_main(tmp_path):
    proj = _project(tmp_path)
    (proj / "stub_due_rc").write_text("0")
    subprocess.run(["git", "-C", str(proj), "checkout", "-q", "--detach"], check=True)
    _run(tmp_path, proj)
    assert _runs(proj) == 0 and OFF_MAIN in _log(proj)


def test_a_copy_that_is_not_a_git_checkout_still_runs(tmp_path):
    proj = _project(tmp_path)
    (proj / "stub_due_rc").write_text("0")
    shutil.rmtree(proj / ".git")
    # GIT_CEILING_DIRECTORIES: the temp folder may itself sit inside a checkout.
    _run(tmp_path, proj, GIT_CEILING_DIRECTORIES=str(tmp_path))
    assert _runs(proj) == 1


def test_a_broken_due_check_runs_anyway(tmp_path):
    proj = _project(tmp_path)
    (proj / "stub_due_rc").write_text("1")
    _run(tmp_path, proj)
    assert _runs(proj) == 1 and "due check failed (exit 1); running anyway" in _log(proj)


def test_no_network_means_no_run_and_a_logged_retry(tmp_path):
    proj = _project(tmp_path)
    (proj / "stub_due_rc").write_text("0")
    (proj / "scripts" / "briefing_catchup.py").write_text(NO_NET)
    _run(tmp_path, proj, INTEL_NET_WAIT="1")
    log = _log(proj)
    assert _runs(proj) == 0 and "NOT reachable" in log and "will try again at the next slot" in log


def test_with_the_network_up_the_desks_run(tmp_path):
    proj = _project(tmp_path)
    (proj / "stub_due_rc").write_text("0")
    (proj / "scripts" / "briefing_catchup.py").write_text('print("network: host reachable after 0s")\n')
    _run(tmp_path, proj, INTEL_NET_WAIT="1")
    assert _runs(proj) == 1


def test_the_plist_starts_the_wrapper_every_five_minutes():
    path = os.path.join(_ROOT, "scripts", "launchd", "com.quis.intelligence.desks.plist")
    with open(path, "rb") as f:
        p = plistlib.load(f)
    assert p["Label"] == "com.quis.intelligence.desks"
    assert p["ProgramArguments"] == ["/bin/bash", "/Users/quis/Intelligence Framework/scripts/scheduled_desks.sh"]
    assert sorted(s["Minute"] for s in p["StartCalendarInterval"]) == list(range(0, 60, 5))
    assert all(set(s) == {"Minute"} for s in p["StartCalendarInterval"])
    assert p["EnvironmentVariables"] == {"TZ": "America/Los_Angeles"} and p["RunAtLoad"] is True
    assert p["StandardOutPath"].endswith("logs/launchd_desks.out")
    assert p["StandardErrorPath"].endswith("logs/launchd_desks.err")


def test_the_install_script_says_when_the_desks_run():
    with open(os.path.join(_ROOT, "scripts", "launchd", "install.sh")) as f:
        assert "desks check every 5 minutes and run once a day from 3:35 AM PT" in f.read()
