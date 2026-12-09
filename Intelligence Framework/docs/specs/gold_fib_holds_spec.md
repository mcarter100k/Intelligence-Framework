# Spec GFH-1: do gold pullbacks hold at Fibonacci levels more than at other prices? (descriptive pre-registration draft)

**Status: DRAFT rev 0, Wed 9 Dec 2026.** Not frozen. No outcome has been
computed. The counts step (§8) counts legs and touches only.
- **Owner request, Wed 9 Dec 2026:** "We need to test every fib level …
  Is the price holding at the 23? Do it hold at the 38? Do it hold at the
  50? … is the hold on the 4 hour? Is it the daily? … We need to look at
  every time frame and see how it holds at every fib level, so we can
  start to understand that that's a support level … or a resistance
  level."
- **Descriptive:** no trading rule and no verdict on an entry. A level
  that passes §6 earns an entry test with costs; it does not become a rule.
- **Free zone:** a study, its tests, and data outside the repo.

**Why.** Every Fibonacci result so far measures something else:
- **R39 and R48** measured how often a pullback *reaches* each level on one
  4-hour detector (gold: 23.6% reached by 93–100%, 38.2% by 71–90%, 50% by
  59–75%, 61.8% by 44–60%). Reaching is not holding.
- **R37 and R38** (GBP) and **R52–R55** (gold) graded entries at 38.2% (and
  50% on GBP) as trades. They test a full trade, not whether the level
  itself stops price.
- **Nothing has asked whether price turns *at* a Fibonacci ratio more often
  than at a nearby ratio that is not one.** That comparison is the whole
  study: any line drawn on a chart "holds" some of the time. A level is
  only support or resistance in a useful sense if it holds more often than
  the prices around it.

**Outside evidence: NOT CHECKED in rev 0.** The independent review is asked
to search for published tests of Fibonacci retracements with a non-Fibonacci
control and report what it finds, with its verification status.

---

## 1. Questions

- **Q1. Where pullbacks end.** On each timeframe, does the deepest point of a
  pullback fall near a Fibonacci ratio (23.6, 38.2, 50, 61.8, 78.6% of the
  move) more often than near the ratios 6 points either side of it?
- **Q2. Does a touched level hold?** This is the trader's question. Once a
  pullback reaches a level the trader could have drawn in time, does the
  move resume to a new extreme before price goes clearly through the level?
  Is that more common at a Fibonacci ratio than at the ratios 6 points
  either side?
- **Q3. What "hold" means changes the answer?** Q2 again with the hold
  judged by a candle close instead of a wick, on the same timeframe and on
  the next one down (the owner's "is the hold on the 4 hour? Is it the
  daily?").

## 2. Data and spans

- **STUDY, 2006-03-21 → 2013-12-31: the primary span.** XAU_USD mid bars:
  - daily, 4-hour, 1-hour: `~/intel_study_archives/leg_data/study/XAU_USD_{D,H4,H1}.csv`;
  - 15-minute: `~/intel_study_archives/gold_m15_study/XAU_USD_M15_STUDY.csv`;
  - 5-minute: `~/intel_study_archives/gold_subhourly_study/XAU_USD_M5_STUDY.csv`;
  - weekly: built from the daily bars (§3.1).
- **USED, 2021-04-27 → 2026-09-09: the replication span** (learning only,
  never evidence). The same timeframes from `leg_data/modern/` and
  `gold_subhourly_used/`.
- **Why STUDY is primary although R52–R55 used it.** R52–R55 graded a 38.2%
  entry as a trade on STUDY. They never measured turn points or hold rates
  at any level. STUDY is the older, less-looked-at span; USED has been read
  many times. Neither span can make a level VALIDATED (§6).
- **2014-01-01 → 2021-04-26 is sealed and never read.** The loader refuses
  any bar in it (tested).
- **After 2026-09-09:** the 2026-09-10 boundary session is embargoed, and
  forward bars are not used in this spec. The loader skips them and prints
  how many it skipped.
- **Session:** a bar's gold session is `(t in New York + 7 hours).date()`.
  - This equals GRL-1's `(t in PT + 9 hours).date()` for every bar outside
    2–3 PM PT.
  - The daily and 4-hour bars are stamped 5 PM New York (2 PM PT), inside
    the daily break. GRL-1's rule would put them on the previous day.
  - Weeks for the bootstrap are the ISO weeks of the session dates.

## 3. Swings, legs and the Fibonacci

### 3.1 Timeframes and swing size

| Timeframe | Swing size k (bars each side) | Role |
|---|---|---|
| Weekly | 2 | descriptive |
| Daily | 3 | primary |
| 4-hour | 4 | primary |
| 1-hour | 5 | primary |
| 15-minute | 5 | primary |
| 5-minute | 5 | descriptive |

- k for weekly, daily, 4-hour and 1-hour is the owner's markup rule
  (`foundation/chart_reading_method.md` §2). The rule gives no k below 1
  hour; 5 is used for both, fixed here before any data.
- **Weekly** bars group daily bars by the ISO week of their gold session:
  open of the first, close of the last, highest high, lowest low.
- **Weekly and 5-minute are descriptive.** Weekly has too few legs. On
  5-minute the ±2-point band is often under the spread (the counts step
  prints the median band in dollars per timeframe and span).

### 3.2 Swings

- **Swing high at bar i:** `h[i] > max(h[i-k..i-1])` and
  `h[i] >= max(h[i+1..i+k])`. A swing low mirrors it. Ties go to the first
  bar.
- A swing is **confirmed at the close of bar i + k**, and is not known before
  then.

### 3.3 The leg (rallies; falls mirror everything)

- **Extreme B:** a swing high whose high exceeds the high of the previous
  swing high on that timeframe. It broke structure, as the method requires
  before drawing a Fibonacci (`chart_reading_method.md` §3).
- **Origin A:** the bar with the lowest low strictly between the previous
  swing high and B. The 0% line is at A's low (the wick of the swing that
  launched the move), and the 100% line at B's high.
- **Minimum size:** `h[B] − l[A] ≥ ATR14` of that timeframe at bar B. ATR14 is
  the mean true range of the 14 bars ending at B. A leg with fewer than 14
  earlier bars is skipped and counted.
- **Ratio of a price p:** `r(p) = (h[B] − p) / (h[B] − l[A]) × 100`. 0 is the
  extreme, 100 the origin.
- **Confirmation:** the close of bar B + k. This is the first moment a
  trader using the rule could draw the Fibonacci.

### 3.4 The pullback window

- It starts at bar B + 1 and ends at the first of these:
  - **Resumed:** a bar's high exceeds `h[B]`, a new extreme. That bar is E.
    This is the method's "new extreme: the old lines are stale".
  - **Failed:** a bar's low falls below `l[A]`. The impulse failed, as in
    the method's "price breaks the origin".
  - **Timed out:** 60 bars of the timeframe without either.
- A bar that does both, a new high and a low under the origin, is
  **ambiguous**: excluded from Q1 and Q2, and counted.
- Rally windows on one timeframe never overlap each other, because each
  ends at the new extreme that starts the next leg. Rally and fall windows
  can overlap.

## 4. What is measured

**Levels:** F = {23.6, 38.2, 50, 61.8, 78.6}.
**Controls:** for each f, the ratios f − 6 and f + 6 (17.6/29.6, 32.2/44.2,
44/56, 55.8/67.8, 72.6/84.6). **Band half-width w = 2 points.**

### 4.1 Q1: where pullbacks end

- **Turn ratio d:** the deepest ratio reached by a wick in bars B + 1 … E − 1
  of a resumed pullback. E's own low is not used, because its order inside
  the bar is unknown. Since B is a swing high, E > B + k, so the window
  always has at least k bars.
- A failed pullback has d ≥ 100. A timed-out one is censored; it is
  reported but not used in Q1.
- **Denominator:** resumed plus failed pullbacks.
- **The statistic for each f:**
  - `share(f)`: the share of pullbacks with d in [f − w, f + w);
  - `ctrl(f)`: the mean of the shares in the two control bands;
  - `bump(f) = share(f) − ctrl(f)`, in percentage points.
  - The two-sided control mean cancels a straight-line slope in the depth
    distribution. A positive bump means turns cluster at the level.
- The same with the turn measured on **closes** (the deepest close),
  descriptive.

### 4.2 Q2: does a touched level hold (the trader's question)

- **Eligible:** a level f, or a control ratio, that was not yet touched by
  the close of bar B + k. Its price is `p(x) = h[B] − x/100 × (h[B] − l[A])`.
- **Touch:** the first bar after B + k whose low is at or below `p(f − w)`,
  that is, inside the band or beyond it.
- **Excluded and counted:**
  - **gap:** the touch bar opens beyond `p(f + w)`, so price jumped the band;
  - **same-bar:** the touch bar also makes the new high (order unknown);
  - **timed out:** the window ends with neither outcome.
- **Wick hold (primary):** after the touch, the move resumes (a high above
  `h[B]`) before any bar's low goes beyond `p(f + w)`. The touch bar's own
  low counts: a touch bar whose wick goes through the band fails.
- **Statistic:** the hold rate of the touches at f, minus the pooled hold
  rate of the touches at its two controls on the same legs, in points.
- **Bounce (descriptive):** price returns to `p(f − 20)` before going
  beyond `p(f + w)`. This is a partial bounce that need not reach a new
  extreme.

### 4.3 Q3: wick or close, this timeframe or the next one down

- **Close hold, same timeframe:** the move resumes before any bar *closes*
  beyond `p(f + w)`. Wicks through the band are allowed.
- **Close hold, next timeframe down** (daily → 4-hour, 4-hour → 1-hour,
  1-hour → 15-minute, 15-minute → 5-minute; weekly → daily):
  - Start at the first lower-timeframe bar, at or after the touch bar's
    open, whose low reaches `p(f − w)`.
  - The level holds if a lower-timeframe high exceeds `h[B]` before a
    lower-timeframe close goes beyond `p(f + w)`.
  - A wick hold does not depend on the timeframe used to judge it, because
    a low is a low. Only the close-based hold changes with the timeframe.
- All descriptive. Each is printed beside the wick hold, with its control
  comparison.

### 4.4 Splits (descriptive)

- rallies vs falls (support vs resistance);
- the touch inside 4–8 AM PT vs the rest (intraday timeframes);
- the touch bar within 15 minutes of a scheduled US release vs not
  (intraday timeframes). Release tables:
  `~/intel_study_archives/us_events_2005_2013` (STUDY) and
  `studies/us_events_2021_2026.csv` (USED);
- the leg's size in ATR, in thirds (does a big move hold its levels
  differently?);
- by year.

## 5. Statistics and honesty

- **Unit:** a leg (Q1) or a touch (Q2). Legs and touches in one calendar
  week share a market, and lower-timeframe legs nest inside higher ones.
  Every interval is therefore a **week-block bootstrap**: 10,000 resamples
  of whole Monday–Friday weeks, seed 20261209, percentile 90% intervals,
  and two-sided p = 2·min(share ≤ 0, share ≥ 0).
- **Primary cells (only these can pass §6):** on STUDY, for each of daily,
  4-hour, 1-hour and 15-minute and each of the five levels, rallies and
  falls pooled:
  - Q1: `bump(f)`;
  - Q2: the wick-hold difference.
  - That is 20 cells per question. **Holm across the 20 within each
    question, at a family-wide 10%.**
- **Everything else is descriptive:**
  - USED;
  - weekly and 5-minute;
  - close-based turns and holds (Q3);
  - the bounce;
  - the splits.
  - The report prints the number of descriptive cells and the expected
    count of chance exclusions (cells × 0.10).
- **Any cell under 20 weeks with an event is INSUFFICIENT.**
- **Power:** entered after the counts step (§8), from the touch counts per
  level and timeframe. Binomial approximation, before the week design
  effect, so optimistic.
- **Hindsight warning,** printed: 2021–2026 has been looked at many times,
  and STUDY was used for R52–R55's 38.2% entry tests.
- **What the comparison can and cannot show:**
  - It can show that price turns at a ratio more than at its neighbours.
  - It cannot show why. Traders acting on Fibonacci lines are one
    explanation, swing structure another: the most recent swing low often
    sits near a common ratio.

## 6. Reading rules (fixed before the run)

- **A level is SUPPORTED on STUDY for a timeframe** if:
  - its Q2 wick-hold difference passes Holm with a positive estimate; AND
  - USED's estimate for the same cell has the same sign.
- A SUPPORTED level earns **one pre-registered entry test with costs**: a
  resting order at the level, the stop beyond the next control band, on
  data not used to choose it. It needs its own spec. SUPPORTED is not
  VALIDATED, and not a trading rule.
- **If no level is SUPPORTED:** DESCRIPTIVE, "on gold, Fibonacci levels do
  not hold more often than the prices next to them". Q1 and Q3 are still
  reported as facts about where pullbacks end and how holds look on each
  timeframe.
- **A Q1 bump without a Q2 difference** means pullbacks end near the level,
  but a trader who waits to see it touched gains nothing. It is reported
  that way.

## 7. Tests (written before the run)

- **Swings:**
  - a planted swing high is found at bar i and confirmed at i + k;
  - ties go to the first bar;
  - nothing is confirmed before i + k (look-ahead).
- **Legs:**
  - a higher high makes B, and a lower one does not;
  - A is the lowest low strictly between the swings;
  - the ATR minimum, with a leg exactly at 1 ATR kept;
  - falls mirror rallies exactly (mirrored prices swap the results).
- **The window:** resumed, failed, timed out and ambiguous, each at its exact
  edge; E's low is not used.
- **Q1:**
  - a pullback ending exactly at f − w is in the band, and at f + w is not;
  - a synthetic depth distribution with a planted spike at 38.2 gives a
    positive bump with an interval above zero (positive control);
  - a smooth one gives an interval spanning zero (null control).
- **Q2:**
  - touch eligibility after B + k only;
  - gap and same-bar exclusions;
  - a touch bar whose wick goes through the band fails;
  - a planted level that holds 80% against controls at 50% is detected
    (positive control);
  - random walks give a difference spanning zero (null control).
- **Q3:** a wick through the band with a close inside holds on closes and
  fails on wicks; the lower-timeframe start bar and its order.
- **Data:**
  - the loader refuses a sealed bar;
  - it skips forward bars and the boundary session, and counts them;
  - weekly bars are built from the daily bars by session week.
- **Statistics:**
  - week blocks share one weight;
  - Holm on known p-values;
  - two-sided p.
- **Run once:** the full step refuses unless the spec's sha256 matches the
  pinned value, and refuses if the report exists.
- **Mutation testing** of the full step before the pin, recorded in this
  spec.

## 8. Process

1. **Counts step** (this rev): legs per timeframe, span and direction;
   legs skipped for ATR history; touches per level and control (eligible
   after confirmation). It computes no turn ratio and no hold. Run once
   through `scripts/reality_run.py --no-env`.
2. **Independent review**, including the outside-evidence search.
3. Power entered; amendments applied; owner sign-off; freeze, with the sha256
   pinned in the runner.
4. **Full run once** through `scripts/reality_run.py --no-env`. Its output
   goes verbatim to `studies/gold_fib_holds_result.md` and the
   validation_log with a finding number, whatever it says. No re-run, no
   amendment after it.

### 8.1 Counts (counts step rev 0, Wed 9 Dec 2026; no turn ratio, no hold, no control-ratio touch computed)

- **Run:** `scripts/reality_run.py --no-env --code <worktree> script <worktree>/studies/gold_fib_holds_study.py counts ~/intel_study_archives`. Exit 0, stderr empty, live project UNCHANGED by hash.
- **Bars:**
  - STUDY: D 2,366; H4 12,873; H1 49,322; M15 189,943; M5 560,243; W 407.
  - USED: D 1,388; H4 8,321; H1 31,816; M15 127,112; M5 381,285; W 281.
  - Forward bars skipped: D 41, H4 248, H1 951. No sealed bar was refused, because none was present.
- **Legs and touches of the Fibonacci levels after confirmation, STUDY** (rally / fall):

  | TF | Legs | Median leg | Median band (4 points) | Touches 23.6 / 38.2 / 50 / 61.8 / 78.6 |
  |---|---|---|---|---|
  | W | 23 / 16 | $131 / $148 | $5.24 / $5.91 | 0/0/2/4/7 ; 0/0/1/5/7 |
  | D | 129 / 93 | $59 / $63 | $2.36 / $2.51 | 2/11/18/23/30 ; 2/12/20/30/35 |
  | H4 | 548 / 463 | $23.5 / $26.5 | $0.94 / $1.06 | 15/83/123/135/139 ; 5/56/96/108/142 |
  | H1 | 1,573 / 1,362 | $14.0 / $15.2 | $0.56 / $0.61 | 53/181/236/267/325 ; 41/134/207/268/333 |
  | M15 | 5,924 / 5,500 | $6.1 / $6.6 | $0.24 / $0.27 | 122/530/936/1266/1429 ; 72/428/865/1183/1451 |
  | M5 | 16,980 / 16,108 | $3.4 / $3.6 | $0.14 / $0.14 | 297/1755/3140/4160/4904 ; 193/1386/2832/3988/4944 |

- **USED** (rally / fall): legs D 69 / 48, H4 365 / 314, H1 981 / 897, M15 3,905 / 3,715, M5 11,453 / 11,038, W 17 / 12. Touches are in the counts output.
- **Few shallow touches, by construction.** By the time a swing high is confirmed (k bars after it), price has usually already passed 23.6%, and often 38.2%. Those levels are then not eligible.
  - So the shallow levels have the fewest Q2 touches: H4 23.6 has 20.
  - A trader who waits for the swing to be confirmed can rarely trade 23.6%.
  - This reveals where price stands k bars after the extreme, not whether any level held.
- **Power for Q2** (STUDY, rallies and falls pooled; hold rate near 50%; controls about twice the touches; binomial, before the week design effect, so optimistic). The smallest difference detectable with 80% power:

  | TF | 23.6 | 38.2 | 50 | 61.8 | 78.6 |
  |---|---|---|---|---|---|
  | D (single test at 10%) | 76 | 32 | 25 | 21 | 19 |
  | H4 (single) / (Holm's first step, 0.5%) | 34 / 50 | 13 / 19 | 10 / 15 | 10 / 14 | 9 / 13 |
  | H1 (single) / (Holm first) | 16 / 23 | 9 / 13 | 7 / 11 | 7 / 10 | 6 / 9 |
  | M15 (single) / (Holm first) | 11 / 16 | 5 / 7 | 4 / 5 | 3 / 5 | 3 / 4 |

  - All figures are in points.
  - For scale: Osler's support/resistance effect in FX was 4.6 points.
  - **Daily** can detect only a very large effect, and **4-hour** only one of 10 points or more.
  - Only **1-hour** and **15-minute** can see an effect of Osler's size. On 15-minute the band is about $0.25, close to the spread.
  - The review should weigh whether daily belongs in the primary family.

### 8.2 Counts-step mutants (Wed 9 Dec 2026, scratch copies, `PYTHONDONTWRITEBYTECODE=1`)

- **15 named mutants.** 11 were caught at first; 4 survived.
- **Three survivors were gaps, now each covered by a test:**
  - the pre-confirmation check removed;
  - the origin allowed on the extreme bar;
  - the window one bar short.
- **One is equivalent:** the touch search starting at B + 1 instead of B + k + 1.
  - The pre-confirmation check has already returned None if any of bars B + 1 … B + k reached the band.
  - So the wider search can find nothing new.
- 20 tests pass on the unmutated copy.

## 9. Not in this spec (a separate spec, BRK-1)

The owner's second question: **what is behind gold's breakouts?** News,
structure, the dollar, or something else? That gets its own spec.
- The breakouts would be those of R45, the latest daily and 4-hour swing.
- Each breakout would be tagged:
  - a US release nearby;
  - the session;
  - the size of the move before it, and whether the range was quiet;
  - the dollar's move the same day (EUR/USD and USD/JPY are on the account);
  - and, if an outside source is approved, US real yields.
- The tags would then be compared between breaks that held and breaks that
  failed. It is kept apart from this spec so that each has its own
  pre-registration and its own correction.
