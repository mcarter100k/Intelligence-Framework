# What a sharp gold trader reads, and what this framework covers

**Rewritten 2026-12-10 for gold only** (owner ruling: the repo is gold only).
The rows about the earlier currency-pair framework are in git history at
9e97244. Rows carry the date they were last changed. This list comes from
reading the code and the foundation docs, not from running anything.
Re-check a row before relying on it. "Have" means the framework covers the
area, not that it has been shown to help: nothing here is VALIDATED.

**Goal (owner, 2026-10-31):** the framework should make us sharp in the
markets. This file lists what matters for that and records which parts we
cover and which we don't. When an area is added or tested, update its row
with the date.

Status key: **HAVE** (live), **MANUAL** (exists, by hand), **PARTIAL**,
**NOT WIRED** (built, not running), **TESTED** (studied, result logged),
**MISSING**.

**Gold is not tradeable on the OANDA account** (instruments probe,
validation_log 2026-11-05); the candles endpoint serves it, so it is a
paper and markup chart only. Prices are in **US dollars**, not pips. The
November plan for closing these gaps (`docs/gold_plan.md`) was out of date and is
removed 2026-12-18 by owner ruling; in git history at 30b8920; the current draft is `docs/how_we_trade.md`.

## What runs live (checked 2026-12-10 against `scripts/launchd/`)

| Area | Status | What we have / what's missing |
|---|---|---|
| The 3:45 AM PT BRIEFING | HAVE | `gold_briefing.py`, `gold_levels.py`, `scripts/scheduled_briefing.sh`: levels (swings, range, prior day and week), the US releases before the next BRIEFING, gold's 4–8 AM PT window, and volatility as a share of price with its rank (docs/specs/configuration_detector_spec.md §14) |
| Economic calendar | HAVE | `calendar_fetch.py` writes `calendar.csv` weekly (Sunday job); the BRIEFING lists high-impact US releases from it and says so when it is missing, empty or unreadable |
| Actual figures of US releases (CPI, jobs, Fed) | HAVE, live confirmation pending (2026-12-10) | `release_actuals.py` (RAF-1) fetches them from the official sources after each release into `release_actuals_log.csv`, beside forecast and previous, and sends one NUMBERS notification (docs/specs/release_actuals_spec.md) |
| Surprise vs forecast (actual minus consensus) | PARTIAL | The ledger above holds both figures; nothing computes or reads the surprise yet |
| ARRIVAL and LEVEL BREAK alerts | NOT WIRED | Specified in configuration_detector_spec.md; the BRIEFING says they are not live yet |
| Weekly proof-of-life | HAVE | `scripts/weekly_heartbeat.sh` (docs/specs/heartbeat_spec.md) |

## How gold behaves

| Area | Status | What we have / what's missing |
|---|---|---|
| Price history | PARTIAL | 2006-03-21 → 2013 (STUDY) and 2021-04 → 2026-09 (USED), fetched and validated 2026-11-05 (`studies/getting_data/gold_and_dollar_data_report.md`, validation_log 2026-11-05). STUDY gold has answered one weekly-correlation question only (G1). **2014–2021 has never been fetched for gold**; gold is outside the data map's partition, so whether that span becomes gold's sealed exam is an open team ruling |
| Sessions and time of day | TESTED, descriptive (2026-11-10) | `studies/timing_and_move_size/gold_session_report.md`, USED span: busiest 4–7 AM PST (5 AM peak), second bump 5 PM PST; the 4–8 AM overlap carries a median 67% of the day's range; by 7 AM PST the day's high is set on 67% of days and the low on 73%. Learning only. Note 2026-11-16: the 67% for the high is UNINFORMATIVE, equal to chance (random-walk baseline 66.2%); the low's 73% is above chance (65.9%) (`docs/reports/timing_claims_sweep.md`) |
| Typical move size | TESTED, descriptive (2026-11-16) | R47, `studies/timing_and_move_size/gold_move_size_report.md`: median daily range 1.61% (2006–13) / 1.35% (2021–26) of price, ATR 1.69% / 1.38%; a 4-hour bar ≈ a third of a day, an hour ≈ a sixth. 2026 (to Sep 8) is the busiest year in either era (ATR 2.61%). Live 2026-11-16: daily ATR $87.05 = 2.26% of price. Thresholds belong in daily ranges, not dollars |
| Breakouts holding | TESTED, descriptive (2026-11-14) | R45, `studies/breakouts_and_levels/gold_breakout_report.md`: a wick through the latest daily swing failed 51% (2006–13) / 66% (2021–26) of the time; a daily close beyond failed 43% / 45%. No entry rule, no costs |
| Pullback depth | TESTED, descriptive (2026-11-16) | R48, `studies/pullbacks_and_fibs/gold_pullback_depth_report.md`: the first-pullback leg detector on gold. 38.2% reached by 71–78% of rally pullbacks and 82–90% of fall bounces; 50% about even in rallies (59–62%), 68–75% in falls; 61.8% 44–60%; whole move given back 19–25%. Stable across eras. No entry rule |
| Candlestick patterns | TESTED, descriptive; labelling DECLINED (2026-11-30) | R51, `studies/candle_patterns/candle_pattern_occurrence_result.md`: all 61 TA-Lib patterns on gold 2021–2026. 4-hour: 23 stable, 15 fire mostly on penny-sized open gaps (engulfing, harami, shooting star, morning/evening star…), 22 near zero, 1 in between. R50 found the common shapes no different from drift. Owner ruling T1: no pattern labels or tags built. Incident I34: the engulfing rule's yes/no turns on sub-$0.10 opens about half the time |
| Reaction to US releases (CPI, jobs, Fed) | TESTED, descriptive (2026-12-09) | R57, `studies/news_and_releases/gold_release_window_result.md`: 5-minute ranges stay elevated from the release to about +35 min for jobs (both eras) and +30 min for CPI (2021–2026 only; none in 2006–2013); for the Fed from 5 min before to at least +175 min. The spread is 2.7–4× normal on the last quote before the release. No sign the first move's direction carries on. Not used by the live path; forward check pending (first look about July 2027) |
| Round numbers ($10 / $50 / $100) | TESTED, descriptive (2026-12-09) | R56, `studies/breakouts_and_levels/gold_round_levels_result.md`, 2021–2026: price bounces off a round level about as often as off an arbitrary price $3–7 away (55.5% vs 55.0%, interval spans zero); gate to a trading test closed |
| Fibonacci levels (do pullbacks hold at 23.6–78.6%?) | TESTED, descriptive (2026-12-09) | R58, R59 (`studies/pullbacks_and_fibs/gold_fib_holds_result.md`): no Fibonacci level held more often than the ratios next to it, weekly to 5-minute; the answer stands with the weekend rule applied |
| What is around a breakout (release, dollar, trend, quiet range, session) | TESTED, descriptive (2026-12-10) | R61 (BRK-1b, replacing R60): no tag SUPPORTED; descriptive leads only: a quiet range before, and breaks on a release bar |
| Falls vs rallies (does gold drop differently from how it climbs?) | MISSING | Matters for trading both directions; 2006–2013 holds both a long climb and the 2011–2013 fall |
| Weekend gaps and the daily 5–6 PM New York break | PARTIAL | The break is pinned in the session study; gap size and how often a gap jumps a typical stop are unmeasured |

## What moves gold (all INFORMED PRIOR unless a finding is cited)

| Area | Status | What we have / what's missing |
|---|---|---|
| The information desks | HAVE (2026-12-14) | Six desks each write one row every weekday morning to `desk_reports.csv`, and a page to `logs/desks/latest.txt`: rates, the dollar, positioning and the chart each give a lean (up, down or no view) from a rule frozen before any outcome was looked at; news and the evidence give facts only. Tested on 2006–2013 and 2021–2026 history, all four lean rules are REFUTED as next-morning direction (positioning: next week; R62, 2026-12-16). The desks are useful as facts about what is moving; the leans keep logging as a baseline and are not a recommendation. Design: `docs/specs/information_desks_design.md` |
| US real interest rates | HAVE (2026-12-14), a daily desk report; its lean rule is REFUTED as direction (R62) | The 10-year real rate from the US Treasury's daily tables, against five published days earlier (the rates desk). Widely reported as the main driver, with a reported break in 2022–2024 |
| US dollar | HAVE (2026-12-14), a daily desk report; its lean rule is REFUTED as direction (R62) | The dollar's five-day change against the yen, the euro and the Australian dollar (the dollar desk); a measure of the dollar, never something to trade. BRK-1b (R61) tagged gold's breaks by the dollar basket's same-bar move: no tag SUPPORTED |
| Gold's slow trend (12 months) | TESTED, SUPPORTED (2026-12-17) | R63 (GST-1): a once-a-month direction that paid in 1976–2005 and again in 2006–2013 and 2022–2026, after placeholder costs. Not VALIDATED. The monthly trend record (`trend_record.py`, docs/specs/trend_record_spec.md) writes the rule's side down before each month, from January 2027 |
| The owner's 38.2% pullback on the 12-month trend's side | SCREENED, promising, not proven (2026-12-17) | R64 (GPF-4): +0.41R a trade with the owner's stop (316 trades), +0.36R with a wide one (149); against the trend −0.25R and −0.29R. Prices already seen, placeholder costs, mostly buys. Needs fresh prices |
| Fed expectations | MISSING | |
| Central-bank and ETF buying | MISSING | Slow, monthly; context for the monthly and weekly read only |
| Positioning (futures traders) | HAVE (2026-12-14), a daily desk report; its lean rule is REFUTED as direction (R62) | Managed-money net long as a share of open contracts, against the report about a week earlier, from the CFTC's futures-only report (the positioning desk). The CFTC publishes twice a week from 2026-12-16, so the daily lean still repeats |
| A written gold macro read | MISSING | Nothing records a weekly gold macro read |

## Trading it

| Area | Status | What we have / what's missing |
|---|---|---|
| A venue | MISSING | No account that can trade gold. Contract sizes, costs and hours depend on the venue the owner picks |
| Spread, slippage, financing | MISSING | Mid-price candles only. A futures venue would also mean a futures chart, which sits apart from the spot chart by the carry |
| Position size against the account | MISSING | The stop rule (0.3–1.5 daily ATR ≈ $27–$135 at $90 a day) on a 10-ounce contract is $270–$1,350 at risk per contract (arithmetic, not checked against any venue) |
| Hand markup tools | HAVE (2026-11-14) | `studies/shared_tools/markup_swings.py` prints gold in US dollars (unit table; an unknown metal is refused). Reality run 2026-11-14: daily average range $89.6, 4-hour $33.6, hourly $15.4 (validation_log 2026-11-14, Phase A). Its 150 monthly candles reach back into 2014–2021: open item for ruling T1 |
| Idea log | MISSING (removed 2026-12-10) | The idea log built 2026-11-14 (`scripts/trader_review.py`) was never used for a real idea and was removed with the currency-pair framework (owner ruling 2026-12-10). Gold calls are logged before and scored after in `markups/gold_forward_calls.md` |
| Weekly markup and Friday scoring | MANUAL (first week W47, 2026-11-16) | `markups/README.md`; gold markups such as `markups/2026-W48_gold.md` |
| A proven gold edge | MISSING | First gold rule tested 2026-11-17: GMW-1 (the 4–7 AM PT window, continuation and fade), **REFUTED in both directions** (R49). GTP-1 and PRC-1 shelved; GNC-1 drafted, not run. **2026-12-06: FRT-1, the owner's break-and-retest with Fibonacci −0.27 targets (1:3+), INCONCLUSIVE in both cells and worse than random same-direction entries (R52). 2026-12-07: GPF-1, the owner's pullback into 38.2% with a 15-minute entry, INCONCLUSIVE in both signals; waiting for the 15-minute signal added nothing over a resting order (R53). The same on the 5-minute, 30-minute and 1-hour charts: no entry signal beat the resting order (R54, GPF-2). 2026-12-08: the owner's 5- or 30-minute structure entry with a structure stop did not beat the resting order either (R55, GPF-3; REFUTED as pre-registered, but the paired comparison was biased against it, and across all setups the two were about even).** All of gold's measured facts on one page: `foundation/gold_playbook.md` |

## Evidence: knowing what actually pays

| Area | Status | What we have / what's missing |
|---|---|---|
| Honest sample counting, power checks, pre-registration | HAVE | `foundation/tools/`, `foundation/methodology.md`. This is the framework's strongest part |
| Tested ideas | HAVE | `foundation/research_findings.md`. Check here before testing an idea |
| Long-history research archive | HAVE | Gold 2006–2013 (STUDY) and 2021–2026 (USED), hash-pinned (`studies/getting_data/gold_and_dollar_data_report.md`). Gold's 2014–2021 has never been fetched |
| A proven edge | MISSING | See "A proven gold edge" above |

## What would sharpen us most, in order

These are recommendations, not approved work. Changes to protected modules
need a spec and team review first (AGENTS.md).

1. **Reps, graded.** Weekly markups scored on Friday, and forward calls
   logged before and scored after (`markups/gold_forward_calls.md`).
2. **A venue**, so costs can be measured (once `docs/gold_plan.md` §0a, removed 2026-12-18 by owner ruling; in git history at 30b8920).
3. **A written weekly gold macro read**, logged so it can be graded.
4. **A circuit breaker** wired and exercised before any real money.
