# GPF-7 1-hour pullback runner Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build the GPF-7 study runner (`counts`, `check`, `full`) and its tests, then run `check` and `counts` on real prices. `full` is built but NOT run (it waits for the review and the freeze).

**Architecture:** A new study file runs GPF-4 Way 1's trade loop with the chart as a parameter (`Chart` settings: timeframe, swing k, bar length, wait, hold, random window). At the 4-hour settings it must match the frozen GPF-4 runner trade for trade. Every frozen runner (GPF-1, FRT-1, GPF-4, GST-1) is imported and never edited.

**Tech Stack:** Python 3 standard library and the project's study helpers; pytest; `scripts/reality_run.py` for real-data runs.

**Paths:** the new study files below (`pullbacks_and_fibs/gold_h1_...`) live under the project's `studies/` folder; the prefix is left off until they exist, so the dangling-path test stays strict.

**Spec:** `docs/specs/gold_h1_pullback_spec.md` (GPF-7 rev 0, approved 26 Dec 2026). Design: `docs/superpowers/specs/2026-12-25-gold-toolbox-design.md`.

## Global Constraints

- Free zone only: `studies/pullbacks_and_fibs/`, `tests/`, docs. No protected file, ledger, log or live job is touched (AGENTS.md).
- Never read gold 2014-01-01 to 2021-04-26. Load bars only through `gold_fib_with_trend_study.load_bars` (it cuts to `F.GOLD_START` and `LAST`).
- Frozen runners are imported unchanged: `gold_fib_with_trend_study` (W), `gold_pullback_fib_study` (P), `gold_fib_retest_study` (F), `gold_slow_trend_study` (T).
- Pads 0.05 / 0.02 daily ATR (`P.STOP_BUF_ATR`, `P.TP_OFF_ATR`), 1:3 rule `F.MIN_RR`, spread `W.SPREAD_PCT` = 0.0002 of price round trip, other spreads `W.OTHER_SPREADS`.
- 1-hour chart: k = 5, wait 30 one-hour bars, hold 30 archive 1-hour bars, random window 120. 4-hour chart: k = 4, 30, 120, 480.
- Decision: 20,000 resamples, seed 7, one-sided 90%; TOO FEW under 20 trades; line = max(0.10, round(0.5 × 2.1 ÷ √(trades a year), 2)); GO ON also needs the mean above zero in each span, else MIXED.
- The suite runs in the worktree, never the live checkout: `PYTHONDONTWRITEBYTECODE=1 "/Users/quis/Intelligence Framework/venv/bin/python" -m pytest -q -p no:cacheprovider`. Read RC and grep `##ALERT##` before any commit.
- Real-data runs only via `scripts/reality_run.py --no-env --code /Users/quis/wt-tb script <runner> <mode> <archive>`, run from the live project. Its output must say "project files: UNCHANGED".
- Explicit `git add` per file; commit trailer `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>`.

## Review Focus

1. **Missing 1-hour bars** (weekend rule, holidays): the wait and hold count bars on the archive's own index, not clock hours. A 30-bar hold across a weekend ends 30 trading bars later.
2. **The daily 2–3 PM PT break and DST days:** a 1-hour hold that spans the break or a DST switch still ends on the 30th archive 1-hour bar. The side's 2 PM PT clock follows DST.
3. **Two setups in the same hour on opposite sides:** they are ordered by time, long first, as in P. Only the slot decides which is taken.
4. **A setup before the first 15-minute bar, or with no ATR yet:** it is counted as "no range or swing yet", never traded.
5. **A swing confirmed on the break bar itself:** a swing needs k = 5 later bars before it counts. A break on the 5th bar after the swing is not a setup.

---

### Task 1: The chart-agnostic trade loop

**Files:**
- Create: `pullbacks_and_fibs/gold_h1_pullback_study.py`
- Test: `tests/test_gold_h1_pullback.py`

**Interfaces:**
- Consumes: W.`load_bars`, `side_at`, `next_change`, `spread_of`, `place`, `reprice`; P.`levels`, `wait_touch`, `C.session_day`; F.`find_setups`, `swing_highs`, `mirror`, `manage`, `financing`, `r_value`, `session_table`, `atr_before`, `H1BAR`, `NEVER`.
- Produces:
  - `Chart = namedtuple("Chart", "tf k bar wait hold window")`; `CHART = {"H4": Chart("H4", 4, timedelta(hours=4), 30, 120, 480), "H1": Chart("H1", 5, timedelta(hours=1), 30, 30, 120)}`
  - `build_setups(bars, sess, ch) -> list[dict]`: P.build_setups with `ch.k`, `ch.bar`, `ch.wait` in place of K4, H4BAR and WINDOW_H4. Same keys and order.
  - `last_bar(i, q_times, h1_times, ch) -> int`: W.last_bar for Way 1 with `ch.hold`.
  - `run(ed, ch, rates, sides, spread=None, against=False, mode="full") -> (list[dict], Counter)`: W.run_way's Way 1 path. Setups come from `ed[ch.tf]`, and the least-mode deadline is the close of the `ch.wait`-th `ch.tf` bar after the touch.

- [ ] **Step 1: Write the failing tests.** Copy the test file's helpers from `tests/test_gold_fib_with_trend.py` (`agg`, `era_of`, `walk`, `walks`, `planted`, with `planted` patching `S.build_setups`). Then add:
  - `test_h4_settings_are_gpf4_way1` (the trade for trade equality behind spec 2.4): for each of the three walks and for sides in (UP, DOWN, None) and mode in ("full", "most", "least"), `[(t["t_in"], t.get("t_out"), t.get("how"), round(t.get("r", 0), 9)) for t in S.run(ed, S.CHART["H4"], RATES, sides, mode=m)[0]]` equals the same from `W.run_way(ed, 1, RATES, sides, mode=m)[0]`, and the Counters are equal.
  - `test_h1_swing_needs_five_bars_each_side`: a 1-hour high beaten by bar +5 is not a swing. With k = 5 the break on bar +6 is a setup and the break on bar +5 is not.
  - `test_h1_wait_is_30_one_hour_bars`: the touch deadline = open of 1-hour bar (break_i + 30) + 1 h. A touch on the last 15-minute bar before it fills; one at the deadline gives "no pullback in time".
  - `test_h1_time_exit_is_the_30th_archive_hour`: a fill at 10:15 with flat prices exits at the close of the 15-minute bar ending with the 30th 1-hour bar after the fill hour. With a 6-hour gap in the bars, the exit is 30 bars later, not 30 clock hours (Review Focus 1).
  - `test_one_to_three_edge_on_a_67_dollar_leg`: ATR 100, A 3600, price 3600-scale spread. B = 3667 enters; B = 3640 gives "below 1:3".
  - `test_side_flip_cancels_a_waiting_h1_order`, `test_unknown_side_not_taken`, `test_sell_is_the_mirror_on_h1`, `test_no_look_ahead_h1` (truncating the bars after any order time leaves the setups before it unchanged), `test_setup_before_data_or_without_atr_is_counted` (Review Focus 4), `test_same_hour_both_sides_long_first` (Review Focus 3), `test_dst_switch_hold` (a hold across 8 Mar 2026 ends on the 30th bar; Review Focus 2).

- [ ] **Step 2: Run the tests and see them fail.**
  Run: `PYTHONDONTWRITEBYTECODE=1 "/Users/quis/Intelligence Framework/venv/bin/python" -m pytest -q -p no:cacheprovider tests/test_gold_h1_pullback.py`
  Expected: errors on import (`gold_h1_pullback_study` not found).

- [ ] **Step 3: Implement `Chart`, `CHART`, `build_setups`, `last_bar` and `run`.** The module header names the spec and imports W, P, F, T as W does. `build_setups` is P.build_setups's loop with the chart's k, bar and wait. `run` is W.run_way restricted to Way 1, with `P.build_setups(ed["H4"], ...)` replaced by `build_setups(ed[ch.tf], F.session_table(ed["D"]), ch)`, `W.last_bar` replaced by `last_bar(..., ch)`, and `P.signal_deadline` replaced by the close of the `ch.wait`-th bar of `ed[ch.tf]` after the touch.

- [ ] **Step 4: Run the tests and see them pass.** Same command. Expected: all pass.

- [ ] **Step 5: Commit** `pullbacks_and_fibs/gold_h1_pullback_study.py` and `tests/test_gold_h1_pullback.py`: "GPF-7 Task 1: the trade loop with the chart as a setting; matches GPF-4 Way 1 at the 4-hour settings".

### Task 2: Counts, the line and TOO FEW (no outcomes)

**Files:** Modify the runner and its test file.

**Interfaces:**
- Produces:
  - `line_for(trades_a_year: float) -> float`
  - `YEARS = {"STUDY": ..., "USED": ...}`: years of setups per span, computed from each span's first and last bar times.
  - `overlapping(h1_setups, h4_setups) -> int`: H1 setups whose order time falls inside a same-side H4 setup's [order_t, touch_deadline).
  - `count_lines(data, sides) -> list[str]`: per span, setups with / against / unknown, most and least fills with buys and sells, below 1:3, median leg (B0 − A) in dollars and in ATRs, overlap. Then trades a year, the line, and TOO FEW when least < 20 (and "sells too few" when the sells' least < 20).
  - `counts(archive)`: prints `count_lines` plus `spot_lines`.
  - `spot_lines(data, sides, n=5, seed=7) -> list[str]`: n fills drawn with `random.Random(seed)` from the most-mode list. Each line shows the swing bar, break bar, A, frozen B, Z, stop, target and fill bar, with the raw 1-hour and 15-minute rows between swing and fill, for working by hand.

- [ ] **Step 1: Write the failing tests:**
  - `test_line_formula_and_floor`: `line_for(25) == 0.21`, `line_for(20) == 0.23`, `line_for(40) == 0.17`, `line_for(80) == 0.12`, `line_for(400) == 0.10`.
  - `test_counts_read_no_outcome`: monkeypatch `F.manage` and `F.financing` to raise. `count_lines` on the walks still returns, and no line contains "R," or "average".
  - `test_too_few_said_below_20`: with `run` patched to return 19 trades in least mode, `count_lines` contains "TOO FEW"; with 20 it doesn't.
  - `test_overlap_counts_same_side_inside_window_only`: three planted H1 setups (inside the window, opposite side, after the deadline) give 1.
  - `test_spot_lines_are_repeatable_and_show_raw_rows`: the same seed gives the same lines, and each block holds the fill bar's raw row.

- [ ] **Step 2: Run them and see them fail** (AttributeError on the missing names).

- [ ] **Step 3: Implement** `line_for`, `YEARS`, `overlapping`, `count_lines`, `spot_lines` and `counts`, using `run(..., mode="most"|"least")`. Trades a year = (least + most) ÷ 2 ÷ (YEARS["STUDY"] + YEARS["USED"]), summed over spans.

- [ ] **Step 4: Run and see them pass**, then commit both files: "GPF-7 Task 2: counts step, the line, TOO FEW, spot-check printout".

### Task 3: Decision, report and the guarded `full`

**Files:** Modify the runner and its test file.

**Interfaces:**
- Produces:
  - `decide(by_span: dict[str, list[float]], line: float) -> tuple[str, float | None]`: "TOO FEW" if fewer than 20 trades in total. Otherwise the 90% upper bound over all trades (`F.bootstrap_upper_bound`, 20,000, seed 7); "STOP" if it is below the line; "MIXED" if any span's mean is ≤ 0; else "GO ON".
  - `add_random(trades, ed, ch, rates, sides, n=200, seed=7)`: W.add_random with `ch.window` and `last_bar(..., ch)`.
  - `year_facts(daily_bars) -> dict[int, tuple[float, float]]`: (gold's change over the year in %, the median daily high−low as a % of close).
  - `report_lines(data, rates, sides, line, head) -> list[str]`: the decision; each span; buys and sells with their own bounds; against the trend; without the best and best ten; worst drop and longest losing streak; exits by kind; hours held; other spreads; by year with `year_facts`; random entries and the difference; the share of H1 trades filled while a same-side GPF-4 Way 1 trade (`run(..., CHART["H4"], ...)`) was open, and both tools by month. It never prints "SUPPORTED".
  - `full` also prints `spot_lines` for five trades drawn with seed 7 from the run's trades, from the swing to the exit, for working by hand after the run (spec 2.9 item 4).
  - `LINE = None`, `SPEC_SHA = None`, `CODE_SHA = None`, `DATA_SHA = None` until the freeze. `full(archive)` refuses while any is None or differs (W.full's guards, with its own marker and report under `~/intel_study_archives/gold_h1_pullback/`).

- [ ] **Step 1: Write the failing tests:**
  - `test_decide_words`: [ ] → TOO FEW; 19 values → TOO FEW; 40 values all +2.0 split 20/20 → GO ON; 40 values of −1.0 → STOP; span A all +3.0 and span B all −0.2 with the total bound above the line → MIXED.
  - `test_random_window_is_120_hours_on_h1`: the pool ends at the 120th archive hour after the fill.
  - `test_year_facts_by_hand`: two made-up years with known closes and ranges.
  - `test_report_never_says_supported_and_shows_both_spans`.
  - `test_full_refuses_until_frozen_and_twice` (as W's test).
  - `test_code_pins_are_exactly_the_project_files_the_run_loads` (as W's test, once pins exist; until then it asserts `CODE_SHA is None`).

- [ ] **Step 2: Run them and see them fail.**
- [ ] **Step 3: Implement.**
- [ ] **Step 4: Run them and see them pass**, then commit: "GPF-7 Task 3: decision with the both-spans rule, report, guarded full".

### Task 4: Planted faults, the real-price check and the counts

**Files:**
- Create: `pullbacks_and_fibs/gold_h1_pullback_mutants.py` (pattern: `gold_fib_with_trend_mutants.py`).
- Modify: `docs/specs/gold_h1_pullback_spec.md` (§2.6 and §2.8 results, written in, no other change).

- [ ] **Step 1: Write the mutants.** At least 12, each a one-line `(old, new)` substitution that must match exactly once:
  - k 5→4 on H1;
  - wait 30→29;
  - hold 30→31;
  - random window 120→480;
  - the H1 bar length 1 h→4 h;
  - the 1:3 rule removed;
  - the floor 0.10 removed;
  - 0.5→0.4 in the line;
  - MIXED never returned;
  - the span check using ≥ 0 where it should use > 0;
  - overlap ignoring the side;
  - TOO FEW at 19.
- [ ] **Step 2: Run them.** `"/Users/quis/Intelligence Framework/venv/bin/python" pullbacks_and_fibs/gold_h1_pullback_mutants.py`. Expected: the clean copy passes first and last, every mutant is killed, and the exit code is 0. A survivor means a test is strengthened and the mutants run again.
- [ ] **Step 3: Full suite in the worktree.** Expected: RC 0, 0 `##ALERT##`. Commit the mutant file.
- [ ] **Step 4: Real-price check (spec 2.4).** Add `check(archive)`: the real data's `run(..., CHART["H4"], ...)` against `W.run_way(..., 1, ...)` with the real sides, trade for trade, per span, printing counts and means. Expected: equal, 194 trades +0.336R and 122 trades +0.522R. Command: `reality_run.py --no-env --code /Users/quis/wt-tb script pullbacks_and_fibs/gold_h1_pullback_study.py check ~/intel_study_archives` (the archive CNF-1 and GPF-4 read), project UNCHANGED.
- [ ] **Step 5: Counts (spec 2.6).** The same command with `counts`. Work the five spot fills by hand from the raw rows printed: swing, A, B, Z, stop, target, fill. Write the counts, trades a year, the line and the strength row into spec §2.6/§2.8, recomputed from the output, never by eye.
- [ ] **Step 6: Suite, then commit** the spec and the runner's `check`: "GPF-7 counts step: <result in a few words>".
- [ ] **Step 7: Stop.** Report to the owner. The independent review, the freeze and `full` wait for their yes.
