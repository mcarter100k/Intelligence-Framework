# studies/: the gold research record

Every research script and its report, all on gold (XAU/USD), sorted by topic.
They are run by hand and are never imported by the live code. Each study's
number (R45, R61 …) is the one `foundation/research_findings.md` and
`validation_log.md` use; the verdicts below are copied from there in short,
and that file has the full numbers.

- **Looking for an old path?** Older documents, frozen specs and log entries
  name files as they were before 2026-12-10. `MOVED_FILES.md` lists where each
  one went.
- **Running a study:** anything that calls OANDA runs through
  `scripts/reality_run.py script studies/<folder>/<file>.py`, which runs it in
  a temp folder and fails if the project changed. Archive data lives outside
  the project, under `~/intel_study_archives`.
- **How studies find each other:** each one loads
  `shared_tools/study_paths.py` first, which puts every folder below on the
  import path. A study never counts folders to find the project.

Words used below: **descriptive** means it measures how gold behaves and is
not a trading rule; **refuted** means a rule was tested and lost;
**inconclusive** means no edge was shown either way.

## shared_tools/: code the studies reuse

| File | What it does |
|---|---|
| `study_paths.py` | Tells every study where the project and the other folders are |
| `gold_oanda_client.py`, `gold_fetch_guard.py` | Read-only OANDA candle client, and fetches that refuse the sealed 2014–2021 data |
| `history_study_convert.py` | The approved weekend-candle rule for the 2006–2013 data (code-pinned: never edit) |
| `gold_rule_costs.py` | How many financing nights a held trade pays |
| `gold_pullback_detector.py` | Finds gold's first pullback after a big move (R48, R50) |
| `gold_hourly_break_detector.py` | The hourly two-close breakout |
| `gold_level_break_detector.py` | Breaks of daily and weekly levels |
| `markup_swings.py` | The swing-high and swing-low rule the weekly chart markup uses |

## event_tables/: the release calendars studies read

US jobs, inflation and Fed release dates and times, 2005–2013 and 2021–2026,
each row with its source (`us_events_sources.json`), and the Fed statement
times for 2006–2013.

## getting_data/: fetching data and checking it

| File | What it does |
|---|---|
| `dollar_and_real_yield_data.py` | The dollar and real-yield data R61 uses |
| `gold_15_minute_study_data.py` | Gold 15-minute candles, 2006–2013 |
| `gold_subhourly_study_data.py`, `gold_subhourly_used_data.py`, `gold_subhourly_probe.py` | Gold 5- and 30-minute candles, and which ones OANDA serves |
| `broker_financing_probe.py`, `metals_availability_probe.py` | Read-only account checks: gold's financing and whether it is tradeable |
| `gold_spread_windows.py` | Gold's quoted spread by Pacific clock window |
| `desk_rules_history_data.py` | The CFTC's gold reports with the day each was published, and the recent prices and rates the desk-rules test uses |
| `gold_slow_trend_data.py` | Daily US dollar gold for 1975–2005, built from The Perth Mint's prices and Federal Reserve exchange rates, and Treasury bill returns |
| `gold_and_dollar_data_report.md` | The data report for gold and the dollar pairs |

## timing_and_move_size/: how far gold moves, and when

| Study | Question | Files | Verdict |
|---|---|---|---|
| R47 (2026-11-16) | How far does gold move, in percent of its price? | `gold_move_size_study.py`, `gold_move_size_report.md` | Descriptive: about 1.4–1.6% of price on a typical day |
| Session study (2026-11-10) | When during the day does gold move, 2021–2026? | `gold_session_study.py` (with its pinned `gold_session_runner.py` and `gold_session_data.py`), `gold_session_report.md` | Descriptive |
| Timing claims (2026-11-16) | Are the common "gold sets its high by …" claims more than chance? | `timing_claims_sweep.py`, report in `docs/reports/timing_claims_sweep.md` | Compared with chance; "high set by 7 AM" is within chance (uninformative) |
| R49, GMW-1 (2026-11-17) | Does gold's 4–7 AM PT move carry on, or reverse, to 1:00 PM PT? | `gold_morning_window_study.py`, `gold_morning_window_result.md` | Refuted (both ways) |

## pullbacks_and_fibs/: pullback depth and the owner's Fibonacci setups

| Study | Question | Files | Verdict |
|---|---|---|---|
| R48 (2026-11-16) | How deep does gold's first pullback go? | `gold_pullback_depth_study.py`, `gold_pullback_depth_report.md` | Descriptive: most reach 38.2%; not tradeable |
| R52 (2026-12-06) | The owner's break-and-retest with Fibonacci targets | `gold_fib_retest_study.py`, `_result.md`, `_mutants.py` | Inconclusive, right at the refuted line: no edge shown |
| R53 (2026-12-07) | The owner's pullback into the Fibonacci with a 15-minute entry | `gold_pullback_fib_study.py`, `_result.md`, `_mutants.py` | Inconclusive: the 15-minute entry did no better than a resting order at 38.2% |
| R54 (2026-12-07) | Which entry timeframe beats a resting order? | `gold_pullback_tf_study.py`, `_result.md`, `_mutants.py` | None did: 5-minute A refuted; 5-minute C, 30-minute A and C, and 1-hour A inconclusive; 1-hour C insufficient (12 pairs) |
| R55 (2026-12-08) | The owner's structure entry with a structure stop | `gold_structure_entry_study.py`, `_result.md`, `_mutants.py`; side check `gold_entry_all_setups.py` | Refuted as pre-registered, qualified: the comparison was biased against the structure entry, so it is not shown to be worse; neither entry made money |
| R58, GFH-1 (2026-12-09) | Do pullbacks hold at Fibonacci levels more than at the prices next to them? | `gold_fib_holds_study.py`, `_result.md`, `_mutants.py` | Descriptive: no, they do not |
| R64, GPF-4 (2026-12-17) | The owner's pullback only on the 12-month trend's side, two ways out | `gold_fib_with_trend_study.py`, `_result.md`, `_mutants.py` | GO ON, both ways (a screen on prices already seen): not ruled out, not proven |
| R59, GFH-2 (2026-12-09) | GFH-1 again on weekend-corrected bars | `gold_fib_holds_v2_study.py`, `_result.md`, `_mutants.py` | R58 stands |
| CNF-1 counts (2026-12-21) | Do stacked lines turn gold more often, or more precisely, than a single line? | `gold_confluence_study.py` (counts step only); record in `docs/specs/gold_confluence_spec.md` §8.1 | Stopped at the counts step: every primary cell INSUFFICIENT (too few stacked touches to test) |

## lower_timeframe_structure/: 4-hour breaks entered on smaller charts

| Study | Question | Files | Verdict |
|---|---|---|---|
| R50, GLS-1 (2026-11-17) | Gold's 30-, 15- and 5-minute structure, 2021–2026 | `gold_lower_timeframe_structure_study.py`, `_result.md`; inputs fixed before any outcome in `gold_lower_timeframe_inputs.py`, `gold_lower_timeframe_volatility.py`, `gold_lower_timeframe_window_financing.py`; report in `docs/reports/gold_ltf_structure_report.md` | Descriptive, not tradeable |

## breakouts_and_levels/: breakouts, what surrounds them, round numbers

| Study | Question | Files | Verdict |
|---|---|---|---|
| R45 (2026-11-14) | Do gold's breaks of a daily swing hold? | `gold_breakout_study.py`, `gold_breakout_report.md` | Descriptive: a wick through failed 2 in 3 times in 2021–26; a daily close beyond still came back inside about 4 in 10 times |
| R56 (2026-12-09) | Do round numbers stop gold? | `gold_round_levels_study.py`, `_result.md` | Descriptive: no barrier this data can see |
| R61, BRK-1b (2026-12-10; replaces R60) | What is around gold's breakouts, and does it change whether they hold? | `gold_breakout_drivers_v2_study.py`, `_result.md`, `_mutants.py`; data from `getting_data/dollar_and_real_yield_data.py` | Descriptive: the dollar and the big trend do not change how often 4-hour breaks hold, once direction and size are allowed for |

## news_and_releases/: gold around US releases

| Study | Question | Files | Verdict |
|---|---|---|---|
| R57, GRW-1 (2026-12-09) | How does gold move around jobs, inflation and Fed releases? | `gold_release_window_study.py`, `_result.md` | Descriptive: a measured stand-aside window and a spread spike; no direction carry-on |
| 2026 reactions (2026-11-16) | How did gold react to each 2026 release? | `gold_2026_release_reactions.py` (prints) | Counts only |

## candle_patterns/: candle shapes on gold

| Study | Question | Files | Verdict |
|---|---|---|---|
| R51 (2026-11-30) | How often do candlestick patterns fire on gold, and how much of it is pennies? | `candle_pattern_occurrence.py`, `_result.md` | Descriptive; closes the candlestick question |

## briefing_alert_design/: how the briefing's levels and alerts were designed

The measurements behind the levels and alerts in the morning BRIEFING (spec
`docs/specs/configuration_detector_spec.md`, code name CCD-1, owner rulings
of 2026-11-17). The live `gold_levels.py` was ported from the first two and
is tested to give the same answer on the same bars.

| File | What it measured |
|---|---|
| `alert_levels_prototype.py`, `_result.md` | The level-finding rules, prototyped before the live code |
| `alert_arrival_calibration.py`, `_result.md` | How often an "arrived at a level" alert would fire |
| `alert_count_budget.py`, `_result.md` | How many alerts a week each level list would send |
| `level_break_alert_budget.py`, `_result.md` | How often an arrival level then closes through |
| `alert_arrival_last_week.py` and its three `_result.md` files | The chosen alerts replayed over a real week |

## rule_screens/: screens across several rules at once

| File | What it does |
|---|---|
| `gold_strategy_screen.py` | Counts how often each proposed gold rule occurs (owner rulings of 2026-11-17); report in `docs/reports/gold_program_screen.md` |
| `desk_rules_history_study.py` | Do the four live desk rules say where gold goes next, on history since 2006? (R62, DRH-1, `docs/specs/desk_rules_history_spec.md`; `_result.md`). All four REFUTED: the dollar and real rates move with gold the same day, not ahead of it |
| `gold_slow_trend_study.py` | Does gold's own 12-month direction pay, after costs, since 1976? (GST-1, R63, `docs/specs/gold_slow_trend_spec.md`; `_result.md`). SUPPORTED: +6.0% a year above bills in 1976–2005, Sharpe 0.53; not VALIDATED |

Each `*_mutants.py` breaks its study on purpose, one named fault at a time,
in a scratch copy of the project, and checks that the study's tests catch
every fault.
