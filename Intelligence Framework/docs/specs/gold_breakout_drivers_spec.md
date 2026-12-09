# Spec BRK-1: what is around gold's breakouts, and does it change whether they hold? (descriptive pre-registration draft)

**Status: DRAFT rev 0, Wed 9 Dec 2026.** Not frozen. No data read for it.
Next steps: a counts step, an independent review, owner sign-off, freeze,
then one run (§9).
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
- **R26 (GBP/AUD):** 12% of large swings started within 2 hours of a release,
  against 8% of all bars. That is a modest tilt, on another pair.
- **R6, R8 (GBP pairs):** a quiet range before a move, and other structural
  precursors, did not single out big moves. Both REFUTED there; untested on
  gold.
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
  release days are?
- **Q2. Does it change the outcome?** This is the primary question. Do breaks
  with the tag hold more often, or less, than breaks without it?
- **Q3. A plain-English split.** Each break is put in one bucket, in a fixed
  order (§4.3), and the report prints the share in each. Descriptive.

## 2. Data and spans

- **STUDY 2006-03-19 → 2013-12-31: primary. USED 2021-04-27 → 2026-09-09:
  replication**, learning only. The sealed 2014-01-01 → 2021-04-26 block is
  refused by the loader. Forward bars and the 2026-09-10 boundary session are
  skipped and counted. The rules are as in GFH-1 §2.
- **Gold:** XAU_USD daily, 4-hour and 1-hour mid bars,
  `~/intel_study_archives/leg_data/{study,modern}/XAU_USD_{D,H4,H1}.csv`.
- **The dollar:** USD/JPY, GBP/USD and AUD/USD, at the same timeframes and in
  the same folders. All three files are on disk for both spans; I checked the
  file names but have not read the bars.
  - **EUR/USD is not in the archive.** The basket therefore leaves out the
    largest part of the dollar index. Adding it needs a fetch from the OANDA
    account into the archive (§10, open question 2).
- **Scheduled US releases:**
  - STUDY: `~/intel_study_archives/us_events_2005_2013/us_events_2005_2013.csv`
    (NFP 108, CPI 108, FOMC 78 rows);
  - USED: `studies/us_events_2021_2026.csv` (NFP 66, CPI 66, FOMC 45).
  - Both are the tables GRW-1 and GFH-1 used. Scheduled rows with a time only.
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
  - **4-hour:** failed if a close is back inside on bars d+1 to d+6, about
    one day. (6 is a draft choice for review: R45 had no 4-hour version.)
  - Otherwise held. A break whose window runs past the data is excluded and
    counted.
- **The break's size:** its close beyond the level, in ATR14 of its
  timeframe. Reported, because R45 found size decides most of the outcome
  (≥ 1 ATR held about 9 in 10).
- **Timeframes:**
  - **4-hour: primary.** R45's daily counts (151 / 96 close breaks) are too
    few to compare subgroups.
  - **Daily:** descriptive, and the direct link to R45.
  - **The hour of the break:** the first 1-hour close beyond the level inside
    the break bar. It is used only for T5.

## 4. Driver tags

Every tag is fixed before data. Each is marked **known ahead** (a trader
could know it before or at the break) or **at the same time** (it only
describes what moved with the break, so it can explain a break but never
signal one).

### 4.1 Tags

| Tag | Definition | When known |
|---|---|---|
| **T1 Scheduled release** | 4-hour: an NFP, CPI or FOMC time inside the break bar, or in the hour before its open. Daily: a release on the break's session. Also split by event type. | ahead |
| **T2 The dollar moved with it** | The dollar basket's move on the same bar, `(r_USDJPY − r_GBPUSD − r_AUDUSD) / 3`. Each r is that pair's close-to-close change on the bar, divided by its own ATR14. The tag is set when the basket moves **≥ 0.5** against the break's direction (the dollar down for an upside gold break). Sensitivities 0.25 and 1.0. | same time |
| **T3 With the big trend** | The break's direction matches the sign of gold's close minus its close 13 weeks earlier (65 daily bars; 390 4-hour bars). This is R45's untested hypothesis. | ahead |
| **T4 Quiet before** | The range of the 20 bars before the break, divided by ATR14, is in the lowest third of that timeframe and span. | ahead |
| **T5 Session of the break** | The PT hour of the first 1-hour close beyond the level: 3–11 PM PT Asia; midnight–4:59 AM London; 5 AM–1:59 PM New York. 2:00–2:59 PM PT is the daily break and gets no session. | ahead (the clock) |
| **T6 Big move, no scheduled news** | The break bar's true range is at least 2 ATR14 and T1 is not set. A stand-in for "something happened" that no data on disk can name. | same time |
| **T7 Real yields** (only if the owner approves an outside source, §10) | The daily change in the US 10-year TIPS yield (FRED series DFII10) on the break session is at least 5 basis points against the break's direction. Daily only. | same time |

### 4.2 The base rate (Q1)

- Each tag's share across **all bars** of the timeframe and span. For T3
  and T4 that means every bar's own value; for T2 and T6, the same move
  thresholds applied to every bar.
- **Q1 statistic:** the share at breaks divided by the base share, with a
  bootstrap interval.

### 4.3 The plain-English split (Q3)

Each break goes to the first bucket it fits:
1. a scheduled release (T1);
2. the dollar moved with it (T2);
3. a big move with no scheduled news (T6);
4. with the big trend after a quiet range (T3 and T4);
5. none of these.

The report prints the share of breaks in each bucket and each bucket's held
share. The order is a choice and changes the shares, so the report also prints
every tag's share without the ordering.

## 5. Statistics

- **Unit: one break.** Breaks are not independent: they cluster in trending
  weeks.
  - **Intervals:** a week-block bootstrap. Blocks are fixed runs of
    consecutive weeks: daily 13, 4-hour 4. 10,000 resamples, seed 20261209.
    Two-sided p = 2·min(share ≤ 0, share ≥ 0), as in GFH-1.
  - Each break belongs to the week of its break bar.
- **Q2 statistic:** the held share of breaks with the tag minus the held
  share of breaks without it, in points.
- **Primary cells (only these can pass §7): 3 cells, 4-hour, STUDY,
  upside and downside pooled:**
  - T1 (release), T2 (dollar, at 0.5), T3 (with the big trend);
  - **Holm across exactly these 3 at a family-wide 10%,** m = 3 fixed.
- **A size control for every primary cell:** the same difference within
  break-size bands (< 0.25, 0.25–0.5, 0.5–1, ≥ 1 ATR, R45's bands), averaged
  with weights equal to each band's share of all breaks. A tag that only
  rides along with big breaks then shows up as "explained by size".
  - Printed beside the raw difference.
  - The verdict uses the size-adjusted difference (§7).
- **Descriptive:** Q1, Q3, daily, USED, T4–T7, the T2 sensitivities, splits
  by event type, direction and year. The report prints the number of
  descriptive cells and the count expected to exclude zero by chance
  (cells × 0.10, counting only cells that are not INSUFFICIENT).
- **INSUFFICIENT:** fewer than 20 weeks with a break on either side of a
  contrast.
- **Power:** unknown until the counts step.
  - A rough guide: 800 4-hour breaks split 20 / 80 by a tag give a standard
    error near 4.4 points, so 80% power reaches only differences of about
    11 points.
  - The counts step replaces this with the real numbers. The review should
    then decide whether 3 primary cells are sized for anything useful.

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
    GBP/USD and AUD/USD fall;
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
  fixed at 3.
- **Data:**
  - the sealed block is refused;
  - forward bars are skipped and counted;
  - the gold and dollar bars line up on the same timestamps.
- **Run once:** the runner refuses unless the spec's sha256 matches the
  pinned value, and refuses if the report already exists.
- **Mutation testing** of the full step before the pin, recorded here.

## 7. Reading rules (fixed before the run)

- **A tag is SUPPORTED on STUDY** if all three hold:
  - its size-adjusted 4-hour difference passes Holm (m = 3);
  - on USED, the same cell is not INSUFFICIENT and has the same sign;
  - the raw and size-adjusted differences have the same sign.
- **What SUPPORTED would mean depends on the tag:**
  - **Known ahead (T1, T3):** a pre-break filter worth one trade test with
    costs, under its own spec. For example, "skip breaks against the 13-week
    trend". It is not a rule until that test.
  - **At the same time (T2):** an explanation of which breaks hold, not a
    signal. It could only become tradeable through a separate,
    known-in-advance version (for example, the dollar's move in the hour
    before the break). That would need its own spec.
- **If no tag is SUPPORTED:** DESCRIPTIVE. "On gold's 4-hour swing breaks,
  scheduled releases, the dollar and the big trend do not change how often
  the break holds." Q1 still says how often each one is present, and Q3 still
  gives the split.

## 8. Not in this spec

- Entries, stops, targets, costs or R.
- Naming unscheduled events. A hand-labelled sample from a news archive could
  follow if the owner wants it, as a separate exercise.
- Positioning and flow data (COT reports, ETF holdings) are not on disk.

## 9. Process

1. **Counts step:** breaks per timeframe, span and direction; held, failed
   and excluded; how many carry each tag; base shares; dollar bars matched and
   missing. No held share by tag. Run through `scripts/reality_run.py --no-env`.
2. **Independent review**, including a search for outside evidence on what
   drives gold breakouts (real yields, the dollar, positioning).
3. Power entered; amendments applied; owner sign-off; freeze, with the sha256
   pinned in the runner.
4. **Full run once.** The output goes verbatim to
   `studies/gold_breakout_drivers_result.md` and to the validation_log with a
   finding number, whatever it says.

## 10. Open questions for the owner before the counts step

1. **Real yields (T7):** may the study download the public FRED series DFII10
   (the US 10-year TIPS yield, daily, 2003 onward)? It is a public file with
   no account and nothing personal sent. If not, T7 is dropped.
2. **EUR/USD:** may EUR/USD daily, 4-hour and 1-hour bars be fetched from the
   OANDA account into the research archive, for both spans? Without them the
   dollar basket misses its largest part.
3. **4-hour failure window:** 6 bars (about one day) is a draft choice. It
   could match R45's 3 days (18 bars) instead. The review will weigh it, but
   it is the owner's call.
