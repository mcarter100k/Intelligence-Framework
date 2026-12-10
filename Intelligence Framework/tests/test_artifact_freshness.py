"""
test_artifact_freshness.py — regime_log_restore spec item 4a (pinned).

Silence must never mean "fine": every artifact with a live writer has an
expected cadence, and anything past it renders a STALE line that the weekly
heartbeat turns into NEEDS ATTENTION. The cadence table itself is pinned —
changing an expected cadence is a reviewed decision, not a drive-by edit.

2026-12-10: the GBP ledgers (regime, session context, shadow, trade signal),
their newest-row ageing, the stopped-writer handling and the N7 agreement
check left with the GBP framework (owner ruling, validation_log 2026-12-10).
"""
from _paths import ROOT
import os
import sys
import time

sys.path.insert(0, os.path.join(ROOT,
                                "scripts"))
import artifact_freshness as af


def test_cadence_table_pinned():
    assert af.CADENCES == [
        ("calendar.csv",  192),
        ("storylines.md", 216),
        # Old -> new 2026-12-10 (GBP removal): regime_classification_log.csv
        # (72h), session_context_log.csv (72h) and shadow_signal_log.csv
        # (504h) removed with their ledgers and writers.
    ]


def _touch(path, age_hours, now):
    """An artifact `age_hours` old, by mtime."""
    mtime = now - age_hours * 3600
    with open(path, "w") as f:
        f.write("x")
    os.utime(path, (mtime, mtime))


def test_fresh_and_stale_detection(tmp_path):
    now = time.time()
    proj = str(tmp_path)
    _touch(os.path.join(proj, "calendar.csv"),   50, now)    # fresh
    _touch(os.path.join(proj, "storylines.md"), 240, now)    # past due (> 216h)
    lines = af.check(now=now, proj=proj)
    assert len(lines) == len(af.CADENCES)
    by_name = {ln.split(": ", 1)[1].split(" — ")[0]: ln for ln in lines}
    assert by_name["calendar.csv"].startswith("fresh:")
    # Human-written: a DUE reminder, never a STALE failure (visible_failures_spec D5).
    assert by_name["storylines.md"].startswith("DUE:")


def test_a_calendar_past_its_cadence_is_stale(tmp_path):
    """The calendar job's output going stale is the alarm this check exists
    for: 200h > 192h."""
    now = time.time()
    _touch(os.path.join(str(tmp_path), "calendar.csv"), 200, now)
    line = [ln for ln in af.check(now=now, proj=str(tmp_path)) if "calendar" in ln][0]
    assert line.startswith("STALE:") and "expected within 192h" in line, line


def test_missing_artifact_is_stale(tmp_path):
    lines = af.check(now=time.time(), proj=str(tmp_path))
    machine = [ln for ln in lines if "storylines.md" not in ln]
    assert all(ln.startswith("STALE:") and "MISSING" in ln for ln in machine)
    human = [ln for ln in lines if "storylines.md" in ln]
    assert human and human[0].startswith("DUE:") and "MISSING" in human[0]


def test_check_never_raises_and_exits_zero(tmp_path):
    assert af.main(["af"]) == 0
    assert af.main(["af", "check"]) == 0
    assert af.main(["af", "bogus"]) == 0


def test_non_ledger_files_still_use_file_time(tmp_path):
    now = time.time()
    _touch(os.path.join(str(tmp_path), "calendar.csv"), 5, now)
    line = [ln for ln in af.check(now=now, proj=str(tmp_path))
            if "calendar" in ln][0]
    assert line.startswith("fresh:") and "file time" in line


def test_a_due_human_file_never_renders_stale(tmp_path):
    """D5: the wrapper fails a run on ^STALE: only."""
    now = time.time()
    _touch(os.path.join(str(tmp_path), "storylines.md"), 5000, now)
    lines = af.check(now=now, proj=str(tmp_path))
    story = [ln for ln in lines if "storylines.md" in ln][0]
    assert story.startswith("DUE:") and not story.startswith("STALE:")


def test_n7_a_crashing_check_fails_the_run(monkeypatch, capsys):
    """It used to print nothing, which the wrapper read as healthy."""
    def boom(*a, **k):
        raise RuntimeError("disk gone")
    monkeypatch.setattr(af, "check", boom)
    assert af.main(["x", "check"]) == 0
    out = capsys.readouterr().out
    assert out.startswith("STALE: artifact_freshness — the check itself failed (RuntimeError: disk gone)")
