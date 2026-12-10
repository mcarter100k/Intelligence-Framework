# Spec: session movement study (descriptive): the five questions and their definitions

**What this file is now (2026-12-10).** It began as the frozen spec of a
descriptive study of the retired currency-pair data (FROZEN 2026-11-05,
commit 85e5c19). Its data, results and pair-specific counts were removed on
2026-12-10 (owner ruling: the repo is gold only); the full original is in
git history at 9e97244. Kept here are the purpose (§1), the definitions
(§3), the five questions (§4) and the two reading rules (§5 DST steps, §6
evenness), under their
original section numbers, because the gold session study
(gold_session_study_spec.md) runs the same five questions through the same
unmodified runner. Edits on 2026-12-10: pair-specific counts, units and
dates were made instrument-neutral, §6 lost its reference to a retired
follow-up question and now applies to one instrument at a time, and the ATR
reference names the function's current module.

## 1. Purpose and limits

- **What it measures:** WHEN an instrument moves during the day: whether
  movement is concentrated in particular hours, and by how much.
- **What it cannot say:** whether day trading it makes money. It
  has no entry, no exit, no direction, no costs and no strategy. The report
  must not drift into that claim. Whether to day trade is the team's call.
- **Why it comes first:** concentration of movement in particular hours is
  the precondition for day trading being viable at all. If movement is
  spread evenly through the day, there is nothing session-specific to trade.
- **No null hypothesis:** a descriptive study has none. Its discipline is
  this frozen question list (§4). Exactly these statistics are computed,
  and no others. Anything else that looks interesting is recorded as a
  hypothesis for a future pre-registered run, never computed in this one.

## 3. Definitions (fixed now)

**Study day.** Day D runs from D−1 21:00 UTC to D 21:00 UTC, and is labelled
by the UTC date at its end. Only Monday–Friday days in the study window are
used (the original window was 2005-01-03 to 2013-12-30; gold's is in
gold_session_study_spec.md).
- This differs from the framework's 17:00-New-York day by one hour in
  northern winter, when 17:00 New York is 22:00 UTC.
- It is chosen so that the five blocks below tile the day exactly.
- In winter, the Friday 21:00–22:00 UTC hour falls in a Saturday study day
  and is not used.

**Session blocks.** These are fixed in UTC, do not overlap, and tile the
day. The Pacific equivalents shift by one hour with US daylight saving.

| Block | UTC | Pacific (PST, winter) | Pacific (PDT, summer) | Hours |
|---|---|---|---|---|
| SYDNEY (Sydney / early Asia) | 21:00–00:00 | 13:00–16:00 | 14:00–17:00 | 3 |
| TOKYO | 00:00–07:00 | 16:00–23:00 | 17:00–00:00 | 7 |
| LONDON | 07:00–12:00 | 23:00–04:00 | 00:00–05:00 | 5 |
| LDN_NY (London / New York overlap) | 12:00–16:00 | 04:00–08:00 | 05:00–09:00 | 4 |
| NY_PM (New York afternoon) | 16:00–21:00 | 08:00–13:00 | 09:00–14:00 | 5 |

- An H1 bar belongs to the block containing its open time.

**Hour index.** A bar's hour index is the number of hours from its study
day's start to its open, from 0 (the 21:00 UTC bar) to 23 (the 20:00 UTC bar).

**Complete study day.** Every H1 slot the market is scheduled open in that
study day has a bar. The weekly window is Sun 17:00 → Fri 17:00 New York.
That means 24 bars, except winter Mondays, which have 23 because the market
opens at 22:00 UTC. (Gold's daily 5–6 PM New York break is removed from the
expected hours: gold_session_study_spec.md §3.)

**Units.** Ranges are in the instrument's price unit; for gold, every figure
the runner labels "pips" is US dollars (gold_session_study_spec.md §3).
Prices are OANDA mid.

**Ties.** When two bars share the day's high (or low), the EARLIEST bar is
taken as where it formed.

**Fold bars.** The approved rule folds Sunday-session quotes into Monday's
first H1 bar (applies to the 2005–2013 STUDY data only). Such a bar's range
contains hours of pre-open quoting that modern data does not have.
- Q1 excludes these bars, because Q1 is about each hour's own movement.
  The count excluded is reported.
- Q2–Q4 use the converted series as approved, unchanged. Q5 does the same,
  because ATR runs on the framework's own bar series.

## 4. THE FROZEN QUESTION LIST: compute these five and nothing else

Every answer is reported **per instrument, separately (never pooled)**, and
then **by day of week** (Monday … Friday) as well as over all days. Any
difference between instruments is described, not tested.

**Q1. Hourly range profile.**
- Population: converted H1 bars in Mon–Fri study days, complete or
  not, excluding fold bars.
- For each UTC hour 0–23: N bars, mean (high − low), median (high − low),
  in the price unit.
- Rows are labelled with UTC and both Pacific equivalents.
- By weekday: the same table for each weekday.

**Q2. Share of daily range by block.**
- Population: complete study days.
- Day range R = highest high − lowest low over the day's bars. Days with
  R = 0 are excluded and counted.
- For each block: share = (block's highest high − block's lowest low) ÷ R.
- Reported per block: N days, mean, p10, p25, median, p75, p90. Percentiles
  use the inclusive method.
- The shares do not sum to 1, because each block's range is measured on its
  own. The report says so.
- In winter, the Monday SYDNEY block holds 2 bars instead of 3. The report
  says so.

**Q3. Where the daily high and low form.**
- Population: complete study days.
- The high bar is the earliest bar whose high equals the day's high. The
  low bar is the same for the low.
- Reported: the percentage of days whose high bar lies in each block, and
  the same for the low (each sums to 100%), plus the percentage of days with
  both in the same block. N days is shown.

**Q4. How early the extremes are set.**
- Population: complete study days.
- For H = 6, 12 and 18: the percentage of days whose high bar's hour index
  is below H, and separately the same for the low bar.
- "High in place by hour 6" means no bar from hour index 6 onward exceeded
  it.
- Hour 6 = 03:00 UTC, hour 12 = 09:00 UTC, hour 18 = 15:00 UTC. The Pacific
  equivalents are shown.

**Q5. ATR by holding timeframe.**
- Indicator: ATR(14), Wilder, exactly the formula of the live
  `compute_atr_series` (now `market_basics.compute_atr_series`). A test pins
  the runner's copy to that function.
- Series: the converted H1, H4 and D1 series, each run chronologically over
  its whole stored span. The value at index j belongs to bar index 14 + j.
- Reported: the mean ATR in the price unit, and N values, over bars whose
  New York session day (`history_study_convert.session_day`) is a Mon–Fri
  trading day in the study window. By weekday uses that same session day.
- **No interpretation, no ratio, no rule proposal.** Q5 is an input to a
  separate team question about whether the minimum-stop floor should scale
  with holding period.

**N and honesty.**
- The unit for Q2–Q4 is the study day. Days do not overlap by construction.
- Q1's unit is the hour bar.
- Any cell with N < 20 is flagged INSUFFICIENT.
- These are descriptive figures. No VALIDATED label applies to them.

## 5. Boundary-step reading rule (DST), fixed now

London and New York shift by an hour twice a year; Tokyo and Sydney do not.
Fixed UTC blocks therefore smear by one hour across the boundaries that a
London or New York event sits on:
- 07:00 UTC: the London open is 08:00 UTC in winter and 07:00 UTC in summer.
- 12:00 UTC: the New York open.
- 16:00 UTC: the London close.
- 21:00 UTC: the New York close.

00:00 UTC (Tokyo) is not exposed.

**Rule:** take Q1's all-days mean range table. For each block boundary b,
compute step = mean(hour b) ÷ mean(hour b − 1). This is arithmetic on two
Q1 figures, not a new statistic.
- A step ≥ 1.5 or ≤ 0.667 is reported as a SHARP STEP AT A BOUNDARY.
- If the boundary is DST-exposed, the report says that the Q2/Q3 figures
  for the two adjacent blocks carry the one-hour smear. It recommends a
  DST-aware re-run before those figures are relied on, instead of reporting
  them as clean.

## 6. Reading rule, fixed now

**"Evenly spread"** means the largest hourly mean in Q1's all-days table is
less than 1.5 times the smallest.
- If it reaches 1.5 or more, movement is concentrated.
