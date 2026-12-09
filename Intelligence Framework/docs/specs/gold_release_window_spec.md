# Spec GRW-1: gold around US releases, measured on our own data (descriptive pre-registration draft)

**Status: DRAFT 2026-12-08.** Not frozen, not run. No price around any
release has been computed for this spec.
- The owner approved the study on 8 Dec 2026 ("yes gold around US releases
  measured on our own data"), following
  `docs/reports/gold_market_research_2026-12-08.md` §5 item 2.
- **Descriptive:** it states no trading rule and returns no verdict.
- **Free zone:** a study, its tests, and data outside the repo. Nothing
  live changes.

**Why.** Published studies put gold's reaction to US releases mostly inside
90 seconds to 5 minutes. They find volatility back to normal in about 10
minutes, and liquidity thinning 5–15 minutes before. But they use COMEX
futures from 1992–2018, not our OANDA quote. This study measures four things
on our own feed:
- the stand-aside window;
- the spread around releases;
- the size of the move;
- whether the first minutes' direction lasts.

---

## 1. Questions

- **Q1. Window.** At each 5-minute bar from 60 minutes before to 180
  minutes after a release, how large is gold's bar range compared with a
  normal day at the same clock time? Which bars are "elevated"?
- **Q2. Spread** (2021–2026 only; the only span with bid/ask data). How
  wide is the bid-ask spread at each 5-minute close from 60 minutes before
  to 60 minutes after, against a normal day?
- **Q3. Size.** What is the median absolute move from the release to +5,
  +15, +60 and +120 minutes, in dollars and in daily ATR? And the move over
  the 60 minutes before the release?
- **Q4. Direction** (2021–2026 only, §2.3). How often does the sign of the
  first 5 and 15 minutes match the sign at +60, +120 and the 1:00 PM PT
  close?

Each question is answered separately for **payrolls (NFP), CPI and FOMC**.

## 2. Data

### 2.1 Spans
- **STUDY, 2006-03-21 → 2013-12-30:** XAU_USD M5 mid
  (`~/intel_study_archives/gold_subhourly_study/XAU_USD_M5_STUDY.csv`,
  hashes in its `data_hashes.json`). **Q1 and Q3 only.**
- **USED, 2021-04-27 → 2026-09-09** (learning only, never evidence):
  XAU_USD M5 mid and M5 bid/ask closes
  (`~/intel_study_archives/gold_subhourly_used/XAU_USD_M5_USED.csv`,
  `XAU_USD_M5_BA_USED.csv`). **Q1–Q4.**
- **2014–2021 is sealed and is never read.**

### 2.2 Release times
- **2006–2013:** `us_events_2005_2013.csv`, scheduled rows only.
  - NFP and CPI at 8:30 AM ET.
  - FOMC only where `studies/fomc_statement_times_2006_2013.csv` gives a
    sourced time (19 meetings, per GNC-1). The untimed meetings are
    excluded, never given a blanket time.
- **2021–2026:** a new table, `studies/us_events_2021_2026.csv`. It is built
  the way the 2005–2013 table was:
  - each NFP and CPI date comes from the BLS release archive;
  - each FOMC statement date and time comes from the Fed's statement page;
  - every row carries its source;
  - scheduled releases only.

  **Failing check:** inside the USED price span (through 2026-09-09), its
  2026 rows must equal `studies/us_events_2026.csv` exactly (date, event,
  time). Any difference stops the run. Rows after the span cannot enter a
  measurement; the runner lists them and never compares them away silently.
  - *Amended 2026-12-08, old → new:* "all 2026 rows" → "2026 rows inside the
    price span". The full comparison failed only on NFP 2026-11-06 and CPI
    2026-11-10. Both are in `us_events_2026.csv` but not yet in the saved BLS
    sources, and both fall after the price data ends.
- **How the 2021–2026 table was built (8 Dec 2026).** It is archived at
  `~/intel_study_archives/us_events_2021_2026/` (raw pages, scripts, NOTES,
  checks, planted errors: 16 of 16 caught).
  - 177 rows: FOMC 45, CPI 66, NFP 66.
  - **Every FOMC date and its 2:00 PM ET time** is read from the Fed's own
    statement page.
  - **CPI and NFP dates** come from the BLS archive index pages saved on
    1 Nov 2026, cross-checked against ALFRED vintage dates.
  - **The 8:30 AM ET time for CPI and NFP is assumed, not read.** bls.gov
    blocked every request (HTTP 403). Inside 2026 the times agree with the
    separately sourced `us_events_2026.csv`.
  - The October 2025 CPI and jobs reports were not published (the
    shutdown), so they are absent.
  - Five jobs reports fell on a day other than Friday; each is listed in the
    archive's checks.
- **Time conversion:** ET → UTC through `zoneinfo` (US Eastern), so
  daylight-saving weeks are handled. A release whose 5-minute bar is
  missing from the data is excluded and counted.

### 2.3 Why Q4 does not run on 2006–2013
GNC-1 (`gold_news_continuation_spec.md`, DRAFT, not run) owns the question
"does the first 30 minutes' direction after NFP or CPI carry on" on
2006–2013. Measuring direction persistence on that span here would spend
its data before it runs. The runner refuses to compute Q4 on STUDY, and a
test enforces it.

Q1–Q3 measure *how much* and *when*, not *which way*. GNC-1 tests which
way, so Q1–Q3 do not touch it.

## 3. Definitions

- **Release bar:** the 5-minute bar that opens at the release time.
  Offsets are counted in bars from it: bar −12 opens 60 minutes before.
- **Bar range:** high − low of the bar (mid prices).
- **Normal-day baseline:** for each release, up to 10 trading days within
  ±15 trading days that hold no NFP, CPI or FOMC release. Each baseline
  bar is the same ET clock time as the matching offset.
  - A baseline day missing that bar is skipped for that offset.
  - Fewer than 5 baseline days at an offset leaves that offset blank for
    that release.
- **Range ratio** at offset k = the release's bar range at k ÷ the median of
  its baseline bar ranges at k. The profile is the **median across
  releases** of that ratio, with the 25th and 75th percentiles.
- **Elevated:** median ratio ≥ 1.5. The window is reported as the first and
  last elevated offsets, plus any gap inside it. 1.5 is fixed here, before
  any data; 1.25 and 2.0 are reported beside it.
- **Spread** at a bar = ask close − bid close. The profile is the median
  across releases, as a ratio to the same-clock baseline and in dollars.
  Honest limit: this is the spread at the bar's close, not the widest
  spread inside the bar.
- **Move** from offset a to b = mid close at b − mid close at a.
  - Size in dollars.
  - Size in daily ATR: the 14-day ATR from completed days before the
    release day.
- **Direction match** (Q4): sign of the move from the release-bar open to
  the close of bar +0 (5 min) or +2 (15 min), against the sign of the move
  from the release-bar open to +60, +120 and the 1:00 PM PT close that day.
  Zero moves count as no match.
  - Control 1: 50%.
  - Control 2: the same statistic with the early sign shuffled across
    releases (10,000 shuffles, seed fixed).

## 4. Counts and honesty

- **Each release is one observation.** Releases are days apart, so they are
  independent by construction.
- **Expected N** (to be confirmed by a counts-only run before freezing; no
  price is read in that run):
  - STUDY: about 93 NFP, 93 CPI, 19 FOMC;
  - USED: about 64 NFP, 64 CPI, 43 FOMC.
- **Any cell under 20 is reported INSUFFICIENT,** with its numbers shown
  but not summarised. STUDY FOMC (19) falls here unless the count changes.
- **Same-day releases:** CPI and FOMC on one day are counted under both
  events, but kept out of each other's baseline. The overlap is listed.
- **Uncertainty:** each profile point carries a bootstrap 90% interval
  across releases (10,000 resamples, seed fixed).

### 4.1 Counts (counts-only run, Tue 8 Dec 2026; bar times only, no price read)

Via `scripts/reality_run.py --no-env --code <worktree>`: exit 0, project
UNCHANGED by hash. The counting code has 10 tests, and six mutants were
caught.

| Span | Event | Releases | Release bar present | Usable (≥ 5 normal days) | Status |
|---|---|---|---|---|---|
| STUDY | NFP | 93 | 93 | 93 | ok |
| STUDY | CPI | 93 | 93 | 93 | ok |
| STUDY | FOMC | 19 | 19 | 19 | **INSUFFICIENT** (declared, §4) |
| USED | NFP | 64 | 62 | 62 | ok |
| USED | CPI | 63 | 63 | 63 | ok |
| USED | FOMC | 43 | 43 | 43 | ok |

- The two USED payroll releases with no bar are 7 Apr 2023 and 3 Apr 2026,
  both Good Fridays, when gold is shut.
- Days with two releases: 30 Oct 2013 (CPI and FOMC) and 12 Jun 2024 (CPI
  and FOMC).

## 5. Output

- One report, `studies/gold_release_window_result.md`, written once.
- **Tables:**
  - Q1 profile per event and span;
  - Q2 spread profile (USED);
  - Q3 sizes;
  - Q4 match rates with both controls (USED).
- **A plain-English paragraph per event:** "on our feed, gold's 5-minute
  range is elevated from X minutes before to Y minutes after; the spread is
  Z times normal at the release; the first 5 minutes' direction held to the
  1 PM close in A of B releases (chance about half)."
- **What it is for:** the input to a later stand-aside spec (a gold
  RELEASE window), which would be written and reviewed separately. This
  study changes nothing live.

## 6. What it cannot say
- Nothing about trading the reaction: no entries, stops or costs.
- Nothing about surprise against the forecast: we hold no forecast or
  actual values.
- Nothing finer than 5 minutes. The first 90 seconds, where the literature
  puts most of the move, sit inside the release bar.
- 2021–2026 is learning data. A pattern there is a hypothesis for a later
  pre-registered test, not evidence.

## 7. Tests (written before the run)
1. **Time alignment.** NFP on a summer date and on a winter date map to
   12:30 and 13:30 UTC; the release bar is the bar opening then.
2. **Baseline exclusion.** No baseline day holds an NFP, CPI or FOMC
   release; same-day overlaps are kept out of each other's baseline.
3. **Ratio arithmetic** on hand-built bars.
4. **Positive control.** On a synthetic series with a planted range spike
   at bars 0 to +2, the window found is exactly 0 to +2.
5. **Null control.** Pseudo-releases on random non-release days give a
   median ratio within 0.9–1.1 at every offset.
6. **Truncation.**
   - Each statistic for a release reads no bar after its own +180 offset,
     or after the 1:00 PM PT close for Q4.
   - Planted read: a peek one bar beyond is caught.
7. **STUDY refusal:** Q4 and the spread question on STUDY raise an error.
8. **Event table check:** a planted mismatch between the new 2026 rows and
   `us_events_2026.csv` stops the run.
9. **Spec pin and run once:** refuse unfrozen or changed bytes; refuse a
   second run.
10. **Named mutants,** each caught, as in GPF-1/2/3.

## 8. Process
1. Draft (this) → counts-only run (N per cell, no prices around releases)
   → independent review → owner sign-off.
2. sha256 pinned in the runner, then one run through
   `scripts/reality_run.py --no-env`.
3. The verbatim output is kept in the result file and the validation_log.
