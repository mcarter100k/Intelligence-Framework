# Where the study files went

On 2026-12-10/11 `studies/` was split into topic folders and the files with coded names
were given plain ones (`docs/specs/studies_reorganization_design.md`). Older documents,
frozen specs, run records and log entries still use the old paths on purpose: their words
are part of the record and are not rewritten. Use this page to find where a file went.

A file's history follows it: `git log --follow <new path>` shows its commits before the move.
`tests/test_no_dangling_study_paths.py` checks this page against every document.

## Moved

| Old path | New path |
|---|---|
| `studies/gold_*` | `studies/*/gold_*` (every gold study is now in a topic folder) |
| `studies/brk1_data.py` | `studies/getting_data/dollar_and_real_yield_data.py` |
| `studies/broker_financing_probe.py` | `studies/getting_data/broker_financing_probe.py` |
| `studies/candle_pattern_occurrence.py` | `studies/candle_patterns/candle_pattern_occurrence.py` |
| `studies/candle_pattern_occurrence_result.md` | `studies/candle_patterns/candle_pattern_occurrence_result.md` |
| `studies/ccd1_arrival_calibration.py` | `studies/briefing_alert_design/alert_arrival_calibration.py` |
| `studies/ccd1_arrival_calibration_result.md` | `studies/briefing_alert_design/alert_arrival_calibration_result.md` |
| `studies/ccd1_arrival_lastweek.py` | `studies/briefing_alert_design/alert_arrival_last_week.py` |
| `studies/ccd1_arrival_lastweek_level_break_result.md` | `studies/briefing_alert_design/alert_arrival_last_week_level_break_result.md` |
| `studies/ccd1_arrival_lastweek_margin_result.md` | `studies/briefing_alert_design/alert_arrival_last_week_margin_result.md` |
| `studies/ccd1_arrival_lastweek_result.md` | `studies/briefing_alert_design/alert_arrival_last_week_result.md` |
| `studies/ccd1_gold_alert_budget.py` | `studies/briefing_alert_design/alert_count_budget.py` |
| `studies/ccd1_gold_alert_budget_result.md` | `studies/briefing_alert_design/alert_count_budget_result.md` |
| `studies/ccd1_level_break_budget.py` | `studies/briefing_alert_design/level_break_alert_budget.py` |
| `studies/ccd1_level_break_budget_result.md` | `studies/briefing_alert_design/level_break_alert_budget_result.md` |
| `studies/ccd1_prototype.py` | `studies/briefing_alert_design/alert_levels_prototype.py` |
| `studies/ccd1_prototype_result.md` | `studies/briefing_alert_design/alert_levels_prototype_result.md` |
| `studies/fomc_statement_times_2006_2013.csv` | `studies/event_tables/fomc_statement_times_2006_2013.csv` |
| `studies/gold_2026_release_reactions.py` | `studies/news_and_releases/gold_2026_release_reactions.py` |
| `studies/gold_breakout_drivers_v2_mutants.py` | `studies/breakouts_and_levels/gold_breakout_drivers_v2_mutants.py` |
| `studies/gold_breakout_drivers_v2_result.md` | `studies/breakouts_and_levels/gold_breakout_drivers_v2_result.md` |
| `studies/gold_breakout_drivers_v2_study.py` | `studies/breakouts_and_levels/gold_breakout_drivers_v2_study.py` |
| `studies/gold_breakout_report.md` | `studies/breakouts_and_levels/gold_breakout_report.md` |
| `studies/gold_breakout_study.py` | `studies/breakouts_and_levels/gold_breakout_study.py` |
| `studies/gold_entry_all_setups.py` | `studies/pullbacks_and_fibs/gold_entry_all_setups.py` |
| `studies/gold_fetch_guard.py` | `studies/shared_tools/gold_fetch_guard.py` |
| `studies/gold_fib_holds_mutants.py` | `studies/pullbacks_and_fibs/gold_fib_holds_mutants.py` |
| `studies/gold_fib_holds_result.md` | `studies/pullbacks_and_fibs/gold_fib_holds_result.md` |
| `studies/gold_fib_holds_study.py` | `studies/pullbacks_and_fibs/gold_fib_holds_study.py` |
| `studies/gold_fib_holds_v2_mutants.py` | `studies/pullbacks_and_fibs/gold_fib_holds_v2_mutants.py` |
| `studies/gold_fib_holds_v2_result.md` | `studies/pullbacks_and_fibs/gold_fib_holds_v2_result.md` |
| `studies/gold_fib_holds_v2_study.py` | `studies/pullbacks_and_fibs/gold_fib_holds_v2_study.py` |
| `studies/gold_fib_retest_mutants.py` | `studies/pullbacks_and_fibs/gold_fib_retest_mutants.py` |
| `studies/gold_fib_retest_result.md` | `studies/pullbacks_and_fibs/gold_fib_retest_result.md` |
| `studies/gold_fib_retest_study.py` | `studies/pullbacks_and_fibs/gold_fib_retest_study.py` |
| `studies/gold_gls1_inputs.py` | `studies/lower_timeframe_structure/gold_lower_timeframe_inputs.py` |
| `studies/gold_gls1_volatility.py` | `studies/lower_timeframe_structure/gold_lower_timeframe_volatility.py` |
| `studies/gold_gls1_window_financing.py` | `studies/lower_timeframe_structure/gold_lower_timeframe_window_financing.py` |
| `studies/gold_hourly_break_detector.py` | `studies/shared_tools/gold_hourly_break_detector.py` |
| `studies/gold_level_break_detector.py` | `studies/shared_tools/gold_level_break_detector.py` |
| `studies/gold_ltf_structure_result.md` | `studies/lower_timeframe_structure/gold_lower_timeframe_structure_result.md` |
| `studies/gold_ltf_structure_study.py` | `studies/lower_timeframe_structure/gold_lower_timeframe_structure_study.py` |
| `studies/gold_m15_study_data.py` | `studies/getting_data/gold_15_minute_study_data.py` |
| `studies/gold_morning_window_result.md` | `studies/timing_and_move_size/gold_morning_window_result.md` |
| `studies/gold_morning_window_study.py` | `studies/timing_and_move_size/gold_morning_window_study.py` |
| `studies/gold_move_size_report.md` | `studies/timing_and_move_size/gold_move_size_report.md` |
| `studies/gold_move_size_study.py` | `studies/timing_and_move_size/gold_move_size_study.py` |
| `studies/gold_oanda_client.py` | `studies/shared_tools/gold_oanda_client.py` |
| `studies/gold_program_screen.py` | `studies/rule_screens/gold_strategy_screen.py` |
| `studies/gold_pullback_depth_report.md` | `studies/pullbacks_and_fibs/gold_pullback_depth_report.md` |
| `studies/gold_pullback_depth_study.py` | `studies/pullbacks_and_fibs/gold_pullback_depth_study.py` |
| `studies/gold_pullback_detector.py` | `studies/shared_tools/gold_pullback_detector.py` |
| `studies/gold_pullback_fib_mutants.py` | `studies/pullbacks_and_fibs/gold_pullback_fib_mutants.py` |
| `studies/gold_pullback_fib_result.md` | `studies/pullbacks_and_fibs/gold_pullback_fib_result.md` |
| `studies/gold_pullback_fib_study.py` | `studies/pullbacks_and_fibs/gold_pullback_fib_study.py` |
| `studies/gold_pullback_tf_mutants.py` | `studies/pullbacks_and_fibs/gold_pullback_tf_mutants.py` |
| `studies/gold_pullback_tf_result.md` | `studies/pullbacks_and_fibs/gold_pullback_tf_result.md` |
| `studies/gold_pullback_tf_study.py` | `studies/pullbacks_and_fibs/gold_pullback_tf_study.py` |
| `studies/gold_release_window_result.md` | `studies/news_and_releases/gold_release_window_result.md` |
| `studies/gold_release_window_study.py` | `studies/news_and_releases/gold_release_window_study.py` |
| `studies/gold_round_levels_result.md` | `studies/breakouts_and_levels/gold_round_levels_result.md` |
| `studies/gold_round_levels_study.py` | `studies/breakouts_and_levels/gold_round_levels_study.py` |
| `studies/gold_rule_costs.py` | `studies/shared_tools/gold_rule_costs.py` |
| `studies/gold_session_data.py` | `studies/timing_and_move_size/gold_session_data.py` |
| `studies/gold_session_report.md` | `studies/timing_and_move_size/gold_session_report.md` |
| `studies/gold_session_runner.py` | `studies/timing_and_move_size/gold_session_runner.py` |
| `studies/gold_session_study.py` | `studies/timing_and_move_size/gold_session_study.py` |
| `studies/gold_spread_windows.py` | `studies/getting_data/gold_spread_windows.py` |
| `studies/gold_structure_entry_mutants.py` | `studies/pullbacks_and_fibs/gold_structure_entry_mutants.py` |
| `studies/gold_structure_entry_result.md` | `studies/pullbacks_and_fibs/gold_structure_entry_result.md` |
| `studies/gold_structure_entry_study.py` | `studies/pullbacks_and_fibs/gold_structure_entry_study.py` |
| `studies/gold_subhourly_probe.py` | `studies/getting_data/gold_subhourly_probe.py` |
| `studies/gold_subhourly_study_data.py` | `studies/getting_data/gold_subhourly_study_data.py` |
| `studies/gold_subhourly_used_data.py` | `studies/getting_data/gold_subhourly_used_data.py` |
| `studies/history_study_convert.py` | `studies/shared_tools/history_study_convert.py` |
| `studies/leg_data_report.md` | `studies/getting_data/gold_and_dollar_data_report.md` |
| `studies/markup_swings.py` | `studies/shared_tools/markup_swings.py` |
| `studies/metals_availability_probe.py` | `studies/getting_data/metals_availability_probe.py` |
| `studies/timing_claims_sweep.py` | `studies/timing_and_move_size/timing_claims_sweep.py` |
| `studies/us_events_2005_2013.csv` | `studies/event_tables/us_events_2005_2013.csv` |
| `studies/us_events_2021_2026.csv` | `studies/event_tables/us_events_2021_2026.csv` |
| `studies/us_events_2026.csv` | `studies/event_tables/us_events_2026.csv` |
| `studies/us_events_sources.json` | `studies/event_tables/us_events_sources.json` |

Test files renamed to match (listed for readers; the check above looks at `studies/` paths only):

| Old test | New test |
|---|---|
| `tests/test_brk1_data.py` | `tests/test_dollar_and_real_yield_data.py` |
| `tests/test_ccd1_arrival.py` | `tests/test_alert_arrival_calibration.py` |
| `tests/test_ccd1_prototype.py` | `tests/test_alert_levels_prototype.py` |
| `tests/test_gold_gls1_inputs.py` | `tests/test_gold_lower_timeframe_inputs.py` |
| `tests/test_gold_gls1_volatility.py` | `tests/test_gold_lower_timeframe_volatility.py` |
| `tests/test_gold_gls1_window_financing.py` | `tests/test_gold_lower_timeframe_window_financing.py` |
| `tests/test_gold_ltf_structure_study.py` | `tests/test_gold_lower_timeframe_structure_study.py` |

## Removed earlier

Study files that older documents name but that were removed before this reorganization,
with the commit that removed each (`git show <commit>^:<path>` shows the file).

| Path | Removed in |
|---|---|
| `studies/gold_breakout_drivers_result.md` | `5ae3e09` (R60's result, replaced by R61: `studies/breakouts_and_levels/gold_breakout_drivers_v2_result.md`) |
| `studies/first_pullback_study.py` | `f364cf0` (gold-only cleanup; its gold detector is `studies/shared_tools/gold_pullback_detector.py`) |
| `studies/shadow_cost_regrade.py` | `f364cf0` (gold-only cleanup; gold financing is `studies/shared_tools/gold_rule_costs.py`) |
| `studies/history_monday_open_check.py` | `35f320b` (gold-only cleanup) |
| `studies/m15_study_data.py` | `35f320b` (gold-only cleanup; gold's is `studies/getting_data/gold_15_minute_study_data.py`) |
| `studies/stage2_gate_report.md` | `35f320b` (gold-only cleanup) |
| `studies/data_cache/` | never tracked: an empty, git-ignored leftover folder in the live checkout, deleted 2026-12-11 on the owner's word ("yes, delete the empty folder"); nothing creates it |
| `studies/gold_news_continuation_result.md` | named in a spec, never created |
| `studies/gold_trend_pullback_result.md` | named in a spec, never created |
| `studies/post_release_continuation_result.md` | named in a spec, never created |
