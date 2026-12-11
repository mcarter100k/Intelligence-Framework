# Reorganizing `studies/` into topic folders: build plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Move the 83 files of `studies/` into 11 plain-English topic folders, rename the coded files, and add the tests and records that prove nothing a study computes has changed.

**Architecture:** One new module, `studies/shared_tools/study_paths.py`, knows the project root and the topic folders. Importing it puts every topic folder on the import path, so the bodies of the studies stay unchanged. Each study changes only its header lines, its project-root and event-table path lines, and the import lines of renamed modules. The work happens in three steps, each leaving the suite green: rename in place, then move, then the tests and records.

**Tech Stack:** Python 3 (project venv), pytest, git (`git mv`), `scripts/reality_run.py` for real-data runs.

**Spec:** `docs/specs/studies_reorganization_design.md` (approved by the owner 2026-12-10, "yes, approved, go ahead"; committed `42a97de`). Read it with this plan; section numbers below (§) refer to it.

## Global Constraints

- Python is always `"/Users/quis/Intelligence Framework/venv/bin/python"`. Run pytest from the worktree root: `PYTHONDONTWRITEBYTECODE=1 <python> -m pytest -q -p no:cacheprovider`.
- **The branch baseline is 1013 passed, 2 skipped.** The 2 skips are the ledger-header tests: the ledgers are gitignored, so the worktree has none. `main`, which has the ledgers, gives 1015 passed.
- **No change to any study's logic, numbers or output (§2).** A moved file may change only:
  - header loader lines;
  - project-root and event-table path lines;
  - import lines naming a renamed module;
  - its module docstring;
  - the named exceptions in Tasks 3 and 4.
- **Byte-identical, never edited:** `gold_session_runner.py`, `gold_session_data.py` and `history_study_convert.py`. The `CODE_PINS` values in `gold_session_study.py` stay as they are.
- **Untouched:**
  - the 9 protected live modules (including the `gold_levels.py` comments that name `studies/ccd1_*.py`);
  - `scripts/launchd/` and every script a scheduled job calls (§9.5);
  - every ledger;
  - every frozen spec in `docs/specs/`;
  - every existing `validation_log.md` entry. One new entry is appended at the end.
  - The run records inside result and report files ("Script: studies/X.py at commit Y") also stay word for word.
- **Run-once studies are never re-run in full mode (§9.2).** Use their non-final modes only.
- **Real-data runs go only through `scripts/reality_run.py`.** Its output must show "project files: UNCHANGED (verified by hash)".
- **Never read data from the sealed span 2014-01-01 → 2021-04-26.**
- **Git:**
  - use `git mv` for every move and rename;
  - `git add` each file explicitly, never blanket staging;
  - after staging, `git diff --cached --name-only` must list only paths under `Intelligence Framework/`.
  - Commit trailer: `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>`.
- **Full suite green before every commit.** Never weaken `conftest.py`, the banned-token floor, or any existing assertion.
- **Times in any log entry:** 12-hour Pacific time ("3:45 PM PT").
- **The 11 folders**, with these exact names and in this order: `shared_tools`, `event_tables`, `getting_data`, `timing_and_move_size`, `pullbacks_and_fibs`, `lower_timeframe_structure`, `breakouts_and_levels`, `news_and_releases`, `candle_patterns`, `briefing_alert_design`, `rule_screens`.

## Review Focus

These are inputs the spec implies but no step below would otherwise test. Each has a test in the task named.

1. **A study started directly with `python3 -I studies/<topic>/<file>.py`** from a working folder outside the project. `-I` leaves the script's own folder off the import path, so the loader must compute every path from `__file__`. Expected: it imports cleanly. Test in Task 3.
2. **A mutation script after the move.** If its scratch copy is written to the old flat path, the tests run against the unbroken original, so every mutant survives and nobody is told why. Expected: each `*_mutants.py` gets its target path from `study_paths.find`. Test in Task 3.
3. **Default event-table paths.** Tests often pass explicit paths, so they would hide a default that still points at the study's own folder. Expected: every default event-table path resolves to a file in `event_tables/`. Test in Task 3.
4. **Two study files with the same name in different folders.** Every folder is on the import path, so one would silently shadow the other. Expected: refused by test. Test in Task 3.
5. **`scripts/week_ahead.py` reading the moved session report.** If the file isn't there, the week-ahead plan could quietly drop the section. Expected: the path it reads exists. Test in Task 6.

---

### Task 1: Record the before picture, and add `study_paths`

**Files:**
- Modify: `docs/specs/studies_reorganization_design.md`:
  - line 3: status → `APPROVED by the owner 2026-12-10 ("yes, approved, go ahead")`;
  - add one line to §12 (text below).
- Create: `studies/shared_tools/study_paths.py`
- Create: `tests/test_study_paths.py`
- Scratch (not committed), all under `/private/tmp/claude-501/s/833078116188/scratchpad/reorg/`:
  - `before_hashes.txt`
  - `before_outputs/`
  - `before_mutants.txt`

**Interfaces:**
- Produces, in `studies/shared_tools/study_paths.py`:
  - `PROJECT_ROOT: str` (absolute; the folder holding `gold_briefing.py`)
  - `STUDIES_DIR: str` = `PROJECT_ROOT/studies`
  - `STUDY_FOLDERS: tuple[str, ...]`: the 11 names in Global Constraints order
  - `EVENT_TABLES: str` = `STUDIES_DIR/event_tables`
  - `find(name: str, studies_dir: str = STUDIES_DIR, folders: tuple = STUDY_FOLDERS) -> str`: the absolute path of the file `name` in one of the folders. Raises `FileNotFoundError` if it is in none, and `ValueError` if it is in more than one.
  - Import side effect: each `os.path.join(STUDIES_DIR, f)` for `f` in `STUDY_FOLDERS` is put at the front of `sys.path` once, in `STUDY_FOLDERS` order. A folder already present is not added again.

- [ ] **Step 1: Hash every current study file**

  Run, in the worktree:
  ```bash
  git ls-tree -r faeacc9 --name-only -- studies | while read p; do printf "%s  %s\n" "$(git show faeacc9:"$p" | shasum -a 256 | cut -d' ' -f1)" "$p"; done
  ```
  Save the output to `before_hashes.txt`. Expected: 83 lines.

- [ ] **Step 2: Capture the before outputs from `main`**

  From `/Users/quis/Intelligence Framework`, run each command below. Save each run's `stdout.txt` (path printed by the tool) to `before_outputs/<study>.txt`. The study arguments are absolute paths under `~/intel_study_archives`.

  ```
  <python> scripts/reality_run.py --no-env script studies/gold_move_size_study.py ~/intel_study_archives/research_archive_legs
  <python> scripts/reality_run.py --no-env script studies/gold_breakout_study.py ~/intel_study_archives
  <python> scripts/reality_run.py --no-env script studies/gold_pullback_depth_study.py ~/intel_study_archives/research_archive_legs
  <python> scripts/reality_run.py --no-env script studies/gold_session_study.py ~/intel_study_archives/leg_data/modern
  <python> scripts/reality_run.py --no-env script studies/ccd1_arrival_calibration.py ~/intel_study_archives
  <python> scripts/reality_run.py --no-env script studies/ccd1_prototype.py counts ~/intel_study_archives/research_archive_legs
  <python> scripts/reality_run.py --no-env script studies/gold_release_window_study.py counts <M5_STUDY.csv> <M5_USED.csv>
  <python> scripts/reality_run.py --no-env script studies/gold_fib_holds_v2_study.py check <archive_dir>
  ```

  - For the last two, take the file arguments from the run record in `studies/gold_release_window_result.md` and `studies/gold_fib_holds_v2_result.md`.
  - Before each run, read the study's docstring. If a mode named above "runs once", don't run it; use that study's non-final mode instead, and note the swap in `before_outputs/SWAPS.txt`.
  - Expected for each run: exit 0, empty stderr, "project files: UNCHANGED (verified by hash)".
  - If a study can't run offline, drop it, note why in `SWAPS.txt` (§13), and continue.

- [ ] **Step 3: Record the mutation baseline on `main`**

  Run `<python> scripts/reality_run.py --no-env script studies/gold_fib_holds_mutants.py` from the live checkout. Save the stdout and the exit code (= the number of survivors) to `before_mutants.txt`. Expected: project UNCHANGED.

- [ ] **Step 4: Write the failing tests in `tests/test_study_paths.py`**

  Load the module with `importlib.util.spec_from_file_location` from `ROOT/studies/shared_tools/study_paths.py` (`ROOT` from `_paths`).

  ```python
  def test_project_root_is_the_project(): assert os.path.isfile(os.path.join(SP.PROJECT_ROOT, "gold_briefing.py"))
  def test_eleven_folders_in_order(): assert SP.STUDY_FOLDERS == ("shared_tools", "event_tables", "getting_data", "timing_and_move_size", "pullbacks_and_fibs", "lower_timeframe_structure", "breakouts_and_levels", "news_and_releases", "candle_patterns", "briefing_alert_design", "rule_screens")
  def test_find_returns_the_one_file(tmp_path):      # make tmp_path/a/x.py; find("x.py", str(tmp_path), ("a", "b")) == str(tmp_path/"a"/"x.py")
  def test_find_refuses_a_missing_file(tmp_path):    # pytest.raises(FileNotFoundError)
  def test_find_refuses_a_name_in_two_folders(tmp_path):  # a/x.py and b/x.py -> pytest.raises(ValueError)
  def test_import_puts_each_folder_on_the_path_once():    # every join(STUDIES_DIR, f) is in sys.path exactly once, in STUDY_FOLDERS order
  ```

- [ ] **Step 5: Run the tests and confirm they fail**

  Run `<python> -m pytest -q -p no:cacheprovider tests/test_study_paths.py`.
  Expected: errors, because the module file does not exist.

- [ ] **Step 6: Write `studies/shared_tools/study_paths.py`**

  - First docstring line: `study_paths.py — tells every study where the project and the other study folders are.`
  - Then a short plain paragraph saying why it exists (the topic folders, §7).
  - Standard library only.

- [ ] **Step 7: Run the tests and confirm they pass**

  Run the same command. Expected: 6 passed.

- [ ] **Step 8: Update the design doc**

  1. Set the status line to APPROVED (see Files).
  2. Add to §12: `Found while planning: the pinned session runner imports history_study_convert from its own folder; it is started only through gold_session_study.py (its usage line), which loads study_paths first, so the runner stays byte-identical and is not started directly (Task 3 test lists it).`

- [ ] **Step 9: Run the full suite**

  Expected: 1019 passed, 2 skipped.

- [ ] **Step 10: Commit**

  Stage the three files explicitly and commit: `study_paths: one place that knows the project root and the study folders (not used yet)`.

---

### Task 2: Rename the coded files in place

Everything stays in the flat `studies/` folder in this task. Only names change.

**Files** (all with `git mv`, under `studies/` unless marked):

| Old name | New name |
|---|---|
| `brk1_data.py` | `dollar_and_real_yield_data.py` |
| `gold_m15_study_data.py` | `gold_15_minute_study_data.py` |
| `leg_data_report.md` | `gold_and_dollar_data_report.md` |
| `gold_ltf_structure_study.py` | `gold_lower_timeframe_structure_study.py` |
| `gold_ltf_structure_result.md` | `gold_lower_timeframe_structure_result.md` |
| `gold_gls1_inputs.py` | `gold_lower_timeframe_inputs.py` |
| `gold_gls1_volatility.py` | `gold_lower_timeframe_volatility.py` |
| `gold_gls1_window_financing.py` | `gold_lower_timeframe_window_financing.py` |
| `ccd1_prototype.py` | `alert_levels_prototype.py` |
| `ccd1_prototype_result.md` | `alert_levels_prototype_result.md` |
| `ccd1_arrival_calibration.py` | `alert_arrival_calibration.py` |
| `ccd1_arrival_calibration_result.md` | `alert_arrival_calibration_result.md` |
| `ccd1_gold_alert_budget.py` | `alert_count_budget.py` |
| `ccd1_gold_alert_budget_result.md` | `alert_count_budget_result.md` |
| `ccd1_level_break_budget.py` | `level_break_alert_budget.py` |
| `ccd1_level_break_budget_result.md` | `level_break_alert_budget_result.md` |
| `ccd1_arrival_lastweek.py` | `alert_arrival_last_week.py` |
| `ccd1_arrival_lastweek_result.md` | `alert_arrival_last_week_result.md` |
| `ccd1_arrival_lastweek_margin_result.md` | `alert_arrival_last_week_margin_result.md` |
| `ccd1_arrival_lastweek_level_break_result.md` | `alert_arrival_last_week_level_break_result.md` |
| `gold_program_screen.py` | `gold_strategy_screen.py` |
| `tests/test_brk1_data.py` | `tests/test_dollar_and_real_yield_data.py` |
| `tests/test_ccd1_arrival.py` | `tests/test_alert_arrival_calibration.py` |
| `tests/test_ccd1_prototype.py` | `tests/test_alert_levels_prototype.py` |
| `tests/test_gold_gls1_inputs.py` | `tests/test_gold_lower_timeframe_inputs.py` |
| `tests/test_gold_gls1_volatility.py` | `tests/test_gold_lower_timeframe_volatility.py` |
| `tests/test_gold_gls1_window_financing.py` | `tests/test_gold_lower_timeframe_window_financing.py` |
| `tests/test_gold_ltf_structure_study.py` | `tests/test_gold_lower_timeframe_structure_study.py` |

Also modify (import lines and names of renamed modules only):
- studies: `alert_*`, `level_break_alert_budget.py`, `gold_lower_timeframe_*`, `gold_strategy_screen.py`;
- tests: `test_completed_periods.py`, `test_gold_levels.py`, `test_owner_clock.py`, `test_visit_history.py`, and the renamed test files.

**Interfaces:**
- Produces: the new module names above. Every importer uses them. Every alias stays as it is: `import alert_arrival_calibration as A`, `import alert_levels_prototype as P`, `import gold_lower_timeframe_inputs as I`, `import gold_lower_timeframe_window_financing as WF`. So module bodies don't change.

- [ ] **Step 1: Extend the live-independence check**

  In `tests/test_gold_levels.py`, move the check at line 128 into a helper:
  ```python
  FORBIDDEN_PREFIXES = ("ccd1_", "studies", "study_paths", "alert_", "level_break_alert_")
  def forbidden_imports(names): return [m for m in names if m.startswith(FORBIDDEN_PREFIXES)]
  ```
  Use it in `test_the_live_module_imports_nothing_from_studies`. Add this positive control:
  ```python
  def test_forbidden_import_check_sees_the_new_names():
      assert forbidden_imports(["alert_levels_prototype", "level_break_alert_budget", "study_paths", "ccd1_prototype"]) == ["alert_levels_prototype", "level_break_alert_budget", "study_paths", "ccd1_prototype"]
      assert forbidden_imports(["market_basics", "display_time"]) == []
  ```

- [ ] **Step 2: Run it and confirm it fails**

  Run `pytest tests/test_gold_levels.py -q`. The new test should pass and the old ones still pass. Then mutate `FORBIDDEN_PREFIXES` back to `("ccd1_", "studies")` (with `PYTHONDONTWRITEBYTECODE=1`). Confirm the positive control FAILS, then revert it.

- [ ] **Step 3: Rename every file in the table**

  Use `git mv` for each row of the table.

- [ ] **Step 4: Update import lines, usage lines and first docstring lines**

  - Update the import lines in every importer, including the test files listed above.
  - Update the usage lines in the renamed files' docstrings to the new file names.
  - In `tests/test_completed_periods.py`, update the strings that name renamed files (lines 43, 49, 51, 58).
  - In `tests/test_gold_lower_timeframe_structure_study.py` line 186, update the file name.
  - Replace the first docstring line of the 4 files that fail §8.3 with a plain description of at least five words. Keep the ruling codes on the next line, so no information is lost:
    - `alert_arrival_last_week.py`
    - `alert_count_budget.py`
    - `level_break_alert_budget.py`
    - `gold_strategy_screen.py`

- [ ] **Step 5: Confirm no old module name is left in code**

  Run:
  ```bash
  grep -rn "ccd1_\|brk1_data\|gold_m15_study_data\|gold_gls1_\|gold_ltf_structure\|gold_program_screen" --include=*.py studies tests scripts
  ```
  Expected: only lines that name the old file on purpose, such as a docstring's "was `ccd1_prototype.py`". No import line may match.

- [ ] **Step 6: Run the full suite**

  Expected: 1020 passed, 2 skipped. That is Task 1's count plus 1 new test.

- [ ] **Step 7: Commit**

  Stage each renamed and modified file explicitly. Commit: `Studies: coded file names replaced with plain ones (no logic change)`.

---

### Task 3: Move every file into its topic folder

**Files:**
- `git mv` every file in `studies/` except `README.md` (and the new `study_paths.py`, already in place) into the folder given in §5's file-by-file table. Use the new names from Task 2.
- The 5 event tables go to `studies/event_tables/`.
- Modify the header and path lines of every moved `.py` file, by the rules in Step 3.
- Modify: `studies/timing_and_move_size/gold_session_study.py` (`check_code_pins`).
- Modify: the six `*_mutants.py` files.
- Modify: `tests/_paths.py`, and every test file that puts `studies/` on the path or opens a study file. These are the tests found at lines like `sys.path.insert(0, …"studies")`, plus:
  - `test_gold_release_window.py` (`STUDIES`)
  - `test_history_study_convert.py`:18
  - `test_gold_session_study.py`:64
  - `test_gold_fetch_guard.py`:59
  - `test_completed_periods.py` `SCANNED`
  - `test_visit_history.py`:24
  - `test_gold_levels.py`:24
- Create: `tests/test_study_folders.py`

**Interfaces:**
- Consumes: `study_paths.PROJECT_ROOT`, `EVENT_TABLES`, `STUDY_FOLDERS`, `find` (Task 1).
- Produces, in `tests/_paths.py`:
  - `STUDIES = os.path.join(ROOT, "studies")`
  - `use_studies() -> module`: puts `STUDIES/shared_tools` on `sys.path`, imports `study_paths` (which adds every folder), and returns it.
  - `STUDY_DIRS`: a tuple of absolute folder paths, derived from `study_paths.STUDY_FOLDERS` (not a second hand-written list).
- Produces, in `gold_session_study.py`: `check_code_pins(folder=None, pins=CODE_PINS)`.
  - `folder=None` looks each file up with `study_paths.find(name)`.
  - A folder argument keeps today's behaviour: `os.path.join(folder, name)`.
  - The calls in `test_gold_session_study.py` keep working unchanged.

- [ ] **Step 1: Write the failing tests in `tests/test_study_folders.py`**

  ```python
  def test_every_study_folder_is_known():          # set(STUDY_FOLDERS) == {d for d in os.listdir(STUDIES) if isdir and d != "__pycache__"}
  def test_no_loose_files_in_studies():            # the only files directly in studies/ are README.md and MOVED_FILES.md (MOVED_FILES may not exist yet: allowed missing)
  def test_no_two_study_files_share_a_name():      # basenames of every .py under studies/ are unique
  def test_every_study_imports_when_started_directly():   # Review Focus 1
  def test_mutation_scripts_find_their_study():    # Review Focus 2: no *_mutants.py contains the text '"studies/' or "'studies/"; each contains 'study_paths.find('
  def test_event_table_defaults_resolve():         # Review Focus 3
  ```

  How `test_every_study_imports_when_started_directly` works:
  - For each `.py` under `studies/`, run a subprocess with `sys.executable, "-I", "-c", LOADER, path` and `cwd=tmp_path`.
  - `LOADER` loads the file with `importlib.util.spec_from_file_location("probe", path)` and runs `exec_module`, so the module name is not `__main__` and the main block does not run.
  - Assert return code 0, and that no `ModuleNotFoundError` or `ImportError` appears in stderr.
  - Exempt only files that do real work when imported, each listed in an `IMPORT_EXEMPT` dict with its reason. Expected entries (the builder confirms each by reading the file and adds any others it finds):
    - `gold_session_runner.py`: pinned byte-identical; started only through `gold_session_study.py`.
    - `gold_strategy_screen.py`: loads data at import.
    - `broker_financing_probe.py`: reads `sys.argv[1]` at import.
    - `gold_subhourly_probe.py`: reads `sys.argv[1]` at import.
    - the six `*_mutants.py`: run at import.
  - Any network attempt in the subprocess must fail fast. Pass an env with `OANDA_*` removed and `HTTPS_PROXY=http://127.0.0.1:9`. Any exempt file that still tries the network belongs in `IMPORT_EXEMPT`, with its reason.

  How `test_event_table_defaults_resolve` works:
  - Static part: no `.py` under `studies/` contains `join(HERE, "us_events` or `join(HERE, "fomc_statement`.
  - Runtime part, each of these must name an existing file under `study_paths.EVENT_TABLES`:
    - `gold_fib_retest_study.EVENTS` and `.FOMC`;
    - `gold_morning_window_study.EVENTS[0]` and `.FOMC[0]`;
    - the path `gold_fib_holds_study.load_releases` builds for `"USED"`. Factor the resolution into a function `release_path(archive, span_name) -> str` in a path line; the call `load_releases` makes stays the same.

- [ ] **Step 2: Run the tests and confirm they fail**

  Run `pytest tests/test_study_folders.py -q`. Expected: the folder and loose-file tests fail, because the folders don't exist yet.

- [ ] **Step 3: Move the files and rewrite the header and path lines**

  Run the `git mv`s first. Then, in every moved `.py` file except the three pinned files, apply these rules:

  - **Topic-folder files (all except `shared_tools/`):** replace the line that put `studies/` on the path (`sys.path.insert(0, HERE)`, `…(0, W)`, `…(0, os.path.dirname(os.path.abspath(__file__)))`) with exactly these two lines:
    ```python
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "shared_tools"))
    import study_paths  # noqa: E402  puts every study folder on the import path
    ```
    A file that had no such line, but now needs `PROJECT_ROOT` or `EVENT_TABLES`, gets the same two lines. An example is `gold_fib_holds_study.py`.
  - **`shared_tools/` files:** the existing `sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))` stays. Add `import study_paths  # noqa: E402` only where the file needs `PROJECT_ROOT`: `gold_fetch_guard.py` and `markup_swings.py`.
  - **Project root:** every expression meaning "the project folder" becomes `study_paths.PROJECT_ROOT`. That covers:
    - `os.path.dirname(HERE)`
    - `os.path.dirname(W)`
    - `os.path.dirname(os.path.dirname(os.path.abspath(__file__)))`
    - `ROOT = os.path.dirname(HERE)`
    - `_PROJECT = …`

    Lines that use it to add the project or `foundation/tools` to the path keep their shape, for example `sys.path.insert(0, os.path.join(study_paths.PROJECT_ROOT, "foundation", "tools"))`.
  - **Event tables:** every `os.path.join(HERE, "<event table file>")` becomes `os.path.join(study_paths.EVENT_TABLES, "<event table file>")`. In `gold_fib_holds_study.py` and `gold_breakout_drivers_v2_study.py`, the `"here"` branch of the release-path line resolves to `study_paths.EVENT_TABLES`.
  - **`HERE` and `W`:** keep their definitions, so other uses are unchanged.
  - **Mutation scripts:**
    - `WT = …` becomes `WT = study_paths.PROJECT_ROOT`, after the two loader lines.
    - Add `TARGET = study_paths.find("<study>.py")` and `REL = os.path.relpath(TARGET, WT)`.
    - `SRC` is read from `TARGET`. The scratch write goes to `os.path.join(d, "p", REL)`.
    - In `gold_structure_entry_mutants.py`, lines 83–85 and 98–99 use `TARGET` and `study_paths`.
    - Update their docstrings' paths to match.
  - **`check_code_pins`:** apply the change given in Interfaces. This is the one body change allowed in this task.
  - **Not edited:** `gold_session_runner.py`, `gold_session_data.py`, `history_study_convert.py`.

- [ ] **Step 4: Point the tests at the new layout**

  - Replace each `sys.path.insert(0, …"studies")` with `from _paths import use_studies` and a call to `use_studies()`.
  - Replace direct study-file paths with `use_studies().find("<name>")` or `study_paths.EVENT_TABLES`.
  - In `test_gold_session_study.py`:64, read the pinned files through `find`.

- [ ] **Step 5: Run the folder tests and confirm they pass**

  Run `pytest tests/test_study_folders.py -q`. Expected: 6 passed.

- [ ] **Step 6: Prove the new tests can fail**

  Use `PYTHONDONTWRITEBYTECODE=1`. Revert each mutation and check it with `git status` before the next.

  | Plant | Must fail |
  |---|---|
  | `mkdir studies/spare` with an empty `x.py` | folder test |
  | `cp studies/shared_tools/markup_swings.py studies/rule_screens/` | duplicate-name test |
  | Change one study's loader back to `sys.path.insert(0, HERE)` | direct-start test |
  | Change one mutants script back to `"studies/<name>.py"` | mutation-script test |
  | Change `gold_fib_retest_study.EVENTS` back to `os.path.join(HERE, …)` | event-table test |

- [ ] **Step 7: Confirm the pinned files are byte-identical**

  Run `shasum -a 256` on the three pinned files. The hashes must equal their `CODE_PINS` values and their rows in `before_hashes.txt`.

- [ ] **Step 8: Run the full suite**

  Expected: 1026 passed, 2 skipped.

- [ ] **Step 9: Commit**

  Stage every moved and modified file explicitly. Commit: `Studies: moved into 11 topic folders; only header, path and renamed-import lines changed`.

---

### Task 4: The two safety guards that the move touches

**Files:**
- Modify: `studies/shared_tools/gold_fetch_guard.py`, the `_outside_repo` line 115.
- Modify: the `fetch` out-dir check in:
  - `studies/getting_data/gold_15_minute_study_data.py`
  - `studies/getting_data/gold_subhourly_study_data.py`
  - `studies/getting_data/gold_subhourly_used_data.py`
- Modify: `studies/pullbacks_and_fibs/gold_fib_holds_v2_study.py` (`GFH1_RUNNER_SHA`, line 35, its comment kept).
- Test: `tests/test_gold_fetch_guard.py`, `tests/test_gold_fib_holds_v2.py`.

**Interfaces:**
- Consumes: `study_paths.PROJECT_ROOT`, `study_paths.find` (Task 1), and the `use_studies()` helper in `tests/_paths.py` (Task 3).

- [ ] **Step 1: Write the failing tests**

  ```python
  # test_gold_fetch_guard.py
  def test_data_dir_anywhere_in_the_project_is_refused():
      with pytest.raises(G.Refused): G._outside_repo(os.path.join(ROOT, "docs", "data"))
  @pytest.mark.parametrize("mod,args", [("gold_15_minute_study_data", ()), ("gold_subhourly_study_data", ("M15",)), ("gold_subhourly_used_data", ())])
  def test_fetchers_refuse_an_out_dir_in_the_project(mod, args):
      # importlib.import_module(mod).fetch(os.path.join(ROOT, "docs", "data"), *args) raises SystemExit or Exception matching "outside the repo"
  # test_gold_fib_holds_v2.py
  def test_gfh1_runner_fingerprint_matches_the_moved_file():
      assert V.GFH1_RUNNER_SHA == hashlib.sha256(open(use_studies().find("gold_fib_holds_study.py"), "rb").read()).hexdigest()
  ```

  Keep the existing `studies/archive` case and update it to `os.path.join(ROOT, "studies", "archive")`.

- [ ] **Step 2: Run the tests and confirm they fail**

  Expected: the fetch-guard tests fail, because "the repo" now resolves to `studies/`. The fingerprint test fails, because the GFH-1 runner's header changed in Task 3.

- [ ] **Step 3: Fix the guards**

  - In the four guards, `os.path.dirname(os.path.dirname(os.path.abspath(__file__)))` and `os.path.dirname(HERE)` become `study_paths.PROJECT_ROOT`.
  - Set `GFH1_RUNNER_SHA` to the new sha256 of `pullbacks_and_fibs/gold_fib_holds_study.py`.
  - Append to its comment: `moved 2026-12-10, was 39d3a439… (validation_log)`.

- [ ] **Step 4: Run the tests and confirm they pass**

  Run both test files. Expected: all pass.

- [ ] **Step 5: Mutation check**

  Revert one fetcher's check to `os.path.dirname(HERE)`: its parametrized case must FAIL. Revert, clear `__pycache__`, and confirm it passes.

- [ ] **Step 6: Run the full suite**

  Expected: 1031 passed, 2 skipped. That is 5 more: 1 + 3 parametrized + 1.

- [ ] **Step 7: Commit**

  Commit: `Studies: data-fetch guards measure the project from study_paths; GFH-1 fingerprint pinned by test`.

---

### Task 5: Every file opens with a plain description

**Files:**
- Create: `tests/test_plain_file_descriptions.py`

**Interfaces:**
- Consumes: `BANNED` from `tests/_plain_english.py`. Do not apply `BANNED_RAW`.

- [ ] **Step 1: Write the test**

  For every `.py` under `studies/` (recursive) and `scripts/` (recursive):
  ```python
  doc = ast.get_docstring(ast.parse(src), clean=True)            # must exist
  first = doc.strip().splitlines()[0]
  rest = re.sub(r"^\S+\.py\s*[—-]\s*", "", first)
  assert len(re.findall(r"\b[A-Za-z]{2,}\b", rest)) >= 5 and not BANNED.search(rest), (path, first)
  ```
  Collect all failures, then assert the list is empty, so a failure names every file.

- [ ] **Step 2: Positive control**

  Run the same check at `faeacc9`, using the scratch copy of the rule in `/private/tmp/claude-501/s/833078116188/scratchpad/first_line.py`, from a checkout of `faeacc9`. Expected: exactly 4 failures, the four files named in §8.3. Then plant `"""x.py — ADX pivot check."""` as the first line of a scratch study file. The test must FAIL and name it. Remove the file.

- [ ] **Step 3: Run the test**

  Expected: PASS. The 4 files were fixed in Task 2, and the new files have plain first lines.

- [ ] **Step 4: Run the full suite**

  Expected: 1032 passed, 2 skipped.

- [ ] **Step 5: Commit**

  Commit: `Test: every study and script opens with a plain description`.

---

### Task 6: `MOVED_FILES.md`, the no-dangling-paths test, and the documents

**Files:**
- Create: `studies/MOVED_FILES.md`
- Create: `tests/test_no_dangling_study_paths.py`
- Create: `README.md` in each of the 11 folders.
- Rewrite: `studies/README.md` (the map).
- Modify (`studies/…` paths only):
  - `README.md`, `AGENTS.md`
  - `foundation/*.md`, `docs/gold_plan.md`, `docs/capability_inventory.md`, `docs/reports/*.md`
  - `docs/specs/README.md` (the index table only)
  - `markups/README.md`, `scripts/README.md`
  - `scripts/week_ahead.py`: lines 56, 72 and 85, and the 118 text
- Test: `tests/test_week_ahead.py` (one test added).

**Interfaces:**
- `MOVED_FILES.md` has two markdown tables, each under its own heading:
  - `## Moved` with columns `| Old path | New path |`
  - `## Removed earlier` with columns `| Path | Removed in |`
  - Every path cell is written in backticks: `` `studies/x.py` ``.
  - "Removed in" holds a commit hash, or the text `named in a spec, never created`.
- The test's scan:
  - files: `validation_log.md`, `README.md`, `AGENTS.md`, the 9 live modules, and every `.md`/`.py`/`.sh` under `docs/`, `foundation/`, `markups/`, `scripts/`, `studies/`;
  - excluded, each named in an `EXCLUDED` dict with its reason: `studies/MOVED_FILES.md` (it lists old paths by design), `docs/specs/studies_reorganization_design.md` and `docs/specs/studies_reorganization_plan.md` (they name old, example and planted paths on purpose);
  - pattern: `studies/[A-Za-z0-9_./*-]+`, with trailing `.,)\`'"` stripped.
  - A path containing `*` passes if `glob` matches at least one file, or if it is listed.

- [ ] **Step 1: Write the failing tests**

  ```python
  def test_every_named_study_path_exists_or_is_listed():    # each scanned path: os.path.exists(ROOT/path) or path in Moved-old ∪ Removed-earlier
  def test_every_moved_to_path_exists():                    # each Moved "New path" exists
  def test_no_listed_old_path_still_exists():               # no Moved "Old path" or Removed-earlier path exists
  def test_every_file_that_moved_is_listed():               # every path in before_hashes (git ls-tree faeacc9 studies) that no longer exists is a Moved old path
  # test_week_ahead.py — Review Focus 5
  def test_week_ahead_session_report_path_exists():         # os.path.isfile(os.path.join(ROOT, week_ahead.SESSION_REPORT))
  ```

  For the fourth test, the list of old files is a constant in the test file: the 83 `faeacc9` paths, minus `studies/README.md`. Don't call git from the test.

- [ ] **Step 2: Run the tests and confirm they fail**

  Expected: failures listing the old paths named in documents. `MOVED_FILES.md` is missing, and `week_ahead` still points at the old report path.

- [ ] **Step 3: Write `MOVED_FILES.md`**

  - **Moved:** one row per file moved or renamed in Tasks 2–3. Add the 7 test renames too, for readers; the test ignores `tests/` paths.
  - **Removed earlier:** one row per path the scan still reports.
    - Find the removing commit with `git log --diff-filter=D --format=%h -1 -- "Intelligence Framework/<path>"`.
    - If git has no record of the path, write `named in a spec, never created`.
  - Expected: about ten rows, including:
    - `gold_breakout_drivers_result.md`
    - `gold_news_continuation_result.md`
    - `gold_trend_pullback_result.md`
    - `post_release_continuation_result.md`
    - `m15_study_data.py`
    - `history_monday_open_check.py`

- [ ] **Step 4: Update the documents to the new paths**

  - Update the free-zone and live-facing documents listed under Files.
  - Leave frozen specs, old `validation_log` entries, `gold_levels.py`, and run records in result and report files word for word. `MOVED_FILES` covers them.
  - In `scripts/week_ahead.py`, `SESSION_REPORT = "studies/timing_and_move_size/gold_session_report.md"`.

- [ ] **Step 5: Write the map and the folder READMEs**

  **`studies/README.md`:**
  - one section per topic folder;
  - for each study: its number (R-number and code), the question in plain words, its files, its verdict and its date;
  - every number and verdict checked against `foundation/research_findings.md`. For example, R61's held share is 33.5%, and R60 is superseded by R61.

  **Each folder `README.md`:** one plain paragraph on what lives there. Shared helpers go in `shared_tools`, never studies on their own.

  All of this text must contain no `BANNED` jargon.

- [ ] **Step 6: Run the tests and confirm they pass**

  Run the two test files. Expected: all pass.

- [ ] **Step 7: Mutation check**

  Run each of these with `PYTHONDONTWRITEBYTECODE=1`, and revert each before the next:
  1. Add `studies/nowhere.py` to a line in `docs/gold_plan.md`: the first test FAILS.
  2. Delete one Moved row: the fourth test FAILS.
  3. Add a Moved row whose new path doesn't exist: the second test FAILS.

- [ ] **Step 8: Run the full suite**

  Expected: 1037 passed, 2 skipped.

- [ ] **Step 9: Commit**

  Commit: `Studies: map, folder guides, MOVED_FILES, and every document pointed at the new paths`.

---

### Task 7: Proof, record, and hand-over

**Files:**
- Modify: `validation_log.md` (one new entry appended at the end).
- Scratch:
  - `/private/tmp/claude-501/s/833078116188/scratchpad/reorg/diff_check.py`
  - `after_outputs/`
  - `fingerprints.md`

- [ ] **Step 1: Line-level diff check (§9.1)**

  `diff_check.py` pairs each `faeacc9` path with its new path (from the Moved table) and diffs them. It labels every changed line with one of these categories:

  | Category | Covers |
  |---|---|
  | `loader` | contains `study_paths`, or is a removed `sys.path.insert(` |
  | `root-path` | |
  | `event-table` | |
  | `renamed-import` | |
  | `module-docstring` | |
  | `mutants-path` | |
  | `named-exception` | `check_code_pins`, `GFH1_RUNNER_SHA`, `release_path` |
  | `OTHER` | anything else |

  Expected: zero `OTHER` lines, and `git diff -M faeacc9 --stat -- studies` showing 100% similarity for every file not edited. Save the per-file summary for the log.

- [ ] **Step 2: Same output after (§9.2)**

  Rerun Task 1 Step 2's commands from the live checkout, with `--code /Users/quis/wt-studies-reorganize/Intelligence\ Framework` and the new study paths. Then `diff` each against `before_outputs/`.

  - Expected: identical, except lines that print a runner's own sha256. List those lines.
  - Every run: exit 0, empty stderr, project UNCHANGED.

- [ ] **Step 3: The mutation script still works (§9.3)**

  Run `studies/pullbacks_and_fibs/gold_fib_holds_mutants.py` the same way. Expected: the same survivor count and the same stdout as `before_mutants.txt`.

- [ ] **Step 4: Live path untouched (§9.5)**

  1. sha256 these files on `main` and on the branch; the two lists must be identical:
     - the 9 live modules;
     - `scripts/launchd/*`;
     - `scripts/scheduled_*.sh`, `weekly_heartbeat.sh`, `live_guard.sh`, `notify.sh`;
     - `briefing_catchup.py`, `briefing_view.py`, `notification_ledger.py`, `run_count.py`, `artifact_freshness.py`.
  2. Check the branch changes no ledger: `git diff --name-only faeacc9 -- '*.csv' logs/` lists only `studies/event_tables/*` renames.
  3. Run `reality_run.py briefing` from `main`, then immediately with `--code <worktree>`. Both must have no failure marker and be UNCHANGED. Their outputs may differ only in lines carrying the run time or a live price; list those lines. Any other difference stops here, and is reported to the owner.

- [ ] **Step 5: Full suite and the fingerprint table**

  1. Run the full suite. Expected: 1037 passed, 2 skipped. That is the baseline 1013 plus 24 new tests.
  2. Build `fingerprints.md`: for every moved `.py` whose bytes changed, list file, old sha256 at `faeacc9`, new sha256, and why (category from Step 1).

- [ ] **Step 6: Append the validation_log entry**

  Title: `## <date> — Studies reorganized into topic folders (owner: "B, go ahead", then "yes, approved, go ahead")`. Follow the format of the BRK-1b docstring entry (validation_log line ~3797). It contains:
  - what moved;
  - the fingerprint table, with `GFH1_RUNNER_SHA` old → new;
  - the three pinned files byte-identical;
  - Gate 1, with the suite count and each mutation check;
  - Gate 2, with the output diffs, briefing and mutants, all with 12-hour PT times;
  - "Not re-run: run-once studies";
  - the run records left word for word.

- [ ] **Step 7: Commit**

  Run the suite one more time and confirm it is green. Then commit: `validation_log: studies reorganization recorded`.

- [ ] **Step 8: Report to the owner and stop**

  Report:
  - files touched and the diffstat;
  - the claims table (VERIFIED / OBSERVED / INFERRED / PENDING);
  - the REALITY GATE output.

  Ask the owner before merging into `main` or pushing. After the merge, rebuild the skill from `main`: `foundation/build_skill.sh`. Remove the worktree once merged.
