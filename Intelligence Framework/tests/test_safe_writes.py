"""
test_safe_writes.py — the verified ledger backups
(docs/specs/safe_ledger_writes_spec.md B4). Each defect here was reproduced
on main before the fix (validation_log, Phase 3).

2026-12-10: the race tests of the GBP graders and loggers (B1, B3, R4) and
of the health state (B5, R3) were removed with those writers (GBP removal,
validation_log). scripts/backup_ledgers.py stays pending the owner's ruling.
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
    (proj / "regime_classification_log.csv").write_text("log_id\nA\n")
    (proj / "shadow_signal_log.csv").write_text("timestamp\n2026-09-01T00:00:00Z\n")
    (proj / "logs" / "health_state.json").write_text('{"jobs": {}}')
    return proj


def test_a_backup_copies_and_verifies_every_present_file(tmp_path):
    bl = _backup_module()
    proj = _evidence_project(tmp_path)
    line = bl.backup(str(proj), stamp="2026-09-30T221500Z")
    day = proj / "backups" / "2026-09-30T221500Z"
    assert line == ("backup 2026-09-30T221500Z: 3 files, "
                    f"{sum((proj / f).stat().st_size for f in ('regime_classification_log.csv', 'shadow_signal_log.csv', 'logs/health_state.json'))} "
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
    assert "trade_signal_log.csv\tABSENT" in manifest


def test_every_run_gets_its_own_backup_and_none_is_ever_overwritten(tmp_path):
    """Review R1/R6: a daily slot keyed by UTC date let a late run take the
    next day's slot (so that day's grader ran with no fresh backup), and a
    delete-then-rename could destroy a complete backup."""
    bl = _backup_module()
    proj = _evidence_project(tmp_path)
    bl.backup(str(proj), stamp="2026-10-01T003000Z")          # late-firing run
    (proj / "regime_classification_log.csv").write_text("log_id\nA\nB\n")
    line = bl.backup(str(proj), stamp="2026-10-01T231500Z")   # next normal run
    assert line.startswith("backup 2026-10-01T231500Z:")
    assert (proj / "backups" / "2026-10-01T003000Z" / "regime_classification_log.csv").read_text() == "log_id\nA\n"
    assert (proj / "backups" / "2026-10-01T231500Z" / "regime_classification_log.csv").read_text() == "log_id\nA\nB\n"
    again = bl.backup(str(proj), stamp="2026-10-01T231500Z")   # same second: new folder
    assert again.startswith("backup 2026-10-01T231500Z-2:")
    assert (proj / "backups" / "2026-10-01T231500Z" / "regime_classification_log.csv").read_text() == "log_id\nA\nB\n"


def test_trade_log_is_backed_up(tmp_path):
    """Review R5: AGENTS.md lists trade_log.csv as evidence; it was omitted."""
    bl = _backup_module()
    proj = _evidence_project(tmp_path)
    (proj / "trade_log.csv").write_text("date,bias\n2026-04-02,BEARISH\n")
    bl.backup(str(proj), stamp="2026-09-30T221500Z")
    assert (proj / "backups" / "2026-09-30T221500Z" / "trade_log.csv").read_text() == \
        "date,bias\n2026-04-02,BEARISH\n"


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


