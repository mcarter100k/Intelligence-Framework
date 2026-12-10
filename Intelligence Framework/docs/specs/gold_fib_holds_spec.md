# Spec GFH-1: do gold pullbacks hold at Fibonacci levels more than at other prices? (descriptive pre-registration draft)

> 2026-12-10, owner ruling (gold only): background lines about the earlier currency-pair studies were removed. No rule, number, cell or verdict changed. The spec as frozen and run is in git history at 9e97244 (sha256 b8ff2338525ed8c0…).

**Status: FROZEN rev 2, Wed 9 Dec 2026.**
- **Owner sign-off:** "approve the fib spec", Wed 9 Dec 2026.
- Rev 2 adds only the freeze notes (§8.3) and the full-step mutation record
  (§8.2). They fix implementation details the design left open. Both were
  written before any outcome was computed on real data.
- The runner pins this file's sha256. Any edit after the freeze makes it
  refuse to run.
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
- **R48** measured how often a pullback *reaches* each level on one
  4-hour detector (gold: 23.6% reached by 93–100%, 38.2% by 71–90%, 50% by
  59–75%, 61.8% by 44–60%). Reaching is not holding.
- **R52–R55** (gold) graded entries at 38.2% as trades. They test a full
  trade, not whether the level itself stops price.
- **Nothing has asked whether price turns *at* a Fibonacci ratio more often
  than at a nearby ratio that is not one.** That comparison is the whole
  study: any line drawn on a chart "holds" some of the time. A level is
  only support or resistance in a useful sense if it holds more often than
  the prices around it.

**Outside evidence (found by the independent review, 9 Dec 2026; each
labelled as the reviewer reported it):**
- **Kerobyan (2016), forexop.com, practitioner:**
  - Data: 9 USD pairs, 1-minute bars, 2003–2016, 40,243 corrections.
  - Result: no peaks at the Fibonacci ratios compared with nearby ratios.
  - VERIFIED on the page by the reviewer.
- **Tsinaslanidis, Guijarro and Voukelatos (2022), *Expert Systems with
  Applications* 187:**
  - Data: automatic Fibonacci retracements in three equity markets.
  - Result: behaviour at Fibonacci and non-Fibonacci zones did not differ
    statistically.
  - Title, authors and venue VERIFIED. The result was READ in a summary only;
    the paper is paywalled.
- **Zhang (2026), arXiv:2612.02302, preprint:**
  - Data: 12 US equities and ETFs, daily bars. Not swing-based, and the
    outcome is a return.
  - Result: the range decile holding 0.618 did worse than both neighbours.
  - VERIFIED in the HTML by the reviewer. A weak analogue.
- **Grimes (2013)**, summarised by Thrasher: no clustering at the Fibonacci
  ratios across stocks, futures and currencies. READ in a secondary summary
  only.
- **No peer-reviewed study was found showing Fibonacci levels beating a
  non-Fibonacci control.** That is a search result, not proof that none
  exists. **None of the above is on gold, and none of it was re-checked by
  me.**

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

- **STUDY, 2006-03-19 (the session of the archive's first bar, an H1 bar
  at 20:00 UTC that Sunday) → 2013-12-31: the primary span.** XAU_USD mid
  bars:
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
  - The method itself says to wait until "the timeframe below is making
    lower highs". k-bar confirmation stands in for that, so that one fixed
    rule applies on every timeframe. The substitution is deliberate.
- **Out of scope:** confluence with higher-timeframe levels (the owner's
  zones). Only the Fibonacci of each leg on its own timeframe is tested.

### 3.4 The pullback window

- It starts at bar B + 1 and ends at the first of these:
  - **Resumed:** a bar's high exceeds `h[B]`, a new extreme. That bar is E.
    This is the method's "new extreme: the old lines are stale".
  - **Failed:** a bar's low falls below `l[A]`. The impulse failed, as in
    the method's "price breaks the origin".
  - **Timed out:** 60 bars of the timeframe without either.
  - **Truncated:** the data ends first. Excluded from Q1 and Q2, and
    counted.
- A bar that does both, a new high and a low under the origin, is
  **ambiguous**: excluded from Q1 and Q2, and counted.
- Rally windows on one timeframe never overlap each other, because each
  ends at the new extreme that starts the next leg. Rally and fall windows
  can overlap.

## 4. What is measured

**Levels:** F = {23.6, 38.2, 50, 61.8, 78.6}.
**Controls:** for each f, the ratios f − 6 and f + 6 (17.6/29.6, 32.2/44.2,
44/56, 55.8/67.8, 72.6/84.6).
**Placebo centres** (calibration, §5): P = {12, 17, 29, 44, 56, 72, 88}.
Each is at least 4 points from every Fibonacci ratio and from the thirds
(33.3, 66.7). Each placebo is scored exactly like a level, with its own
±6 controls.
**"Reaches"** means at or beyond the price, for every line in this spec.

### 4.1 Q1: where pullbacks end (descriptive)

- **Turn ratio d:** the deepest ratio reached by a wick in bars B + 1 … E − 1
  of a resumed pullback. E's own low is not used, because its order inside
  the bar is unknown. Since B is a swing high, E > B + k, so the window
  always has at least k bars.
- A failed pullback has d ≥ 100. Timed-out, truncated and ambiguous ones are
  reported but not used.
- **Denominator:** resumed plus failed pullbacks.
- **The statistic for each f,** with band half-width w = 2 points:
  - `share(f)`: the share of pullbacks with d in [f − w, f + w);
  - `ctrl(f)`: the mean of the shares in the two control bands;
  - `bump(f) = share(f) − ctrl(f)`, in percentage points.
  - The same for each placebo centre. The report prints each level's rank
    among the 7 placebos.
- **Why Q1 is descriptive (rev 1):**
  - It is conditioned on hindsight: the end of the pullback is known only
    afterwards.
  - On random walks it shows a small positive bump at 23.6 and 38.2 (about
    +0.1 points), because the depth distribution is a hump (review M3).
- The same with the turn measured on **closes**, descriptive.

### 4.2 Q2: does a touched level hold (the trader's question; primary)

- **Eligible:** a ratio x (a level, control or placebo) whose price
  `p(x) = h[B] − x/100 × (h[B] − l[A])` was not reached by any low in bars
  B + 1 … B + k.
- **Matched legs (rev 1):** a level and its two controls are compared only
  on legs where **all three** are eligible at B + k. The same applies to
  each placebo and its controls.
- **Touch:** the first bar after B + k, within the pullback window (§3.4),
  whose low reaches `p(x)`. Ambiguous and truncated legs give no touches.
- **Outcome: a 1:1 test from the level, D = 8 ratio points (rev 1):**
  - after the touch, does price reach `p(x − D)` (back toward the extreme)
    before it reaches `p(x + D)` (through the level)? That is a hold, or
    else a break.
  - **On the touch bar** only a low reaching `p(x + D)` counts, as a break,
    because its high may have come before the touch. A touch bar that
    reaches both is ambiguous.
  - **On later bars,** a bar reaching both is ambiguous.
  - Each outcome is looked for over up to 60 bars from the touch. It may run
    past the pullback window: a new extreme counts as a hold, because
    `p(x − D)` lies below it.
- **Excluded and counted:**
  - **gap:** the touch bar opens at or beyond `p(x)`;
  - **ambiguous:** as above;
  - **timed out:** neither outcome within 60 bars;
  - **truncated:** the data ends first.
- **Statistic:**
  - each level's hold rate minus the **equal-weight mean** of its two
    controls' hold rates (rev 1; it was the pooled rate), on matched legs,
    in points.
- **Why this outcome (review H2):**
  - Rev 0's "wick hold" (a new extreme before going 2 points through) had
    a 4–14% rate on random walks, and mostly re-measured Q1.
  - A symmetric barrier is depth-neutral when price has no memory.
  - It reads directly as a trade with a 1:1 reward-to-risk ratio.
- **Null calibration (observed this session):** random walks from the
  reviewer's generator were run through the counts code (`legs`,
  `window_end`) with my own barrier implementation. Each run used 6 seeds ×
  200,000 bars; the two configurations were k = 4 with fat tails and k = 5
  Gaussian.
  - Hold rates were 42–50%.
  - The level-minus-controls differences were −0.65 to +2.02 points, of
    mixed sign across levels and configurations: noise, not a lean.
  - Rev 0's pooled wick-hold difference on the same kind of walks was
    +0.38 to +0.73 points at 23.6–61.8, every one of them positive.
- **Placebo ranks:** the report prints each level's statistic and its rank
  among the 7 placebo centres on the same timeframe.

### 4.3 Q3: what "hold" means (descriptive)

- **Close version, same timeframe:**
  - a hold if a high reaches `p(x − D)`;
  - a break only when a bar *closes* at or beyond `p(x + D)`. Wicks through
    are allowed.
- **Close version, next timeframe down** (daily → 4-hour, 4-hour → 1-hour,
  1-hour → 15-minute, 15-minute → 5-minute; weekly → daily):
  - It starts at the first lower-timeframe bar, at or after the touch bar's
    open, whose low reaches `p(x)`.
  - It runs to the time 60 higher-timeframe bars after the touch.
  - A touch with no lower-timeframe bars in that span is excluded and
    counted.
- **New-extreme hold** (rev 0's wick hold): the move makes a new extreme
  before any low reaches `p(x + 2)`.
- **Bounce:** price reaches `p(x − 20)` before `p(x + 2)`.
- Each is printed beside the 1:1 outcome, with the same matched-control
  difference.

### 4.4 Sensitivities and splits (descriptive)

- **Controls at ±8** in place of ±6, because the thirds (33.3, 66.7) sit
  inside the ±6 control bands of 38.2 and 61.8 (review M6).
- **The thirds** 33.3 and 66.7 scored as their own levels.
- **Legs of 2 ATR or more** in place of 1 ATR (review L10). The earlier
  first-pullback spec used 2 daily ATR.
- rallies vs falls (support vs resistance);
- the touch inside 4–8 AM PT vs the rest (intraday timeframes);
- the touch bar within 15 minutes of a scheduled US release vs not
  (intraday timeframes). Release tables:
  `~/intel_study_archives/us_events_2005_2013` (STUDY) and
  `studies/us_events_2021_2026.csv` (USED);
- the leg's size in ATR, in thirds;
- by year.

## 5. Statistics and honesty

- **Unit:** a touch (Q2) or a leg (Q1). The fib-minus-control difference is
  a comparison within each leg.
  - Every touch is assigned to the week of its leg's confirmation bar
    B + k, so a leg's touches stay together (review M5).
  - Intervals come from a **block bootstrap of weeks**: 10,000 resamples,
    seed 20261209, percentile 90% intervals, two-sided
    p = 2·min(share ≤ 0, share ≥ 0).
  - **Block length** by the timeframe's window: weekly 52 weeks, daily 13,
    4-hour 4, and 1-hour, 15-minute and 5-minute 1.
  - Timeframes are never pooled.
- **Primary cells (only these can pass §6):** Q2's 1:1 difference on
  STUDY, rallies and falls pooled, in these **12 cells** (rev 1):
  - 4-hour, 1-hour and 15-minute;
  - each at 38.2, 50, 61.8 and 78.6.
  - **Holm across exactly these 12, at a family-wide 10%.** m = 12 is fixed.
  - An INSUFFICIENT cell still counts in m and cannot pass.
- **Descriptive by count, not by outcome:**
  - Daily (review M4).
  - 23.6 on every timeframe. After the review, the matched-leg counts gave
    only 5 / 34 / 60 touches on 4-hour / 1-hour / 15-minute, so the
    detectable difference is 19 points or more (§8.1).
  - A swing confirmed k bars after its extreme has usually already passed
    23.6%. A trader using that rule can rarely trade it.
- **Everything else is descriptive:**
  - Q1;
  - USED;
  - weekly, daily and 5-minute;
  - Q3;
  - the sensitivities and splits.
  - The report prints the number of descriptive cells and the expected
    count of chance exclusions (cells × 0.10).
- **Any cell with fewer than 20 weeks with a touch is INSUFFICIENT.**
- **Power:** §8.1, recomputed on matched legs in counts rev 1.
- **Hindsight warning,** printed: 2021–2026 has been looked at many times,
  and STUDY was used for R52–R55's 38.2% entry tests.
- **What the comparison can and cannot show:**
  - It can show that price holds at a ratio more than at its neighbours.
  - It cannot show why. Traders acting on Fibonacci lines are one
    explanation, swing structure another.

## 6. Reading rules (fixed before the run)

- **A level is SUPPORTED on STUDY for a timeframe** if all three hold:
  - its Q2 1:1 difference passes Holm (m = 12) with a positive estimate;
  - its statistic is above every one of the 7 placebo centres' on that
    timeframe;
  - on USED, the same cell is not INSUFFICIENT and its estimate has the same
    sign (review L7). USED's interval is printed.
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
- **Matched legs:** a leg where the shallow control was reached by B + k
  gives no touch at the level or at either control.
- **Q1:**
  - a pullback ending exactly at f − w is in the band, and at f + w is not;
  - a synthetic depth distribution with a planted spike at 38.2 gives a
    positive bump with an interval above zero (positive control);
  - a smooth one gives an interval spanning zero (null control).
- **Q2:**
  - touch eligibility after B + k only;
  - the gap exclusion;
  - on the touch bar, only the break barrier counts;
  - both barriers in one bar is ambiguous;
  - a hold past the pullback window counts;
  - the equal-weight control mean;
  - a planted level that holds 80% against controls at 50% is detected
    (positive control);
  - random walks give an interval spanning zero (null control);
  - the placebo rank.
- **Q3:**
  - a wick through the barrier with a close inside holds on closes and
    breaks on wicks;
  - the lower-timeframe start bar, its end, and missing bars.
- **Falls:** a planted fall leg whose expected B, A and touch are written out
  by hand (review L9).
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

1. **Counts step:** legs per timeframe, span and direction; legs skipped
   for ATR history; touches at each level, eligible after confirmation
   (rev 0). Rev 1 adds matched-leg touches at each level and its controls,
   with ambiguous legs excluded. It computes no turn ratio and no hold. Run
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

### 8.1a Counts rev 1 (Wed 9 Dec 2026; matched legs; no turn ratio, no hold computed)

- **Runs:** `reality_run.py --no-env --code <worktree> script … counts ~/intel_study_archives`.
  - **The first run stopped on purpose.** The 1-hour file's first bar
    (Sunday 2006-03-19 20:00 UTC) fell before a 2006-03-20 start, and the
    span guard refused it: exit 1, project UNCHANGED by hash.
  - STUDY now starts at 2006-03-19. The second run: exit 0, stderr empty,
    project UNCHANGED by hash.
- **STUDY matched-leg touches, rallies + falls,** given as level (low
  control, high control):

  | TF | 23.6 | 38.2 | 50 | 61.8 | 78.6 |
  |---|---|---|---|---|---|
  | D | 1 (1, 0) | 14 (16, 11) | 31 (33, 26) | 43 (48, 40) | 61 (63, 58) |
  | H4 | 5 (7, 4) | 74 (97, 61) | 172 (191, 151) | 222 (244, 208) | 249 (271, 232) |
  | H1 | 34 (52, 27) | 206 (259, 175) | 343 (403, 304) | 436 (489, 391) | 568 (623, 535) |
  | M15 | 60 (83, 50) | 581 (730, 477) | 1,327 (1,526, 1,153) | 2,023 (2,254, 1,825) | 2,562 (2,854, 2,340) |

  - Ambiguous legs: 0–35 per cell. Truncated: 0–1.
  - USED's counts are in the run output (roughly 60% of STUDY's on 4-hour
    and below).
- **Power on the 1:1 outcome** (hold rate near 45% from the null
  simulations; the variance is p(1−p)[1/n_level + (1/n_low + 1/n_high)/4];
  80% power). These figures supersede §8.1's power table. The smallest
  difference detectable, as a single test at 10% / at Holm's first step
  with m = 12:

  | TF | 23.6 | 38.2 | 50 | 61.8 | 78.6 |
  |---|---|---|---|---|---|
  | D | — | 41 / 58 | 28 / 39 | 23 / 33 | 19 / 28 |
  | H4 | 68 / 96 | 18 / 25 | 12 / 17 | 10 / 14 | 10 / 14 |
  | H1 | 26 / 37 | 11 / 15 | 8 / 12 | 7 / 10 | 6 / 9 |
  | M15 | 19 / 28 | 6 / 9 | 4 / 6 | 3 / 5 | 3 / 4 |

  - The Holm figures were computed with m = 14 before the family was cut to
    12, so they are slightly conservative.
  - The formula ignores two effects that pull in opposite directions:
    - the positive correlation between a level and its controls on the same
      legs, which narrows the interval;
    - the week-block design effect, which widens it.
  - **What the 12 primary cells can see:**
    - **15-minute:** a level holding about 3–9 points more often than its
      neighbours.
    - **1-hour:** about 6–15 points.
    - **4-hour:** about 10–25 points.
    - Osler's support/resistance effect in FX was 4.6 points. Only
      15-minute (and 1-hour at the deeper levels) is sized for that.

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
- **Rev 1, 22 named mutants** (the rev 0 set adapted, plus matched legs,
  the ambiguous and truncated exclusions, the touch at p(x) rather than the
  band edge, the offset, and the STUDY start):
  - 19 were caught at first. 3 survived:
    - the offset moved to 5 and the STUDY start moved to 1 January. Both
      are now pinned by a test and caught.
    - the touch search from B + 1, which is equivalent as before.
- 23 tests pass on the unmutated copy.
- **Full step, 42 named mutants** (`studies/gold_fib_holds_mutants.py`,
  Wed 9 Dec 2026, each on a scratch copy, `PYTHONDONTWRITEBYTECODE=1`):
  - 37 were caught at first. 5 survived, and each was a real gap:
    - a one-sided p;
    - INSUFFICIENT counting records instead of weeks;
    - the 2-ATR subset at 1 ATR;
    - the close version's window one bar short;
    - a tie with a placebo counted as beating it.
  - Each now has a test. Rerun: **42 of 42 caught**, and 62 tests pass on
    the unmutated code.
  - **Finding from the 2-ATR test:** on random walks every leg in a 12,000-bar
    hourly walk was at least 2 ATR. The 2-ATR sensitivity may therefore differ
    little from the main cells. The test now uses a hand-built 1.5-ATR leg.

### 8.3 Freeze notes (rev 2: implementation details fixed before any outcome)

These settle points the design left open. None was chosen by looking at real
outcomes. The only data seen were random walks and hand-built bars in the
tests.
1. **Placebo rule (§6).** A level must beat every placebo centre that has an
   estimate and is not INSUFFICIENT, and at least one placebo must qualify.
   - On a random walk, centre 12 had no matched touch and centre 17 had 5: a
     swing confirmed k bars after its extreme has nearly always passed 6–23%.
   - Read literally ("all 7"), the rule could never pass. The report prints
     how many placebos were compared and how many skipped.
2. **Bootstrap (§5).**
   - Blocks are fixed runs of L consecutive weeks, counted from the Monday of
     the span's first session, over every week of the span (empty weeks
     included).
   - The weights are multinomial over the blocks: 10,000 resamples, seed
     20261209.
   - A resample in which a rate is undefined is dropped and counted.
3. **INSUFFICIENT (§5).** Q2 and Q3: the smallest, across the level and its
   two controls, of the number of weeks with a graded touch. Q1: weeks with a
   pullback ending in each band.
4. **Q2 scan.** The touch bar, then the next 60 bars.
5. **Close version.**
   - On a later bar, a high reaching the hold line counts before that bar's
     close, because the high comes no later than the close.
   - A start bar that closes through while its high reaches the hold line is
     ambiguous.
6. **Next timeframe down.**
   - The span ends at the open of the higher bar t + 61, matching Q2's touch
     bar plus 60 bars.
   - Two kinds of touch are excluded and counted: no lower bars in the span
     (`ltf_missing`), and lower bars that never reach the level
     (`ltf_no_touch`).
   - It is truncated, not timed out, if the lower data end before the span
     does.
7. **New-extreme hold.** The hold line is a high above the extreme, and the
   touch-bar rule is as in Q2.
8. **Exclusions.** The gap, ambiguous, timeout and truncated exclusions apply
   to every Q3 measure too.
9. **Splits.**
   - **Morning:** the touch bar opens 4:00–7:59 AM PT.
   - **Release:** a scheduled US release falls between 15 minutes before the
     touch bar's open and 15 minutes after its close.
   - Morning and release classify each touch by its own bar.
   - **Leg-size thirds:** cut at the 1/3 and 2/3 order statistics of size/ATR
     over the timeframe and span's legs, both directions.
   - **Year:** the session year of B + k.

## 9. Review record

- **Independent review, Wed 9 Dec 2026: REQUEST CHANGES.**
  - The reviewer computed nothing on real data and opened no sealed data.
  - Their simulations used the counts code on random walks.
- **HIGH:**
  - **H1:** the pooled Q2 control was biased toward a false positive.
    Reproduced by me: on 6 × 200,000 Gaussian bars, the pooled difference
    was +0.38 to +0.73 points at 23.6–61.8.
    - Fixed by the equal-weight mean, matched legs and placebo ranks
      (§4.2, §6).
  - **H2:** the wick hold mostly re-measured Q1, with a 4–14% base rate.
    - Fixed by the symmetric 1:1 barrier as the primary outcome (§4.2). The
      wick hold is now descriptive (§4.3).
- **MEDIUM:**
  - **M3:** the Q1 bump is biased too. Q1 is now descriptive, with placebo
    ranks.
  - **M4:** the primary family was not pinned.
    - Now 12 cells, m fixed, and INSUFFICIENT cells counted in m.
    - Daily and 23.6 are descriptive. 23.6 on 1-hour and 15-minute moved
      after the rev 1 matched-leg counts and before any outcome (§8.1).
  - **M5:** week blocks were too short, and a leg's touches were split
    across weeks.
    - Now each touch goes to the week of B + k, and the block length
      follows the timeframe.
  - **M6:** the thirds sit inside the ±6 control bands. Added ±8 controls
    and the thirds as descriptive cells.
- **LOW:**
  - **L7:** the replication rule. USED must not be INSUFFICIENT, and its
    interval is printed.
  - **L8:** spec gaps. "Reaches" is defined, the same-bar and later-bar
    cases are set, and "truncated" is its own label. The lower-timeframe end
    and missing bars are set.
  - **L9, code:**
    - `count_cell` now excludes ambiguous legs;
    - STUDY starts at the session of the archive's first bar (2006-03-19). The first rev 1 counts run stopped on that bar under a 2006-03-20 start: the span guard refused it, exit 1, project unchanged;
    - a hand-written fall test was added.
  - **L10:** the k-bar confirmation substitution is stated, a 2-ATR
    sensitivity is added, and confluence is named out of scope.
- **Owner sign-off, Wed 9 Dec 2026:** "approve the fib spec". Frozen as rev
  2 with the freeze notes (§8.3).
- **Not checked by the reviewer:** Osler (2000), whose PDF was unreadable,
  and weekend gaps, which the simulations did not contain. The 4.6-point
  figure is VERIFIED in GRL-1's own review (`gold_round_levels_spec.md`).

## 10. Not in this spec (a separate spec, BRK-1)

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
