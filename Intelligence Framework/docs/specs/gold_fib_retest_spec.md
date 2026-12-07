# Spec FRT-1: gold break-and-retest with Fibonacci extension targets (pre-registration draft)

**Status:** DRAFT, 2026-12-06. Not frozen, not run. **No outcome on any
data has been computed.** It runs only after independent review and the
owner's sign-off, at a freeze commit that pins this file's sha256. Any
change after freezing is a new id (FRT-2) and a fresh run.

**Free zone:** a study, its tests, and data outside the repo. No protected
module, no ledger, no SEALED EXAM bar (2014-01-01 → 2021-04-25 is never
loaded; the loader refuses any row dated inside it).

**Request (owner, 2026-12-06):** "do a real back test on Gold … precise
entries, every trade will be 1:3+ ratio, take profit will be on fib -27 &
-618 … consistently catch buys and sells week in and week out."

**Owner's rules (answers given 2026-12-06, before any data was looked at):**
1. The fib is drawn on **the impulse that broke structure**: for a buy, from
   the swing low that started the move to the new swing high it made. Take
   profits project beyond that high.
2. Entry is **the break and retest of a level**: price closes beyond a key
   level, comes back to it, entry on the retest, stop the other side of the
   level.
3. **Both timeframes, tested separately:** swing (4-hour structure, holds
   for days) and day trade (1-hour structure, flat by the end of the session).
4. **All out at −0.27; −0.618 is the stretch.**
5. Every trade is **1:3 or better**.

## Amendments

- 2026-12-06 (counts, §5 and §6): `counts` run once through
  `scripts/reality_run.py --no-env --code <worktree>` (exit 0, stderr empty,
  live project UNCHANGED by hash). No R and no outcome computed. Figures in
  §5 and §6 below. The counts mode gained one outcome-free line (reward:risk
  of filled orders) before that run; the earlier run printed the same counts.

## What you are deciding (plain English)

- This turns your method into exact rules a computer can follow with no
  judgement, then runs it once on 2006–2013 gold, the history the framework
  has never used for a gold entry rule.
- It answers one question per timeframe: **after spreads and overnight
  costs, does taking every one of these trades make money on average, by
  more than luck would?**
- It can say **SUPPORTED** (yes, beyond luck), **REFUTED** (no: even the
  best case is under +0.05R a trade), **INCONCLUSIVE** (can't tell) or
  **INSUFFICIENT** (under 20 trades).
- **Even SUPPORTED cannot be traded yet.** There is no gold venue (team ruling
  J5), so the costs here are stand-ins. A pass would earn a forward test and
  a venue search, not money.
- The 1:3 rule means you win about 1 trade in 4 or 5. That makes results swing
  a lot, so this test needs **hundreds** of trades to see a modest edge (§6).

## 1. The idea, and what already bears on it

**Why it might work (INFORMED PRIOR, untested on gold):** a close beyond a
swing is a change in who controls the market; the first return to the broken
level is where late sellers (for a buy) are trapped and early buyers add.
The extension target asks only that the new leg run 27% further than the
impulse that started it.

**Close cousins already tested (cited so the result can be read honestly):**
- **R43 cell C / R44 cell C (GBP/AUD, REFUTED):** retest entries after
  hourly and daily/weekly breaks, with timed exits (R43) or 1.5R / 2.5R
  targets with management (R44). Both lost after costs. FRT-1 differs in its
  **exit** (an extension of the breaking impulse, not a fixed multiple of
  risk), its **3R minimum** and its **instrument**.
- **R45 (gold, descriptive):** a daily close beyond a swing came back inside
  43–45% of the time. A retest entry is a bet on the other ~55%.
- **R48 / R50 (gold, descriptive):** most first pullbacks reach 38.2%;
  "reached" is not "held". R50: stops under 0.3 daily ATR took out most
  winners, so FRT-1's stop is never under 0.3 ATR.
- **90-day review (unmerged branch `feat/gold-90day-review`, hindsight,
  not evidence):** level-break entries lost in every row; its reviewers noted
  its Fibonacci legs were *not* impulses that broke structure, which is
  exactly this spec's anchor.

**M41 futility check (reach):** no estimate exists in FRT-1's own unit (R of
this entry with this exit). The GBP cousins' bounds are in a different unit
(different exits), so M41's condition does not apply. The spec justifies
running on other grounds: it is the owner's actual method, its exit has never
been tested, and §6 states what its counted N can and cannot detect.

## 2. Data and costs

- **Verdict data:** `~/intel_study_archives/research_archive_legs/`
  XAU_USD D, H4 and H1, rows labelled STUDY, from the 2006-03-20T22:00 UTC
  session (T2) to 2013-12-31. sha256 pins:
  - D `6202a13d86459d2d3453c31ea9ddf40a3aca44243a6d4ff75bf3d0c165d0e3ca`
  - H4 `e101117de1af589820a10eb4b5e65b30a4f294e9ee7683ac1baf8a8c02f0011c`
  - H1 `eabec6652e055540b256aa743971a1a5aa5cbb459e94b4887da6f28b8e02a4be`
- **Replication (learning only, never proof):** the same files' USED rows,
  2021-04-26 → 2026-09-10, run by the same code, reported separately. This
  span has been looked at many times (R45–R51, the 90-day review). No verdict.
- **Spread:** $0.50 a round trip, both eras (the GMW-1 placeholder; OANDA's
  measured 2026 median quote is $0.47). Charged once per trade.
- **Financing** (per night held, counted by `gold_rule_costs.held_nights`,
  Wednesday ×3, an exit exactly at 17:00 New York not charged): longs pay
  (Fed target + 2.5%) / 365 × entry price; shorts pay 2.5% / 365 × entry
  price (GNC-1 §3.3 convention; shorts never credited). Fed target:
  `fred_DFEDTAR.csv` to 2008-12-15, then `fred_DFEDTARU.csv` (upper bound),
  from `~/intel_study_archives/us_events_2005_2013/raw/fred/`, sha256
  `323b6d9f…f360376c` and `8bf90ca4…4e8080` (full hashes in the runner).
- **These costs are placeholders, not a venue's (J5).** Every verdict line
  says so.

## 3. The rule (written for a BUY; a SELL is the exact mirror)

Two cells share every rule except the four lines in §3.7.

### 3.1 Swings
A bar's high is a **swing high** if it is strictly higher than the highs of
the k bars on each side (`markup_swings.swings`, the markup rule). It is
**confirmed** at the close of the k-th bar after it, and is unknown to the rule
before then. Swing lows mirror. k = 4 on 4-hour bars, k = 5 on 1-hour bars
(`markup_swings.FRAMES`).

### 3.2 The level and the break
- **Level** = the most recent swing high confirmed at or before the bar being
  tested.
- **Break** = the first bar after that confirmation that **closes** above the
  level (a close, not a wick: R45). Each level breaks at most once.

### 3.3 The impulse and the fib
- **Extreme B** = the high of the first swing high confirmed at or after the
  break bar's close (it may sit on the break bar, or on a bar just before it
  whose wick went higher before a later bar closed above the level). The fib
  exists from B's confirmation bar close (§3.1).
- **Origin A** = the lowest low from the level's swing bar to B's bar,
  inclusive (the low that launched the leg to B).
- A swing high can never be broken before it is confirmed (its k following
  bars all have lower highs), so the level in force is always one the trader
  could see.
- **The setup is void** if, on any bar after the break bar up to and
  including B's confirmation bar, price closes back below the level (failed
  break), or trades at or below the stop (§3.4), or if B ≤ level.
- **Targets:** TP1 = B + 0.27 × (B − A). Stretch TP2 = B + 0.618 × (B − A).
- **Anchors are fixed once the order is placed.** A later higher high does not
  redraw the fib (the "same anchors every time" rule; recorded decision).

### 3.4 Entry and stop
- At B's confirmation close, a **buy limit at the level** is placed.
- **Stop** = level − 0.30 × daily ATR(14), the ATR of the 14 sessions completed
  before the order (Wilder-free simple mean of true ranges, as GMW-1). 0.30 is
  `risk_and_execution.md`'s minimum stop, so the stop is always inside its
  0.3–1.5 ATR band.
- **The 1:3 rule:** the order is placed only if
  (TP1 − level − spread) ÷ (level − stop + spread) ≥ 3.0. Otherwise the setup
  is skipped and counted.
- **Fill:** the first 1-hour bar opening at or after placement whose low ≤
  level. If that bar opens at or below the level, the fill is at its open. A
  bar that reaches both the level and TP1 counts as a fill.
- **Cancelled before filling** if: a bar trades at or above TP1 without
  reaching the level (the move left without a retest), or the order window
  ends (§3.7).
- **Skipped** if the fill bar opens at or beyond the stop (a gap through
  both): the trade has no defined risk. Counted.

### 3.5 Exit (graded on 1-hour bars, both cells)
- **Primary (the verdict): all out at TP1 (−0.27).**
- **Stretch (side result, same fills): all out at TP2 (−0.618).**
- **Stop:** −1R plus costs. If a bar opens beyond the stop, the exit is at its
  open (worse than −1R).
- **A bar touching both the stop and the target counts the stop.** On the fill
  bar itself, the stop counts if the bar's low reaches it; a target on the
  fill bar counts only if the bar opened at or below the level (otherwise the
  order of the touches inside the bar is unknown, and the stop is assumed).
- **Time exit** at a bar close (§3.7).

### 3.6 One position at a time, per cell
A setup whose order time (B's confirmation close) falls while the cell has an
order waiting or a trade open is skipped and counted. A cancelled order frees
the slot at its cancel bar's close (window end for a window cancel). Every counted trade therefore starts after the last one ended: trades
are **independent episodes by construction** (M4). Longs and shorts share the
one slot.

### 3.7 The two cells

| | S: swing | D: day trade |
|---|---|---|
| Structure (swings, level, break) | 4-hour bars, k = 4 | 1-hour bars, k = 5 |
| Order window | 30 four-hour bars from placement | until the session's 17:00 New York close |
| Time exit | close of the 120th 1-hour bar after the fill (≈ 30 four-hour bars) | the last 1-hour bar closing at the 17:00 New York roll of the fill's session (no night held) |
| Financing | charged | none by construction |

A session is the 17:00 → 17:00 New York trading day
(`history_study_convert.session_day`).

### 3.8 R
R = [±(exit − entry) − spread − financing] ÷ (entry − stop), using the
actual fill price. (A gap-open fill below the level enlarges the risk and the
reward together; R is still measured on that trade's own distance.)

## 4. Verdicts

### 4.1 The family
Two verdict cells, S-TP1 and D-TP1, longs and shorts pooled. Šidák α =
1 − 0.95^½ = **0.0253** (the GMW-1 family-of-two value).

### 4.2 Statistics per cell
N trades; mean, median, SD of R; win share; TP1 hit share; mean without the
best trade; maximum drawdown in R (trades in time order); bootstrap of the
mean (20,000 resamples, seed 7) giving a **one-sided 97.47% lower bound** and
a **one-sided 90% upper bound**.

### 4.3 The control (drift)
Gold rose 2006–2011 and fell 2011–2013, so a direction alone can look like an
edge. For every trade, a **control trade** with the same direction, the same
stop and target distances in dollars, the same time exit and the same costs
is entered at the close of a 1-hour bar drawn at random (seed 7) from the same
calendar month, excluding the real trade's own entry bar. Reported: control
mean R and (trade − control) mean with its 90% bootstrap interval.

### 4.4 Verdict rules (applied in order)
1. **INSUFFICIENT** if N < 20.
2. **SUPPORTED** if the 97.47% lower bound > 0, the mean without the best
   trade > 0, and the mean exceeds the control's mean.
3. **REFUTED** if the 90% upper bound < +0.05R (GMW-1's line).
4. Otherwise **INCONCLUSIVE**.

Every verdict carries the suffix **"placeholder costs; no venue (J5)"**. A
SUPPORTED cell is not tradeable and goes nowhere near the sealed exam until a
venue is named and costed (gold_plan §0a) and the team rules T1.

## 5. Expected trades (counted 2026-12-06; no outcome)

Per cell, 2006–2013 STUDY (2021–2026 USED in brackets). Fills are counted
**without the one-slot rule**, so they are an upper bound on N.

| | S: swing | D: day trade |
|---|---|---|
| Breaks (long / short) | 737 (410 / 327) [520] | 2,266 (1,220 / 1,046) [1,461] |
| Void: closed back inside before B confirmed | 344 [274] | 1,371 [880] |
| Void: other (stop traded first, no ATR, B not above, end of data) | 11 [11] | 18 [11] |
| Skipped: under 1:3 | 77 [26] | 469 [287] |
| Orders | 305 [209] | 408 [283] |
| Cancelled: TP1 before the retest | 108 [82] | 81 [42] |
| Cancelled: window ended | 30 [20] | 258 [187] |
| **Filled (upper bound on N)** | **167** (87 long / 80 short) [106] | **69** (23 / 46) [54] |
| Reward:risk of filled orders, p25 / median / p75 | 3.86 / 4.75 / 6.21 [3.95 / 5.04 / 6.51] | 3.32 / 3.66 / 4.49 [3.22 / 3.64 / 4.37] |

Plain reading:
- About half the 4-hour breaks and 6 in 10 hourly breaks close back inside
  before the new high forms (in line with R45).
- The 0.30-ATR stop is wide next to 1-hour moves, so 7 in 10 surviving hourly
  setups fail the 1:3 rule, and most hourly orders expire at the session end.

## 6. Power (at the Šidák α = 0.0253, 80% power)

A zero-edge trade that ends at its stop or its T-R target has SD √T, so the
filled orders imply SD ≈ 2.3R (S) and 2.0R (D) before time exits, which
shrink it. Range used: 1.5–2.3R (S), 1.5–2.0R (D). `power_check.py`:

| Cell | N assumed | Smallest detectable edge |
|---|---|---|
| S | 140–167 | **+0.32R to +0.54R** |
| D | 55–69 | **+0.50R to +0.75R** |

- **Neither cell can detect a +0.15R edge.** At N 160 and SD 2.0R, power for
  +0.15R is 16%.
- REFUTED needs the 90% upper bound under +0.05R. At N 160 and SD 2.0R that
  means an observed mean below about −0.15R.
- **The most likely verdict for a rule with a small or zero edge is
  INCONCLUSIVE.** The test can catch a strong method (S: a third to half a
  risk unit a trade) or a clearly losing one. It cannot certify a modest one.
- D's cell is near the edge of being worth running: it can see only edges
  of +0.5R or more. It runs because the owner asked for both timeframes, and
  its verdict is read with this limit.

## 7. Side results (reported; never change a verdict)

1. Longs and shorts separately, each with its own control.
2. The TP2 (−0.618) stretch exit on the same fills.
3. How far price ran beyond B before the stop or the time exit, in fib units:
   shares reaching −0.27, −0.618 and −1.0.
4. Trades whose hold contained a US jobs report, CPI or Fed statement
   (`studies/us_events_2005_2013.csv`, `fomc_statement_times_2006_2013.csv`)
   vs not.
5. Entry hour in Pacific time, in four blocks.
6. With or against the 13-week direction known at entry (close vs the close 65
   sessions earlier).
7. Every skip and cancel count by reason; time from placement to fill.
8. The USED-era replication, every statistic above, labelled learning only.

## 8. Implementation decisions recorded here

- Swing confirmation and the level use only bars closed before the decision
  bar. A truncation test proves it (§9).
- Daily ATR uses only sessions completed before the order's session.
- The S cell's 4-hour structure is read from the H4 file; fills, stops and
  targets from the H1 file, starting with the first 1-hour bar opening at or
  after the 4-hour confirmation bar's close.
- Prices are OANDA mid. The spread is charged in R, not by shifting fills.
- A missing 1-hour bar is skipped; nothing is interpolated.
- Trades still open at the end of an era's data are dropped and counted.

## 9. Tests before the run

Committed with the runner, before any `full` run. Each named mutant must make
at least one test fail:

| Test | Mutant it must catch |
|---|---|
| Truncation: every setup is reproduced from the series ending at its own decision bar (12 random walks); positive control: ending one bar earlier reproduces none | M1b void check reads past the decision bar |
| A close above an old level while a newer spike is still unconfirmed breaks the old level | M1a a swing used as the level before it is confirmed |
| A wick through the level without a close is not a break | M2 break on the high instead of the close |
| A both-touch bar counts the stop | M3 target first on a both-touch bar |
| A gap-open beyond the stop exits at the open | M4 exit at the stop price on a gap |
| A setup under 3.0 reward:risk is skipped | M5 1:3 filter removed |
| Mirror: longs on prices equal shorts on mirrored prices, same R (day cell, no financing) | (consistency check) |
| Spread and financing reduce R by the pinned amounts | M7 spread dropped; M8 Wednesday counted once |
| A second break while a trade is open is skipped | M9 overlapping trades allowed |
| A row in 2014-01-01 → 2021-04-25 makes the loader refuse | M10 sealed-span check removed |
| The order is cancelled when TP1 trades before the retest | M11 no cancel on TP1 |
| A target on the fill bar counts only after a gap open | M12 fill-bar target without a gap open |
| A hand-built SELL read back in real prices (independent of the mirror) | M6 mirror without the high/low swap |

## 10. Run discipline

1. This spec reviewed by independent reviewers (statistics and look-ahead;
   execution and costs; Fibonacci and chart method). Findings answered here as
   dated amendments.
2. `counts` run once through `scripts/reality_run.py --no-env`; counts and
   power entered (§5, §6).
3. Owner sign-off; freeze commit pins this file's sha256 in the runner.
4. `full` run once through `scripts/reality_run.py --no-env`. Its output goes
   verbatim to `studies/gold_fib_retest_result.md` and `validation_log.md`
   with a finding number, whatever it says. No re-run, no amendment after it.
