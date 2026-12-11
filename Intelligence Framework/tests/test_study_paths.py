"""Pins studies/shared_tools/study_paths.py: the one place that knows where the
project is and which topic folders hold the studies
(docs/specs/studies_reorganization_design.md §7)."""
import importlib.util
import os
import sys

import pytest

from _paths import ROOT

_spec = importlib.util.spec_from_file_location(
    "study_paths", os.path.join(ROOT, "studies", "shared_tools", "study_paths.py"))
SP = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(SP)


def test_project_root_is_the_project():
    assert os.path.isfile(os.path.join(SP.PROJECT_ROOT, "gold_briefing.py"))
    assert SP.STUDIES_DIR == os.path.join(SP.PROJECT_ROOT, "studies")
    assert SP.EVENT_TABLES == os.path.join(SP.STUDIES_DIR, "event_tables")


def test_eleven_folders_in_order():
    assert SP.STUDY_FOLDERS == (
        "shared_tools", "event_tables", "getting_data", "timing_and_move_size",
        "pullbacks_and_fibs", "lower_timeframe_structure", "breakouts_and_levels",
        "news_and_releases", "candle_patterns", "briefing_alert_design", "rule_screens")


def test_find_returns_the_one_file(tmp_path):
    (tmp_path / "a").mkdir()
    (tmp_path / "b").mkdir()
    (tmp_path / "a" / "x.py").write_text("")
    assert SP.find("x.py", str(tmp_path), ("a", "b")) == str(tmp_path / "a" / "x.py")


def test_find_refuses_a_missing_file(tmp_path):
    (tmp_path / "a").mkdir()
    with pytest.raises(FileNotFoundError):
        SP.find("x.py", str(tmp_path), ("a",))


def test_find_refuses_a_name_in_two_folders(tmp_path):
    for d in ("a", "b"):
        (tmp_path / d).mkdir()
        (tmp_path / d / "x.py").write_text("")
    with pytest.raises(ValueError):
        SP.find("x.py", str(tmp_path), ("a", "b"))


def test_import_puts_each_folder_on_the_path_once(monkeypatch):
    # Checked on a controlled path: other modules loaded during a full run may
    # add shared_tools again on their own, which is harmless.
    want = [os.path.join(SP.STUDIES_DIR, f) for f in SP.STUDY_FOLDERS]
    monkeypatch.setattr(sys, "path", ["x", want[3], "y", want[3]])
    SP._add_folders_to_import_path()
    assert sys.path == want + ["x", "y"]
