# Gold forward calls: written before the market moves, scored after

**Why this file exists (owner, Wed 9 Dec 2026):** "i need you to learn from
market movement starting today". Claude keeps no memory between sessions;
what lasts is what is written here. So every call is written down, with its
exact rules, **before** the outcome. The commit time proves it came first.
Each call is then scored against OANDA candles when its window ends. Lessons
go at the bottom.

**Rules for this file:**
- **A call is never edited after it is committed.** A correction is a new
  dated line under it, in the same way as `validation_log.md`.
- **Score every call, including the ones that look embarrassing.** A call
  that is never scored teaches nothing.
- **One call is an anecdote, not evidence** (AGENTS.md rule 3). A lesson
  becomes a rule only through the Friday review (`markups/README.md` §1),
  one rule at a time, and a pattern only counts at 20+ scored calls.
- **Every session that touches gold reads this file first** and scores any
  call whose window has ended, before it gives a new read.
- **Prices** are OANDA mid in US dollars. **Times** are 12-hour PT; a candle
  is named by when it started. **Swings** use the fixed rule
  (`studies/markup_swings.py`: k = 4 on the 4-hour). **Daily range** = the
  markup tool's 14-day ATR.

**Scoring fields (fill in when the window ends):** filled or not, and when;
how it exited (target / stop / time-out / cancelled), with the price and
time; R after a $0.50 spread; the furthest price went for and against;
anything the call did not foresee.

---

## Call 1: Wed 9 Dec 2026, written about 9:00 PM PT (before Thursday's 5:30 AM PT CPI)

**Whose plan:** the owner's arrows on two 4-hour charts (a line down to
$3,669.15 / $3,652.42, then up to about $4,000). The owner confirmed the
meaning before 9:00 PM PT: **"2"**, i.e. sell down to the zone, then buy.
(Before asking, Claude had wrongly called it a buy plan; see the page
correction, artifact "Gold buy plan".)

**Snapshot when written** (`markup_swings.py XAU_USD` and the 4-hour/1-hour
candles, through `reality_run.py` at 8:29 PM PT, project unchanged by hash):
- Price $3,786.25; spread about $0.13.
- Monthly, weekly and daily all **down**: the daily's last swing high was
  $4,148.71 (Nov 8), then a new low of $3,426.81 (Nov 24).
- 4-hour: the last break is **up**. The Fed candle (10 AM–2 PM PT Wed)
  closed at $3,833.47, above the swing highs $3,801.34 and $3,823.34.
  Before that, the Tue 2 PM–6 PM PT candle closed at $3,745.96, below the
  swing low $3,747.50 (a break down).
- The 6 PM PT Wed close was $3,761.30, back below $3,801.34.
- High of the climb: $3,854.38, a Fed-news wick, **not yet confirmed** on
  the 4-hour (it needs the 6:00 AM PT Thu close).
- The bounce has retraced 59.2% of the daily fall from $4,148.71 to
  $3,426.81.
- Daily range $105.90. CPI is due at 5:30 AM PT Thu 10 Dec (calendar.csv).

### 1a. Sell now at market down to the zone: DOES NOT QUALIFY

- Sell at $3,786.25.
- Stop above the climb high: $3,854.38 + 0.05 of a daily range =
  $3,859.67.
- Target just before the zone: $3,669.15 + 0.02 of a daily range =
  $3,671.27.
- That is **1.55 to 1** after spread, below the owner's 3-to-1 minimum.
- **Not taken.** It is scored on paper anyway, to learn whether the
  3-to-1 filter cost anything. Score it as a sell from $3,786.25 with that
  stop and target; window to Fri 18 Dec 2026 2:00 PM PT.

### 1b. Rules-based sell (the owner's tested setup, mirrored for a sell)

- **Trigger:** a 4-hour close below the latest confirmed 4-hour swing low.
  - The candidate swing low is $3,717.67 (the Fed wick). It is confirmed
    at the 6:00 AM PT Thu close if no 4-hour low goes beneath it first.
  - If a lower confirmed swing low forms first, that one is the trigger
    instead.
- **Fibonacci:**
  - Top A = the highest high from the last 4-hour swing high before the
    swing-low candle, through to the break candle. With today's prices,
    A = $3,854.38.
  - Bottom B = the lowest low from the break candle until price bounces
    to 38.2%. B is frozen at that touch.
- **Entry:** sell at B + 0.382 × (A − B).
- **Stop:** B + 0.5 × (A − B) + 0.05 of a daily range.
- **Target:** B − 0.27 × (A − B) + 0.02 of a daily range.
- **Wait for the bounce:** 30 four-hour candles at most. **Hold:** up to
  120 hours.
- **Worked in advance** (daily range $105.90, A $3,854.38):

| Bottom B | Sell at | Stop | Target | Stop width | Reward:risk |
|---|---|---|---|---|---|
| $3,700 | $3,758.97 | $3,782.48 | $3,660.44 | 0.22 range | 4.1 |
| $3,669.15 | $3,739.91 | $3,767.06 | $3,621.26 | 0.26 range | 4.3 |
| $3,630 | $3,715.71 | $3,747.48 | $3,571.54 | 0.30 range | 4.5 |
| $3,600 | $3,697.17 | $3,732.48 | $3,533.44 | 0.33 range | 4.6 |

- **The stop-width rule passes only if the drop reaches about $3,630 before
  the bounce.** That is below the owner's buy zone.
  - Shallower drops leave the stop under the 0.3 minimum (risk rules).
  - In that case the call records **"setup fired, stop too tight: not
    taken"** and is scored on paper with the tested stop.

### 1c. Buy at the zone (the owner's setup on the whole climb)

- **Fibonacci:** $3,426.81 (Nov 24/25 low wick) to $3,854.38 (Wed high
  wick).
  - If a new high prints before the order fills, B moves to it and every
    price below is recomputed. That is logged as a dated line here.
  - Below $3,426.81 the plan is deleted.
- **Order:** a resting buy limit at **$3,691.04** (38.2%), placed after
  6:05 AM PT Thu.
- **Stop:** $3,635.30, which is 50% minus 0.05 of a daily range (0.53 of a
  range).
- **Target:** $3,967.70, which is −0.27 minus 0.02 of a daily range (4.9
  to 1 after spread).
- **Window:** 30 four-hour candles from placement (about Thu 17 Dec 6:00 AM
  PT) to fill. Hold up to 120 hours after the fill.
- **Variant, scored on paper beside it:**
  - Entry at the owner's zone, $3,669.15.
  - Stop under the Dec 3 low as well: $3,630.72 − 0.05 of a range =
    $3,625.42.
  - Same target.

### 1d. When the two legs overlap

- The 1b sell enters on a bounce after the low. The 1c buy rests near the
  low. If both fill, they are open at once in opposite directions: a flat
  position that pays two spreads.
- **Rule for scoring:** each leg is scored on its own, as if it were the
  only trade. The overlap is noted.

### 1e. What the evidence expects (base rates; one call cannot test them)

- **R48:** most first pullbacks in a rally reach 38.2% (71–78%). About 60%
  reach 50%, and about 1 in 5 rallies is given back completely.
- **R53:** the tested setup broke even with a resting order. The target was
  hit about 18% of the time.
- **R50:** nothing measured separates a climb that goes on from one that
  turns.
- **Claude's own lean, written down so it can be scored:** the question is
  whether price trades at $3,691.04 before it trades above $3,854.38.
  - **Random-walk baseline: 42%.** From $3,786.25, the high is $68.12 away
    and the entry $95.21, and $68.12 / ($68.12 + $95.21) = 0.42.
  - **Claude's lean: 50%.** It sits above the baseline only because R48
    says most rallies' pullbacks reach 38.2%. Nothing tested supports that
    gap.
  - Across many calls, the scoring will show whether these leans beat the
    baseline. One call cannot.
  - The scored result is which of the two prices trades first. If neither
    trades by Fri 18 Dec 2026 2:00 PM PT, it scores as "neither".

### 1f. Already seen before this call (context, not scored)

**The tested 4-hour setup was stopped out on both sides within about 30
hours.** These are hand calculations from 4-hour and hourly candles, not the
study's code (INFERRED).

- **Sell:**
  - Trigger: the Tue 2 PM PT candle closed below $3,747.50.
  - Fibonacci $3,823.34 to $3,736.67.
  - Sell at $3,769.78, filled about 8 PM PT Tue; stop $3,785.30.
  - Stopped in the Wed 2–6 AM PT candle (high $3,788.60). The stop was only
    0.15 of a daily range.
- **Buy:**
  - Trigger: the Fed candle closed above $3,801.34.
  - Fibonacci $3,717.67 to $3,854.38.
  - Buy at $3,802.15; stop about $3,780.72.
  - Stopped in the 5 PM PT Wed hour (low $3,754.23).

### Score for Call 1

*(empty until the windows end: 1a and the lean by Fri 18 Dec 2026 2:00 PM
PT; 1b and 1c when their own windows end)*

**Status, Thu 10 Dec 2026, 7:42 AM PT** (OANDA candles via `reality_run.py`,
project unchanged by hash; a status line, not a score):
- **The fib end is confirmed.** `markup_swings` lists $3,854.38 as a
  confirmed 4-hour swing high after the 6:00 AM PT close (the 4-hour highs
  since were $3,843.08, $3,803.03, $3,786.24 and $3,831.87). The Fed low
  $3,717.67 is confirmed as a swing low on the same candle. 1c's prices stand
  unchanged.
- **CPI, 5:30 AM PT.** The 5 AM PT hour spiked from $3,776.49 to $3,831.87
  ($55.38, 0.52 of a daily range), stayed under the Wed high, and fell to
  $3,730.84 by 7 AM PT ($101.03 off the spike). The spread at the 5 AM close
  was $0.40 against $0.13 overnight (about 3×; R57 measured 2.7×). The actual
  CPI figures were not checked.
- **1a** (paper sell from $3,786.25): open. It is +$39.38 (+0.53R) at
  $3,746.88; the high since the call was $3,831.87, under the $3,859.67 stop.
- **1b:** no trigger. The lowest price was $3,730.84 and no 4-hour candle has
  closed below $3,717.67. The first chance is the 10:00 AM PT close.
- **1c:** not filled. The order is $55.84 above the low.
- **1e:** neither price has traded.

**The actual figures, fetched Thu 10 Dec 2026 about 8:00 AM PT (the owner
asked for them; the system had not fetched them):**
- **CPI (November, from the BLS public API):**

  | Figure | Actual | Forecast | Index values used |
  |---|---|---|---|
  | CPI m/m | −0.1% | −0.1% | 337.196 / 337.476, seasonally adjusted (−0.083%) |
  | CPI y/y | 3.7% | 3.7% | 336.040 / 324.122, not adjusted (3.677%) |
  | Core m/m | 0.2% | 0.2% | 340.732 / 339.900 (0.245%) |
  | Core y/y | 2.9% | 2.9% | 339.968 / 330.425 (2.888%) |

  - **All four matched the forecast.**
  - **Check on the method:** the same calculation reproduces the
    calendar's "previous" figures, CPI m/m 0.4% (0.350%) and core m/m 0.3%
    (0.296%).
  - The release time was not checked; the API only marks November as the
    latest.
- **FOMC, Wed 9 Dec** (from the federalreserve.gov statement, published
  11:00 AM PT):
  - Rates **raised 1/4 point to 4–4.25%**, by a 12–0 vote.
  - The forecast was 4.25%, previous 4.00%, so this also matched the
    forecast.
- **What this shows (one observation, not evidence):** both of this week's
  big gold swings came on numbers that matched forecast. The Fed candle
  moved $136.71 from low to high. The CPI spike was $55.38 up, then $101.03
  down. Neither move was a reaction to a surprise in the headline figures.

**Seen only after Call 1 was committed (a flaw in the call, recorded, not
edited): 1b and 1c cannot both work.** 1b's stop only reaches the 0.3
minimum if the drop goes to about $3,630, which is below 1c's stop at
$3,635.30. So the sell becomes a legal trade only after the buy has already
been stopped out.

## Call 2: Thu 10 Dec 2026, 7:45 AM PT

**Question:** which 4-hour close comes first, a close below $3,717.67 (down)
or a close above $3,854.38 (up)? Window: to Fri 18 Dec 2026 2:00 PM PT; if
neither happens, it scores as "neither".
- **Random-walk baseline: about 79% down first,** using touches as the
  stand-in for closes: from $3,746.88, the low is $29.21 away and the high
  $107.50 away.
- **Claude's lean: 75% down first.** That is slightly under the baseline.
  Reasons for leaning down: the daily, weekly and monthly trends are down,
  the CPI spike failed under Wednesday's high, and the 1-hour chart is
  testing its last higher low ($3,756.22). The reason for shading below the
  baseline: R60 found that 4-hour breaks hold only about a third of the
  time whichever way the trend points, and a 4-hour close beyond a level
  is harder to reach than a touch of it. None of these reasons is tested
  as a predictor.

**Status, Mon 14 Dec 2026, 12:41 PM PT** (OANDA 1-hour and 4-hour candles
via `reality_run.py`, project unchanged by hash; a status line, not the final
score; ties inside one hour are assumed stop-first):
- **1a** (paper sell from $3,786.25): **target hit** in the 3 PM PT hour
  Thu 10 Dec at $3,671.27, **+1.56R** after spread. The 3-to-1 filter
  skipped it.
- **1b:** triggered by the Thu 10 AM PT 4-hour candle's close at
  $3,683.32. B $3,641.615; the sell at $3,722.89 filled in the 1 AM PT hour
  Fri 11 Dec. Stop $3,753.29 is 0.29 of a daily range: **"setup fired, stop
  too tight: not taken"**, scored on paper. Target $3,586.29. Open, +1.88R
  before spread at $3,665.68; the hold ends Wed 16 Dec 1 AM PT.
- **1c:** the buy at $3,691.04 filled in the 1 PM PT hour Thu 10 Dec. The
  stop $3,635.30 is untouched (low since $3,641.61). Open, −0.46R; the hold
  ends Tue 15 Dec 1 PM PT. Variant ($3,669.15) filled in the 3 PM PT hour
  Thu, open −0.08R.
- **1e:** **$3,691.04 traded first** (1 PM PT hour Thu 10 Dec). Lean 50% vs
  baseline 42%: squared error 0.25 vs 0.34, the lean was closer.
- **Call 2:** **down first**, the Thu 10 AM PT 4-hour candle closed at
  $3,683.32. Lean 75% vs baseline 79%: squared error 0.0625 vs 0.0441, the
  baseline was closer.

## Call 3: Mon 14 Dec 2026, 12:45 PM PT (owner: "i like the sell right now on Gold", then "so whats you analysis at this point in time?")

**Snapshot** (`markup_swings.py XAU_USD` at 12:41 PM PT and the 15-minute
candles and live price at 12:44 PM PT, through `reality_run.py`, project
unchanged by hash):
- Price $3,666.05 mid; bid $3,665.85, ask $3,666.26.
- Monthly, weekly and daily **down** (daily: $4,148.71 lower high, then
  $3,426.81 lower low). Daily range $109.00.
- 4-hour **down**: lower low $3,641.615 (Thu 6 PM PT candle), lower high
  $3,747.66 (Sun 2 PM PT candle). Older 4-hour lows: $3,630.72 (Dec 3),
  $3,570.99 (Dec 1).
- 1-hour: last high $3,718.195 (Mon 4 AM PT).
- Since 10 AM PT price has sat in a $12.57 box, $3,659.70 to $3,672.27.
- Price is $24.44 (0.22 range) above $3,641.615 and $35.33 (0.32 range)
  above $3,630.72.
- PPI is due Tue 15 Dec 5:30 AM PT, Retail Sales Wed 16 Dec 5:30 AM PT
  (calendar.csv).

### 3a. Sell now at market: DOES NOT QUALIFY (scored on paper)

- Sell at $3,666.05; stop above the 1-hour high, $3,718.195 + 0.05 range =
  $3,723.64 (0.53 range).
- Target just above the Dec 1 low, $3,570.99 + 0.02 range = $3,573.17.
- **1.60 to 1** after spread, under the 3-to-1 minimum. 3-to-1 from here
  would need $3,492.77, below two more lows.
- With the stop above the 4-hour high instead ($3,753.11), 3-to-1 would
  need $3,404.37, below November's low.
- Scored like 1a, to learn whether the filter costs winners. Window to Fri
  18 Dec 2026 2:00 PM PT.

### 3b. Which trades first: $3,630.72 or $3,718.20?

- **Random-walk baseline: 59.6% down first** ($35.33 down, $52.14 up).
- **Claude's lean: 60% down first**, the same as the baseline. Every
  timeframe is down and this morning's bounce has gone sideways, but
  nothing tested says either predicts the next move: trend did not change
  whether 4-hour breaks hold (R61), and levels are not barriers (R56,
  R58/R59). PPI tomorrow can move it either way.
- Window to Fri 18 Dec 2026 2:00 PM PT; neither = "neither".

---

## Final scores for Calls 1 to 3, Sat 19 Dec 2026, about 1:10 PM PT

From OANDA 15-minute mid candles (1,001 candles, Thu 3 Dec 5:45 PM PT to Fri 18
Dec 1:45 PM PT), via `reality_run.py`, project unchanged by hash; scratch script
`score_calls.py` (not in the repo). A stop and target in the same 15-minute candle
count as the stop. R after a $0.50 spread.

| Leg | Result | R | Furthest for / against since the fill |
|---|---|---|---|
| 1a paper sell (the 3-to-1 filter said no) | Target, Thu 10 Dec 3 PM PT hour (status line, 14 Dec) | +1.56 | as recorded 14 Dec |
| 1b paper sell ("stop too tight: not taken") | Time up, $3,665.85, Wed 16 Dec 12:45 AM PT candle | +1.86 | low $3,652.43 / high $3,747.66 |
| 1c buy at $3,691.04 | Time up, $3,702.99, Tue 15 Dec 12:45 PM PT candle | +0.21 | high $3,747.66 / low $3,641.61 |
| 1c variant buy at $3,669.15 | Time up, $3,703.68, Tue 15 Dec 1:45 PM PT candle | +0.78 | high $3,747.66 / low $3,641.61 |
| 3a paper sell (the 3-to-1 filter said no) | Stopped at $3,723.64, Tue 15 Dec 10:00 AM PT candle | −1.01 | not computed |

- **1e** (scored 14 Dec): $3,691.04 traded first; the lean (50%) beat the baseline (42%).
- **Call 2** (scored 14 Dec): down first; the baseline (79%) beat the lean (75%).
- **3b:** **$3,718.20 traded first** (Tue 15 Dec 9:45 AM PT candle), not the
  $3,630.72 below. Lean 60% down, baseline 59.6% down: both wrong; squared error
  0.360 for the lean, 0.355 for the baseline. The baseline was closer, barely.
- **The 3-to-1 filter:** it skipped one winner (1a, +1.56R) and one loser (3a,
  −1.01R). Two cases say nothing yet.
- **Leans against the baseline so far:** the lean was closer once (1e), the
  baseline twice (Call 2, 3b). Three is an anecdote, not evidence.

## Call 4: Sat 19 Dec 2026, about 1:30 PM PT (the W52 week plan)

**Owner:** "i just need for tomorrow to have an outlook on the week ahead so we
can position ourselves to catch buys or sell. we adapt to the market. be
aggressive and strategic." The full read is `markups/2026-W52_gold.md`.

**Snapshot** (`markup_swings.py XAU_USD`, Sat 19 Dec about 1:10 PM PT, via
`reality_run.py`, project unchanged by hash): gold closed for the weekend at
$3,657.90 (Fri 18 Dec 2:00 PM PT). Monthly, weekly, daily, 4-hour and 1-hour all
down. 4-hour lower highs $3,747.66, $3,726.70, $3,719.30; 4-hour low $3,613.65.
Daily range $100.50. The trend record's rule says sell for December (practice).

### 4a. Sell the bounce into the zone (resting order, scored on paper)

- Sell limit **$3,719.30**; stop **$3,752.68** ($3,747.66 + 0.05 of a day, the
  owner's market-level rule); target **$3,615.66** ($3,613.65 + 0.02 of a day).
  Risk $33.38 (0.33 of a day); **3.09 to 1** after spread.
- **Cancelled unfilled** if a 4-hour candle closes above $3,747.66 first.
- Window to fill: from this commit to gold's last candle on Thu 24 Dec. Hold to
  the stop or target, or out at Thu 31 Dec 2026 2:00 PM PT.
- Scored as a resting order: the owner's M5 trigger is not modelled (R54: the
  trigger mostly changes the fill price).

### 4b. A break down, then the bounce (the watcher's frozen rule)

- Whatever `GOLD_PULLBACK_TREND_v1` produces this week on the sell side is scored
  by the watcher in its own practice files; this call adds nothing to it. The
  week plan's table gives the prices for lows of $3,600 to $3,526.81.

### 4c. Which trades first: $3,747.66 or $3,613.65?

- From $3,657.90: $89.76 up, $44.25 down. **Random-walk baseline: 67.0% down
  first.**
- **Claude's lean: 67% down first**, the same as the baseline. Every timeframe is
  down, but nothing tested says that predicts the next move (R61), and a thin
  holiday week can jump either way.
- Window to gold's last candle on Thu 24 Dec; neither = "neither".

**Correction, Sat 19 Dec 2026, 1:10 PM PT:** the times above were estimated, not
checked. The data runs (the scores, the snapshot, the account check) finished at
1:02 PM PT, and Call 4 was committed at 1:08 PM PT (48de07c), not "about 1:10"
or "about 1:30 PM PT". Gold was closed throughout, so no price or number changes.

### Score for 4c, Wed 23 Dec 2026, 12:05 AM PT

From OANDA 15-minute mid candles (220 candles, Sun 20 Dec 3:00 PM PT open
$3,662.58 to the Tue 22 Dec 11:45 PM PT candle), via `reality_run.py`, project
unchanged by hash; scratch script `score4c.py` (not in the repo).

- **$3,613.65 traded first:** the Mon 21 Dec 6:30 AM PT candle (low $3,612.60).
  The highest price before it, and since the open, was $3,690.31 (Sun 20 Dec
  5 PM PT hour), so $3,747.66 never traded. Scored before the window ends
  because the first price has traded (as 1e was).
- **Lean 67% down, baseline 67.0% down: both right.** Squared error 0.109 for
  both (0.1089 and 0.1090): a tie, as it had to be when the lean copied the
  baseline.
- **Leans against the baseline so far:** the lean was closer once (1e), the
  baseline twice (Call 2, 3b), one tie (4c). Four is an anecdote, not evidence.
- **Seen after the call (not foreseen by it):** gold kept falling through the
  December low ($3,570.99) to $3,567.93 (Tue 22 Dec 2:00 AM PT 4-hour candle).
  4a is still open (not filled; the window runs to Thu 24 Dec).

## Lessons (one line each, dated, with the call that taught it)

*(none yet)*
