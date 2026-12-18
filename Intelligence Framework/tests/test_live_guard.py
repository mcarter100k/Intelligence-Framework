"""
test_live_guard.py — scheduled runs must flag a live checkout that is not on main.

From 2026-09-16 to 2026-09-29 launchd ran an unmerged branch for 13 days
unnoticed (2026-09-29 audit). scripts/live_guard.sh is sourced by every
scheduled wrapper; these tests drive it under /bin/bash against throwaway
git repos, with `notify` stubbed so no real notification is ever posted.
"""
import glob
import os
import subprocess

import pytest

from _paths import ROOT
GUARD = os.path.join(ROOT, "scripts", "live_guard.sh")

pytestmark = pytest.mark.skipif(
    not os.path.exists("/bin/bash") or subprocess.run(
        ["git", "--version"], capture_output=True).returncode != 0,
    reason="needs /bin/bash and git")


def _repo(tmp_path, branch):
    proj = tmp_path / "proj"
    (proj / "logs").mkdir(parents=True)
    run = lambda *a: subprocess.run(["git", "-C", str(proj), *a], check=True,
                                    capture_output=True)
    run("init", "-q", "-b", "main")
    run("-c", "user.email=t@t", "-c", "user.name=t", "commit", "-q",
        "--allow-empty", "-m", "init")
    if branch == "DETACHED":
        run("checkout", "-q", "--detach")
    elif branch != "main":
        run("checkout", "-q", "-b", branch)
    return proj


def _guard(proj, live=None):
    """live: the path the guard treats as the live checkout (default: proj)."""
    script = (f'PROJ="{proj}"\n'
              f'INTEL_LIVE_PROJ_PATH="{live or proj}"\n'
              'notify() { echo "NOTIFY|$1|$2|$3"; }\n'
              f'. "{GUARD}"\n'
              'live_guard "logs/brief_test.log"\n'
              'echo "rc=$?"\n')
    r = subprocess.run(["/bin/bash", "-c", script], capture_output=True, text=True)
    log = proj / "logs" / "brief_test.log"
    return r.stdout, (log.read_text() if log.exists() else "")


def test_main_is_silent(tmp_path):
    out, log = _guard(_repo(tmp_path, "main"))
    assert "NOTIFY" not in out and log == "" and "rc=0" in out


@pytest.mark.parametrize("branch", ["feat/exclusion-registry", "DETACHED"])
def test_off_main_alerts_in_log_and_notification(tmp_path, branch):
    out, log = _guard(_repo(tmp_path, branch))
    assert log.startswith("##ALERT## LIVE BRANCH:")
    assert "NOTIFY|LIVE BRANCH|" in out and "rc=0" in out
    # 2026-11-30 (ruling Y1/Y2, live_guard_tiers_spec.md): category ALERT ->
    # LIVE BRANCH; "detached HEAD or git unavailable" -> "detached at <sha>".
    expected = f"on branch {branch}" if branch != "DETACHED" else "detached at "
    assert expected in log


def test_every_scheduled_wrapper_runs_the_guard():
    wrappers = glob.glob(os.path.join(ROOT, "scripts", "scheduled_*.sh")) + [
        os.path.join(ROOT, "scripts", "weekly_heartbeat.sh")]
    # 4 -> 5 on 2026-11-19: scheduled_briefing.sh (configuration_detector_spec §14.2).
    # 5 -> 6 on 2026-12-10: scheduled_release_actuals.sh (release_actuals_spec D4).
    # 6 -> 4 on 2026-12-10: two wrappers removed (owner ruling: gold only).
    # 4 -> 5 on 2026-12-14: scheduled_desks.sh (information_desks_plan.md, detail 4,
    #   approved by the owner 2026-12-16). It is the one wrapper that does NOT run
    #   the guard: it sends no notification at all, and off main it does not run.
    #   Its own main-only check is asserted below and exercised in
    #   test_desks_wrapper.py; the others still must run the guard.
    # 5 -> 6 on 2026-12-17: scheduled_trend_record.sh (trend_record_spec.md, approved
    #   by the owner that day with "no phone message"). Like the desks it sends nothing
    #   and does not run off main, so it has the same main-only check and no guard.
    # 6 -> 7 on 2026-12-18: scheduled_gold_watcher.sh (gold_watcher_spec.md, GW-1 Task 7). It sends messages, so
    #   it runs the guard (asserted below) for the code check; like the trend record it does not run off main, so
    #   unmerged code never writes its record (its main-only check is asserted at the end, and exercised in
    #   test_gold_watcher_job.py).
    assert len(wrappers) == 7
    silent = {"scheduled_desks.sh": "scripts/run_desks.py run", "scheduled_trend_record.sh": "scripts/run_trend_record.py run"}
    desks = [w for w in wrappers if os.path.basename(w) in silent]
    assert len(desks) == 2
    for w in desks:
        body = open(w).read()
        assert 'symbolic-ref --short -q HEAD' in body and '"$BRANCH" != "main"' in body
        assert body.index('"$BRANCH" != "main"') < body.index(silent[os.path.basename(w)]), \
            "the branch check must come before the run"
    for w in wrappers:
        if w in desks:
            continue
        body = open(w).read()
        assert '. "$PROJ/scripts/live_guard.sh"' in body, w
        assert 'live_guard "$LOG"' in body, w
        # the guard needs notify(), so notify.sh must be sourced before it
        assert body.index("scripts/notify.sh") < body.index("scripts/live_guard.sh"), w
    watcher = open(os.path.join(ROOT, "scripts", "scheduled_gold_watcher.sh")).read()
    assert watcher.index('"$BRANCH" != "main"') < watcher.index('live_guard "$LOG"') < \
        watcher.index("scripts/run_gold_watcher.py run"), "the branch check, then the guard, then the run"


# ── Live code must match main (2026-11-01, incident I31) ──────────────────────
# At 00:03 on 2026-11-01 an unreviewed edit left a live module unparseable
# in the live checkout. Its importer loaded it lazily inside
# `try/except Exception`, so the scheduled run would have degraded silently. The
# guard now alerts whenever a tracked code file (*.py, *.sh) under $PROJ
# differs from HEAD. These repos mirror production: the git root is ABOVE
# the project folder (the real root is $HOME) and the folder name has a space.

def _nested_repo(tmp_path):
    root = tmp_path / "home"
    proj = root / "Intel Proj"
    (proj / "logs").mkdir(parents=True)
    (proj / "scripts").mkdir()
    (proj / "gold_levels.py").write_text('result = {}\nresult["prev_week_high"] = 1\n')
    (proj / "scripts" / "wrapper.sh").write_text("echo ok\n")
    (proj / "notes.md").write_text("# notes\n")
    (root / "personal.py").write_text("x = 1\n")
    run = lambda *a: subprocess.run(["git", "-C", str(root), *a], check=True,
                                    capture_output=True)
    run("init", "-q", "-b", "main")
    run("add", "-A")
    run("-c", "user.email=t@t", "-c", "user.name=t", "commit", "-q", "-m", "init")
    return root, proj


def test_clean_live_code_is_silent(tmp_path):
    _, proj = _nested_repo(tmp_path)
    out, log = _guard(proj)
    assert "NOTIFY" not in out and log == "" and "rc=0" in out


def test_unparseable_python_alerts_and_says_so(tmp_path):
    # the I31 edit, byte for byte
    _, proj = _nested_repo(tmp_path)
    (proj / "gold_levels.py").write_text('result = {}\nresult["n] = 1\n')
    out, log = _guard(proj)
    assert log.startswith("##ALERT## LIVE CODE MODIFIED:")
    assert "gold_levels.py (does not parse)" in log
    assert "NOTIFY|LIVE BRANCH|" in out and "gold_levels.py" in out and "rc=0" in out


def test_parseable_edit_still_alerts(tmp_path):
    # an edit that parses is still unreviewed code on the live path
    _, proj = _nested_repo(tmp_path)
    (proj / "gold_levels.py").write_text('result = {}\nresult["prev_week_low"] = 1\n')
    out, log = _guard(proj)
    assert log.startswith("##ALERT## LIVE CODE MODIFIED:")
    assert "gold_levels.py" in log and "does not parse" not in log
    assert "NOTIFY|LIVE BRANCH|" in out


def test_staged_and_shell_and_deleted_edits_alert(tmp_path):
    root, proj = _nested_repo(tmp_path)
    (proj / "scripts" / "wrapper.sh").write_text("echo changed\n")
    subprocess.run(["git", "-C", str(root), "add", "-A"], check=True)  # staged, uncommitted
    (proj / "gold_levels.py").unlink()
    out, log = _guard(proj)
    assert "scripts/wrapper.sh" in log
    assert "gold_levels.py (deleted)" in log
    assert "NOTIFY|LIVE BRANCH|" in out


@pytest.mark.parametrize("what", ["doc", "outside_project", "untracked"])
def test_non_code_or_out_of_scope_changes_do_not_reach_the_owner(tmp_path, what):
    # rule 12: the owner hears only about live code. A doc edit is the
    # owner's own writing; files elsewhere under $HOME are not this project;
    # an untracked .py is imported by nothing on the live path.
    root, proj = _nested_repo(tmp_path)
    if what == "doc":
        (proj / "notes.md").write_text("# notes\nchanged\n")
    elif what == "outside_project":
        (root / "personal.py").write_text("x = 2\n")
    else:
        (proj / "scratch.py").write_text("x = (\n")
    out, log = _guard(proj)
    assert "NOTIFY" not in out and log == "" and "rc=0" in out


def test_alert_repeats_while_the_condition_persists(tmp_path):
    # Deliberate, like the branch alert: every scheduled run while live code
    # is modified says so, until it is committed through review or reverted.
    _, proj = _nested_repo(tmp_path)
    (proj / "gold_levels.py").write_text('result = {}\nresult["n] = 1\n')
    _guard(proj)
    out, log = _guard(proj)
    assert log.count("##ALERT## LIVE CODE MODIFIED:") == 2
    assert "NOTIFY|LIVE BRANCH|" in out


def test_off_main_and_modified_code_both_alert(tmp_path):
    root, proj = _nested_repo(tmp_path)
    subprocess.run(["git", "-C", str(root), "checkout", "-q", "-b", "feat/x"], check=True)
    (proj / "gold_levels.py").write_text('result = {}\nresult["n] = 1\n')
    out, log = _guard(proj)
    assert "##ALERT## LIVE BRANCH:" in log and "##ALERT## LIVE CODE MODIFIED:" in log
    assert out.count("NOTIFY|LIVE BRANCH|") == 2


# ── Y2: git unavailable is not "not main" (live_guard_tiers_spec.md) ────────

def test_a_test_copy_without_git_is_one_plain_line_and_no_notification(tmp_path):
    proj = tmp_path / "copy"
    (proj / "logs").mkdir(parents=True)
    out, log = _guard(proj, live=str(tmp_path / "the-live-checkout"))
    assert "NOTIFY" not in out and "rc=0" in out
    assert log == "guard: not a git checkout (a test copy); branch and code not checked\n"
    assert "##ALERT##" not in log


def test_the_live_checkout_without_git_is_guard_blind(tmp_path):
    proj = tmp_path / "live"
    (proj / "logs").mkdir(parents=True)
    out, log = _guard(proj)                       # proj IS the live path here
    assert log.startswith("##ALERT## GUARD BLIND: Cannot check the live checkout: git unavailable")
    assert "NOTIFY|ALERT|Cannot check the live checkout" in out
    assert "LIVE BRANCH" not in out and "not main" not in log


def test_detached_names_its_commit(tmp_path):
    proj = _repo(tmp_path, "DETACHED")
    sha = subprocess.run(["git", "-C", str(proj), "log", "-1", "--format=%h"],
                         capture_output=True, text=True).stdout.strip()
    out, log = _guard(proj)
    assert f"Live checkout is detached at {sha} (committed " in log


def test_the_guard_works_sourced_without_notify_sh(tmp_path):
    """Its own tests source it alone: the _nt_is_live fallback must exist."""
    proj = tmp_path / "copy"
    (proj / "logs").mkdir(parents=True)
    script = (f'PROJ="{proj}"\nnotify() {{ echo "NOTIFY|$1"; }}\n. "{GUARD}"\n'
              'type _nt_is_live >/dev/null && echo has-fallback\nlive_guard "logs/x.log"\n')
    r = subprocess.run(["/bin/bash", "-c", script], capture_output=True, text=True)
    assert "has-fallback" in r.stdout and "NOTIFY" not in r.stdout
