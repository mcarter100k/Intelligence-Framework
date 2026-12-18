# Market and data facts — OANDA, sessions, feeds, gold costs

Hard-won facts about the data itself. Most silent bugs in this framework came from violating one of these (price scale, bar stamping, the forming bar, DST).

> Citations: `VL:n` = `validation_log.md` line n; `AUDIT §n` = the 2026-09-29 audit (`docs/audit_2026-09-29.md`, in git history); "the data map" = the pre-registered data partition spec (`docs/specs/data_map_spec.md`, in git history); other paths are repo files. Line numbers are as of the 2026-09-29 audit (commit efd293e) — search by content if they have drifted.
>
> **2026-12-10 (owner ruling: gold only):** the facts measured only on the framework's earlier, removed instruments (their price scales, feed-overlap tables, spread schedules and operational timings) were removed; they are in git history. What stays is true of OANDA's candles and clock for any instrument, including XAU_USD, plus gold's own cost facts (§2g).

## 2a. OANDA candle conventions

| Fact | Detail | Source |
|---|---|---|
| Timestamp = bar OPEN | "OANDA D bars are stamped at bar OPEN" | the removed regime code (git history, before 35f320b) |
| Daily alignment | NY 17:00 close. A D1 bar opens **21:00 UTC (NY summer time) / 22:00 UTC (winter)**. Trading day D = NY time ≤17:00 on D | `market_basics.py` (`_market_status`); AUDIT §2 #15 |
| `complete` flag | `_get_bars` requests `count+1` and **drops** `complete=false` (the forming bar). So the live feed never includes the forming bar | `oanda_feed.py:207,240`; VL:1185-1190 |
| `to=` semantics | Candles whose open time is strictly less than `to` are returned. `to = <date>T22:00Z` includes that session | git history: `historical_scenario_replay.py:53-58` |
| Price type | `price="M"` (mid) in the live feed. Gold cost studies read bid/ask separately (§2g) | `oanda_feed.py:208` |
| Max count | 5,000 per request. Studies page with from/to | `oanda_feed.py:207` |
| H4 slots | 6 per day, aligned to 17:00 NY. Opens at 21, 01, 05, 09, 13, 17 UTC in summer; 22, 02, 06, 10, 14, 18 UTC in winter. In PDT: 14:00 (slot 0 = rollover), 18:00, 22:00, 02:00, 06:00, 10:00 | git history: `studies/stage2_gate_report.md:36-37` |
| Bars per year (modern, 2014→) | **258–260 D1/yr, 6.00 H4/day** (about 1,550 H4/yr) | the data map |
| Old convention (pre-2014 OANDA) | 330–360 raw "D1" rows/yr (weekend/extra candles). H4 ~4.8–5.7 bars/day, with 70–95 short days/yr. Unusable until converted (see the 2026-10-22 correction below) | the data map |
| Holidays | **Corrected 2026-12-17 (AF-1).** Was: "Missing weekdays in OANDA's D1 bars over 2023–2026: Dec 25 and Jan 1 only". Gold's own 5-minute candles, Dec 2021–Sep 2026, also have no candles on **Good Friday** (every year 2022–2026) and follow the observed-holiday rule: Christmas on a Saturday closes Fri 24 Dec (2021), on a Sunday closes Mon 26 Dec (2022); New Year's on a Sunday closes Mon 2 Jan (2023), on a Saturday closes no Friday (31 Dec 2021 traded). In 2013 gold did trade on Good Friday. This is the one trading calendar | `market_basics.is_trading_day`; `docs/specs/one_source_fixes_spec.md` §1 |
| Forward-window clock | 30 H4 bars ≈ **168 clock hours**, not 120 (weekends) | AUDIT §2 #3 |
| Calendar vs bar count | 14 calendar days with holiday gaps = **8 real bars** vs 10 by calendar approximation. Count bars from the index | VL:1004-1013 |
| ATR series length | `compute_atr_series` returns **n − 14** values: 300 H4 bars → 286 ATR, offset 14. Map by index with `atr[b − (len(C)−len(atr))]` | VL:2226-2234; `market_basics.py` |
| Structure (pivot) rule | A pivot needs 3 bars each side higher/lower, plus one later close back through it. **It cannot confirm a trend mid-leg**; it confirms on the first bounce, so first-leg participation is lost by design | `market_basics._detect_structure`; VL:2003-2006; VL:1960-1966 |
| Gold history depth | XAU_USD study bars run from 2006-03-21 (STUDY 2006–2013); the USED span is 2021-04 → 2026-09 | `research_findings.md` R47 |

## 2b. Sessions, DST, clock facts

- **FX week and market hours**
  - **Gold** is open from **18:00 New York Sunday** to 17:00 New York Friday, on gold's trading days (above). Corrected 2026-12-17 (AF-1); was "17:00 New York Sunday ... minus Dec 25 and Jan 1", which is the FX week: 239 of 241 Sundays 2022–2026 had gold's first 5-minute candle at 18:00 New York, 2 at 18:05, none at 17:00. A hard-coded 21:00 UTC is **wrong in winter** (22:00) and ignores holidays (AUDIT §2 #15). The one answer is `market_basics.gold_open`.
  - Gold also has a daily break, 5–6 PM New York (2–3 PM PT): no quotes (§2g).
- **Daily grading must run after the D1 close (21:00 UTC in summer).**
  - 15:15 America/Los_Angeles = 22:15 UTC, which is correct.
  - 15:15 EDT = 19:15 UTC, which is *before* the close and grades stale bars.
  - launchd computes StartCalendarInterval in the **session's** timezone, not from the plist's `EnvironmentVariables` (VL:2100-2127).
- **Staleness checks**
  - Measure a D1 bar's staleness from its CLOSE (open + 24h), weekend-aware. A completed D1 bar's open is always >24h old, so "open > 30h" false-alarmed every weekday morning (VL:1179-1182).
  - Weekly-bar age threshold: 168h (VL:844).
- **Release local times.** Handle DST per event: US prints in New York time (8:30 AM ET for jobs and CPI; FOMC statements in the afternoon). calendar_fetch stores naive UTC (VL:2066-2069).
- **Rollover.** The 17:00-NY hour dominates cross-feed disagreement: the H4 slot-0 disagreement was many times the other slots' (VL:2350-2354).

## 2c. Price-scale bugs

**Scale bugs are the most common data defect class.** They showed up three times on the earlier instruments: a hard-coded `*10000` read an ATR about 100x too large, a hard-coded `*0.0001` made outcome measurement 100x wrong, and a fixed proximity threshold had to be restated in price units (VL:114-118, VL:815-829, VL:2398-2400). For gold, keep every threshold in daily ranges (ATR) or percent of price, never in fixed dollars or pips (R47).

## 2d. Data-source findings (Stage 2, 2026-09-11)

- **datafeed.dukascopy.com** (raw bi5, M1/tick): HTTP 503, then timeouts, all session.
- **HistData.com**: `/get.php` returns **0 bytes** for every dataset. The form token is served empty even to a rendered headless-Chrome DOM.
- **freeserv.dukascopy.com** (H1 transport): reachable, but its overlap with OANDA failed the pre-registered gate (the data map; VL:2341-2354).

**Lesson:** two feeds of "the same" market disagree on daily opens by pips, and a residual mid-session disagreement and close offset between liquidity pools remain even without rollover (VL:2363-2365). Thresholds validated on one feed (v1 used yfinance) do not transfer blindly to another (OANDA).

**Calendar source:** ForexFactory weekly JSON (`nfs.faireconomy.media/ff_calendar_thisweek.json`), HIGH impact only (`calendar_fetch.py`; VL:1339-1355).

## 2e. Costs on old data

"Modern costs on old data manufacture profit that never existed" (the data map). Charge each era its own spread, and charge financing on every night held.

## 2f. Operational measurements

Staleness cadences live in `scripts/artifact_freshness.py`, each with its reason; artifacts with no live writer carry no cadence (methodology M25).

## 2g. Gold (XAU/USD) cost facts, 2021–2026 (measured 2026-11-17)

Source: GLS-1 inputs (`docs/specs/gold_ltf_structure_spec.md` §1.2–1.4;
validation_log 2026-11-17, GLS-1 v2–v4). OANDA bid/ask 5-minute closes and
the hash-pinned archive; no broker offers gold on the account.

| Fact | Value |
|---|---|
| Spread, whole span | median $0.350, p90 $0.760 (381,285 closes) |
| Spread by year (median) | 2022 $0.254, 2024 $0.390, 2025 $0.630, 2026 $0.710: it follows price |
| **Spread as a share of price** | **0.014–0.019% in every year**, 2021–2026 |
| Spread by Pacific hour | $0.33–0.35 most hours; $0.394 at 1 PM; none 2–3 PM (daily break); $0.430 at the 3 PM reopen |
| Structure stops are not price-scaled | 5-minute stop 0.159% of price (2023) → 0.379% (2026); they follow volatility |
| **Tight entries are dearest in quiet markets** | spread ÷ 5-minute structure stop, median: **10.0%** in the low third of daily ATR ÷ price, 8.1% middle, **5.4%** high. 2026 is entirely in the high third |
| Cost of any fixed cost across timeframes | share of risk ∝ 1 ÷ stop: median stops daily $114.20, 4-hour $38.12, 30-minute $12.86, 15-minute $8.75, 5-minute $4.86 |

DESCRIPTIVE, 2021–2026 only (a trending, volatile span).

---

## Corrections (dated, appended; earlier rows are not rewritten)

- **2026-10-22 — §2a row "Old convention (pre-2014 OANDA)": INFERRED correction.**
  - **The row says:** H4 "~4.8–5.7 bars/day, with 70–95 short days/yr" and "unusable until converted".
  - **Measured on the 17:00-NY session grid** (2026-10-20, timestamps only): the weekday grid is intact.
    - Weekday D1: 259–262 a year.
    - H4 sessions with all 6 bars: 99.23–100% of weekdays.
    - The only gaps are Dec 24–26 and Dec 31–Jan 2.
  - **What the "old convention" actually is:** 14–101 *extra* weekend-session D1 candles a year (and their H4/H1), on top of a complete grid.
  - **Evidence (arithmetic match only):** H4 rows ÷ D1 rows with weekend candles counted gives 4.71–5.75, matching "~4.8–5.7". Raw D1 rows are 331–361 for 2005–2012, matching "330–360". The census method was never recorded, so the explanation is INFERRED.
  - **"Unusable until converted" still holds in one respect:** the weekend candles need a rule (approved 2026-10-22: `docs/specs/study_weekend_candle_spec.md` §6, applied by `studies/shared_tools/history_study_convert.py`).
  - Source: the data map §11.3.
- **2026-12-10 — this file was cut to gold (owner ruling).** See the note at the top.
