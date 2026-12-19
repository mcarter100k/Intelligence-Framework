"""
test_imessage.py
────────────────
Pins scripts/imessage.sh (docs/specs/gold_watcher_spec.md §2.9 item 1): the
gold watcher's iMessage to the owner's phone.

Every test runs the real script under /bin/bash 3.2 (launchd's interpreter)
with a FAKE `osascript` first on PATH. The fake records its arguments and
its process id, then succeeds, fails or hangs. The real osascript is never
run and no message is ever sent; the recipient is always the made-up
+15550000000.

What is pinned:
  - exit codes: 0 sent, 2 no recipient (osascript never called),
    3 osascript failed, 4 timed out (the fake is gone afterwards);
  - the text and the recipient reach osascript as `on run argv` arguments,
    never spliced into the AppleScript, so quotes and new lines arrive intact;
  - the recipient never appears on stdout or stderr, whatever osascript prints;
  - the TEST COPY mark when $PROJ is not the live checkout.

Run: pytest tests/test_imessage.py
"""
import os
import subprocess
import time

import pytest

from _paths import ROOT

pytestmark = pytest.mark.skipif(not os.path.exists("/bin/bash"),
                                reason="needs launchd's /bin/bash")

SCRIPT = os.path.join(ROOT, "scripts", "imessage.sh")
TO = "+15550000000"                       # made up; never a real number
TEST_TEXT = ("Gold watcher test message. If you can read this on your phone, "
             "iMessage works.")
LIVE = "/live/Intelligence Framework"     # stands in for the live checkout

# Fake osascript bodies. `exec sleep` makes the fake BE the hanging process,
# as the real osascript would be (test_notify_helper.py: a child sleep was
# orphaned when only its parent shell was killed).
OK = "exit 0"
FAIL = 'echo "execution error: Not authorized to send Apple events to Messages. (-1743)" >&2; exit 1'
# A failing osascript whose own output carries the recipient, as a real
# "Can't get participant" error does.
FAIL_LEAKY = (f'echo "{TO}"; echo "execution error: Can\'t get participant '
              f'\\"{TO}\\". (-1728)" >&2; exit 1')
OK_LEAKY = f'echo "sent to {TO}"; echo "{TO}" >&2; exit 0'
HANG = "exec sleep 60"


def _run(tmp_path, args, fake=OK, to=TO, proj=None, timeout_secs="2",
         wall=40):
    """Run imessage.sh with the fake osascript. Returns (result, argv-or-None,
    fake-pid-or-None, seconds)."""
    bindir = tmp_path / "bin"
    bindir.mkdir(exist_ok=True)
    argv_file = tmp_path / "osa.argv"
    pid_file = tmp_path / "osa.pid"
    fake_osa = bindir / "osascript"
    fake_osa.write_text(
        "#!/bin/bash\n"
        f'echo $$ > "{pid_file}"\n'
        f"printf '%s\\0' \"$@\" > \"{argv_file}\"\n"
        f"{fake}\n")
    fake_osa.chmod(0o755)

    env = {k: v for k, v in os.environ.items()
           if k not in ("IMESSAGE_TO", "PROJ", "IMESSAGE_TIMEOUT_SECS",
                        "INTEL_LIVE_PROJ_PATH")}
    env.update(PATH=f"{bindir}:/usr/bin:/bin", INTEL_LIVE_PROJ_PATH=LIVE)
    if to is not None:
        env["IMESSAGE_TO"] = to
    if proj is not None:
        env["PROJ"] = proj
    if timeout_secs is not None:
        env["IMESSAGE_TIMEOUT_SECS"] = timeout_secs

    start = time.monotonic()
    r = subprocess.run(["/bin/bash", SCRIPT, *args], env=env,
                       capture_output=True, text=True, timeout=wall)
    took = time.monotonic() - start
    argv = (argv_file.read_bytes().decode().split("\0")[:-1]
            if argv_file.exists() else None)
    pid = int(pid_file.read_text()) if pid_file.exists() else None
    return r, argv, pid, took


def _no_leak(r):
    assert TO not in r.stdout, "recipient leaked on stdout"
    assert TO not in r.stderr, "recipient leaked on stderr"
    assert TO.lstrip("+") not in r.stdout + r.stderr


def _gone(pid):
    for _ in range(100):                   # kill delivery is asynchronous
        try:
            os.kill(pid, 0)
        except ProcessLookupError:
            return True
        time.sleep(0.05)
    os.kill(pid, 9)                        # never leave it behind
    return False


# ── exit 0: sent ────────────────────────────────────────────────────────────

def test_success_passes_text_and_recipient_as_arguments(tmp_path):
    r, argv, _, _ = _run(tmp_path, ["Gold is near the order level."])
    assert r.returncode == 0, r.stderr
    assert argv is not None
    # the two run arguments come last: text, then recipient
    assert argv[-2:] == ["Gold is near the order level.", TO]
    # each appears once only: neither is spliced into the AppleScript source
    assert argv.count(TO) == 1
    assert sum(TO in a for a in argv) == 1
    script = "\n".join(argv[:-2])
    assert "on run argv" in script
    assert "Messages" in script and "iMessage" in script and "send" in script
    _no_leak(r)


def test_test_flag_sends_the_fixed_test_text(tmp_path):
    r, argv, _, _ = _run(tmp_path, ["--test"])
    assert r.returncode == 0, r.stderr
    assert argv[-2:] == [TEST_TEXT, TO]
    _no_leak(r)


def test_quotes_and_new_lines_arrive_intact(tmp_path):
    text = 'He said "sell" at $2,650.\nLine two: it\'s \\ done & "$HOME" `x`'
    r, argv, _, _ = _run(tmp_path, [text])
    assert r.returncode == 0, r.stderr
    assert argv[-2:] == [text, TO]


# ── exit 2: no recipient ────────────────────────────────────────────────────

@pytest.mark.parametrize("to", [None, ""], ids=["unset", "empty"])
def test_no_recipient_exits_2_and_never_calls_osascript(tmp_path, to):
    r, argv, pid, _ = _run(tmp_path, ["hello"], to=to)
    assert r.returncode == 2
    assert argv is None and pid is None, "osascript was called with no recipient"
    assert r.stderr.strip()                # says why, in plain words


# ── exit 3: osascript failed ────────────────────────────────────────────────

def test_osascript_failure_exits_3_and_keeps_the_error_number(tmp_path):
    r, argv, _, _ = _run(tmp_path, ["hello"], fake=FAIL)
    assert r.returncode == 3
    assert argv is not None
    assert "-1743" in r.stderr             # the reason survives, as a number
    _no_leak(r)


# ── exit 4: timed out ───────────────────────────────────────────────────────

def test_hang_is_cut_off_exits_4_and_leaves_no_process(tmp_path):
    r, argv, pid, took = _run(tmp_path, ["hello"], fake=HANG, timeout_secs="2")
    assert r.returncode == 4, (r.returncode, r.stderr)
    assert took < 8, f"took {took:.1f}s with a 2-second cap"
    assert pid is not None
    assert _gone(pid), f"hung osascript {pid} survived the time limit"
    _no_leak(r)


def test_default_cap_is_20_seconds(tmp_path):
    # the plan's case: osascript hangs for 60 s, the script gives up at ~20 s
    r, _, pid, took = _run(tmp_path, ["hello"], fake=HANG, timeout_secs=None,
                           wall=45)
    assert r.returncode == 4
    assert 19 <= took < 25, f"took {took:.1f}s; the default cap is 20 s"
    assert _gone(pid)


@pytest.mark.parametrize("bad", ["", "abc", "0", "-5"])
def test_bad_cap_falls_back_to_a_working_cap(tmp_path, bad):
    # a broken setting must never mean "no cap"; checked against a fast
    # success so the test stays quick
    r, argv, _, _ = _run(tmp_path, ["hello"], timeout_secs=bad)
    assert r.returncode == 0, r.stderr
    assert argv[-2:] == ["hello", TO]


# ── the recipient never leaks ───────────────────────────────────────────────

@pytest.mark.parametrize("fake", [OK, OK_LEAKY, FAIL, FAIL_LEAKY],
                         ids=["ok", "ok-leaky", "fail", "fail-leaky"])
@pytest.mark.parametrize("proj", [None, "/tmp/some worktree"],
                         ids=["live", "test-copy"])
def test_recipient_never_printed(tmp_path, fake, proj):
    r, argv, _, _ = _run(tmp_path, ["hello"], fake=fake, proj=proj)
    assert argv is not None
    _no_leak(r)


def test_recipient_never_printed_on_usage_error(tmp_path):
    r, argv, _, _ = _run(tmp_path, [])
    assert r.returncode not in (0, 2, 3, 4)
    assert argv is None
    _no_leak(r)


# ── TEST COPY marking (live_guard_tiers_spec.md ruling Y3) ──────────────────

def test_test_copy_prefix_when_proj_is_not_live(tmp_path):
    r, argv, _, _ = _run(tmp_path, ["hello"], proj=str(tmp_path / "wt proj"))
    assert r.returncode == 0, r.stderr
    assert argv[-2] == "TEST COPY, not the live system · hello"


def test_no_prefix_when_proj_is_the_live_checkout(tmp_path):
    r, argv, _, _ = _run(tmp_path, ["hello"], proj=LIVE)
    assert r.returncode == 0, r.stderr
    assert argv[-2] == "hello"


def test_no_prefix_when_proj_unset(tmp_path):
    r, argv, _, _ = _run(tmp_path, ["hello"], proj=None)
    assert argv[-2] == "hello"
