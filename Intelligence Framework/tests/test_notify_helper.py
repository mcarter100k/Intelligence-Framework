"""
test_notify_helper.py
─────────────────────
Pins scripts/notify.sh (docs/specs/notify_click_through_spec.md): correct
terminal-notifier invocation with click-to-open URL, the always-appended log
pointer, and the osascript fallback on every failure shape (missing binary,
hung binary, nonzero exit). Runs bash with a fake $HOME whose stub binaries
record their argv; no real notification is posted.

Run: pytest tests/test_notify_helper.py
"""
import os
import time
import subprocess

import pytest

from _paths import ROOT as _ROOT
_HELPER = os.path.join(_ROOT, "scripts", "notify.sh")


def _proj(tmp_path):
    """A throwaway PROJ. notify() now writes notification_log.csv under $PROJ
    (docs/specs/notification_ledger_spec.md); pointing PROJ at the repo wrote
    rows into a real project (caught by conftest, 2026-10-18). The space in
    the name keeps the %20 click-URL check meaningful."""
    proj = tmp_path / "proj dir"
    (proj / "scripts").mkdir(parents=True)
    (proj / "logs").mkdir()
    for rel in ("ledger_io.py", os.path.join("scripts", "notification_ledger.py")):
        with open(os.path.join(_ROOT, rel)) as src, open(proj / rel, "w") as dst:
            dst.write(src.read())
    return proj


def _run(tmp_path, tn_body=None, watchdog="2",
         call='notify "ALERT" "hello world" "logs/briefing_2026-09-09.log"',
         muted=False, live=None):
    """Source the helper under a fake HOME + stub osascript; return
    (tn_argv_or_None, osa_argv_or_None)."""
    home = tmp_path / "home"
    macos = home / "Applications" / "terminal-notifier.app" / "Contents" / "MacOS"
    macos.mkdir(parents=True)
    tn_log = tmp_path / "tn.argv"
    osa_log = tmp_path / "osa.argv"

    if tn_body is not None:
        tn = macos / "terminal-notifier"
        tn.write_text(f'#!/bin/bash\nprintf \'%s\\n\' "$@" > "{tn_log}"\n{tn_body}\n')
        tn.chmod(0o755)

    stub_bin = tmp_path / "bin"
    stub_bin.mkdir()
    osa = stub_bin / "osascript"
    osa.write_text(f'#!/bin/bash\nprintf \'%s\\n\' "$@" > "{osa_log}"\n')
    osa.chmod(0o755)

    proj = _proj(tmp_path)
    # The temp project stands in for the live checkout unless a test says
    # otherwise (live_guard_tiers_spec.md: anything else is marked TEST COPY).
    env = dict(os.environ, HOME=str(home),
               PATH=f"{stub_bin}:/usr/bin:/bin",
               NOTIFY_WATCHDOG_SECS=watchdog,
               INTEL_LIVE_PROJ_PATH=str(proj) if live is None else live)
    if muted:
        (proj / "ALERTS_MUTED").write_text("")
    script = f'PROJ="{proj}"; . "{_HELPER}"; {call}'
    r = subprocess.run(["bash", "-c", script], env=env,
                       capture_output=True, text=True, timeout=30)
    assert r.returncode == 0                       # exit-0 discipline, always
    tn_argv = tn_log.read_text().splitlines() if tn_log.exists() else None
    osa_argv = osa_log.read_text() if osa_log.exists() else None
    return tn_argv, osa_argv, proj


def test_terminal_notifier_invocation_pinned(tmp_path):
    tn, osa, proj = _run(tmp_path, tn_body="exit 0")
    assert osa is None                             # no fallback on success
    args = dict(zip(tn[0::2], tn[1::2]))
    assert args["-title"] == "Intelligence Framework"
    assert args["-subtitle"] == "ALERT"
    assert args["-message"] == "hello world → logs/briefing_2026-09-09.log"
    # click target: absolute file URL, space %20-encoded, pointing at the log
    assert args["-open"] == (
        "file://" + str(proj).replace(" ", "%20") + "/logs/briefing_2026-09-09.log")

def test_pointer_always_appended(tmp_path):
    tn, _, _ = _run(tmp_path, tn_body="exit 0",
                 call='notify "HEARTBEAT" "healthy" "logs/heartbeat_x.log"')
    args = dict(zip(tn[0::2], tn[1::2]))
    assert args["-message"].endswith("→ logs/heartbeat_x.log")

def test_missing_binary_falls_back_to_osascript_with_pointer(tmp_path):
    tn, osa, _ = _run(tmp_path, tn_body=None)
    assert tn is None
    assert "hello world → logs/briefing_2026-09-09.log" in osa
    assert "Intelligence Framework" in osa and "ALERT" in osa

def test_hung_binary_watchdog_fires_fallback(tmp_path):
    # simulates the unauthorized first post: binary blocks forever.
    # `exec` makes the stub BE the blocking process, as the real binary is.
    # The first version ran `sleep 300` as a CHILD of the stub script: the
    # watchdog killed the script and orphaned the sleep, one leaked process
    # per test run (found 2026-09-29: two orphans alive after two runs).
    pidfile = tmp_path / "tn.pid"
    tn, osa, _ = _run(tmp_path, watchdog="1",
                   tn_body=f'echo $$ > "{pidfile}"; exec sleep 300')
    assert osa is not None                         # message not lost
    assert "hello world" in osa

    pid = int(pidfile.read_text())
    for _ in range(50):                            # kill delivery is async
        try:
            os.kill(pid, 0)
        except ProcessLookupError:
            break
        time.sleep(0.02)
    else:
        os.kill(pid, 9)
        raise AssertionError(f"hung notifier process {pid} survived the watchdog")

def test_nonzero_exit_falls_back(tmp_path):
    tn, osa, _ = _run(tmp_path, tn_body="exit 3")
    assert osa is not None
    assert "hello world" in osa

def test_success_does_not_double_notify(tmp_path):
    tn, osa, _ = _run(tmp_path, tn_body="exit 0")
    assert tn is not None and osa is None


# ── Mute switch (docs/specs/alert_mute_spec.md; AGENTS.md rule 12) ──────────

def test_muted_sends_nothing_and_logs_the_alert(tmp_path):
    tn, osa, proj = _run(tmp_path, tn_body="exit 0", muted=True)
    assert tn is None and osa is None              # nothing reached the owner
    log = (proj / "logs" / "briefing_2026-09-09.log").read_text()
    assert log == ("MUTED (not sent; ALERTS_MUTED present) ALERT: "
                   "hello world → logs/briefing_2026-09-09.log\n")
    assert not (proj / "notification_log.csv").exists()   # not sent, no row


def test_muted_without_terminal_notifier_skips_osascript_too(tmp_path):
    tn, osa, proj = _run(tmp_path, tn_body=None, muted=True)
    assert tn is None and osa is None
    assert "MUTED" in (proj / "logs" / "briefing_2026-09-09.log").read_text()


def test_muted_alert_goes_to_the_record_log(tmp_path):
    # a caller whose click target is a regenerated view passes the day log as
    # RECORD-LOG; a muted line in the view would be overwritten next run.
    _, _, proj = _run(tmp_path, tn_body="exit 0", muted=True,
                      call='notify "ALERT" "d" "logs/latest_briefing.log" "" "" "logs/day.log"')
    assert "MUTED (not sent; ALERTS_MUTED present) ALERT: d" in (
        proj / "logs" / "day.log").read_text()
    assert not (proj / "logs" / "latest_briefing.log").exists()


def test_unmuted_still_sends_and_records(tmp_path):
    tn, osa, proj = _run(tmp_path, tn_body="exit 0", muted=False)
    assert tn is not None and osa is None
    assert (proj / "notification_log.csv").exists()
    assert not (proj / "logs" / "briefing_2026-09-09.log").exists()


# The one other sender: scripts/imessage.sh, the gold watcher's iMessage to
# the owner's phone (docs/specs/gold_watcher_spec.md §2.9 item 1, owner
# 17 Dec 2026). It does not read the mute switch itself; mute is decided
# before a message is queued (§2.9 item 5: a muted message is marked
# "muted, not sent" in watcher_messages.csv and never reaches the sender).
# So only the listed callers may run it, and each must take its messages
# from that mute-aware queue.
_OTHER_SENDERS = {os.path.join("scripts", "imessage.sh")}
_IMESSAGE_CALLERS = {os.path.join("scripts", "scheduled_gold_watcher.sh")}


def _script_files():
    scripts = os.path.join(_ROOT, "scripts")
    for root, dirs, files in os.walk(scripts):
        dirs[:] = [d for d in dirs if d != "__pycache__"]
        for name in files:
            if name.endswith((".sh", ".py", ".plist")):
                yield os.path.join(root, name)


def _code_lines(path):
    for line in open(path, encoding="utf-8"):
        yield line.split("#", 1)[0]


def test_notify_is_the_only_sender():
    """Nothing in scripts/ may post around the mute switch."""
    offenders = []
    for path in _script_files():
        rel = os.path.relpath(path, _ROOT)
        if os.path.basename(path) == "notify.sh" or rel in _OTHER_SENDERS:
            continue
        for code in _code_lines(path):
            if "osascript" in code or "terminal-notifier" in code:
                offenders.append(rel)
    assert offenders == []


def test_imessage_is_run_only_by_the_listed_callers():
    """imessage.sh skips the mute switch, so a new caller must be reviewed
    (and added above) rather than slip in."""
    callers = set()
    for path in _script_files():
        rel = os.path.relpath(path, _ROOT)
        if rel in _OTHER_SENDERS:
            continue
        if any("imessage.sh" in code for code in _code_lines(path)):
            callers.add(rel)
    assert callers <= _IMESSAGE_CALLERS, sorted(callers - _IMESSAGE_CALLERS)


# ── Y3: a test copy is never mistakable for the live system (I35) ───────────

def test_a_test_copy_is_marked_in_title_and_message(tmp_path):
    tn, _, _ = _run(tmp_path, tn_body="exit 0", live="/somewhere/else")
    args = dict(zip(tn[0::2], tn[1::2]))
    assert args["-title"] == "Intelligence Framework · TEST COPY"
    assert args["-message"] == ("TEST COPY, not the live system · hello world "
                                "→ logs/briefing_2026-09-09.log")
    assert args["-subtitle"] == "ALERT"            # unchanged: the exemption reads it


def test_a_test_copy_is_marked_on_the_osascript_path_too(tmp_path):
    _, osa, _ = _run(tmp_path, tn_body=None, live="/somewhere/else")
    assert "TEST COPY, not the live system · hello world" in osa
    assert 'with title "Intelligence Framework · TEST COPY"' in osa


def test_the_live_checkout_is_not_marked(tmp_path):
    tn, _, _ = _run(tmp_path, tn_body="exit 0")     # live path == PROJ
    args = dict(zip(tn[0::2], tn[1::2]))
    assert args["-title"] == "Intelligence Framework" and "TEST COPY" not in args["-message"]


def test_the_default_live_path_is_the_project_folder(tmp_path):
    script = (f'. "{_HELPER}"; PROJ="/Users/quis/Intelligence Framework"; '
              '_nt_is_live && echo live; PROJ=/tmp/x; _nt_is_live || echo copy')
    env = {k: v for k, v in os.environ.items() if k != "INTEL_LIVE_PROJ_PATH"}
    r = subprocess.run(["bash", "-c", script], env=env, capture_output=True, text=True)
    assert r.stdout.split() == ["live", "copy"]
