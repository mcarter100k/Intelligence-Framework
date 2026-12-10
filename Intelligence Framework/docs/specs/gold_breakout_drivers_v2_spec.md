# Spec BRK-1b: what is around gold's breakouts, and does it change whether they hold? (descriptive pre-registration; BRK-1 with a three-pair dollar basket)

**Status: FROZEN, Thu 10 Dec 2026.** The sha256 of this file is pinned in
`studies/gold_breakout_drivers_v2_study.py`, which runs once. The counts step
and the detection floor have run (§9.1, §5); no held share by tag had been
computed for BRK-1b at the freeze.

## 0. What BRK-1b is, and what it is not

- **One change from BRK-1 rev 1.** BRK-1 (frozen Wed 9 Dec 2026, run once,
  R60) measured the dollar with four currency pairs. On 2026-12-10 the owner
  ruled the repo gold only and asked for the fourth pair, the last non-gold
  market left in it, to go as well (the exact request and the pair are in the
  validation_log entry for this change and in git at 5cb485c). Offered a
  choice between deleting BRK-1 and re-running it, the owner chose "Re-run
  without it": a new pre-registered study with a three-pair dollar basket.
  T2's basket is now `(r_USDJPY − r_EURUSD − r_AUDUSD) / 3`. Every other rule, threshold, span,
  seed, cell, test and reading rule is BRK-1 rev 1's, unchanged.
- **Not a blind test.** BRK-1's result was read before this spec was
  written: no tag SUPPORTED; the dollar cell +1.7 points [−3.9, +7.5], not
  beating its placebo. The change was made for a reason unrelated to that
  result, and nothing else changed, so no choice here was tuned to it.
  BRK-1b replaces R60 as the record of this question. It re-asks the same
  question on almost the same measure; it does not independently confirm
  BRK-1.
- **The T2 threshold stays at 0.5.** An average of three pairs need not
  cross 0.5 on the same bars as an average of four. Changing the threshold
  after seeing R60 would be a choice made with the answer in view, so it
  stays. (§9.1: T2 tags 271 of 740 STUDY 4-hour breaks; BRK-1 tagged 276.)
  The EUR/USD-only sensitivity never used the fourth pair and is unchanged.
- **Where BRK-1 went.** Its spec, runner, tests and mutants were moved to
  the BRK-1b files with `git mv`, so their history follows. Its result file
  was removed. All of it is in git at 5cb485c. The fourth pair's price files
  were deleted from the archive on 2026-12-10 (owner ruling), so BRK-1
  cannot be re-run from disk.
- **What the sections below hold.** §1–§8 are BRK-1 rev 1's method with
  the basket changed. §9.1, §11 and §12 keep BRK-1's design record, which
  BRK-1b inherits. Wherever a number depends on the basket, BRK-1b's own
  figure is given and labelled.
- **Review.** There is no new independent review. The method is BRK-1 rev
  1's, which had one (§11), and the code change is the one line listing the
  pairs. The mutation set was rerun on the BRK-1b code before the freeze
  (§12).

**BRK-1's status and revisions (rev 1, frozen Wed 9 Dec 2026).** Owner
sign-off: "approve rev 1, then build the breakout study". Its full step was
built and tested (§12), its spec's sha256 was pinned in its runner, and it
ran once (R60).
- **Rev 1 (independent review, §11):** the review asked for changes. Applied:
  - the primary statistic is now a difference **within direction and size
    band**, because upside breaks dominate T3 and hold differently (§5);
  - a **shifted-tag placebo** is added to the reading rules, because a tag
    that persists for weeks makes the bootstrap too generous (§5, §7);
  - **T1 moves to descriptive** (it can see only differences of 20+ points),
    so the primary family is T2 and T3, Holm m = 2;
  - Q1 ratios get **baselines**: clock-matched for T1, a shuffled-return null
    for T2, T4 and T6 (§4.2);
  - a thin-cell rule, an EUR/USD-only sensitivity, the T5 wording matched to
    the code, T4 relabelled, and more printed counts.
- **Rev 0.2:** the STUDY bars now go through the approved weekend rule (§2).
  The first counts run read the raw files without it (§9.1).
- **Owner decisions, Wed 9 Dec 2026:** "yes to all three, use 3 days". That
  means:
  - real yields from FRED are in (T7);
  - EUR/USD was fetched and joins the dollar basket (§2);
  - the 4-hour failure window is 3 days, 18 bars (§3).
- **Owner request, Wed 9 Dec 2026:** "We want to understand how this pair is
  moving, what is driving these moves. When we're having breakouts, is it
  news that's affecting this? Is it just market structure? Did something
  happen? … connect the dots."
- **Descriptive:** no trading rule. A tag that passes §7 earns a trade test
  with costs, under its own spec.
- **Free zone:** a study, its tests, and data outside the repo.

**Why.** What is already known about gold breakouts:
- **R45** measured how often gold's daily swing breaks hold: a close beyond
  still came back inside about 4 times in 10. It never asked what was
  happening when a break occurred. Its suggestion that "breaks against the big
  trend fail more" is untested.
- **R57** measured how long US releases disturb gold:
  - NFP: from the release to about +35 minutes;
  - CPI: none in 2006–2013, and about +30 minutes in 2021–2026;
  - FOMC: from 5 minutes before to at least +175 minutes.
  - It did not ask whether breakouts cluster on release days.
- **R58:** Fibonacci levels did not hold better than nearby prices, so
  "structure" here means swing breaks, not fib lines.

**What this can and cannot answer:**
- It **can** say how often breakouts coincide with each candidate driver,
  compared with how often that driver is present at all. It can also say
  whether breaks with the driver hold more or less often than breaks without.
- It **cannot** prove a cause. "The break came on a CPI day" is a
  coincidence that can be counted, not proof that CPI moved it.
- **Unscheduled news** (a war headline, a surprise central-bank move) is not in
  any data on disk. The study can only flag a big move with no scheduled
  release (T6), and cannot name what happened.

---

## 1. Questions

- **Q1. What is around a breakout?** For each driver tag (§4), compare its
  share at breakouts with its share across all bars (the base rate), as a
  ratio. "Is it news?" becomes: are breakouts on release days more common than
  release days are? **A raw ratio is not evidence by itself (rev 1):** with no
  driver at all, breaks still fall on big bars and busy clock hours more than
  on others. In the review's random-walk simulations, T1 from the clock alone
  gave 1.71, T2 2.49, T4 1.54 and T6 3.49. Every ratio is printed beside its
  baseline (§4.2).
- **Q2. Does it change the outcome?** This is the primary question. Do breaks
  with the tag hold more often, or less, than breaks of the same direction
  and size without it?
- **Q3. A plain-English split.** Each break is put in one bucket, in a fixed
  order (§4.3), and the report prints the share in each. Descriptive.

## 2. Data and spans

- **STUDY 2006-03-19 → 2013-12-31: primary. USED 2021-04-27 → 2026-09-09:
  replication**, learning only. The sealed 2014-01-01 → 2021-04-26 block is
  refused by the loader. Forward bars and the 2026-09-10 boundary session are
  skipped and counted. The rules are as in GFH-1 §2.
- **Gold:** XAU_USD daily, 4-hour and 1-hour mid bars,
  `~/intel_study_archives/leg_data/{study,modern}/XAU_USD_{D,H4,H1}.csv`.
- **The weekend rule (rev 0.2).** Every instrument's D, H4 and H1 bars go
  through `history_study_convert.convert` before the span cut. That is the
  approved rule (`study_weekend_candle_spec.md` §6): Saturday-session candles
  are dropped, and Sunday-session candles are folded into the next session.
  - It is the same code that built `research_archive_legs`.
  - The counts step checks that the converted gold bars are identical to
    that archive's rows, span by span, and prints the result.
  - The raw STUDY files hold weekend-session candles: gold D 14.4%, H4 5.9%,
    H1 2.7%. The USED files hold none.
- **The dollar (BRK-1b):** USD/JPY, EUR/USD and AUD/USD, at the same
  timeframes, in `leg_data/{study,modern}/`. BRK-1 also used a fourth pair;
  BRK-1b does not, and its files are no longer on disk (§0).
  - **EUR/USD (added rev 0.1):** fetched Wed 9 Dec 2026 2:50 PM PT by
    `studies/brk1_data.py eurusd`, into
    `leg_data/{study,modern}/EUR_USD_{D,H4,H1}.csv`.
    - It used the same two guarded fetches as the other legs, so the sealed
      block was refused before sending and on receipt.
    - Hashes are in `leg_data/data_hashes_eur_usd.json`.
    - Candles: STUDY D 3,005, H4 15,268, H1 58,726; modern D 1,460, H4 8,760,
      H1 35,037.
    - The run went through `reality_run.py`: exit 0, project unchanged.
  - The dollar-leg files start in January 2005. The loader skips bars
    before the span's start and counts them.
- **Scheduled US releases:**
  - STUDY: `~/intel_study_archives/us_events_2005_2013/us_events_2005_2013.csv`
    (NFP 108, CPI 108, FOMC 78 rows);
  - USED: `studies/us_events_2021_2026.csv` (NFP 66, CPI 66, FOMC 45).
  - Both are the tables GRW-1 and GFH-1 used. Scheduled rows with a time only.
- **US real yields (T7, added rev 0.1):** FRED series DFII10, the daily US
  10-year TIPS yield.
  - Fetched Wed 9 Dec 2026 by `studies/brk1_data.py fred` into
    `~/intel_study_archives/fred/DFII10_{study,used}.csv`, with hashes in
    `fred/data_hashes.json`.
  - It was requested one window at a time (2005-01-01 → 2013-12-31 and
    2021-04-27 → 2026-09-09), so no sealed-block row was downloaded. The
    parser refuses one in any case (tested).
  - Rows: STUDY 2,347 (94 holidays); USED 1,402 (59 holidays).
  - The fetch sent no account details and nothing personal.
- **Session:** `(t in New York + 7 hours).date()`, as in GFH-1.

## 3. Breakouts

- **Swings:** the markup rule, through the `markup_swings.swings` function
  that R45 used: daily k = 3, 4-hour k = 4. A swing is known only k bars
  after its extreme.
- **The level:** the latest confirmed swing high (for upside breaks) or swing
  low (for downside breaks) at the time of the bar.
- **A break (R45's definition C):** the first bar that closes beyond the
  level. Each level gives at most one break.
- **Held or failed:**
  - **Daily:** failed if a close is back inside on bars d+1 to d+3 (R45).
  - **4-hour:** failed if a close is back inside on bars d+1 to d+18, the
    same 3 days as R45's daily window. Owner decision, Wed 9 Dec 2026: "use 3
    days".
  - Otherwise held. A break whose window runs past the data is excluded and
    counted.
- **The break's size:** its close beyond the level, in ATR14 of its
  timeframe. Reported, because R45 found size decides most of the outcome
  (≥ 1 ATR held about 9 in 10).
- **Timeframes:**
  - **4-hour: primary.** R45's daily counts (151 / 96 close breaks) are too
    few to compare subgroups.
  - **Daily:** descriptive, and the direct link to R45.
  - **The hour of the break:** the first 1-hour bar inside the break bar
    whose close is beyond the level. Its **opening** hour, in PT, sets T5
    (rev 1: the wording now matches the code; a bar opening at 1 PM PT and
    closing at 2 PM PT counts as New York).

## 4. Driver tags

Every tag is fixed before data. Each is marked **known ahead** (a trader
could know it before or at the break) or **at the same time** (it only
describes what moved with the break, so it can explain a break but never
signal one).

### 4.1 Tags

| Tag | Definition | When known |
|---|---|---|
| **T1 Scheduled release** (descriptive from rev 1) | 4-hour: an NFP, CPI or FOMC time inside the break bar, or in the hour before its open. Daily: a release on the break's session. Also split by event type, and by inside the bar vs the hour before it. | ahead |
| **T2 The dollar moved with it** | The dollar basket's move on the same bar, `(r_USDJPY − r_EURUSD − r_AUDUSD) / 3`, equal weights (BRK-1b; BRK-1 had a fourth pair, §0). Each r is that pair's close-to-close change on the bar, divided by its own ATR14. The tag is set when the basket moves **≥ 0.5** against the break's direction (the dollar down for an upside gold break). Sensitivities 0.25 and 1.0, and **EUR/USD alone** at 0.5 (rev 1: AUD/USD and USD/JPY also move with gold for reasons other than the dollar). Each leg's own share of tagged breaks is printed, and so is the number of breaks where T2 could not be computed. | same time |
| **T3 With the big trend** | The break's direction matches the sign of gold's close minus its close 13 weeks earlier (65 daily bars; 390 4-hour bars). This is R45's untested hypothesis. | ahead |
| **T4 Quiet before** | The range of the 20 bars before the break, divided by ATR14, is in the lowest third of that timeframe and span. | ahead, except the cut: the thirds come from the whole span, a mild look-ahead (rev 1). Descriptive only |
| **T5 Session of the break** | The PT opening hour of the first 1-hour bar that closes beyond the level (§3): 3–11 PM PT Asia; midnight–4:59 AM London; 5 AM–1:59 PM New York. 2:00–2:59 PM PT is the daily break and gets no session. | ahead (the clock) |
| **T6 Big move, no scheduled news** | The break bar's true range is at least 2 ATR14 and T1 is not set. A stand-in for "something happened" that no data on disk can name. | same time |
| **T7 Real yields** (owner-approved, rev 0.1) | The daily change in the US 10-year TIPS yield (FRED series DFII10) on the break session is at least 5 basis points against the break's direction. Daily only. The report counts gold sessions on bond holidays (no value) and the changes that span two sessions as a result. | same time |

### 4.2 The base rate (Q1)

- Each tag's share across **all bars** of the timeframe and span. For T3
  and T4 that means every bar's own value; for T2 and T6, the same move
  thresholds applied to every bar.
- **Q1 statistic:** the share at breaks divided by the base share, with a
  bootstrap interval.
- **Baselines (rev 1).** Every ratio is printed beside one of these, and only
  the comparison is read:
  - **T1, clock-matched:** the break rate on release bars against the break
    rate on bars with the same weekday and New York opening time in weeks with
    no release on that weekday. This is R57's own method.
  - **T2, T4 and T6, shuffled-return null:** gold's bar returns, together with
    the three dollar legs' returns on the same bar, are shuffled jointly across
    bars, so each bar keeps its cross-section of moves. Prices are rebuilt, and
    the breaks and tags are recomputed. 200 shuffles, seed 20261209. The report
    prints the median null ratio and its 5th–95th percentile range. The same
    shuffles give the held share a 4-hour break would have with no structure
    (18-bar window), printed beside the real held share as a descriptive.
- **The §9.1 sentence "7.3% vs 3.2%" is not baselined** and is not read as
  "breakouts cluster on news" until the clock-matched comparison is printed.

### 4.3 The plain-English split (Q3)

Each break goes to the first bucket it fits:
1. a scheduled release (T1);
2. the dollar moved with it (T2);
3. a big move with no scheduled news (T6);
4. with the big trend after a quiet range (T3 and T4);
5. none of these.

The report prints the share of breaks in each bucket and each bucket's held
share. The order is a choice and changes the shares, so the report also prints
every tag's share without the ordering, and the overlap tables T1 × T2 and
T2 × T6.

## 5. Statistics

- **Unit: one break.** Breaks are not independent: they cluster in trending
  weeks.
  - **Intervals:** a week-block bootstrap. Blocks are fixed runs of
    consecutive weeks: daily 13, 4-hour 4. 10,000 resamples, seed 20261209.
    Two-sided p = 2·min(share ≤ 0, share ≥ 0), as in GFH-1.
  - Each break belongs to the week of its break bar.
- **Primary cells (only these can pass §7): 2 cells, 4-hour, STUDY:**
  - T2 (dollar, at 0.5) and T3 (with the big trend);
  - **Holm across exactly these 2 at a family-wide 10%,** m = 2 fixed.
  - T1 was primary in rev 0.2. At 54 tagged breaks it could detect only
    about 17–20 points before the week and stratification costs, so it moves
    to descriptive (§11, M2). It is still reported in full, against its
    clock-matched baseline and its own placebo.
- **Q2 statistic (rev 1): the stratified difference.**
  - **Strata:** direction (up, down) × R45's break-size bands (< 0.25,
    0.25–0.5, 0.5–1, ≥ 1 ATR): 8 strata.
  - In each stratum: the held share of breaks with the tag minus the held
    share of breaks without it.
  - **The statistic:** the weighted mean of the stratum differences, with
    weights equal to each stratum's share of the cell's breaks (tagged and
    untagged; breaks where the tag cannot be computed are left out and
    counted).
  - **Why:** upside breaks make up 62% of T3's base and hold differently from
    downside breaks (R45). In the review's simulation, a random walk with
    drift and no trend effect gave a pooled T3 difference of +4.95 points and
    a within-direction difference of −0.10. A tag that only rides with big
    breaks is removed by the size bands in the same way.
  - **Printed beside it:** the raw pooled difference, and the within-up and
    within-down differences before the size bands.
- **Thin cells (rev 1).** The band layout is fixed once, on the real sample,
  by this rule, and then held fixed in every resample and placebo:
  - Within each direction, a band with fewer than 5 breaks on either side
    (tagged or untagged) is merged, in this order: < 0.25 into 0.25–0.5;
    then ≥ 1 into 0.5–1; then the two remaining bands into one. Merging stops
    as soon as every band in that direction has 5 or more on each side.
  - If a direction is still thin as a single band, it is dropped, and the
    weights are renormalised over the other direction. If both are dropped,
    the cell is INSUFFICIENT.
  - In a resample or a placebo, a stratum with no break on one side is left
    out and the weights are renormalised. The report prints how often this
    happened.
- **The shifted-tag placebo (rev 1).**
  - **Why:** T3 is a 13-week state, and the held share can drift with slow
    regimes such as volatility or the 2008 crisis. A tag with no link to
    holding can then match it by accident, and a block bootstrap does not
    allow for this. In the review's simulation (persistent tag, ±8-point
    regime, no real effect), 4-, 13- and 26-week blocks gave false positives
    at the 10% level 18.0%, 17.0% and 16.7% of the time.
  - **How:** each tag is first computed for every 4-hour bar of the span, once
    for each direction (for T2, the dollar basket against an up break and
    against a down break; for T3, the trend sign). For a shift of s bars, a
    break at bar i in direction d takes the tag of bar (i + s) mod N for that
    direction. A break whose shifted tag cannot be computed is left out of
    that placebo. The stratified statistic is recomputed with the same band
    layout.
  - **Shifts:** 200, drawn uniformly from [780, N − 780] bars (780 4-hour
    bars is about 26 weeks), seed 20261209. Both series keep their own
    persistence; only their alignment is broken.
  - **For T1 (descriptive):** the release times are shifted by whole weeks,
    keeping weekday and clock time, by every k in ±4 … ±52 weeks: 98 shifts.
  - **The placebo condition:** the real statistic's size exceeds the 95th
    percentile of the placebo sizes (|value|; the 190th of 200 sorted from
    smallest). The report prints the rank.
- **Descriptive:** Q1, Q3, T1, daily, USED, T4–T7, the T2 sensitivities and
  leg breakdown, splits by event type, direction and year, and the overlap
  tables. The report prints the number of descriptive cells and the count
  expected to exclude zero by chance (cells × 0.10, counting only cells that
  are not INSUFFICIENT).
- **INSUFFICIENT:** fewer than 20 weeks with a break on either side of a
  contrast.
- **Futility condition 2 (M41):** no estimate of any primary cell's effect
  exists in this spec's unit (a held-share difference on gold's 4-hour swing
  breaks) from data outside its verdict, so the condition does not apply.
- **Power.** Binomial, held share near 33%, before the week design effect
  and the stratification, which both widen it. Smallest difference
  detectable at 80% power, as a single test at 10% / at Holm's first step
  with m = 2 (5%):
  - T2, dollar (BRK-1b counts: 271 with / 469 without): 9 / 10 points;
  - T3, big trend (438 / 302): 9 / 10 points.
  - **The detection floor (entered before the freeze, §12):** the standard
    deviation of each primary cell's shifted-tag placebo distribution on
    STUDY 4-hour, which needs no real statistic. Detectable at 80% power, at
    10% / at Holm's first step (5%):
    - **T2, dollar: SD 5.3 points; 13.1 / 14.8 points** (BRK-1b's floor run,
      §12; BRK-1's was SD 5.2, 12.9 / 14.5);
    - **T3, big trend: SD 3.9 points; 9.7 / 11.0 points.**
    - T2's floor is wider than the binomial figure above. That fits the
      review's point (H2) that persistent tags and drifting held shares widen
      the honest spread. With held shares near 33%, only a large driver
      effect is visible; a smaller one would read as DESCRIPTIVE.

## 6. Tests (written before the run)

- **Breaks:**
  - a planted swing is broken by the first close beyond it, not a wick;
  - one break per level;
  - held and failed at the exact edge of the window;
  - a window running off the data is excluded.
- **T1:** a release inside the break bar, in the hour before it, and one
  minute outside the window. Times are converted from New York and
  daylight saving is handled.
- **T2:**
  - the basket's signs: the dollar is up when USD/JPY rises and when
    EUR/USD and AUD/USD fall, and the sum is divided by three (BRK-1b);
  - each pair is divided by its own ATR;
  - the bars are matched on time, and a missing bar for any pair leaves T2
    unset and counted.
- **T3, T4, T5, T6:** each at its threshold edge. T5 at 2:00 PM PT gets no
  session.
- **Q1:** a planted tag on every break gives a ratio equal to 1 / base share.
- **Q2:**
  - a planted 80% vs 50% held split is detected (positive control);
  - random tags give an interval spanning zero (null control);
  - the size-band adjustment removes a planted size-only effect.
- **Statistics:** week blocks share one weight; Holm on known p values; m
  fixed at 2.
- **Stratification (rev 1):**
  - a planted direction confound (up breaks hold more, and the tag is mostly
    on up breaks, with no effect within direction) gives a pooled difference
    away from zero and a stratified difference near zero;
  - a planted size-only effect is removed in the same way;
  - each step of the thin-cell merge, at exactly 4 and 5 breaks on a side;
    a direction dropped; both dropped gives INSUFFICIENT;
  - a resample stratum with one empty side is left out and counted.
- **Placebo (rev 1):**
  - a shift moves each break's tag to bar (i + s) mod N for its own
    direction, and a missing shifted tag drops only that break;
  - the shifts fall inside [780, N − 780] and repeat with the seed;
  - the placebo condition at the 190th and 191st value;
  - T1's week shifts keep the weekday and New York clock time across a
    daylight-saving change.
- **Baselines (rev 1):** the clock-matched T1 base uses only same-weekday,
  same-clock bars in weeks with no release that weekday; the joint shuffle
  keeps every bar's four returns together.
- **Data:**
  - the sealed block is refused;
  - forward bars are skipped and counted;
  - the gold and dollar bars line up on the same timestamps.
- **Run once:** the runner refuses unless the spec's sha256 matches the
  pinned value, and refuses if the report already exists.
- **Mutation testing** of the full step before the pin, recorded here.

## 7. Reading rules (fixed before the run)

- **A tag is SUPPORTED on STUDY** if all four hold:
  - its stratified 4-hour difference passes Holm (m = 2);
  - it beats the shifted-tag placebo (§5: its size above the 95th percentile
    of the placebo sizes);
  - on USED, the same cell is not INSUFFICIENT and has the same sign;
  - the raw pooled and stratified differences have the same sign.
- **What the USED condition can and cannot do (rev 1):**
  - "Same sign" passes half the time by chance, so on its own it is weak
    protection. The placebo is the main guard against an accidental match.
  - STUDY 2006–2013 and USED 2021–2026 are both gold bull markets, so USED
    cannot catch a bias that comes from the trend itself. The stratification
    handles that.
  - A STUDY/USED mismatch for T2 (and T7) may reflect a change in how gold
    relates to the dollar and real yields after 2022, not noise. The review
    cites a secondary source for that change (RBC Wealth Management,
    26 Jun 2025); I have not checked it. The report says so beside any
    mismatch.
- **What SUPPORTED would mean depends on the tag:**
  - **Known ahead (T3):** a pre-break filter worth one trade test with
    costs, under its own spec. For example, "skip breaks against the 13-week
    trend". It is not a rule until that test.
  - **At the same time (T2):** an explanation of which breaks hold, not a
    signal. It could only become tradeable through a separate,
    known-in-advance version (for example, the dollar's move in the hour
    before the break). That would need its own spec.
- **If no tag is SUPPORTED:** DESCRIPTIVE. "On gold's 4-hour swing breaks,
  the dollar and the big trend do not change how often the break holds, once
  direction and size are allowed for." Scheduled releases are described
  against their clock-matched baseline, not tested. Q1 still says how often
  each tag is present, and Q3 still gives the split.

## 8. Not in this spec

- Entries, stops, targets, costs or R.
- Naming unscheduled events. A hand-labelled sample from a news archive could
  follow if the owner wants it, as a separate exercise.
- Positioning and flow data (COT reports, ETF holdings) are not on disk.

## 9. Process

1. **Counts step (done, §9.1):** breaks per timeframe, span and direction; held, failed
   and excluded; how many carry each tag; base shares; dollar bars matched and
   missing. No held share by tag. Run through `scripts/reality_run.py --no-env`.
2. **Independent review (done, §11)**, including a search for outside
   evidence on what drives gold breakouts. Amendments applied in rev 1.
3. **Owner sign-off on rev 1.**
4. **Build the full step:** the stratified statistic, thin-cell rule,
   bootstrap, placebo, baselines and Holm, with the §6 tests and mutation
   testing. The runner prints each primary cell's placebo SD (no real
   statistic) as the detection floor, entered in §5.
5. **Freeze,** with the sha256 pinned in the runner.
6. **Full run once.** The output goes verbatim to
   `studies/gold_breakout_drivers_result.md` and to the validation_log with a
   finding number, whatever it says.

**BRK-1b (Thu 10 Dec 2026):** the counts step (§9.1), the detection floor
(§5), the mutation rerun (§12), then the freeze. Then one full run: the
output goes verbatim to `studies/gold_breakout_drivers_v2_result.md` and to
the validation_log as finding **R61**, replacing R60, whatever it says.

### 9.1 Counts (no held share by tag)

**BRK-1b counts (Thu 10 Dec 2026, three-pair basket):**
`reality_run.py --no-env --code <worktree> script … counts
~/intel_study_archives`. Exit 0, stderr empty, project UNCHANGED by hash.
- **Gold's bars and breaks are identical to BRK-1's** (they do not use the
  dollar):
  - converted gold bars identical to `research_archive_legs`: True for D,
    H4 and H1, on STUDY and USED;
  - daily graded breaks: STUDY 82 + 69 = 151, USED 59 + 37 = 96;
  - 4-hour graded breaks: STUDY up 412, down 328 (740); USED 289 + 230
    (519);
  - 4-hour STUDY tags other than T2: T1 54, T3 438, T4 381, T6 288, T5 Asia
    131, London 178, New York 426, none 5; T3 not computable on 18. All
    equal BRK-1's figures below.
- **Only T2 changes:**
  - graded 4-hour STUDY breaks with T2: up 150 + down 121 = 271 (BRK-1:
    276); USED 134 + 116 = 250;
  - base share over all STUDY 4-hour bars: 11.7% (up) / 11.5% (down)
    (BRK-1: 12.1% / 11.7%);
  - the dollar legs matched: STUDY USD/JPY 12,135, EUR/USD 12,133,
    AUD/USD 12,137 4-hour bars after the weekend rule.

**BRK-1's counts (Wed 9 Dec 2026), as recorded at its freeze.** Its T2
figures used the four-pair basket.

- **First run, rev 0.1 (superseded):**
  - It read the raw STUDY files without the weekend rule: exit 0, project
    UNCHANGED.
  - It found 186 graded daily breaks on STUDY against R45's 151. That
    mismatch led to the weekend-candle check above.
  - Its numbers are not used.
- **Rev 0.2 run:** `reality_run.py --no-env --code <worktree> script … counts
  ~/intel_study_archives`. Exit 0, stderr empty, project UNCHANGED by hash.
  - **Converted gold bars are identical to `research_archive_legs`:** True
    for D, H4 and H1, on STUDY and on USED.
    - STUDY: D 2,025, H4 12,111, H1 47,989 bars.
    - USED: D 1,388, H4 8,321, H1 31,816.
  - **Daily graded breaks equal R45's exactly:** STUDY 82 up + 69 down = 151;
    USED 59 + 37 = 96. This is an independent check of the break logic.
- **4-hour graded breaks, STUDY (USED):**
  - up 412 (289), down 328 (230);
  - total 740 (519);
  - weeks with a graded break: up 275, down 248.
- **Tags among graded 4-hour STUDY breaks (up + down):**
  - T1 54;
  - T2 276;
  - T3 438;
  - T4 381;
  - T6 288;
  - T5: Asia 131, London 178, New York 426, none 5.
  - The tag could not be computed for T3 on 18 breaks (under 13 weeks of
    history).
- **Base shares over all STUDY 4-hour bars:**
  - T1 3.2%;
  - T2 12.1% (up) / 11.7% (down);
  - T3 61.6% / 38.3%;
  - T4 33.3% (by construction);
  - T6 6.8%.
- **Seen in the counts, though it was not meant as a result:** the counts and
  base shares together give Q1's point estimates. For example, 7.3% of 4-hour
  STUDY breaks carry T1 against 3.2% of bars. Q1 is descriptive, and Q2
  (primary) has not been computed. The spec planned this output in §9 step 1.
  - **Not baselined (rev 1):** the review's simulations give ratios of this
    size with no driver at all (§1). The real T4 ratio, 381/740 = 51.5%
    against 33.3% (1.54), equals the review's no-effect figure. None of these
    ratios is read until printed beside its §4.2 baseline.
- **Power for the rev 0.2 primary cells** (superseded by §5 in rev 1; 4-hour STUDY, held share near 33%,
  binomial, before the week design effect and the size adjustment, both of
  which widen it). The smallest difference detectable at 80% power, as a
  single test at 10% / at Holm's first step with m = 3:
  - **T1, release** (54 with / 686 without): 17 / 20 points;
  - **T2, dollar** (276 / 464): 9 / 11 points;
  - **T3, big trend** (438 / 302): 9 / 10 points.
  - T1 can only see a very large effect.
  - The review should weigh whether T1 belongs in the primary family, or
    whether daily breaks plus 4-hour breaks within ±1 hour of a release would
    give it more.
- **Counts-step mutants** (`studies/gold_breakout_drivers_v2_mutants.py`,
  scratch copies, `PYTHONDONTWRITEBYTECODE=1`): 22 named.
  - 17 of the first 21 were caught at first. Three survivors were gaps, now
    each covered by a test:
    - the trend lookback one bar short;
    - the big-move ATR at the current bar;
    - the quiet range including the break bar.
  - The weekend rule skipped (C22) is caught.
  - Removing one sealed check survives, because the span cut refuses
    sealed bars again. Removing both is caught.
  - **One is equivalent:** a swing usable on its own confirmation bar. A bar
    that closes beyond a swing lies inside that swing's window, so its high
    cancels the swing.
  - Rerun: 21 of 22 caught, the remaining one equivalent. 17 tests pass.

## 10. Owner decisions (were open questions in rev 0)

1. **Real yields (T7):** yes. Fetched; see §2.
2. **EUR/USD:** yes. Fetched; see §2.
3. **4-hour failure window:** 3 days (18 bars), matching R45; see §3.

## 11. Independent review (Wed 9 Dec 2026) and what rev 1 changed

An independent reviewer read rev 0.2 and the counts-step code. They read no
real data and ran synthetic simulations only. Verdict: **request changes**,
for three design flaws, each able to produce a false SUPPORTED or a
misleading headline. Their simulation settings (volatility by clock slot,
regime persistence) are illustrative, not fitted to gold.

| Finding | What it said | Rev 1 |
|---|---|---|
| **H1** (high) | T3 is confounded with direction: upside breaks dominate T3 and hold differently. Pooled +4.95 points with no trend effect; within direction −0.10. Same-sign replication cannot catch it (both spans are bull markets) | Primary statistic is stratified by direction × size band (§5) |
| **H2** (high) | A persistent tag plus a drifting held share makes the block bootstrap too generous: 16.7–18.0% false positives at 10% | Shifted-tag placebo added to §7 |
| **H3** (high) | Q1 ratios with no driver: T1 1.71, T2 2.49, T4 1.54, T6 3.49; the real T4 ratio equals its null | Baselines in §4.2; §9.1 sentence marked not baselined |
| **M1** | Size bands work on 4-hour data (33 / 24 / 25 / 17% of breaks) but there is no rule for thin cells | Thin-cell rule (§5) |
| **M2** | T1 cannot do its job as a primary cell (about 17–20 points detectable before design costs) | T1 descriptive; m = 2 |
| **M3** | The basket mixes in moves not about the dollar (AUD/USD, USD/JPY); T2's missing count not printed | EUR/USD-only sensitivity, leg breakdown, missing count (§4.1) |
| **M4** | USED same-sign is weak; a regime change in real yields could explain a mismatch; no M41 statement | §7 text; M41 statement in §5 |
| Low | T4's cut uses the whole span; T5 wording does not match the code; T1 mixes in-bar and hour-before releases; T7 holiday count; overlap tables | T4 relabelled; T5 wording fixed (checked against `session_name`: it uses the bar's opening hour); splits and counts added |
| Code | `breaks()` implements definition C; T1, T3, T4, T6, T7 and the base-share loops match the spec; no bugs found. The full-step code is not yet written | Full step to be built and mutation-tested before the freeze (§9) |

**Outside evidence the reviewer found** (abstracts or summaries they read; I
have not re-checked them): US scheduled news moves gold futures quickly,
with 8:30 AM releases mattering most (Elder, Miao & Ramchander 2012); US
news predicts about a third of gold's rare intraday jumps (Sobti 2025);
gold's link to 10-year real yields weakened sharply after 2022 (RBC Wealth
Management 2025). These support keeping T6, treating T1 descriptively, and
reading a T2/T7 era mismatch with care. Positioning data (COT, ETF flows)
remains off disk (§8).

## 12. Build notes and mutation record (before the freeze)

**Owner sign-off, Wed 9 Dec 2026 3:46 PM PT:** "approve rev 1, then build the
breakout study".

**Build notes.** Each is a detail the spec text left open, fixed here before
the freeze:
- **T2 is measured from gold's previous bar.** Each pair's move runs from
  its close at gold's previous bar time to its close at the break bar's time,
  over its ATR at the earlier time. The counts step used each pair's own
  previous bar, which could cover a different stretch of time where gold has
  a gap in its data. The reviewer flagged this as minor, and I told the owner
  it would change before the sign-off.
- **Holm uses alpha = 0.10 exactly.** Written as `1 − 0.90`, floating point
  gives 0.0999…, so a p value exactly on a threshold (0.05 at the first step)
  would wrongly fail. The frozen GFH-1 runner has the same expression; R58's
  and R59's smallest p values (0.074 and 0.085, against a first-step
  threshold of 0.0083) are nowhere near a threshold, so their verdicts
  stand. Recorded in the validation_log.
- **Q1 intervals** resample breaks by week block, with each tag's base share
  over all bars held fixed (thousands of bars, so its own spread is small).
- **The joint shuffle** uses log moves from the previous close. The dollar
  legs start at 1.0, because every leg is measured in its own ATR, so scale
  does not matter. A leg with no bar at a gold time, or at the previous one,
  stays missing after the shuffle.
- **Daily clock-matched baseline:** a daily bar's clock is always 5 PM New
  York, so the match is the same session weekday in weeks with no release on
  that weekday.
- **The placebo threshold** is the ceil(0.95 × n)-th smallest placebo size:
  the 190th of 200.
- **Descriptive cells:**
  - 4-hour: T1 and its splits (inside the bar, the hour before, NFP, CPI,
    FOMC), T2 at 0.5, 0.25 and 1.0, EUR/USD alone, T3, T4, each session, T6;
  - daily: the same without the T1 splits, plus T7;
  - T2 and T3 on up breaks only and on down breaks only;
  - on 4-hour, T2 and T3 by calendar year.
  - Each has the same stratified statistic and interval. The chance count
    covers every descriptive cell that is not INSUFFICIENT.

**Tests:**
- `tests/test_gold_breakout_drivers_v2_full.py` (BRK-1's, moved): 34 tests. Together with the 17
  counts-step tests, 51 pass.
- An end-to-end run on a synthetic random-walk market (no effect planted)
  produces every report section and reads "no tag is SUPPORTED".
- Writing the tests found three bugs, now fixed:
  - the floating-point Holm threshold;
  - Q1 needing every tag to compute one tag's base;
  - the shuffle count fixed when the function was defined, which kept a test
    from shortening it.

**Mutation record** (`studies/gold_breakout_drivers_v2_mutants.py`, scratch
copies, `PYTHONDONTWRITEBYTECODE=1`, both test files):
- **57 mutants:** 22 for the counts step (C1–C22; C9 updated for the T2
  change) and 35 for the full step (F1–F35).
- **The first run caught 55 of 57:**
  - C2 is the known equivalent mutant (§9.1);
  - F7 survived: resample weights by tagged breaks only. My fixture happened
    to have the same tagged share in every stratum. A new test with unequal
    shares catches it.
- The full rerun is recorded in the validation_log entry for the run.

**Detection floor run:** `reality_run.py --no-env --code <worktree> script …
floor ~/intel_study_archives`. Exit 0, stderr empty, project UNCHANGED by
hash. Both primary cells keep all four size bands in both directions. No
stratum was left out in any of the 200 shifts. Figures in §5.

### 12.1 BRK-1b before the freeze (Thu 10 Dec 2026)

- **Code change:** `LEGS` lists three pairs, and the docstrings, file names
  and report titles say BRK-1b. Every calculation goes through `len(LEGS)`,
  so the basket divides by three. `SPEC_SHA` is pinned to this file.
- **Tests:** the BRK-1 tests, moved to `tests/test_gold_breakout_drivers_v2.py`
  and `tests/test_gold_breakout_drivers_v2_full.py`, with the basket fixtures
  on three pairs. One assertion is added: a single pair moving 1 ATR moves
  the basket 1/3. 51 pass.
- **Detection floor run:** `reality_run.py --no-env --code <worktree> script
  … floor ~/intel_study_archives`. Exit 0, stderr empty, project UNCHANGED by
  hash. Both primary cells keep all four size bands in both directions; no
  stratum was left out in any of the 200 shifts.
  - T2: SD 5.3 points; 13.1 / 14.8 points detectable.
  - T3: SD 3.9; 9.7 / 11.0, the same as BRK-1's (T3 does not use the
    dollar).
- **Mutation rerun** (`studies/gold_breakout_drivers_v2_mutants.py`, scratch
  copies, both test files): **59 mutants**, BRK-1's 57 plus two for the
  basket:
  - C23: the basket divided by four;
  - C24: a fourth pair in the basket.
  - **58 of 59 caught**, both new ones included. The survivor is C2, the
    known equivalent mutant (§9.1).
