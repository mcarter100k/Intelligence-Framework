# Intelligence Framework

A research and briefing framework for gold (XAU_USD) on OANDA data. Gold is
not tradeable on the OANDA account, so it is a paper and markup chart: the
framework reads it, briefs the owner every trading morning at 3:45 AM PT, and
tests trading ideas on gold's history before anything is trusted. Rules for
working here are in [AGENTS.md](AGENTS.md); the evidence record is
[validation_log.md](validation_log.md).

Until 2026-12-10 the framework also traded two currency pairs. The owner
ruled it gold only that day; that earlier work is in git history.

## Where things are

| Folder | What is in it |
|---|---|
| project root | The live code (the Python modules below), the evidence ledgers (`*.csv`) and `validation_log.md` |
| `desks/` | The information desks: six sources of gold information (rates, the dollar, positioning, the chart, news, the evidence), each writing one row every weekday morning to `desk_reports.csv`. Live code, protected like the root modules (docs/specs/information_desks_design.md) |
| `scripts/` | The scheduled jobs (`scheduled_*.sh`, `weekly_heartbeat.sh`), their helpers, and the verification tools. See [scripts/README.md](scripts/README.md) |
| `tests/` | The test suite. Run it with `python -m pytest -q` from the project root. `conftest.py` stays at the root so its evidence guard covers the whole project |
| `studies/` | Research scripts and their reports: the methodology record, never imported by the live code and never deleted. Sorted into topic folders; the map is [studies/README.md](studies/README.md), and [studies/MOVED_FILES.md](studies/MOVED_FILES.md) says where older paths went |
| `docs/` | Specs (one per change to protected code, committed before the change was built: [docs/specs/README.md](docs/specs/README.md)), the gold plan, the capability inventory and reports |
| `foundation/` | The curated knowledge base that builds the `trading-foundation` skill |
| `markups/` | The owner's weekly gold markups, the markup playbook and the forward-calls log |
| `logs/`, `backups/` | Day logs written by the scheduled jobs, and hash-checked ledger copies (both gitignored) |

The live modules stay flat at the root on purpose. The scheduled jobs run
them by file name, their ledger paths are relative to the root, and the
verification tool copies root-level ledgers only. The one exception is the
`desks/` folder, a package of its own; its ledger still sits at the root.

## The live modules

- `oanda_feed.py`: the only market-data source; fetches OANDA mid candles and drops the bar still forming.
- `market_basics.py`: the shared price helpers (ATR, swing structure, the trading calendar and market hours).
- `gold_levels.py`: the qualifying levels behind the BRIEFING (docs/specs/configuration_detector_spec.md).
- `gold_briefing.py`: the 3:45 AM PT BRIEFING, run by `scripts/scheduled_briefing.sh`.
- `calendar_fetch.py` → `calendar.csv`: the weekly economic calendar, run by `scripts/scheduled_calendar.sh`.
- `news_gate.py`: the calendar's coverage rule (docs/specs/news_gate_spec.md).
- `release_actuals.py` → `release_actuals_log.csv`: the actual figures of US CPI, jobs and Fed releases, run every minute by `scripts/scheduled_release_actuals.sh` (docs/specs/release_actuals_spec.md).
- `desks/` → `desk_reports.csv`: the six information desks, run once each weekday morning from 3:35 AM PT by `scripts/scheduled_desks.sh` through `scripts/run_desks.py`. Four desks give a lean (up, down or no view) from a frozen rule; two give facts only. The leans are untested rule outputs, not recommendations; nothing grades them yet. The day's page is `logs/desks/latest.txt` (docs/specs/information_desks_design.md).
- `trend_record.py` → `trend_record.csv`, `trend_results.csv`: the monthly trend record. On the first day of each month gold trades it writes down which side of gold the 12-month trend rule is on (R63), and a month later what happened. Run by `scripts/scheduled_trend_record.sh` through `scripts/run_trend_record.py`; the page is `logs/trend/latest.txt`. A record, not a recommendation (docs/specs/trend_record_spec.md).
- `gold_watcher.py` → `pullback_orders.csv`, `pullback_trades.csv`, `pullback_checks.csv` (`practice_*` before 4 Jan 2027), `watcher_messages.csv`, `watcher_disagreements.csv`: the gold watcher. Every 15 minutes while gold is open it runs the owner's with-trend pullback rule (R64's Way 1, frozen in `gold_pullback_rule.py`, pinned by its hash) on live candles, records it forward as candidate GOLD_PULLBACK_TREND_v1, keeps the "where we are" page `logs/watcher/latest.txt`, and sends each new stage once by iMessage. Run by `scripts/scheduled_gold_watcher.sh` through `scripts/run_gold_watcher.py`. It places no trades; a record, not a recommendation (docs/specs/gold_watcher_spec.md).
- `display_time.py`: the one place a time becomes human-readable (Pacific, 12-hour).
- `ledger_io.py`: every ledger write goes through it (locked, crash-safe).

## Rules that matter most

- The modules listed in AGENTS.md are protected: a change needs a spec and team review before it merges.
- Ledgers are append-only and are written only through `ledger_io.py`.
- Nothing is called done without evidence that could have failed (the `evidence-validation` skill).
