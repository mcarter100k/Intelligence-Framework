# Spec FRT-1: gold break-and-retest with Fibonacci extension targets (pre-registration draft, amended)

**Status:** FROZEN. **Signed off by the owner Sun 6 Dec 2026, about 7:55 PM
PT** ("Sign off: freeze and run"), after independent review and the owner's
rulings. The freeze commit pins this file's sha256 in the runner
(`SPEC_SHA`). No outcome on any data was computed before the freeze. It runs
once. Any change after freezing is a new id (FRT-2) and a fresh run.

**Free zone:** a study, its tests, and data outside the repo. No protected
module, no ledger, no SEALED EXAM bar (2014-01-01 → 2021-04-25 is never
loaded; the loader refuses any row dated inside it).

**Request (owner, 2026-12-06):** "do a real back test on Gold … precise
entries, every trade will be 1:3+ ratio, take profit will be on fib -27 &
-618 … consistently catch buys and sells week in and week out."

**Owner's rules (2026-12-06, all given before any outcome was computed):**
1. The fib is drawn on **the impulse that broke structure**: for a buy, from
   the swing low that started the move to the new swing high it made. Take
   profits project beyond that high.
2. Entry is **the break and retest of a level**: price closes beyond a key
   level, comes back to it, entry on the retest, stop the other side.
3. **Both timeframes, tested separately:** swing (4-hour) and day trade
   (1-hour).
4. **All out at −0.27; −0.618 is the stretch.**
5. Every trade is **1:3 or better**.
6. (Rulings after review.) A retest may close back inside the level: **only
   the stop line kills a setup.** The key level is **any swing on the same
   chart.** The day-trade stop goes **beyond the retest low.** A day trade
   may be **held overnight, 24 hours at most.**

## Amendments

- 2026-12-06, first counts: `counts` run through `scripts/reality_run.py
  --no-env --code <worktree>` on the first draft (exit 0, stderr empty, live
  project UNCHANGED by hash; run twice, the second adding one outcome-free
  reward:risk line). Those counts are superseded by the amended rule below.
- 2026-12-06, independent review (three reviewers: statistics and look-ahead;
  execution and costs; Fibonacci and chart method). No outcome was computed
  by any reviewer. Changes made:
  - **R is measured on the planned risk** (level − stop for S; entry − stop
    for D). The draft divided by the actual distance after a gap fill, which
    shrinks toward zero: a gap fill just above the stop could score +174R and
    set the verdict alone (reproduced on synthetic bars). The draft's note
    that a gap "enlarges the risk" was wrong.
  - **The order exists from the break bar's close**, with a running extreme
    B (highest high of the bars before the current one) frozen at entry. The
    draft placed the order only after B was confirmed k bars later, so in
    27–38% of setups the first retest had already happened (outcome-free
    geometry, Fibonacci reviewer). Redrawing B to a new extreme before entry
    follows `chart_reading_method.md` §3 ("New extreme: move the 100%
    anchor"); "same anchors every time" means the same anchoring rule.
  - **The failed-break void is removed** (owner ruling): most draft "failed
    breaks" were the retest itself closing $2–5 inside after B. Before entry,
    S dies only at its stop line; D dies at the impulse origin A (its stop is
    not known until entry).
  - **D's stop is beyond the retest low** (owner ruling). Because the retest
    low cannot be known while a limit order is filling, **D enters at the
    close of the first 1-hour bar that closes back above the level** after
    touching it (recorded decision; the owner confirms at sign-off).
  - **D's hold is 24 clock hours** (owner ruling), financing charged.
  - **The drift condition is the paired difference** (trade − control): its
    90% lower bound must exceed 0. The draft's "mean above the control's
    mean" blocked only about half of drift-made passes.
  - Side results added: $1.00 spread, 0.012% of price spread (GMW-1's
    values), literal bid/ask triggers.
  - `counts` now prints an outcome-free lower bound on N, and gap fills.
  - Tests: 53, with 36 named mutants each caught (§9), including every
    mutant the reviewers showed surviving the draft's tests.
- 2026-12-06, amended counts: §5 and §6 below.
- 2026-12-06, about 7:55 PM PT: owner sign-off; frozen. Queued next (owner): the pullback-into-fib entry of the 9–19 Nov short, as its own spec after FRT-1.

## What you are deciding (plain English)

- This turns your method into exact rules a computer follows with no
  judgement, then runs it **once** on 2006–2013 gold, history the framework
  has never used for a gold entry rule.
- One question per timeframe: **after spreads and overnight costs, does
  taking every one of these trades make money, by more than luck would, and
  more than simply being long or short gold that month would?**
- Verdicts: **SUPPORTED**, **REFUTED** (even the best case is under +0.05R a
  trade), **INCONCLUSIVE** (can't tell), **INSUFFICIENT** (under 20 trades).
- **Even SUPPORTED cannot be traded yet.** There is no gold venue (J5); costs
  are stand-ins. A pass earns a forward test and a venue search, not money.
- **A 1:3+ rule wins about 1 trade in 4 or 5, so results swing a lot.** This
  test can see a strong method (roughly +0.3R to +0.7R a trade) or a clearly
  losing one. **It cannot tell a modest edge from luck** (§6).

## 1. The idea, and what already bears on it

**Why it might work (INFORMED PRIOR, untested on gold):** a close beyond a
swing shows a change in control; the first return to the broken level is
where late sellers are trapped and early buyers add. The target asks only
that the new leg run 27% of the breaking impulse beyond its extreme.

**Close cousins already tested:**
- **R43 cell C / R44 cell C (GBP/AUD, REFUTED):** retest entries with timed
  exits or 1.5R / 2.5R targets. FRT-1 differs in its exit (an extension of
  the breaking impulse), its 3R minimum and its instrument.
- **R46 (GBP/AUD, REFUTED):** entering on a lower-timeframe close back beyond
  the level after a retest, with a stop under the retest low. **This is close
  to D's entry.** D differs in its target, its 3R minimum and its instrument.
- **R45 (gold, descriptive):** a daily close beyond a swing came back inside
  43–45% of the time.
- **R48 / R50 (gold, descriptive):** most pullbacks reach 38.2%; reaching is
  not holding. R50: stops under 0.3 daily ATR took out most winners. S uses
  0.30 ATR. **D's retest-low stop may be as close as 0.10 ATR: the owner chose
  it knowing R50** (it breaks `risk_and_execution.md`'s 0.3 ATR minimum by
  owner ruling).
- **90-day review (unmerged `feat/gold-90day-review`, hindsight):** level
  breaks lost in every row; its Fibonacci legs were not impulses that broke
  structure, which is this spec's anchor.

**M41 futility check:** no estimate exists in FRT-1's own unit. The GBP
cousins' bounds are for different exits, so M41's condition does not apply.
FRT-1 runs on other grounds: it is the owner's method, its exit is untested,
and §6 states what it can detect.

## 2. Data and costs

- **Verdict data:** `~/intel_study_archives/research_archive_legs/`
  XAU_USD D, H4, H1, rows labelled STUDY, from the 2006-03-20T22:00 UTC
  session (T2) to 2013-12-31. sha256 pins:
  - D `6202a13d86459d2d3453c31ea9ddf40a3aca44243a6d4ff75bf3d0c165d0e3ca`
  - H4 `e101117de1af589820a10eb4b5e65b30a4f294e9ee7683ac1baf8a8c02f0011c`
  - H1 `eabec6652e055540b256aa743971a1a5aa5cbb459e94b4887da6f28b8e02a4be`
  - Checked by the execution reviewer: all STUDY H4 bars open on the New York
    17/21/1/5/9/13 grid; each H4 bar's high and low equal its four H1 bars'.
- **Replication (learning only, never proof):** the same files' USED rows,
  2021-04-26 → 2026-09-10. Looked at many times (R45–R51, the 90-day review).
  No verdict.
- **Spread:** $0.50 a round trip, charged once per trade in R (the GMW-1
  placeholder). Fills, stops and targets trigger on the mid price, which is
  the same as orders offset by half a constant spread.
- **Financing** per night held (`gold_rule_costs.held_nights`: Wednesday ×3;
  an exit exactly at 17:00 New York not charged): longs pay (Fed target +
  2.5%) / 365 × entry price; shorts pay 2.5% / 365 × entry price. Fed target:
  `fred_DFEDTAR.csv` to 2008-12-15, `fred_DFEDTARU.csv` (upper bound) after,
  pinned in the runner. A long S trade held 5 sessions costs about 0.13R
  (median); shorts pay a third of that in 2006–07. **This skews the
  long-vs-short side result, not the pooled verdict** (its control carries
  the same costs).
- **Not modelled (stated limits):** stop slippage (on news, $1 is 0.1–0.3R of
  these stops), a wider spread at the daily roll, a real venue's quotes.
- **All costs are placeholders (J5).** Every verdict line says so.

## 3. The rule (written for a BUY; a SELL is the exact mirror)

### 3.1 Swings
A bar's high is a **swing high** if it is strictly higher than the highs of
the k bars on each side (`markup_swings.swings`). It is **confirmed** at the
close of the k-th bar after it, and unknown to the rule before then. k = 4 on
4-hour bars (S), k = 5 on 1-hour bars (D) (`markup_swings.FRAMES`).

### 3.2 The level and the break
- **Level** = the most recent swing high confirmed before the bar being
  tested (any swing on the same chart; a newer swing replaces an older one).
- **Break** = the first bar after that confirmation that **closes** above the
  level. Each level breaks at most once. A swing can never be broken before it
  is confirmed (its k following bars all have lower highs).

### 3.3 The fib
- **Origin A** = the lowest low from the level's swing bar to the break bar.
- **Extreme B** runs: it starts at the break bar's high and becomes the
  highest high of every 1-hour bar **before** the bar being tested. It is
  frozen at entry (S) or at the first touch of the level (D).
- **TP1 = B + 0.27 × (B − A); stretch TP2 = B + 0.618 × (B − A).** On a
  TradingView fib drawn from A to B (1 at A, 0 at B) these are the −0.27 and
  −0.618 lines; in `chart_reading_method.md`'s labelling (0% at the origin)
  they are the 127% and 161.8% extensions.

### 3.4 S (swing): limit at the level
- The order exists from the break bar's close for 30 four-hour bars.
- **Stop** = level − 0.30 × daily ATR(14) (simple mean true range of the 14
  sessions completed before the order's session). Planned risk = level − stop.
- **Entry:** the first 1-hour bar whose low reaches the level **while** TP1
  (from the running B) gives (TP1 − level − spread) ÷ (risk + spread) ≥ 3.
  Fill at the level, or at the bar's open if it opened below the level.
- A touch that does not yet give 1:3 is not taken; the order keeps waiting.
- **Dies** if price trades at or below the stop line before entry, or if a bar
  reaches TP1 without touching the level (the move left without a retest), or
  at the window's end. **Skipped** if the entry bar opens at or below the stop.

### 3.5 D (day trade): close back above, stop beyond the retest low
- The setup exists from the break bar's close for 24 hours.
- Before a touch, it dies if a bar reaches TP1 (from the running B).
- **Touch:** the first bar whose low reaches the level. B is frozen from the
  bars before it. Closes back inside are tolerated (owner ruling).
- **Entry** at the close of the first bar (the touch bar included) that
  closes above the level.
- **Stop** = the lowest low since the touch − 0.05 daily ATR, but never nearer
  the entry than 0.10 daily ATR. Planned risk = entry − stop. Skipped if the
  stop is more than 1.5 daily ATR away.
- Taken only if (TP1 − entry − spread) ÷ (risk + spread) ≥ 3; otherwise the
  setup is skipped (counted).
- **Dies** before entry if price trades at or below the origin A (the impulse
  failed), or at the 24-hour window's end.

### 3.6 Exit (graded on 1-hour bars, both cells)
- **Primary (the verdict): all out at TP1 (−0.27).** Stretch: all out at TP2
  on the same entries (side result).
- **Stop:** −1R plus costs. A bar opening beyond the stop exits at its open.
  A bar opening beyond the target exits at its open.
- **A bar touching both the stop and the target counts the stop.** For S, on
  the entry bar the stop counts if reached; a target on the entry bar counts
  only if the bar opened at or below the level. D is managed from the bar
  after its entry bar.
- **Time exit** at a bar close: S the 120th 1-hour bar after the entry bar
  (about 7 days, at most 12 over holidays); D the last bar closing within 24
  clock hours of the entry.

### 3.7 One position at a time, per cell
A setup whose order time (the break bar's close) falls while the cell has an
order waiting or a trade open is skipped and counted. Trades are therefore
**independent episodes by construction** (M4). Longs and shorts share the slot;
on a tie the long is taken first.

### 3.8 R
R = [±(exit − entry) − spread − financing] ÷ planned risk.

## 4. Verdicts

### 4.1 The family
Two verdict cells, S-TP1 and D-TP1, longs and shorts pooled. Šidák α =
1 − 0.95^½ = **0.0253**. (Conservative: the two cells' trades overlap in time.)

### 4.2 Statistics per cell
N; mean, median, SD of R; win share; TP1 hit share; mean without the best
trade; maximum drawdown in R (time order); percentile bootstrap of the mean
(20,000 resamples, seed 7): **one-sided 97.47% lower bound** and **one-sided
90% upper bound**. (Under a zero mean the bootstrap's false-pass rate came out
1.6–1.8% against the nominal 2.53%: conservative here.)

### 4.3 The control (drift)
Gold rose 2006–2011 and fell 2011–2013, so a direction alone can look like an
edge. For every trade, a **control trade**: same direction, same planned risk
and target distance in dollars, same time-exit rule and costs, entered at the
close of a 1-hour bar drawn at random (seed 7) from the same calendar month,
not the trade's own entry bar, managed from the next bar. Reported: control
mean R, and the mean of (trade − control) with its one-sided 90% lower bound.

### 4.4 Verdict rules (applied in order)
1. **INSUFFICIENT** if N < 20.
2. **SUPPORTED** if the 97.47% lower bound > 0, the mean without the best
   trade > 0, **and** the 90% lower bound of (trade − control) > 0.
3. **REFUTED** if the 90% upper bound < +0.05R.
4. Otherwise **INCONCLUSIVE**.

Every verdict carries **"placeholder costs; no venue (J5)"**. A SUPPORTED cell
is not tradeable and goes nowhere near the sealed exam until a venue is named
and costed (gold_plan §0a) and the team rules T1.

## 5. Expected trades (counted 2026-12-06 on the amended rule; no outcome)

Run through `scripts/reality_run.py --no-env --code <worktree>`: exit 0,
stderr empty, live project UNCHANGED by hash. 2006–2013 STUDY, 2021–2026 USED
in brackets.

| | S: swing | D: day trade |
|---|---|---|
| Breaks | 737 [520] | 2,266 [1,461] |
| Died at the stop line (S) / origin (D) | 267 [198] | 304 [176] |
| Skipped: under 1:3 at entry (D) | — | 1,213 [766] |
| Cancelled: TP1 before the retest | 145 [84] | 409 [235] |
| Cancelled: window ended | 90 [63] | 208 [163] |
| **Entries, no slot rule (upper bound on N)** | **231** (121 long / 110 short) [169] | **116** (55 / 61) [105] |
| **Entries, slot held to every deadline and time exit (lower bound)** | **74** [56] | **78** [67] |
| Reward:risk at entry, p25 / median / p75 (lower-bound set) | 3.37 / 4.06 / 5.88 | 3.40 / 3.89 / 4.56 |
| Gap fills | 2 [0] | — |

The real N lies between the bounds: the slot is released as soon as a trade
ends or an order dies, which the lower bound ignores.

## 6. Power (Šidák α 0.0253, 80% power, `power_check.py`)

A zero-edge trade ending at its stop or its T-R target has SD √T: about
2.2R (S) and 2.1R (D) here; time exits shrink it (1.34R in a reviewer's
simulation with 48% time exits). Range used: 1.5–2.2R.

| Cell | N | Smallest detectable edge |
|---|---|---|
| S | 74 (floor) / 150 / 231 (ceiling) | +0.49–0.72R / +0.34–0.50R / +0.28–0.40R |
| D | 78 (floor) / 116 (ceiling) | +0.47–0.70R / +0.39–0.57R |

- **Neither cell can detect +0.15R** (power 21% at N 231, SD 2.0R).
- SUPPORTED also needs the drift bound and the without-best condition, so its
  real power is lower than these figures.
- REFUTED needs the 90% upper bound under +0.05R: roughly an observed mean
  below −0.15R to −0.25R.
- **The likely verdict for a small or zero edge is INCONCLUSIVE.** The owner
  asked for both cells; they run with this limit stated.

## 7. Side results (reported; never change a verdict)

1. Longs and shorts separately, each with its control mean (financing skews
   this split, §2).
2. TP2 (−0.618) stretch exit on the same entries.
3. Spread $1.00; spread 0.012% of price; literal bid/ask triggers (a buy
   fills when the ask, mid + $0.25, reaches the line; exits when the bid
   does; no separate spread charge; its own entries).
4. How far price ran beyond B before the stop or the time exit, in fib units:
   shares reaching −0.27, −0.618 and −1.0.
5. Trades whose hold contained a US jobs report, CPI or Fed statement vs not.
6. Entry hour in Pacific time, four blocks.
7. With or against the 13-week direction known at the order (close vs 65
   sessions earlier). Never promoted into the verdict after the run.
8. Every skip, cancel and kill count; hours from order to entry; exit types.
9. The USED-era replication, every statistic above, labelled learning only.

## 8. Implementation decisions recorded here

- Setups read only bars up to the break bar; waits read only bars up to the
  entry bar; ATR and trend read only completed sessions (all proven by tests).
- The S cell's structure is read from the H4 file; waits, fills and exits from
  the H1 file, starting with the first 1-hour bar opening at or after the
  4-hour break bar's close.
- A missing 1-hour bar is skipped; nothing is interpolated. Trades still open
  at an era's end are dropped and counted (at most one per cell and era).
- A bar opening beyond the target and also touching the stop counts the stop
  (rare; pessimistic).

## 9. Tests before the run

`tests/test_gold_fib_retest.py`: 53 tests. Each named mutant below makes at
least one fail (run with a scratch mutation script, 36 of 36 caught):

| Area | Mutants caught |
|---|---|
| Structure and look-ahead | M1a swing used as a level before confirmed; M1b setup reads past the break; M2 break on the high; M15 order at the break bar's open; M16 ATR includes the order's session; M17 trend reads the current session; M19 S running B reads the current bar; M20 D B includes the touch bar |
| Orders | M5a / M5b 1:3 removed (S / D); M11 / M31 no cancel on TP1 (S / D); M18 D window 48 h; M21 D stop floor removed; M22 D origin kill removed; M23 D entry at the level not the close; M32 S stop-line kill removed |
| Exits | M3 target first on a both-touch bar; M4 gap exits at the stop price; M12 fill-bar target without a gap open; M33 D hold 48 h; M34 S hold 30 bars; M27 exit time at the bar's open |
| R and costs | M7 spread dropped; M8 Wednesday counted once; M13 R on the actual gap risk; M14 gap fill booked at the level |
| Sides and slot | M6 mirror without the high/low swap; M9 overlapping trades |
| Control | M24 any month; M25 hold ×10; M26 entered at the open |
| Verdict | M28 drift condition removed; M29 REFUTED line 0.15; M30 lower bound at 90% |
| Data | M10 sealed-span check removed |

Independent re-implementations check every simulated trade's exit and R, and
every control's R, on a random walk.

## 10. Run discipline

1. Owner sign-off on this amended spec, including the D entry decision (§3.5).
2. Freeze commit pins this file's sha256 in the runner (`SPEC_SHA`).
3. `full` runs once through `scripts/reality_run.py --no-env --code
   <worktree>`. Its output goes verbatim to
   `studies/gold_fib_retest_result.md` and `validation_log.md` with a finding
   number, whatever it says. No re-run, no amendment after it.
