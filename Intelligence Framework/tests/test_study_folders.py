"""The studies/ layout stays the way studies/README.md describes it
(docs/specs/studies_reorganization_design.md §5, §7, §8.1): every topic folder
is known to study_paths, nothing sits loose, no two study files share a name,
every study still starts on its own, the mutation scripts break the file the
tests actually run, and the default event-table paths point at event_tables/."""
import os
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

import pytest

from _paths import ROOT, use_studies

SP = use_studies()
STUDIES = os.path.join(ROOT, "studies")


def _study_files(ext=".py"):
    out = []
    for d, dirs, files in os.walk(STUDIES):
        dirs[:] = [x for x in dirs if x != "__pycache__"]
        out += [os.path.join(d, f) for f in files if f.endswith(ext)]
    return sorted(out)


def _folders_holding_files(studies_dir):
    """The folders directly under studies_dir that hold at least one file (caches aside)."""
    out = set()
    for d in os.listdir(studies_dir):
        top = os.path.join(studies_dir, d)
        if d == "__pycache__" or not os.path.isdir(top):
            continue
        for _, dirs, files in os.walk(top):
            dirs[:] = [x for x in dirs if x != "__pycache__"]
            if files:
                out.add(d)
                break
    return out


def test_every_study_folder_is_known():
    assert set(SP.STUDY_FOLDERS) == _folders_holding_files(STUDIES)


def test_no_loose_files_in_studies():
    loose = {f for f in os.listdir(STUDIES) if os.path.isfile(os.path.join(STUDIES, f))}
    assert loose <= {"README.md", "MOVED_FILES.md"}, sorted(loose)
    assert "README.md" in loose


def test_no_two_study_files_share_a_name():
    names = [os.path.basename(p) for p in _study_files()]
    assert sorted(n for n in set(names) if names.count(n) > 1) == []


# Files that do real work the moment they are loaded, so loading them alone
# proves nothing or needs arguments. Each is started some other way.
IMPORT_EXEMPT = {
    "gold_session_runner.py": "pinned byte-identical (CODE_PINS); started only through gold_session_study.py, "
                              "which loads study_paths first",
    "gold_strategy_screen.py": "loads the archive data when loaded",
    "broker_financing_probe.py": "reads its folder argument when loaded",
    "gold_subhourly_probe.py": "reads its folder argument when loaded",
    "gold_spread_windows.py": "asks OANDA for live candles when loaded (needs credentials)",
    "gold_breakout_drivers_v2_mutants.py": "runs every mutant when loaded",
    "gold_fib_holds_mutants.py": "runs every mutant when loaded",
    "gold_fib_holds_v2_mutants.py": "runs every mutant when loaded",
    "gold_fib_retest_mutants.py": "runs every mutant when loaded",
    "gold_pullback_fib_mutants.py": "runs every mutant when loaded",
    "gold_pullback_tf_mutants.py": "runs every mutant when loaded",
    "gold_structure_entry_mutants.py": "runs every mutant when loaded",
}

LOADER = ("import importlib.util, sys\n"
          "spec = importlib.util.spec_from_file_location('probe', sys.argv[1])\n"
          "spec.loader.exec_module(importlib.util.module_from_spec(spec))\n")


def _start(path, cwd):
    env = {k: v for k, v in os.environ.items() if not k.startswith("OANDA")}
    env["HTTPS_PROXY"] = env["HTTP_PROXY"] = "http://127.0.0.1:9"
    r = subprocess.run([sys.executable, "-I", "-B", "-c", LOADER, path], cwd=cwd, env=env,
                       capture_output=True, text=True, timeout=120)
    return path, r.returncode, r.stderr


def test_every_study_imports_when_started_directly(tmp_path):
    # -I keeps the study's own folder off the import path, as `python3 -I x.py` does.
    paths = [p for p in _study_files() if os.path.basename(p) not in IMPORT_EXEMPT]
    with ThreadPoolExecutor(max_workers=8) as pool:
        results = list(pool.map(lambda p: _start(p, str(tmp_path)), paths))
    bad = [(os.path.relpath(p, ROOT), err.strip().splitlines()[-1:] if err.strip() else rc)
           for p, rc, err in results if rc != 0]
    assert bad == []
    assert len(paths) >= 40   # the walk found the studies (42 on 2026-12-11)


def test_every_exempt_file_exists():
    names = {os.path.basename(p) for p in _study_files()}
    assert set(IMPORT_EXEMPT) <= names, sorted(set(IMPORT_EXEMPT) - names)


def test_mutation_scripts_find_their_study():
    scripts = [p for p in _study_files() if p.endswith("_mutants.py")]
    assert len(scripts) == 9
    for p in scripts:
        src = open(p).read()
        assert '"studies/' not in src and "'studies/" not in src, p
        assert "study_paths.find(" in src, p


def test_event_table_defaults_resolve():
    for p in _study_files():
        src = open(p).read()
        for bad in ('join(HERE, "us_events', 'join(HERE, "fomc_statement', "else HERE, rel)"):
            assert bad not in src, (os.path.relpath(p, ROOT), bad)
    import gold_fib_retest_study as FR
    import gold_morning_window_study as MW
    import gold_fib_holds_study as GFH1
    import gold_breakout_drivers_v2_study as BRK
    tables = os.path.realpath(SP.EVENT_TABLES)
    for path in (FR.EVENTS, FR.FOMC, MW.EVENTS[0], MW.FOMC[0]):
        assert os.path.isfile(path) and os.path.dirname(os.path.realpath(path)) == tables, path
    # the "here" span reads the table from event_tables/; the archive argument is not used for it
    assert GFH1.load_releases("unused", "USED")
    assert BRK.load_releases("unused", "USED")
    assert BRK.load_release_events("unused", "USED")


def test_an_empty_folder_is_not_a_study_folder(tmp_path):
    """git keeps no empty folders, so a leftover one (the live checkout once held an
    empty, ignored cache folder under studies) is not a study folder. One file makes it one."""
    (tmp_path / "shared_tools").mkdir()
    (tmp_path / "shared_tools" / "a.py").write_text("")
    (tmp_path / "leftover").mkdir()
    (tmp_path / "leftover" / "__pycache__").mkdir()
    assert _folders_holding_files(str(tmp_path)) == {"shared_tools"}
    (tmp_path / "leftover" / "b.py").write_text("")
    assert _folders_holding_files(str(tmp_path)) == {"shared_tools", "leftover"}
