"""
test_safe_writes.py — the verified ledger backups
(docs/specs/safe_ledger_writes_spec.md B4). Each defect here was reproduced
on main before the fix (validation_log, Phase 3).
"""
from _paths import ROOT
import hashlib
import importlib.util
import os

import pytest

from _paths import ROOT as _ROOT


# ── B4: verified daily backups ────────────────────────────────────────────────

def _backup_module():
    s = importlib.util.spec_from_file_location(
        "backup_ledgers", os.path.join(_ROOT, "scripts", "backup_ledgers.py"))
    m = importlib.util.module_from_spec(s)
    s.loader.exec_module(m)
    return m


def _evidence_project(tmp_path):
    proj = tmp_path / "proj"
    (proj / "logs").mkdir(parents=True)
    (proj / "notification_log.csv").write_text("log_id\nA\n")
    (proj / "release_actuals_log.csv").write_text("recorded_at\n2026-12-10T13:30:00Z\n")
    return proj


def test_a_backup_copies_and_verifies_every_present_file(tmp_path):
    bl = _backup_module()
    proj = _evidence_project(tmp_path)
    line = bl.backup(str(proj), stamp="2026-09-30T221500Z")
    day = proj / "backups" / "2026-09-30T221500Z"
    assert line == ("backup 2026-09-30T221500Z: 2 files, "
                    f"{sum((proj / f).stat().st_size for f in ('notification_log.csv', 'release_actuals_log.csv'))} "
                    "bytes, all sha256 verified -> backups/2026-09-30T221500Z")
    manifest = (day / "MANIFEST.txt").read_text().splitlines()
    for entry in manifest:
        parts = entry.split("\t")
        if parts[1] == "ABSENT":
            assert not (proj / parts[0]).exists()
            continue
        copy = day / parts[0].replace(os.sep, "__")
        assert hashlib.sha256(copy.read_bytes()).hexdigest() == parts[2]
        assert copy.read_bytes() == (proj / parts[0]).read_bytes()
    assert [e.split("\t")[0] for e in manifest] == bl.EVIDENCE


def test_an_absent_ledger_is_recorded_absent_not_skipped(tmp_path):
    bl = _backup_module()
    proj = _evidence_project(tmp_path)
    (proj / "release_actuals_log.csv").unlink()
    line = bl.backup(str(proj), stamp="2026-09-30T221500Z")
    assert line.startswith("backup 2026-09-30T221500Z: 1 files, ")
    manifest = (proj / "backups" / "2026-09-30T221500Z" / "MANIFEST.txt").read_text()
    assert "release_actuals_log.csv\tABSENT" in manifest.splitlines()


def test_the_gold_ledgers_are_the_evidence():
    """Owner ruling 2026-12-10, gold only (old list: the currency-pair ledgers,
    the trade journal and the job health state)."""
    assert _backup_module().EVIDENCE == ["notification_log.csv", "release_actuals_log.csv",
                                         "desk_reports.csv",   # added 2026-12-14 (information_desks_design.md)
                                         "trend_record.csv", "trend_results.csv",   # added 2026-12-17 (trend_record_spec.md)
                                         # added 2026-12-18 (gold_watcher_spec.md, GW-1 Task 7)
                                         "pullback_orders.csv", "pullback_trades.csv", "pullback_checks.csv",
                                         "practice_orders.csv", "practice_trades.csv", "practice_checks.csv",
                                         "watcher_messages.csv", "watcher_disagreements.csv"]


def test_every_run_gets_its_own_backup_and_none_is_ever_overwritten(tmp_path):
    """Review R1/R6: a daily slot keyed by UTC date let a late run take the
    next day's slot (leaving that day with no fresh backup), and a
    delete-then-rename could destroy a complete backup."""
    bl = _backup_module()
    proj = _evidence_project(tmp_path)
    bl.backup(str(proj), stamp="2026-10-01T003000Z")          # late-firing run
    (proj / "notification_log.csv").write_text("log_id\nA\nB\n")
    line = bl.backup(str(proj), stamp="2026-10-01T231500Z")   # next normal run
    assert line.startswith("backup 2026-10-01T231500Z:")
    assert (proj / "backups" / "2026-10-01T003000Z" / "notification_log.csv").read_text() == "log_id\nA\n"
    assert (proj / "backups" / "2026-10-01T231500Z" / "notification_log.csv").read_text() == "log_id\nA\nB\n"
    again = bl.backup(str(proj), stamp="2026-10-01T231500Z")   # same second: new folder
    assert again.startswith("backup 2026-10-01T231500Z-2:")
    assert (proj / "backups" / "2026-10-01T231500Z" / "notification_log.csv").read_text() == "log_id\nA\nB\n"


def test_a_failed_backup_leaves_no_folder_that_looks_complete(tmp_path, monkeypatch):
    bl = _backup_module()
    proj = _evidence_project(tmp_path)
    calls = {"n": 0}
    real = bl.shutil.copy2

    def flaky(src, dst):
        calls["n"] += 1
        if calls["n"] == 2:
            raise OSError("disk full (simulated)")
        return real(src, dst)
    monkeypatch.setattr(bl.shutil, "copy2", flaky)
    with pytest.raises(OSError):
        bl.backup(str(proj), stamp="2026-09-30T221500Z")
    assert not (proj / "backups" / "2026-09-30").exists()
    assert [p for p in os.listdir(proj / "backups") if not p.startswith(".")] == []


def test_backup_main_reports_failure_and_exits_zero(tmp_path, monkeypatch, capsys):
    bl = _backup_module()
    monkeypatch.setattr(bl, "backup", lambda *a, **k: (_ for _ in ()).throw(OSError("no space")))
    assert bl.main(["x"]) == 0
    assert capsys.readouterr().out.startswith("BACKUP FAILED: OSError: no space")


def test_a_corrupted_copy_fails_the_backup(tmp_path, monkeypatch):
    """The hash check must actually reject a bad copy; without this test the
    verification step could be deleted and every other backup test pass."""
    bl = _backup_module()
    proj = _evidence_project(tmp_path)
    real = bl.shutil.copy2

    def corrupting(src, dst):
        real(src, dst)
        with open(dst, "ab") as f:
            f.write(b"CORRUPTED")
    monkeypatch.setattr(bl.shutil, "copy2", corrupting)
    with pytest.raises(RuntimeError, match="hash mismatch"):
        bl.backup(str(proj), stamp="2026-09-30T221500Z")
    assert not (proj / "backups" / "2026-09-30").exists()


