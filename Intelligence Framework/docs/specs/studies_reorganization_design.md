# Reorganizing `studies/` into plain-English topic folders: design

**Date:** 2026-12-10. **Status:** APPROVED by the owner 2026-12-10 ("yes, approved, go ahead").
Build plan: `docs/specs/studies_reorganization_plan.md`.
**Branch:** `feat/studies-reorganize` (worktree `/Users/quis/wt-studies-reorganize`).
**Baseline:** `main` at `faeacc9`, full suite 1,015 passed (2026-12-10, this session).

---

## 1. Why

The owner wants to open the project and know, from the names alone, where
everything lives and what each file does, with plain-English comments at the
top of every file. This is the first of four projects; the next three (the
information desks, the decision record and its grading, the combined read in
the briefing) will add new research. This cleanup gives that research an
obvious home.

**Today:** `studies/` is one folder of 83 files. About 15 have coded names
(`ccd1_…`, `gold_gls1_…`, `brk1_data.py`, `gold_m15_…`, `leg_data_report.md`).
The study numbers (R45 … R61) appear in no file name and not in
`studies/README.md`; only `foundation/research_findings.md` maps them.

## 2. Goals, non-goals, anti-goals

**Goals**
1. `studies/` split into topic folders with plain names (section 5).
2. Coded file names replaced with plain ones (section 6).
3. `studies/README.md` rewritten as the map: per topic, each study's number,
   the question in plain words, its files, its verdict and date.
4. Old paths still lead somewhere: `studies/MOVED_FILES.md` lists every old
   path and its new path.
5. Tests that keep it that way (section 8).
6. Every live-facing and free-zone document that names a moved file updated
   to the new path.

**Non-goals**
- No change to any study's logic, numbers or output. A moved study must print
  the same result it printed before (section 9 proves it).
- No change to the live code (the 9 protected modules), the scheduled jobs,
  or any ledger. `news_gate.py` keeps its name (option C was not chosen).
- No edits to frozen specs in `docs/specs/` (their bytes are pinned, section 4).
- No change to `validation_log.md` other than one new entry at the end.
- The eight unmerged branches and the unpushed commits are not part of this
  work (section 11).

**Anti-goals (a failure even if everything "works")**
- A study whose recorded result can no longer be reproduced, or whose change
  of fingerprint is not recorded.
- A test weakened, skipped or deleted to make the move pass.
- A name or link left pointing nowhere with no entry in `MOVED_FILES.md`.

## 3. Approaches considered (owner picked B on 2026-12-10)

| | What | Trade-off |
|---|---|---|
| A | Maps only: a new index and README, nothing moves | Safe and fast; the folder stays a flat list of 83 files with coded names |
| **B** | **Topic folders and plain names for `studies/`; live code untouched** | **Clear layout; needs path edits in about 30 study files, so their fingerprints change and are recorded (section 4)** |
| C | B plus renaming protected live modules (`news_gate.py`) | Cleanest; touches protected code and the scheduled jobs, needs team review |

## 4. Constraints found in the code (checked 2026-12-10)

1. **Studies import each other by bare module name**, with the `studies/`
   folder on the import path. About 30 import links cross what will become
   different topic folders (for example `gold_ltf_structure_study.py` imports
   from six other studies). Tests put `studies/` on the path the same way
   (`sys.path.insert(0, …/"studies")`, in about 25 test files).
2. **Studies find the project by going one folder up** (`os.path.dirname(HERE)`)
   to reach `docs/specs/…` and the repo root. One level deeper, that points at
   `studies/` instead. Seven studies also read the event tables
   (`us_events_*.csv`, `fomc_statement_times_2006_2013.csv`) relative to their
   own folder.
3. **Frozen specs are pinned by fingerprint (sha256).** Several studies refuse
   to run unless their spec's bytes match (`SPEC_SHA`). So the specs must not
   be edited, which means the old study paths written inside them stay. That
   is what `MOVED_FILES.md` is for.
4. **Study code is pinned too:**
   - `gold_session_study.py` refuses to run unless `gold_session_runner.py`,
     `gold_session_data.py` and `history_study_convert.py` are byte-identical
     (`CODE_PINS`), and it looks for them in its own folder.
   - `gold_fib_holds_v2_study.py` refuses to run unless
     `gold_fib_holds_study.py` matches a recorded fingerprint
     (`GFH1_RUNNER_SHA`).
   - `validation_log.md` records runner fingerprints for some results (for
     example GMW-1 at line 1027, GLS-1 at line 1362).
5. **Mutation scripts** (`*_mutants.py`) find their study as
   `<project>/studies/<name>.py` and run a named test file against a scratch copy.
6. **A protected live file names two studies in its comments:** `gold_levels.py`
   says it was ported from `studies/ccd1_prototype.py` and
   `studies/ccd1_arrival_calibration.py`. Its comments can't change without
   team review, so those names stay, covered by `MOVED_FILES.md`.
   `tests/test_gold_levels.py` runs the live module and those two studies on
   the same bars and requires identical output, and it checks that the live
   module imports nothing whose name starts with `ccd1_` or `studies`.
7. `scripts/week_ahead.py` reads `studies/gold_session_report.md` and names
   two other study files in its output.
8. Every study and script already opens with a docstring (checked: none
   missing in the first 300 bytes). Whether each is plain English has not
   been checked.

## 5. The new layout

```
studies/
  README.md                       the map: topic → study number → question → files → verdict
  MOVED_FILES.md                  every old path → its new path (for old log entries and frozen specs)
  shared_tools/                   code other studies reuse; never a study on its own
  event_tables/                   the US release and Fed tables several studies read
  getting_data/                   scripts that fetch or probe data, and the data reports
  timing_and_move_size/           how far gold moves and when (R47, R49, sessions, timing sweep)
  pullbacks_and_fibs/             pullback depth and the owner's fib setups (R48, R52–R55, R58, R59)
  lower_timeframe_structure/      4-hour breaks entered on 30/15/5-minute charts (R50)
  breakouts_and_levels/           breakouts, what surrounds them, round numbers (R45, R56, R61)
  news_and_releases/              gold around CPI, jobs and Fed releases (R57)
  candle_patterns/                candle shapes on gold (R51)
  briefing_alert_design/          how the briefing's levels and alerts were designed (CCD-1)
  rule_screens/                   screens across several rules at once
```

Each folder gets a short `README.md`: one plain paragraph on what lives there.

### File by file

| New folder | Files (new names in bold where renamed) |
|---|---|
| `shared_tools/` | **`study_paths.py`** (new, section 7), `gold_oanda_client.py`, `gold_fetch_guard.py`, `history_study_convert.py`, `gold_rule_costs.py`, `gold_pullback_detector.py`, `gold_hourly_break_detector.py`, `gold_level_break_detector.py`, `markup_swings.py` |
| `event_tables/` | `us_events_2005_2013.csv`, `us_events_2021_2026.csv`, `us_events_2026.csv`, `us_events_sources.json`, `fomc_statement_times_2006_2013.csv` |
| `getting_data/` | **`dollar_and_real_yield_data.py`** (was `brk1_data.py`), **`gold_15_minute_study_data.py`** (was `gold_m15_study_data.py`), `gold_subhourly_study_data.py`, `gold_subhourly_used_data.py`, `gold_subhourly_probe.py`, `broker_financing_probe.py`, `metals_availability_probe.py`, `gold_spread_windows.py`, **`gold_and_dollar_data_report.md`** (was `leg_data_report.md`) |
| `timing_and_move_size/` | `gold_move_size_study.py` + `_report.md` (R47); `gold_session_study.py`, `gold_session_runner.py`, `gold_session_data.py`, `gold_session_report.md`; `timing_claims_sweep.py`; `gold_morning_window_study.py` + `_result.md` (R49) |
| `pullbacks_and_fibs/` | `gold_pullback_depth_study.py` + `_report.md` (R48); `gold_fib_retest_*` (R52); `gold_pullback_fib_*` (R53); `gold_pullback_tf_*` (R54); `gold_structure_entry_*` (R55); `gold_entry_all_setups.py`; `gold_fib_holds_*` (R58); `gold_fib_holds_v2_*` (R59) (each with its `_study.py`, `_result.md`, `_mutants.py`) |
| `lower_timeframe_structure/` | **`gold_lower_timeframe_structure_study.py`** + **`_result.md`** (was `gold_ltf_structure_*`, R50); **`gold_lower_timeframe_inputs.py`**, **`gold_lower_timeframe_volatility.py`**, **`gold_lower_timeframe_window_financing.py`** (were `gold_gls1_*`) |
| `breakouts_and_levels/` | `gold_breakout_study.py` + `gold_breakout_report.md` (R45); `gold_breakout_drivers_v2_*` (R61); `gold_round_levels_*` (R56) |
| `news_and_releases/` | `gold_release_window_study.py` + `_result.md` (R57); `gold_2026_release_reactions.py` |
| `candle_patterns/` | `candle_pattern_occurrence.py` + `_result.md` (R51) |
| `briefing_alert_design/` | **`alert_levels_prototype.py`** + `_result.md` (was `ccd1_prototype`); **`alert_arrival_calibration.py`** + `_result.md` (was `ccd1_arrival_calibration`); **`alert_count_budget.py`** + `_result.md` (was `ccd1_gold_alert_budget`); **`level_break_alert_budget.py`** + `_result.md` (was `ccd1_level_break_budget`); **`alert_arrival_last_week.py`** + `_result.md`, `_margin_result.md`, `_level_break_result.md` (was `ccd1_arrival_lastweek*`) |
| `rule_screens/` | **`gold_strategy_screen.py`** (was `gold_program_screen.py`; its report stays at `docs/reports/gold_program_screen.md`) |

The session trio stays together in one folder because of `CODE_PINS`.
`history_study_convert.py` moves to `shared_tools/` with its bytes unchanged;
`gold_session_study.py` finds it through `study_paths` (section 7).

Test files that are named after a renamed study are renamed to match (for
example `test_brk1_data.py` → `test_dollar_and_real_yield_data.py`,
`test_ccd1_arrival.py` → `test_alert_arrival_calibration.py`). Test files stay
flat in `tests/`.

## 6. Naming rules

- Plain words, no project codes: `alert_count_budget.py`, not `ccd1_gold_alert_budget.py`.
- Keep the `gold_` prefix where it is today (renaming 60 files for a prefix
  adds churn and no clarity). New files may drop it.
- A study's outputs share its stem: `X_study.py`, `X_result.md` or `X_report.md`, `X_mutants.py`.
- Study codes and numbers (GFH-1, R58) live in the README map and in each
  file's docstring, not in file names.

## 7. How moved studies find each other: `shared_tools/study_paths.py`

One small module, imported first by every study that imports another study or
needs the project root:

- `PROJECT_ROOT`: the project folder, so a study no longer counts folders up.
- `STUDY_FOLDERS`: the explicit list of topic folders. Importing the module
  puts each one on the import path, so `from gold_breakout_study import …`
  keeps working unchanged inside the study bodies.
- `find(name)`: the path of a study file by name, wherever it lives. Used by
  `check_code_pins` and the mutation scripts.

Each study changes only its header: the existing `sys.path.insert(…)` line
becomes the two lines that load `study_paths`; `os.path.dirname(HERE)` for
the project root becomes `study_paths.PROJECT_ROOT`; event-table paths point
at `event_tables/`. Imports of renamed studies change to the new names.
**Nothing else in a study body changes.**

`tests/_paths.py` gets the same list (`STUDY_DIRS`), and the test files' many
`sys.path.insert(…"studies")` lines are replaced by one helper call.

## 8. New tests (each shown able to fail; section 9)

1. **Every study folder is known:** `STUDY_FOLDERS` equals the set of folders
   on disk under `studies/`, both ways.
2. **No dangling paths:** every `studies/…` path named in `validation_log.md`,
   `docs/`, `foundation/`, `markups/`, `scripts/`, `studies/` (the result
   files' run records included), `README.md`, `AGENTS.md` and the live modules
   either exists, or is listed in `MOVED_FILES.md`. That file has two tables:
   **Moved** (old path → new path, this work) and **Removed earlier** (path →
   the commit that removed it, or "named in a spec, never created"). Today's
   documents already name about ten study files that no longer exist (for
   example R60's `gold_breakout_drivers_result.md` and several in frozen
   specs); each gets a Removed-earlier row, found by searching git history.
   Every new path in the Moved table must exist; every path in either table
   must not.
3. **Every file opens with a plain description:** every `.py` under
   `studies/` and `scripts/` has a docstring whose **first line**, after an
   optional leading `name.py —`, describes what the file does in at least
   five words and contains none of the jargon in `tests/_plain_english.py`'s
   `BANNED` pattern. The underscore pattern (`BANNED_RAW`) is not applied:
   AGENTS rule 4 keeps technical names in code. Measured 2026-12-10: 4 files
   fail this today (`ccd1_arrival_lastweek.py`, `ccd1_gold_alert_budget.py`,
   `ccd1_level_break_budget.py`, `gold_program_screen.py`), all of them files
   this work renames anyway; none is on a scheduled path or pinned. Rewriting
   the rest of every docstring into plain English is **not** in this work: it
   would change pinned and scheduled-path files.
4. **Live code still independent:** the existing check in
   `test_gold_levels.py` is updated so the forbidden names include the new
   alert-design names as well as `ccd1_`.
5. **The GFH-1 fingerprint guard matches the file:** `GFH1_RUNNER_SHA` in
   `gold_fib_holds_v2_study.py` equals the sha256 of the moved
   `gold_fib_holds_study.py`. (The guard itself runs only in GFH-2's run-once
   full mode, which this work does not re-run; section 9.2.)
6. **No data lands inside the project:** `gold_fetch_guard.py` and the three
   15-minute and subhourly data scripts compute "the repo" as the folder above
   their own (`gold_fetch_guard.py` line 115). Moved one level down, that
   would let fetched data be written into the project. They switch to
   `study_paths.PROJECT_ROOT`, and the existing `test_gold_fetch_guard.py`
   check is extended to refuse an output folder anywhere under the project
   root from the new location.

## 9. Proof the move changed nothing (Gate 1 and Gate 2)

1. **Line-level diff check.** A scratch script lists, per moved file, every
   changed line. It must show pure renames (100% similarity in
   `git diff -M --stat`) or only header, path and import-name lines. The
   output goes in the validation_log entry.
2. **Same output before and after.** Run a fixed set of offline studies on the
   real archives (`~/intel_study_archives`) from `main` and from the branch,
   both through `scripts/reality_run.py script` (`--code <worktree>` for the
   branch), and diff their printed output. Lines that print the runner's own
   fingerprint are expected to differ and are listed.
   **Run-once studies are never re-run in full mode** (precedent: the BRK-1b
   docstring change, validation_log 2026-12-10, "Not re-run: the frozen run is
   run-once"). For those, use their non-final modes (`counts`, `check`) and a
   comparison of the parsed code with the header lines removed (AST), as
   BRK-1b did. The set, as a starting point: `gold_move_size_study`,
   `gold_breakout_study`, `gold_pullback_depth_study`, `gold_session_study`
   (exercises `CODE_PINS`), `alert_arrival_calibration` and `alert_levels_prototype`
   (the pair `test_gold_levels.py` ties to the live levels), plus the
   non-final modes of `gold_release_window_study` (event tables) and
   `gold_fib_holds_v2_study`. Before running any, the builder reads each
   study's docstring for a "runs once" rule; a study that has one is
   moved to the non-final-mode list, and the swap is stated.
3. **Mutation scripts still work:** run one (`gold_fib_holds_mutants.py`) from
   its new folder; it must report the same survivor count as on `main`.
4. **New tests can fail:** for each test in section 8, plant the violation
   (an unlisted folder, a dangling path, a file without a docstring, a
   forbidden import) and show it fails; revert, clear `__pycache__`, show it
   passes (`PYTHONDONTWRITEBYTECODE=1`).
5. **Live path untouched:** sha256 of the 9 live modules, `scripts/launchd/`,
   every script a scheduled job calls (`scheduled_*.sh`, `weekly_heartbeat.sh`,
   `live_guard.sh`, `notify.sh`, `briefing_catchup.py`, `briefing_view.py`,
   `notification_ledger.py`, `run_count.py`, `artifact_freshness.py`) and every
   ledger is identical on `main` and the branch. `reality_run.py briefing`
   runs from `main` and from the branch (`--code <worktree>`) back to back;
   both must pass (no failure marker), and their outputs must differ only in
   lines carrying the run time or a live price, which are listed. Any other
   difference stops the merge.
6. **Full suite green** on the branch, with the count compared to 1,015 plus
   the new tests.

## 10. Records that change

- **Fingerprints.** Studies whose bytes change get a table in the
  validation_log entry (file, old sha256 at `faeacc9`, new sha256, why). The
  two code guards are updated to the new fingerprints in the same commit:
  `GFH1_RUNNER_SHA` in `gold_fib_holds_v2_study.py`, and `CODE_PINS` if any
  pinned file changes (the design keeps all three byte-identical). The old
  bytes stay verifiable at their recorded commits in git history.
- **Documents updated to new paths:** `studies/README.md` (rewritten),
  `README.md`, `AGENTS.md` (free-zone paragraph and any study path),
  `foundation/*.md` (about 43 references; then rebuild the skill with
  `foundation/build_skill.sh`), `docs/gold_plan.md`,
  `docs/capability_inventory.md`, `docs/reports/*`, `docs/specs/README.md`
  (the index table only), `markups/README.md`, `scripts/week_ahead.py`,
  `scripts/README.md`.
- **Not edited:** frozen specs, old validation_log entries, `gold_levels.py`,
  ledgers, and the run records inside result and report files ("Script:
  studies/X.py at commit Y": the commit makes them exact). `MOVED_FILES.md`
  covers their old paths.
- **validation_log:** one new dated entry: what moved, the fingerprint table,
  the section 9 evidence, the suite count.

## 11. Outside this work (owner's decisions, listed so they are not lost)

- **Eight unmerged branches**, all made before the gold-only cleanup:
  `feat/briefing-cc1`, `feat/decision-reasoning`, `feat/gold-90day-review`,
  `feat/gold-arrival`, `feat/gold-case-nov-short`, `feat/release-warning`,
  `feat/gold-live-hardening` (LH-1), `feat/gold-quiet-range` (QRB-1, cites
  R60). Any that is kept will need its study paths updated after this merges.
  `feat/brk1b-docstring` is merged, so its worktree can be removed.
- **Local `main` is 2 commits ahead of GitHub** (`de40eaf`, `faeacc9`).

## 12. Calls made after the builder check (2026-12-10)

An independent reviewer read this design as its builder and raised four
questions. None needed the owner; each was settled as follows (my calls):
1. Docstring test: first line only, jargon pattern only (section 8.3), after
   measuring that this fails 4 files, all already being renamed.
2. Run-once studies are not re-run in full; non-final modes and a code
   comparison instead, and a test pins the GFH-1 fingerprint (sections 8.5, 9.2).
3. References to study files removed before this work get a "Removed
   earlier" table in `MOVED_FILES.md`; run records in result files stay word
   for word (sections 8.2, 10).
4. The briefing comparison lists lines that change with time or price;
   anything else stops the merge (section 9.5).
Added from the review: the data-fetch scripts' project-root check
(section 8.6).
Found while planning: the pinned session runner imports history_study_convert
from its own folder; it is started only through gold_session_study.py (its
usage line), which loads study_paths first, so the runner stays byte-identical
and is not started directly (the plan's Task 3 test lists it).

## 13. Left to the builder

- The exact wording of each folder `README.md` and of the new study map, in
  plain English, checked against `foundation/research_findings.md` for every
  study number and verdict.
- The order of commits (suggested: `study_paths.py` and its test; the moves
  with `git mv` and header edits, one topic per commit; the renames; the
  tests; the documents; the validation_log entry last).
- Which offline studies make up the section 9.2 set, if one of the named
  seven can't run offline.
