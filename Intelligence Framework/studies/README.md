# studies/: the gold research record

Standalone research scripts and their reports, all on gold (XAU_USD). They
are run by hand and are never imported by the live code. validation_log.md
and foundation/ cite them by file name. Studies retired on 2026-12-10, when
the repo became gold only (owner ruling), live only in git history.

Any study that calls OANDA must run through
`scripts/reality_run.py script studies/<name>.py`. That runs it in a temp
directory and fails if the project changed. Archive data lives outside the
repo, under `~/intel_study_archives`.

## Shared gold helpers (imported by the studies, never by live code)

| Module | What it holds |
|---|---|
| `gold_pullback_detector.py` | The first-pullback leg detector and its daily context (R39, R48, GLS-1, the program screen) |
| `gold_hourly_break_detector.py` | The hourly two-close breakout detector (R43) |
| `gold_level_break_detector.py` | Daily and weekly level breaks (R44) |
| `gold_session_data.py`, `gold_session_runner.py` | Study-day helpers and the session movement runner, code-pinned by `gold_session_study.py` |
| `gold_oanda_client.py`, `gold_fetch_guard.py` | The read-only OANDA candles client and the embargo-guarded fetches |
| `history_study_convert.py` | The approved weekend-candle conversion for STUDY data |

These were moved verbatim on 2026-12-10 out of retired modules; each one's
docstring names its source.

## Data

| Script | Report | What it makes |
|---|---|---|
| `brk1_data.py` | | BRK-1's two added data sets (EUR/USD, real yields), used by BRK-1b |
| `gold_m15_study_data.py` | | 15-minute STUDY candles (GPF-1) |
| `gold_subhourly_study_data.py`, `gold_subhourly_used_data.py`, `gold_subhourly_probe.py` | | Sub-hourly STUDY and USED candles, and what OANDA serves |
| `broker_financing_probe.py`, `metals_availability_probe.py` | | Read-only account probes: gold's financing and availability |
| `gold_spread_windows.py` | | Gold's quoted spread by Pacific clock window |
| | `leg_data_report.md` | Gold and the US-dollar legs: the data report |

Event tables: `us_events_2005_2013.csv`, `us_events_2021_2026.csv`,
`us_events_2026.csv`, `us_events_sources.json`,
`fomc_statement_times_2006_2013.csv`.

## Descriptive studies

| Script | Report |
|---|---|
| `gold_move_size_study.py` | `gold_move_size_report.md` |
| `gold_breakout_study.py` | `gold_breakout_report.md` |
| `gold_pullback_depth_study.py` | `gold_pullback_depth_report.md` |
| `gold_session_study.py` | `gold_session_report.md` |
| `gold_breakout_drivers_v2_study.py` | `gold_breakout_drivers_v2_result.md` |
| `gold_fib_holds_study.py`, `gold_fib_holds_v2_study.py` | `gold_fib_holds_result.md`, `gold_fib_holds_v2_result.md` |
| `gold_release_window_study.py` | `gold_release_window_result.md` |
| `gold_round_levels_study.py` | `gold_round_levels_result.md` |
| `gold_2026_release_reactions.py` | (prints) |
| `gold_ltf_structure_study.py` | `gold_ltf_structure_result.md` |
| `gold_gls1_inputs.py`, `gold_gls1_volatility.py`, `gold_gls1_window_financing.py` | (prints; GLS-1 inputs fixed before any outcome) |
| `timing_claims_sweep.py` | docs/reports/timing_claims_sweep.md |
| `candle_pattern_occurrence.py` | `candle_pattern_occurrence_result.md` |

## Rule tests

| Script | Report |
|---|---|
| `gold_morning_window_study.py` | `gold_morning_window_result.md` |
| `gold_fib_retest_study.py` | `gold_fib_retest_result.md` |
| `gold_pullback_fib_study.py` | `gold_pullback_fib_result.md` |
| `gold_pullback_tf_study.py` | `gold_pullback_tf_result.md` |
| `gold_structure_entry_study.py` | `gold_structure_entry_result.md` |
| `gold_entry_all_setups.py` | (post-hoc side check, learning only) |
| `gold_program_screen.py` | docs/reports/gold_program_screen.md |
| `gold_rule_costs.py` | (financing nights for the gold rule specs) |

Each `*_mutants.py` applies its spec's named mutants to a scratch copy of the
matching study and runs that study's tests against it.

## Alerts (CCD-1)

| Script | Report |
|---|---|
| `ccd1_prototype.py` | `ccd1_prototype_result.md` |
| `ccd1_arrival_calibration.py` | `ccd1_arrival_calibration_result.md` |
| `ccd1_gold_alert_budget.py` | `ccd1_gold_alert_budget_result.md` |
| `ccd1_level_break_budget.py` | `ccd1_level_break_budget_result.md` |
| `ccd1_arrival_lastweek.py` | `ccd1_arrival_lastweek_result.md`, `ccd1_arrival_lastweek_margin_result.md`, `ccd1_arrival_lastweek_level_break_result.md` |

## Chart markup

| Script | Note |
|---|---|
| `markup_swings.py` | Exact swing prices for the weekly hand markup (foundation/chart_reading_method.md) |
