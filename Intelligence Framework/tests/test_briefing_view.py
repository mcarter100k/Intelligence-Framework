"""
test_briefing_view.py
─────────────────────
Pins scripts/briefing_view.py (docs/specs/configuration_detector_spec.md
§14.4, owner ruling W2): the latest gold BRIEFING readable on demand, with
when it last ran on the first line, so a stale date is the "it didn't run"
signal. Unit tests on hand-made day logs; wrapper tests through the real
scheduled_briefing.sh.
"""
import os
import sys
from datetime import datetime, timezone

from _paths import ROOT
sys.path.insert(0, os.path.join(ROOT, "scripts"))
import briefing_view as bv  # noqa: E402


def _block(logs, day, hhmmss, rc, body, zone="PST"):
    p = logs / f"briefing_{day}.log"
    with open(p, "a") as f:
        f.write(f"===== briefing {day} {hhmmss} {zone} =====\n{body}\nexit {rc}\n\n")


def _logs(tmp_path):
    d = tmp_path / "logs"
    d.mkdir()
    return d


def test_last_sent_and_last_try_differ_after_failures(tmp_path):
    logs = _logs(tmp_path)
    _block(logs, "2026-11-24", "03:45:18", 0, "GOLD BRIEFING — Tue\nPrice: $3,634.47")
    _block(logs, "2026-11-25", "03:59:10", 2, "BRIEFING FAILED: no D bars for gold (connection failed)")
    text = bv.render(str(logs))
    lines = text.splitlines()
    assert lines[0] == "LAST BRIEFING SENT: Tue 24 Nov 2026 3:45 AM PT"
    assert lines[1] == ("LAST TRY: Wed 25 Nov 2026 3:59 AM PT, FAILED (exit 2): "
                        "BRIEFING FAILED: no D bars for gold (connection failed)")
    assert lines[2].startswith("If the date of the last BRIEFING sent is not today")
    assert lines[5:] == ["GOLD BRIEFING — Tue", "Price: $3,634.47"]


def test_market_closed_is_a_try_not_a_failure(tmp_path):
    logs = _logs(tmp_path)
    _block(logs, "2026-11-27", "03:55:42", 0, "GOLD BRIEFING — Fri")
    _block(logs, "2026-11-28", "03:49:00", 3, "gold market closed")
    lines = bv.render(str(logs)).splitlines()
    assert lines[0] == "LAST BRIEFING SENT: Fri 27 Nov 2026 3:55 AM PT"
    assert lines[1] == "LAST TRY: Sat 28 Nov 2026 3:49 AM PT, market closed, no BRIEFING due"


def test_nothing_recorded(tmp_path):
    lines = bv.render(str(_logs(tmp_path))).splitlines()
    assert lines[:2] == ["LAST BRIEFING SENT: none recorded", "LAST TRY: none recorded"]
    assert lines[-1] == bv.RULE


def test_a_block_without_an_exit_line_is_a_failed_try(tmp_path):
    logs = _logs(tmp_path)
    _block(logs, "2026-11-24", "03:45:18", 0, "GOLD BRIEFING — Tue")
    with open(logs / "briefing_2026-11-30.log", "a") as f:
        f.write("===== briefing 2026-11-30 03:46:00 PST =====\nhalf a run\n")
    lines = bv.render(str(logs)).splitlines()
    assert lines[1] == "LAST TRY: Mon 30 Nov 2026 3:46 AM PT, FAILED (no exit recorded): half a run"
    assert lines[0] == "LAST BRIEFING SENT: Tue 24 Nov 2026 3:45 AM PT"


def test_est_header_is_converted(tmp_path):
    logs = _logs(tmp_path)
    _block(logs, "2026-11-30", "06:45:30", 0, "GOLD BRIEFING — Mon", zone="EST")
    assert bv.render(str(logs)).splitlines()[0] == "LAST BRIEFING SENT: Mon 30 Nov 2026 3:45 AM PT"


def test_lines_after_the_exit_are_not_part_of_the_block(tmp_path):
    logs = _logs(tmp_path)
    _block(logs, "2026-11-24", "03:45:18", 0, "GOLD BRIEFING — Tue")
    with open(logs / "briefing_2026-11-24.log", "a") as f:
        f.write("SENT WHILE MUTED (exempt category) BRIEFING\n")
    assert "SENT WHILE MUTED" not in bv.render(str(logs))


def test_the_newest_sent_wins_across_files(tmp_path):
    logs = _logs(tmp_path)
    _block(logs, "2026-11-23", "03:52:18", 0, "GOLD BRIEFING — Mon")
    _block(logs, "2026-11-24", "03:45:18", 0, "GOLD BRIEFING — Tue")
    text = bv.render(str(logs))
    assert "GOLD BRIEFING — Tue" in text and "GOLD BRIEFING — Mon" not in text


def test_on_demand_says_how_long_ago(tmp_path):
    logs = _logs(tmp_path)
    _block(logs, "2026-11-24", "03:45:18", 0, "GOLD BRIEFING — Tue")
    now = datetime(2026, 11, 30, 11, 0, tzinfo=timezone.utc)      # Mon 3:00 AM PT
    lines = bv.render(str(logs), now=now).splitlines()
    assert lines[0] == "LAST BRIEFING SENT: Tue 24 Nov 2026 3:45 AM PT (5 days 23 h ago)"
    now2 = datetime(2026, 11, 24, 12, 50, tzinfo=timezone.utc)    # 1 h 4 min later
    assert bv.render(str(logs), now=now2).splitlines()[0].endswith("(1 h 4 min ago)")


def test_write_is_absolute_and_atomic(tmp_path):
    logs = _logs(tmp_path)
    _block(logs, "2026-11-24", "03:45:18", 0, "GOLD BRIEFING — Tue")
    out = tmp_path / "latest_briefing.log"
    bv.write(str(logs), str(out))
    text = out.read_text()
    assert text.startswith("LAST BRIEFING SENT: Tue 24 Nov 2026 3:45 AM PT\n")
    assert " ago" not in text and not (tmp_path / "latest_briefing.log.tmp").exists()


def test_unknown_zone_is_loud(tmp_path):
    logs = _logs(tmp_path)
    _block(logs, "2026-11-24", "03:45:18", 0, "x", zone="XYZ")
    try:
        bv.render(str(logs))
    except ValueError as e:
        assert "unknown zone" in str(e)
    else:
        raise AssertionError("an unknown zone must not be read silently")


# ── through the real wrapper ────────────────────────────────────────────────

def test_the_wrapper_regenerates_the_view_after_a_sent_run(tmp_path):
    from test_gold_briefing import _brun, _stub
    from test_wrapper_behavior import _project
    proj = _project(tmp_path)
    _stub(proj, 0, "GOLD BRIEFING — Mon 30 Nov 2026 3:46 AM PT\nPrice: $3,550.22",
          "Gold $3,550.22 at 3:45 AM PT · above none")
    _brun(tmp_path, proj)
    view = (proj / "logs" / "latest_briefing.log").read_text().splitlines()
    assert view[0] == "LAST BRIEFING SENT: Mon 30 Nov 2026 3:46 AM PT", view
    assert view[1] == "LAST TRY: Mon 30 Nov 2026 3:46 AM PT, sent"
    assert "Price: $3,550.22" in view


def test_a_failed_run_keeps_the_last_sent_text_and_shows_the_failure(tmp_path):
    from test_gold_briefing import _brun, _stub
    from test_wrapper_behavior import _project
    proj = _project(tmp_path)
    _block(proj / "logs", "2026-11-27", "03:55:42", 0, "GOLD BRIEFING — Fri 27 Nov\nPrice: $3,600.00")
    _stub(proj, 2, "BRIEFING FAILED: no D bars for gold (connection failed)")
    _brun(tmp_path, proj)
    view = (proj / "logs" / "latest_briefing.log").read_text()
    assert view.startswith("LAST BRIEFING SENT: Fri 27 Nov 2026 3:55 AM PT\n"), view
    assert "LAST TRY: Mon 30 Nov 2026 3:46 AM PT, FAILED (exit 2): BRIEFING FAILED" in view
    assert "Price: $3,600.00" in view


def test_a_view_failure_never_breaks_the_run(tmp_path):
    from test_gold_briefing import _brun, _stub
    from test_wrapper_behavior import _project, _notes, _log
    proj = _project(tmp_path)
    (proj / "scripts" / "briefing_view.py").write_text("raise SystemExit(1)\n")
    _stub(proj, 0, "GOLD BRIEFING — text", "Gold $3,550.22 at 3:45 AM PT · above none")
    _brun(tmp_path, proj)
    assert "Gold $3,550.22" in _notes(tmp_path)
    assert "latest view not written" in _log(proj, "briefing")
