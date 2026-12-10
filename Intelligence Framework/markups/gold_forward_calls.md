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

---

## Lessons (one line each, dated, with the call that taught it)

*(none yet)*
