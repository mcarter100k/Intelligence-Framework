"""
test_artifact_freshness.py — the artifact cadence check (pinned).

Silence must never mean "fine": every artifact with a live writer has an
expected cadence, and anything past it renders a STALE line that the weekly
heartbeat turns into NEEDS ATTENTION. The cadence table itself is pinned —
changing an expected cadence is a reviewed decision, not a drive-by edit.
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
        # Old -> new 2026-12-10 (owner ruling: gold only): every other
        # cadence was removed with the files it watched.
        ("desk_reports.csv", 120),
        # Old -> new 2026-12-14 (information_desks_plan.md, detail 8): the
        # desks' ledger has a live weekday writer, so it gets a cadence
        # (rule 8). 120h: Thursday 3:35 AM to Monday 2:00 PM PT across a
        # Friday closure is 106h.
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
    lines = af.check(now=now, proj=proj)
    assert len(lines) == len(af.CADENCES)
    by_name = {ln.split(": ", 1)[1].split(" — ")[0]: ln for ln in lines}
    assert by_name["calendar.csv"].startswith("fresh:")


def test_a_calendar_past_its_cadence_is_stale(tmp_path):
    """The calendar job's output going stale is the alarm this check exists
    for: 200h > 192h."""
    now = time.time()
    _touch(os.path.join(str(tmp_path), "calendar.csv"), 200, now)
    line = [ln for ln in af.check(now=now, proj=str(tmp_path)) if "calendar" in ln][0]
    assert line.startswith("STALE:") and "expected within 192h" in line, line


def test_missing_artifact_is_stale(tmp_path):
    lines = af.check(now=time.time(), proj=str(tmp_path))
    assert lines and all(ln.startswith("STALE:") and "MISSING" in ln for ln in lines)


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


def test_n7_a_crashing_check_fails_the_run(monkeypatch, capsys):
    """It used to print nothing, which the wrapper read as healthy."""
    def boom(*a, **k):
        raise RuntimeError("disk gone")
    monkeypatch.setattr(af, "check", boom)
    assert af.main(["x", "check"]) == 0
    out = capsys.readouterr().out
    assert out.startswith("STALE: artifact_freshness — the check itself failed (RuntimeError: disk gone)")
