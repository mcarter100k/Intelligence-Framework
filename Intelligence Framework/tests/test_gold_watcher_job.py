"""
test_gold_watcher_job.py — GW-1 plan Task 7: the gold watcher's scheduled job and its wiring.

docs/specs/gold_watcher_spec.md §2.4, §2.6 and §2.9 items 1, 5 and 6; pullback_record_spec.md §2.3 and §2.6; AGENTS.md
rules 8, 9, 10 and 12.

  - scripts/scheduled_gold_watcher.sh, EXECUTED under /bin/bash 3.2 (launchd's) in a throwaway project, with a stub
    command line and a stub imessage.sh (or the real one with a fake osascript first on PATH). Rule 12: each queued
    message reaches imessage.sh once and is reported SENT; a failed iMessage becomes a WATCHER banner reported FELL
    BACK; a stale outbox is never sent; nothing queued sends nothing; the recipient never reaches the day log.
  - scripts/run_gold_watcher.py: `due` at the edges of gold's hours, `sent`, `report`, `heartbeat` (under the system
    Python, without pandas).
  - gold_watcher.run_once: one whole run from a temp working folder writes only there; its exit codes; the page is
    written even when the run crashes; the disagreement log keeps each disagreement once.
  - gold_watcher.heartbeat_lines: plain English, FELL BACK and never-reported counts, SHORTFALL when it should be.
  - The schedule file, install and uninstall.

No real message is ever sent: every recipient here is made up, every osascript is a fake, and nothing is fetched.
"""
import csv
import os
import plistlib
import re
import shutil
import subprocess
import sys
import textwrap
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

import pytest

import gold_watcher as W
import ledger_io
import market_basics
import trend_record as T
from _paths import ROOT
from _plain_english import BANNED, BANNED_RAW
from test_gold_pullback_rule import Q, above, session_day, to_stop, touch, window_at
from test_gold_watcher_record import JAN, after, jan_bars, line, nov_bars, practice_inputs, write_book

UTC = timezone.utc
PT = ZoneInfo("America/Los_Angeles")
MIN = timedelta(minutes=1)
LABEL = "com.quis.intelligence.gold-watcher"
SECRET = "+15550002222"                                     # made up; never a real number
bash = pytest.mark.skipif(not (os.path.exists("/bin/bash") and os.path.exists("/usr/bin/python3")),
                          reason="needs launchd's /bin/bash and /usr/bin/python3")


def pt(y, mo, d, h, mi=0):
    return datetime(y, mo, d, h, mi, tzinfo=PT)


def plain(text):
    assert not BANNED.search(text), BANNED.search(text).group(0)
    assert not BANNED_RAW.search(text), BANNED_RAW.search(text).group(0)


def rows(path):
    if not os.path.exists(path):
        return []
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


# ══ the wrapper, executed ═════════════════════════════════════════════════════

# The command line's stand-in. `run` records that it ran, notes whether an outbox was still there when it started
# (it must not be), and writes the outbox the test planned (stub_outbox), as a real run would.
STUB = """
import os, shutil, sys
ctl = lambda n, d: open(n).read().strip() if os.path.exists(n) else d
cmd = sys.argv[1]
if cmd == "due":
    sys.exit(int(ctl("stub_due_rc", "0")))
if cmd == "run":
    open("stub_runs", "a").write("run\\n")
    if os.path.exists(os.path.join("logs", "watcher", "outbox.txt")):
        open("stub_saw_outbox", "a").write("an outbox was there before the run\\n")
    if os.path.exists("stub_outbox"):
        os.makedirs(os.path.join("logs", "watcher"), exist_ok=True)
        shutil.copy("stub_outbox", os.path.join("logs", "watcher", "outbox.txt"))
    print("gold watcher run: stub")
    sys.exit(int(ctl("stub_run_rc", "0")))
if cmd == "sent":
    open("stub_sent", "a").write(sys.argv[2] + "|" + " ".join(sys.argv[3:]) + "\\n")
    sys.exit(int(ctl("stub_sent_rc", "0")))
sys.exit(2)
"""

# imessage.sh's stand-in: records each call (its text, whether a recipient reached it, and the PROJ it saw), then
# exits with the planned code. stub_im_leak makes it print the recipient on failure, as no real script should.
IM_STUB = """#!/bin/bash
D="$(cd "$(dirname "$0")/.." && pwd)"
printf '%s\\0' "$1" >> "$D/stub_im_calls"
[ -n "${IMESSAGE_TO:-}" ] && echo "had a recipient" >> "$D/stub_im_to"
RC="$(cat "$D/stub_im_rc" 2>/dev/null || echo 0)"
if [ "$RC" != "0" ] && [ -f "$D/stub_im_leak" ]; then
    echo "iMessage not sent: Can't get participant $IMESSAGE_TO" >&2
    echo "to $IMESSAGE_TO"
fi
[ "$RC" = "0" ] && echo "iMessage sent."
[ "$RC" = "3" ] && echo "iMessage not sent: osascript failed (exit 1, error (-1743))." >&2
exit "$RC"
"""

TEXT_A = ("GOLD SETUP FORMING — buy side (trend up)\nOrder level: buy at $3,661.80 (moves up while gold keeps rising).\n"
          "Stop $3,648.00. Target $3,726.20. Pays 4.4 to 1 right now.\nNot proven: a forward record, not a recommendation.")
TEXT_B = ("GOLD FILLED — buy side (trend up)\nIt reached the level: \"filled\" at $3,661.80; `date` and $HOME stay as they are.\n"
          "\nNot proven: a forward record, not a recommendation.")
KEY_A = "2026-12-17T14:00Z long SETUP FORMING"
KEY_B = "2026-12-17T14:00Z long FILLED"


def block(key, text):
    return f"{W.BLOCK} {key}\n{text}\n"


@pytest.fixture
def proj(tmp_path):
    proj = tmp_path / "proj"
    (proj / "logs").mkdir(parents=True)
    shutil.copytree(os.path.join(ROOT, "scripts"), proj / "scripts", ignore=shutil.ignore_patterns("__pycache__", "launchd"))
    shutil.copy(os.path.join(ROOT, "ledger_io.py"), proj / "ledger_io.py")        # notify.sh's notification ledger
    (proj / "scripts" / "run_gold_watcher.py").write_text(textwrap.dedent(STUB))
    (proj / "scripts" / "imessage.sh").write_text(IM_STUB)
    _git(proj, "init", "-q", "-b", "main")
    _git(proj, "-c", "user.email=t@t", "-c", "user.name=t", "commit", "-q", "--allow-empty", "-m", "init")
    (tmp_path / "bin").mkdir(), (tmp_path / "home").mkdir()
    osa = tmp_path / "bin" / "osascript"                      # notify.sh's banner, and the real imessage.sh's send
    osa.write_text(textwrap.dedent(f"""\
        #!/bin/bash
        case "$*" in
            *"on run argv"*)
                printf '%s\\0' "$@" >> "{tmp_path / 'osa_imessage'}"
                exit "$(cat "{tmp_path / 'osa_rc'}" 2>/dev/null || echo 0)" ;;
            *) printf '%s\\n' "$*" >> "{tmp_path / 'banners.txt'}" ;;
        esac
        """))
    osa.chmod(0o755)
    return proj


def _git(proj, *a):
    subprocess.run(["git", "-C", str(proj), *a], check=True, capture_output=True)


def _run(proj, env_file=False, **extra):
    """Run the wrapper. Returns (stdout + stderr, the day logs)."""
    tmp = proj.parent
    env = {"HOME": str(tmp / "home"), "PATH": f"{tmp / 'bin'}:/usr/bin:/bin", "INTEL_PROJ": str(proj),
           "INTEL_NET_WAIT": "0", "INTEL_LIVE_PROJ_PATH": str(proj), "INTEL_LAUNCHD_DISABLED": "",
           "IMESSAGE_TIMEOUT_SECS": "5", **extra}
    if not env_file:
        env["INTEL_NO_ENV_FILE"] = "1"
    r = subprocess.run(["/bin/bash", str(proj / "scripts" / "scheduled_gold_watcher.sh")], env=env, capture_output=True,
                       text=True, timeout=120)
    assert r.returncode == 0, r.stderr                                     # exit-0 discipline
    return r.stdout + r.stderr, "".join(p.read_text() for p in sorted((proj / "logs").glob("watcher_*.log")))


def im_calls(proj):
    p = proj / "stub_im_calls"
    return p.read_text().split("\0")[:-1] if p.exists() else []


def reports(proj):
    p = proj / "stub_sent"
    return p.read_text().splitlines() if p.exists() else []


def banners(proj):
    p = proj.parent / "banners.txt"
    return p.read_text() if p.exists() else ""


def runs(proj):
    p = proj / "stub_runs"
    return len(p.read_text().splitlines()) if p.exists() else 0


@bash
def test_a_queued_message_goes_to_imessage_once_and_is_reported_sent(proj):
    (proj / "stub_outbox").write_text(block(KEY_A, TEXT_A))
    out, log = _run(proj)
    assert im_calls(proj) == [TEXT_A]
    assert reports(proj) == [f"{KEY_A}|SENT"]
    assert banners(proj) == ""                                             # no banner when the iMessage went
    assert f"SENT by iMessage: {KEY_A}" in log and "===== gold watcher " in log and "exit 0" in log
    assert not (proj / "logs" / "watcher" / "outbox.txt").exists()        # spent


@bash
def test_two_messages_each_go_once_in_order_with_their_text_exact(proj):
    (proj / "stub_outbox").write_text(block(KEY_A, TEXT_A) + block(KEY_B, TEXT_B))
    _run(proj)
    assert im_calls(proj) == [TEXT_A, TEXT_B]                             # quotes, $, backticks, a blank line: as written
    assert reports(proj) == [f"{KEY_A}|SENT", f"{KEY_B}|SENT"]


@bash
@pytest.mark.parametrize("rc", ["2", "3", "4"])
def test_a_failed_imessage_becomes_a_watcher_banner_reported_fell_back(proj, rc):
    (proj / "stub_outbox").write_text(block(KEY_A, TEXT_A))
    (proj / "stub_im_rc").write_text(rc)
    out, log = _run(proj)
    assert im_calls(proj) == [TEXT_A]
    assert reports(proj) == [f"{KEY_A}|FELL BACK"]
    b = banners(proj)
    assert b.count("display notification") == 1 and 'subtitle "WATCHER"' in b and "GOLD SETUP FORMING" in b
    assert f"FELL BACK: {KEY_A}: the iMessage failed (imessage exit {rc}" in log
    assert TEXT_A in log                                                   # the banner's click opens the day log
    ledger = rows(proj / "notification_log.csv")
    assert [r["category"] for r in ledger] == ["WATCHER"]


@bash
def test_a_stale_outbox_is_deleted_before_the_run_and_never_sent(proj):
    (proj / "logs" / "watcher").mkdir(parents=True)
    (proj / "logs" / "watcher" / "outbox.txt").write_text(block(KEY_A, TEXT_A))
    _run(proj)                                                             # this run queues nothing
    assert runs(proj) == 1
    assert not (proj / "stub_saw_outbox").exists()
    assert im_calls(proj) == [] and reports(proj) == [] and banners(proj) == ""


@bash
def test_nothing_queued_sends_nothing(proj):
    out, log = _run(proj)
    assert runs(proj) == 1 and im_calls(proj) == [] and reports(proj) == [] and banners(proj) == ""
    assert "gold watcher run: stub" in log


@bash
def test_not_due_runs_nothing_sends_nothing_and_writes_no_log(proj):
    (proj / "stub_due_rc").write_text("10")
    (proj / "logs" / "watcher").mkdir(parents=True)
    (proj / "logs" / "watcher" / "outbox.txt").write_text(block(KEY_A, TEXT_A))
    out, log = _run(proj)
    assert runs(proj) == 0 and im_calls(proj) == [] and log == ""


@bash
def test_a_broken_due_check_runs_anyway(proj):
    (proj / "stub_due_rc").write_text("1")
    out, log = _run(proj)
    assert runs(proj) == 1 and "due check failed (exit 1); running anyway" in log


@bash
@pytest.mark.parametrize("rc", ["4", "5"])
def test_what_a_failed_run_queued_is_still_sent(proj, rc):
    """The outbox only ever holds what this run queued (it was deleted first), so a run that went wrong after
    queueing still sends: otherwise the queued message would never go."""
    (proj / "stub_outbox").write_text(block(KEY_A, TEXT_A))
    (proj / "stub_run_rc").write_text(rc)
    out, log = _run(proj)
    assert im_calls(proj) == [TEXT_A] and reports(proj) == [f"{KEY_A}|SENT"] and f"exit {rc}" in log


@bash
@pytest.mark.parametrize("where", [("-b", "other"), ("--detach",)])
def test_off_main_it_does_not_run_or_send_and_says_so_once(proj, where):
    (proj / "stub_outbox").write_text(block(KEY_A, TEXT_A))
    _git(proj, "checkout", "-q", *where)
    _run(proj)
    out, log = _run(proj)
    assert runs(proj) == 0 and im_calls(proj) == []
    assert log.count("gold watcher not run: the live checkout is not on main") == 1


@bash
def test_it_waits_for_the_network_and_otherwise_leaves_the_run(proj):
    (proj / "scripts" / "briefing_catchup.py").write_text("import sys\nprint('network: stub')\nsys.exit(1)\n")
    out, log = _run(proj, INTEL_NET_WAIT="1")
    assert runs(proj) == 0 and "will try again at the next slot" in log


@bash
def test_a_report_that_fails_is_logged(proj):
    (proj / "stub_outbox").write_text(block(KEY_A, TEXT_A))
    (proj / "stub_sent_rc").write_text("6")
    out, log = _run(proj)
    assert f"REPORT FAILED for {KEY_A} (SENT)" in log


@bash
def test_the_recipient_comes_from_env_and_never_reaches_the_log_or_the_output(proj):
    (proj / ".env").write_text(f"IMESSAGE_TO={SECRET}\n")
    (proj / "stub_outbox").write_text(block(KEY_A, TEXT_A) + block(KEY_B, TEXT_B))
    (proj / "stub_im_rc").write_text("3")
    (proj / "stub_im_leak").write_text("")                                # a sender that (wrongly) names it
    out, log = _run(proj, env_file=True)
    assert (proj / "stub_im_to").read_text().count("had a recipient") == 2  # .env reached imessage.sh
    assert reports(proj) == [f"{KEY_A}|FELL BACK", f"{KEY_B}|FELL BACK"]
    assert "its reason was withheld: it named the recipient" in log
    digits = SECRET.lstrip("+")
    for text in (out, log, banners(proj), (proj / "notification_log.csv").read_text()):
        assert digits not in text


# ── the real imessage.sh, with a fake osascript ─────────────────────────────

@pytest.fixture
def real_im(proj):
    shutil.copy(os.path.join(ROOT, "scripts", "imessage.sh"), proj / "scripts" / "imessage.sh")
    return proj


@bash
def test_through_the_real_imessage_script_a_message_is_sent_once(real_im):
    (real_im / "stub_outbox").write_text(block(KEY_A, TEXT_A))
    out, log = _run(real_im, IMESSAGE_TO=SECRET)
    argv = (real_im.parent / "osa_imessage").read_text().split("\0")[:-1]
    assert argv.count("on run argv") == 1 and argv[-2:] == [TEXT_A, SECRET]   # the text and recipient as arguments
    assert reports(real_im) == [f"{KEY_A}|SENT"] and banners(real_im) == ""
    assert SECRET.lstrip("+") not in log + out


@bash
def test_through_the_real_imessage_script_a_failure_falls_back(real_im):
    (real_im / "stub_outbox").write_text(block(KEY_A, TEXT_A))
    (real_im.parent / "osa_rc").write_text("1")
    out, log = _run(real_im, IMESSAGE_TO=SECRET)
    assert reports(real_im) == [f"{KEY_A}|FELL BACK"]
    assert 'subtitle "WATCHER"' in banners(real_im)
    assert "imessage exit 3: iMessage not sent: osascript failed" in log
    assert SECRET.lstrip("+") not in log + out + banners(real_im)


@bash
def test_without_a_recipient_nothing_is_sent_by_imessage_and_the_banner_shows(real_im):
    (real_im / "stub_outbox").write_text(block(KEY_A, TEXT_A))
    out, log = _run(real_im)
    assert not (real_im.parent / "osa_imessage").exists()
    assert reports(real_im) == [f"{KEY_A}|FELL BACK"] and "imessage exit 2" in log


def _code_words(path):
    """The names, imports and string values of a Python file, without its comments and docstrings."""
    import ast
    tree = ast.parse(open(path, encoding="utf-8").read())
    docs = {id(n.value) for n in ast.walk(tree) if isinstance(n, ast.Expr) and isinstance(n.value, ast.Constant)}
    out = []
    for n in ast.walk(tree):
        if isinstance(n, ast.Name):
            out.append(n.id)
        elif isinstance(n, (ast.FunctionDef, ast.ClassDef)):
            out.append(n.name)
        elif isinstance(n, ast.Attribute):
            out.append(n.attr)
        elif isinstance(n, (ast.Import, ast.ImportFrom)):
            out += [a.name for a in n.names] + ([n.module] if isinstance(n, ast.ImportFrom) and n.module else [])
        elif isinstance(n, ast.Constant) and isinstance(n.value, str) and id(n) not in docs:
            out.append(n.value)
    return "\n".join(out)


def test_only_the_wrapper_sends_python_never_does():
    for rel in ("gold_watcher.py", os.path.join("scripts", "run_gold_watcher.py")):
        words = _code_words(os.path.join(ROOT, rel))
        assert "run_once" in words or "main" in words                     # the scan reads code at all
        assert not re.search(r"notify|imessage|osascript|terminal-notifier|subprocess|\bsystem\b|popen", words), rel


# ══ the command line ══════════════════════════════════════════════════════════

def _cli(*args, now, python=sys.executable):
    return subprocess.run([python, os.path.join(ROOT, "scripts", "run_gold_watcher.py"), *args], capture_output=True,
                          text=True, env={"HOME": os.getcwd(), "PATH": "/usr/bin:/bin", "INTEL_NOW": now.isoformat(),
                                          "INTEL_LAUNCHD_DISABLED": "", "PYTHONDONTWRITEBYTECODE": "1"})


def check_row(last_order_time, source=W.PRACTICE):
    ledger_io.append_row(W.FILES[source]["checks"], W.CHECK_FIELDS,
                         {"rule_id": "GOLD_PULLBACK_TREND_v1", "written_at": W.ts(last_order_time),
                          "first_candle": "2026-10-01T00:00:00Z", "last_order_time": W.ts(last_order_time),
                          "last_candle_close": W.ts(last_order_time), "rule_sha": W.RULE_SHA})


FRI_CLOSE = pt(2026, 12, 18, 14)                            # Fri 18 Dec 2026 2:00 PM PT: gold closes for the weekend
SAT = pt(2026, 12, 19, 10)


def test_last_close_before_finds_the_weekend_and_the_daily_break():
    assert W.last_close_before(SAT) == FRI_CLOSE.astimezone(UTC)
    assert W.last_close_before(pt(2026, 12, 17, 14, 5)) == pt(2026, 12, 17, 14).astimezone(UTC)   # the daily break
    assert W.last_close_before(pt(2026, 12, 17, 9, 20)) == pt(2026, 12, 16, 14).astimezone(UTC)   # open: yesterday's
    assert W.last_close_before(pt(2026, 12, 17, 14)) == pt(2026, 12, 17, 14).astimezone(UTC)      # at the close itself
    xmas = pt(2026, 12, 25, 10)                                                                    # Christmas, a Friday
    assert W.last_close_before(xmas) == pt(2026, 12, 24, 14).astimezone(UTC)


def test_due_while_gold_is_open():
    r = _cli("due", now=pt(2026, 12, 17, 9, 20))
    assert (r.returncode, r.stdout) == (0, "due: gold is open\n"), r.stderr


def test_due_after_the_close_until_the_last_candle_is_checked():
    r = _cli("due", now=SAT)                                                # never checked
    assert r.returncode == 0 and "not checked yet" in r.stdout, r.stderr
    check_row(FRI_CLOSE - timedelta(hours=4))                               # checked up to the 4-hour candle before
    assert _cli("due", now=SAT).returncode == 0
    check_row(FRI_CLOSE)                                                    # checked up to the close
    r = _cli("due", now=SAT)
    assert (r.returncode, r.stdout) == (10, "not due: gold is closed and its candles up to the close are checked\n")


def test_the_graded_files_count_for_due_too():
    check_row(FRI_CLOSE, source=W.RECORD)
    assert _cli("due", now=SAT).returncode == 10


def test_due_in_the_daily_break_until_the_close_is_checked():
    brk = pt(2026, 12, 17, 14, 16)
    assert not market_basics.gold_open(brk)
    check_row(pt(2026, 12, 17, 10))
    assert _cli("due", now=brk).returncode == 0
    check_row(pt(2026, 12, 17, 14))
    assert _cli("due", now=brk).returncode == 10
    assert _cli("due", now=pt(2026, 12, 17, 15, 1)).returncode == 0         # open again at 3:00 PM PT


def test_held_messages_make_a_closed_market_due_after_the_quiet_hours():
    check_row(FRI_CLOSE)
    ledger_io.append_row(W.MESSAGES_FILE, W.MESSAGE_FIELDS, {
        "key": "2026-12-18T18:00Z long WON", "stage": "WON", "due_t": W.ts(pt(2026, 12, 19, 4)), "status": W.HELD,
        "written_at": W.ts(pt(2026, 12, 18, 22)), "text": "GOLD WON\n" + W.NOT_PROVEN})
    assert _cli("due", now=pt(2026, 12, 19, 3, 46)).returncode == 10         # still quiet hours
    r = _cli("due", now=pt(2026, 12, 19, 4, 1))
    assert (r.returncode, r.stdout) == (0, "due: messages held for the quiet hours are due\n")
    ledger_io.append_row(W.MESSAGES_FILE, W.MESSAGE_FIELDS, {
        "key": "OVERNIGHT x", "stage": W.OVERNIGHT, "due_t": W.ts(pt(2026, 12, 19, 4, 1)), "status": W.QUEUED,
        "written_at": W.ts(pt(2026, 12, 19, 4, 1)), "text": "GOLD OVERNIGHT"})
    assert _cli("due", now=pt(2026, 12, 19, 4, 16)).returncode == 10         # carried: nothing left


def test_a_damaged_checks_file_breaks_the_due_check_so_the_wrapper_runs_anyway():
    with open(W.FILES[W.PRACTICE]["checks"], "w") as f:
        f.write("not,the,header\n")
    assert _cli("due", now=SAT).returncode not in (0, 10)


def test_sent_records_the_wrappers_report_once():
    ledger_io.append_row(W.MESSAGES_FILE, W.MESSAGE_FIELDS, {"key": KEY_A, "stage": "SETUP FORMING", "due_t": "x",
                                                             "status": W.QUEUED, "written_at": "x", "text": TEXT_A})
    r = _cli("sent", KEY_A, "FELL BACK", now=SAT)
    assert (r.returncode, r.stdout) == (0, "recorded: FELL BACK\n"), r.stderr
    assert [(x["status"], x["written_at"]) for x in rows(W.MESSAGES_FILE)] == [(W.QUEUED, "x"), (W.FELL_BACK, W.ts(SAT))]
    r = _cli("sent", KEY_A, "SENT", now=SAT)
    assert r.returncode == 6 and "already reported" in r.stdout
    assert _cli("sent", "no such key", "SENT", now=SAT).returncode == 6
    assert _cli("sent", KEY_A, "MAYBE", now=SAT).returncode == 6
    assert len(rows(W.MESSAGES_FILE)) == 2


def test_report_prints_the_page():
    assert "has not written its page here yet" in _cli("report", now=SAT).stdout
    W.write_page("GOLD WATCHER: where we are\nthe page\n")
    assert _cli("report", now=SAT).stdout == "GOLD WATCHER: where we are\nthe page\n"


@bash
def test_the_heartbeat_needs_neither_pandas_nor_requests():
    """The heartbeat may run under the system Python, which has neither."""
    r = _cli("heartbeat", now=pt(2026, 12, 20, 12, 30), python="/usr/bin/python3")
    assert r.stdout == "gold watcher: not installed; the graded record starts Mon 04 Jan 2027 2:00 PM PT\n", r.stderr


def test_a_heartbeat_check_that_cannot_run_says_so(monkeypatch):
    sys.path.insert(0, os.path.join(ROOT, "scripts"))
    import run_gold_watcher
    monkeypatch.setattr(W, "heartbeat_lines", lambda *a, **k: 1 / 0)
    assert run_gold_watcher.heartbeat() == ["gold watcher: WATCHER CHECK UNAVAILABLE (division by zero)"]


def test_the_heartbeat_is_in_the_sunday_report_and_its_failure_needs_attention():
    with open(os.path.join(ROOT, "scripts", "weekly_heartbeat.sh")) as f:
        body = f.read()
    assert "lines.extend(run_gold_watcher.heartbeat())" in body
    assert "WATCHER CHECK UNAVAILABLE" in re.search(r"^ATTN='([^']*)'", body, re.M).group(1)


# ══ one run, in process, from the test's own working folder ═══════════════════

def _project_files():
    """Every file in the project and its size and time (the conftest guard's view, here per test)."""
    out = {}
    for dirpath, dirnames, filenames in os.walk(ROOT):
        dirnames[:] = [d for d in dirnames if d not in ("venv", "__pycache__", ".pytest_cache", ".git")]
        for n in filenames:
            p = os.path.join(dirpath, n)
            st = os.stat(p)
            out[p] = (st.st_size, st.st_mtime_ns)
    return out


def _played(bars, times, **kw):
    """run_once at each time on the candles finished by then. Returns (exit codes, printed lines)."""
    sess = [session_day(t) for t in bars["D"]["t"]]
    codes, said = [], []
    for now in times:
        win = window_at(bars, sess, now)
        codes.append(W.run_once(now, fetch=lambda: win, out=said.append, **kw))
    return codes, said


def _expected(now):
    return W.RAN if market_basics.gold_open(now) else W.RAN_CLOSED


def test_a_run_writes_only_in_its_working_folder():
    bars, tt = jan_bars(lambda x: above(x, 2) + [touch(x), to_stop(x)])
    write_book(".", line(JAN))
    before = _project_files()
    times = [tt[1] + Q + MIN, tt[-1] + Q + MIN]
    codes, said = _played(bars, times)
    assert codes == [_expected(t) for t in times], said
    assert _project_files() == before                                       # nothing outside the working folder
    here = {os.path.relpath(os.path.join(d, n)) for d, _, ns in os.walk(".") for n in ns if not n.startswith(".")}
    assert here == {"trend_record.csv", "pullback_orders.csv", "pullback_trades.csv", "pullback_checks.csv",
                    "watcher_messages.csv", W.PAGE, W.OUTBOX, W.LAST_RUN}


def test_a_run_queues_once_writes_the_outbox_and_a_second_run_sends_nothing_again():
    bars, tt = jan_bars(lambda x: above(x, 2) + [touch(x), to_stop(x)])
    write_book(".", line(JAN))
    _played(bars, [tt[1] + Q + MIN])                                        # the watcher's first run: history only
    assert open(W.OUTBOX).read() == ""
    _played(bars, [tt[-1] + Q + MIN])                                       # Thu 11:01 PM PT: quiet hours
    assert open(W.OUTBOX).read() == ""
    assert [r["status"] for r in rows(W.MESSAGES_FILE)] == [W.HELD]
    morning = pt(2027, 1, 29, 4, 1)
    _played(bars, [morning])
    box = open(W.OUTBOX).read()
    assert box.startswith(f"{W.BLOCK} OVERNIGHT 2027-01-29T12:01:00Z\nGOLD OVERNIGHT — 1 message held during quiet hours")
    assert "1) GOLD FILLED, then STOPPED — buy side (trend up)" in box
    assert box.count(W.BLOCK) == 1 and box.endswith(W.NOT_PROVEN + "\n")
    _played(bars, [morning + 15 * MIN])
    assert open(W.OUTBOX).read() == ""                                      # nothing new: an empty outbox
    assert [r["status"] for r in rows(W.MESSAGES_FILE)] == [W.HELD, W.QUEUED]
    page = open(W.PAGE).read()
    assert "Queued but never reported sent: 1" in page                      # the wrapper never reported here
    plain(page)


def test_the_exit_codes_and_the_last_run_stamp():
    bars, tt = jan_bars(lambda x: above(x, 2))
    write_book(".", line(JAN))
    now = after(tt)
    said = []
    assert W.run_once(now, fetch=lambda: bars, out=said.append) == _expected(now)
    assert W.last_run() == (now, W.COMPLETE_WORD)
    assert said[0].startswith(f"gold watcher run {W.to_display(now)}: complete")
    for line_ in said:
        plain(line_)


@pytest.mark.parametrize("closed", [False, True])
def test_ran_with_gold_open_is_0_and_closed_is_3(monkeypatch, closed):
    bars, tt = jan_bars(lambda x: above(x, 2))
    write_book(".", line(JAN))
    monkeypatch.setattr(market_basics, "gold_open", lambda t: not closed)
    assert W.run_once(after(tt), fetch=lambda: bars, out=lambda s: None) == (W.RAN_CLOSED if closed else W.RAN)


def test_no_candles_is_incomplete_and_the_page_says_why():
    write_book(".", line(JAN))
    now = datetime(2027, 1, 20, 17, tzinfo=UTC)

    def none():
        raise W.NoBars("gold's 15-minute candles could not be read (the network is down)")
    said = []
    assert W.run_once(now, fetch=none, out=said.append) == W.INCOMPLETE
    page = open(W.PAGE).read()
    assert "THIS RUN DID NOT COMPLETE" in page and "the network is down" in page
    assert W.last_run()[1] == W.INCOMPLETE_WORD
    assert open(W.OUTBOX).read() == "" and any("network is down" in s for s in said)


def test_an_unexpected_error_still_writes_the_page_and_says_so(capsys):
    write_book(".", line(JAN))
    now = datetime(2027, 1, 20, 17, tzinfo=UTC)

    def broken():
        raise RuntimeError("something nobody expected")
    said = []
    assert W.run_once(now, fetch=broken, out=said.append) == W.CRASHED
    page = open(W.PAGE).read()
    assert "THIS RUN DID NOT COMPLETE" in page and "something nobody expected" in page
    assert W.last_run()[1] == W.CRASHED_WORD
    assert "Traceback" in capsys.readouterr().err                           # reality_run.py treats this as a failure
    assert not os.path.exists(W.OUTBOX)                                     # nothing to send


def test_a_crash_after_the_record_keeps_the_side_on_the_page(monkeypatch):
    bars, tt = jan_bars(lambda x: above(x, 2))
    write_book(".", line(JAN))
    monkeypatch.setattr(W, "outbox", lambda rows_, path=W.OUTBOX: 1 / 0)
    assert W.run_once(after(tt), fetch=lambda: bars, out=lambda s: None) == W.CRASHED
    page = open(W.PAGE).read()
    assert "ZeroDivisionError" in page and "Source: RECORD" in page


def test_a_practice_run_writes_the_practice_files():
    bars, tt = nov_bars(lambda x: above(x, 2) + [touch(x)])
    now = after(tt)
    assert W.run_once(now, fetch=lambda: bars, practice=practice_inputs, out=lambda s: None) == _expected(now)
    assert os.path.exists("practice_checks.csv") and not os.path.exists("pullback_checks.csv")


# ── the disagreement log: each disagreement once (Task 3 left it here) ───────

D1 = {"key": "2027-01-29T06:00Z long", "row": "END", "fields": {"exit_px": ("3700.0", "3700.5")},
      "why": "the candles now end this order differently; the written row stands"}
D2 = {"key": "2027-01-29T06:00Z long", "row": "order", "fields": {}, "why": "a written order is no longer found"}


def test_a_disagreement_is_logged_once_however_many_runs_find_it():
    now = datetime(2027, 2, 1, tzinfo=UTC)
    assert W.log_disagreements(now, [D1]) == 1
    assert W.log_disagreements(now + 15 * MIN, [D1]) == 0
    assert W.log_disagreements(now + 30 * MIN, [D1, D2]) == 1
    got = rows(W.DISAGREEMENTS_FILE)
    assert [(r["key"], r["row"], r["what"]) for r in got] == [
        ("2027-01-29T06:00Z long", "END", "exit_px 3700.0 to 3700.5"), ("2027-01-29T06:00Z long", "order", "")]
    assert got[0]["logged_at"] == W.ts(now)
    changed_again = dict(D1, fields={"exit_px": ("3700.0", "3701.0")})     # the candle revised a second way: new
    assert W.log_disagreements(now + 45 * MIN, [changed_again]) == 1


def test_no_disagreement_touches_no_file():
    assert W.log_disagreements(datetime(2027, 2, 1, tzinfo=UTC), []) == 0
    assert os.listdir(".") == []


def test_a_run_logs_the_runs_disagreements_once(monkeypatch):
    bars, tt = jan_bars(lambda x: above(x, 2))
    write_book(".", line(JAN))
    real = W.record_step

    def with_one(*a, **k):
        got = real(*a, **k)
        got["disagreements"] = [D1]
        return got
    monkeypatch.setattr(W, "record_step", with_one)
    for k in range(3):
        W.run_once(after(tt) + k * 15 * MIN, fetch=lambda: bars, out=lambda s: None)
    assert len(rows(W.DISAGREEMENTS_FILE)) == 1


# ══ the heartbeat lines ═══════════════════════════════════════════════════════

SUN = pt(2027, 1, 17, 12, 30)                               # a Sunday in the graded record


def healthy(now=SUN):
    write_book(".", line(JAN))
    W._stamp(W.last_close_before(now), W.COMPLETE_WORD)
    check_row(W.last_close_before(now), source=W.RECORD)


def message(key, status, when, text="GOLD X\n" + W.NOT_PROVEN):
    ledger_io.append_row(W.MESSAGES_FILE, W.MESSAGE_FIELDS, {"key": key, "stage": "X", "due_t": W.ts(when),
                                                             "status": status, "written_at": W.ts(when), "text": text})


def test_a_healthy_week_reads_healthy_and_plain():
    healthy()
    got = W.heartbeat_lines(SUN)
    assert got == [
        "gold watcher: last run Fri 15 Jan 2027 2:00 PM PT, complete",
        "gold watcher: last 7 days 0 orders, 0 trades, 0 written late, 0 missed stretches; in all 0 orders, 0 trades, "
        "0 written late, 0 missed stretches",
        "gold watcher: disagreements with revised candles 0 in the last 7 days, 0 in all (the written rows stand)",
        "gold watcher messages, last 7 days: sent by iMessage 0, FELL BACK to a Mac banner 0, muted 0, never reported sent 0",
        f"gold watcher: the frozen rule's file matches its pinned fingerprint {W.RULE_SHA[:12]}"]
    for ln in got:
        plain(ln)
    assert not any("SHORTFALL" in ln for ln in got)


def test_fell_back_and_never_reported_are_counted_and_need_attention():
    healthy()
    t = SUN - timedelta(days=2)
    message("a", W.QUEUED, t), message("a", W.SENT, t + MIN)
    message("b", W.QUEUED, t), message("b", W.FELL_BACK, t + MIN)
    message("c", W.QUEUED, t)                                               # the wrapper never reported it
    message("d", W.QUEUED, SUN - 10 * MIN)                                  # just queued: its report may be on the way
    message("e", W.QUEUED, SUN - timedelta(days=9)), message("e", W.FELL_BACK, SUN - timedelta(days=9))  # last week
    got = W.heartbeat_lines(SUN)
    assert ("gold watcher messages, last 7 days: sent by iMessage 1, FELL BACK to a Mac banner 1, muted 0, "
            "never reported sent 1") in got
    assert ("gold watcher: SHORTFALL — 1 message FELL BACK to a Mac banner this week: the iMessage failed (the reason "
            "is in the watcher's day logs)") in got
    assert ("gold watcher: SHORTFALL — 1 message queued this week but never reported sent (the sending step stopped "
            "before it reported)") in got
    for ln in got:
        plain(ln)


def test_a_watcher_that_never_ran_or_missed_the_close_needs_attention():
    write_book(".", line(JAN))
    got = W.heartbeat_lines(SUN)
    assert "gold watcher: SHORTFALL — installed, but it has never run" in got
    assert any(ln.startswith("gold watcher: SHORTFALL — the candles up to gold's close at Fri 15 Jan 2027 2:00 PM PT "
                             "were not checked (no candle has been checked yet)") for ln in got)


def test_a_changed_rule_file_needs_attention(monkeypatch):
    healthy()
    monkeypatch.setattr(W, "rule_hash", lambda path=None: "0" * 64)
    assert (f"gold watcher: SHORTFALL — the frozen rule's file has changed (fingerprint 000000000000, pinned "
            f"{W.RULE_SHA[:12]}), so nothing is written") in W.heartbeat_lines(SUN)


def test_the_weeks_record_counts_and_a_missed_stretch():
    bars, tt = jan_bars(lambda x: above(x, 2) + [touch(x), to_stop(x)])
    now = after(tt)
    here = now.astimezone(PT)
    sun = datetime(here.year, here.month, here.day, 12, 30, tzinfo=PT) + timedelta(days=(6 - here.weekday()) % 7 or 7)
    healthy(sun)
    s = W.run_record(now, fetch=lambda: bars)                                # the order row an hour after its time: LATE
    assert s["ok"] and s["written"]["orders"] == 1, s
    ledger_io.append_row(W.FILES[W.RECORD]["trades"], W.TRADE_FIELDS, {
        **dict.fromkeys(W.TRADE_FIELDS, ""), "rule_id": "GOLD_PULLBACK_TREND_v1", "key": "MISSED x", "row": W.MISSED,
        "written_at": W.ts(sun - timedelta(days=1))})
    got = W.heartbeat_lines(sun)
    assert got[1].startswith("gold watcher: last 7 days 1 orders, 1 trades, 1 written late, 1 missed stretches")
    assert any(ln.startswith("gold watcher: SHORTFALL — 1 missed stretch written this week") for ln in got)


def test_disagreements_are_counted_by_week():
    healthy()
    W.log_disagreements(SUN - timedelta(days=10), [D2])
    W.log_disagreements(SUN - timedelta(days=1), [D1])
    assert ("gold watcher: disagreements with revised candles 1 in the last 7 days, 2 in all (the written rows stand)"
            in W.heartbeat_lines(SUN))


def test_practice_is_labelled_and_not_installed_or_stopped_say_so():
    assert W.heartbeat_lines(pt(2026, 12, 20, 12, 30), installed=False) == [
        "gold watcher: not installed; the graded record starts Mon 04 Jan 2027 2:00 PM PT"]
    assert W.heartbeat_lines(SUN, installed=False) == [
        "gold watcher: SHORTFALL — not installed, so gold is not watched and no record is written"]
    assert W.heartbeat_lines(SUN, stopped=True) == [
        "gold watcher: stopped (launchd job disabled); gold is not watched and no record is written"]
    dec = pt(2026, 12, 20, 12, 30)
    W._stamp(W.last_close_before(dec), W.COMPLETE_WORD)
    check_row(W.last_close_before(dec))
    got = W.heartbeat_lines(dec)
    assert got[1].startswith("gold watcher (PRACTICE, not graded): last 7 days")
    assert not any("SHORTFALL" in ln for ln in got)


# ══ the schedule, install and the wiring ══════════════════════════════════════

def test_the_schedule_starts_the_wrapper_every_15_minutes():
    with open(os.path.join(ROOT, "scripts", "launchd", f"{LABEL}.plist"), "rb") as f:
        p = plistlib.load(f)
    live = "/Users/quis/Intelligence Framework/"
    assert p["Label"] == LABEL
    assert p["ProgramArguments"] == ["/bin/bash", live + "scripts/scheduled_gold_watcher.sh"]
    assert os.path.exists(os.path.join(ROOT, p["ProgramArguments"][1][len(live):]))
    assert p["StartCalendarInterval"] == [{"Minute": m} for m in (1, 16, 31, 46)]
    assert p["EnvironmentVariables"] == {"TZ": "America/Los_Angeles"} and p["RunAtLoad"] is True
    assert p["StandardOutPath"] == live + "logs/launchd_gold_watcher.out"
    assert p["StandardErrorPath"] == live + "logs/launchd_gold_watcher.err"


def test_install_says_when_it_runs_and_uninstall_removes_it():
    with open(os.path.join(ROOT, "scripts", "launchd", "install.sh")) as f:
        assert "the gold watcher checks every 15 minutes" in f.read()
    with open(os.path.join(ROOT, "scripts", "launchd", "uninstall.sh")) as f:
        assert LABEL in f.read()


def test_the_watchers_files_are_gitignored_backed_up_and_inventoried():
    sys.path.insert(0, os.path.join(ROOT, "scripts"))
    import artifact_freshness as af
    import backup_ledgers
    files = set(W.FILES[W.RECORD].values()) | set(W.FILES[W.PRACTICE].values()) | {W.MESSAGES_FILE, W.DISAGREEMENTS_FILE}
    assert len(files) == 8
    with open(os.path.join(ROOT, ".gitignore")) as f:
        ignored = set(f.read().split())
    assert files <= ignored
    assert files <= set(backup_ledgers.EVIDENCE)
    assert files <= {rel for rel, _ in af.READ_SIDE_NO_CADENCE}
    with open(os.path.join(ROOT, "AGENTS.md")) as f:
        agents = f.read()
    for name in files:
        assert f"`{name}`" in agents, name
    assert "launchd runs seven jobs" in agents and "`gold-watcher` — `scripts/scheduled_gold_watcher.sh`" in agents
