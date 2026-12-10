# Spec GPF-1: gold pullback into the Fibonacci, 15-minute entry (pre-registration draft)

> 2026-12-10, owner ruling (gold only): background lines about the earlier currency-pair studies were removed. No rule, number, cell or verdict changed. The spec as frozen and run is in git history at 9e97244 (sha256 9f71ed77d2588885…).

**Status:** FROZEN. **Signed off by the owner Mon 7 Dec 2026, about 12:10 AM
PT** ("freeze and run"), after independent review and the owner's rulings
G1–G5. The freeze commit pins this file's sha256 in the runner (`SPEC_SHA`).
No outcome on any data was computed before the freeze. It runs once. Any
change after freezing is a new id (GPF-2) and a fresh run.

**Amendments (before any outcome):**
- 2026-12-06, independent code review: (1) a signal whose risk exceeds 1.5
  ATR is now passed like a 1:3 failure, so a later signal can be taken (it
  used to end the setup); (2) for C, a swing high already closed above
  between its confirmation and the touch is spent and arms nothing (it used to
  let C fire on the touch bar itself, which is no turn); (3) the time-exit and
  1:3 wording below now states what the code does; (4) §8 records the
  review's other edge cases. Counts re-run (§5).

**Where it comes from.** The owner's chart of the 25 Nov–3 Dec 2026 gold long
(a 4-hour impulse up, a pullback into 38.2%, a stop under the 50% line, a
target just under −0.27) and their entry method: "the entry should be on a
lower timeframe ... we have to see some candlestick pattern ... any strong
indication that lines up with the higher timeframe". It is the queued
"pullback-into-fib" entry (validation_log 2026-12-06, R52), widened to both
sides.

**Owner rulings (2026-12-06, before any outcome):**

| # | Question | Ruling |
|---|---|---|
| G1 | Which lower-timeframe signal | **A** and **C** (§3.5), tested side by side |
| G2 | Where the Fibonacci starts | The bottom of the move (§3.3) |
| G3 | Stop | 0.05 daily ATR under the 50% line |
| G4 | Target | 0.02 daily ATR before the −0.27 line |
| G5 | Timing | Wait up to 30 four-hour bars for the signal; hold up to 120 hours |

## What you are deciding (plain English)

- After a 4-hour close breaks the last swing high, draw the Fibonacci from the
  bottom of the move to its top. When price pulls back to 38.2%, watch the
  15-minute chart for a turn, and buy on it. Stop under 50%, target just
  before −0.27. Sells are the mirror.
- Two 15-minute signals are tested, each with its own verdict:
  - **A:** the first 15-minute close above the highs of the candle that made
    the pullback's low and the candle before it.
  - **C:** the first 15-minute close above the last 15-minute swing high.
- **L**, a buy order simply waiting at 38.2% (what your December order did),
  is run on the same setups as a reference. It gets no verdict.
- The question each verdict answers: **does this entry make money after
  costs, and more than entering at a random hour of the same month in the
  same direction?** FRT-1 failed the second half in every cell.

## 1. The idea, and what already bears on it

- **R48:** 38.2% is reached by 71–78% of first pullbacks after a big rally
  and 82–90% after a big fall; 50% about half the time after rallies.
  Reaching the zone is common, so the fill is not the edge.
- **R50 (closest cousin):** on 2021–2026 gold, no 30/15/5-minute entry beat
  the 4-hour entry after 4-hour structure breaks, and 15-minute structure
  stops took out 49–77% of trades that would have worked. Its setups were
  breaks, not Fibonacci pullbacks, and its stops were the lower timeframe's,
  not a 50% line. Nothing measured (speed, 15-minute structure, candle
  patterns) separated a pullback that continues from one that reverses.
- **GTP-1** (gold, 2-daily-range moves) was shelved as too thin;
  this spec uses every 4-hour structure break instead, which gives far more
  setups (§5).
- **R51:** textbook candle patterns on gold turn on pennies; signal A is a
  plain close-above rule, not a named pattern, for that reason.
- **R52 (FRT-1):** the owner's break-and-retest with −0.27 targets did worse
  than random same-direction entries. **Hindsight (R50):** remembered charts
  overstate the share of winners 1.3–2.2 times. One December trade is not
  evidence.

## 2. Data and costs

- **4-hour and daily bars:** `~/intel_study_archives/research_archive_legs/`,
  the FRT-1 files and pins (D `6202a13d…`, H4 `e101117d…`, H1 `eabec665…`),
  loaded by `gold_fib_retest_study.load` (sealed span refused).
- **15-minute bars, verdict span:** `~/intel_study_archives/gold_m15_study/
  XAU_USD_M15_STUDY.csv`, fetched 2026-12-06 by
  `studies/gold_m15_study_data.py` (prerequisite P1): 189,943 bars,
  2006-03-20 00:15Z → 2013-12-30 21:45Z, sha256
  `0af8f2e7e0b68695168ce7e617c15dfecdeddf80e6cc29e8c8076c605f13bb59`.
  Every archive STUDY hour has at least one 15-minute bar; 96.31% of hours
  have all four. **Check against the archive H1: PASS**, 99.849% of fully
  covered hours within $0.05; the 70 larger differences are almost all
  Sunday-open hours. Positive control: a $1 plant on one hour's high raised
  the count to 71.
- **15-minute bars, replication (learning only):** `gold_subhourly_used/
  XAU_USD_M15_USED.csv`, sha256 `ccc62418…ddc7f3` (GLS-1), 2021-04-27 →
  2026-09-09. Looked at many times; no verdict.
- **The sealed span 2014–2021 is never read.**
- **Costs: FRT-1's, unchanged.** $0.50 round-trip spread charged once in R;
  triggers on the mid price. Financing per night held
  (`gold_rule_costs.held_nights`): longs Fed target + 2.5% a year, shorts
  2.5%, pinned FRED files. **All costs are placeholders (J5).**

## 3. The rule (written for a BUY; a SELL is the exact mirror)

### 3.1 Swings
- **4-hour:** FRT-1 §3.1 unchanged: strict swing, k = 4, confirmed at the
  close of the 4th bar after it.
- **15-minute (signal C):** the same strict rule with k = 4 (R50's rule on
  every timeframe), confirmed at the close of the 4th 15-minute bar after it.

### 3.2 The break
FRT-1 §3.2 unchanged: the most recent confirmed 4-hour swing high; the first
4-hour bar after its confirmation that **closes** above it. The setup starts
at that bar's close (the **order time**).

### 3.3 The Fibonacci (ruling G2)
- **A (the bottom of the move)** = the lowest low from the last 4-hour swing
  low before the broken swing high's bar, to the break bar. (That swing low
  is always confirmed by then.) No such swing low: the setup is skipped and
  counted.
- **B (the top)** runs: the break bar's high, then the highest high of every
  15-minute bar before the bar being tested, until the touch (§3.4), when it
  is frozen.
- From the frozen A and B, with ATR = FRT-1's daily ATR(14) for the order
  time's session:
  - **Zone line Z** = B − 0.382 × (B − A)
  - **Stop** = B − 0.5 × (B − A) − 0.05 × ATR (ruling G3)
  - **Target** = B + 0.27 × (B − A) − 0.02 × ATR (ruling G4)
  - **Stretch** = B + 0.618 × (B − A) − 0.02 × ATR (side result)

### 3.4 Waiting for the pullback (15-minute bars)
- From the order time, for 30 four-hour bars (FRT-1's window), each bar in
  turn:
  - **Touch:** its low reaches Z, computed from the running B. B freezes.
  - **Left without a pullback:** its high reaches the target computed from
    the running B before any touch. The setup dies (counted).
- The window ends without either: the setup dies (counted).

### 3.5 Entry
Everything below starts at the touch bar and runs for **30 four-hour bars**
(ruling G5): to the close of the 30th 4-hour bar after the one holding the
touch.

- **L (reference): a buy order waiting at Z.** Fills on the touch bar at Z,
  or at the bar's open if it opened below Z. Skipped if that open is at or
  below the stop. Taken only if (target − Z − spread) ÷ (Z − stop + spread)
  ≥ 3; otherwise skipped.
- **A: close above the low candle and the one before it.** Track the bar
  with the lowest low since the touch (touch bar included; only a strictly
  lower low replaces it). **Signal:** the first later bar that closes above
  the higher of that bar's high and the previous 15-minute bar's high. Each
  new low arms one signal.
- **C: close above the last 15-minute swing high.** **Signal:** a bar, the
  touch bar or later, that closes above the most recent 15-minute swing high
  confirmed before it. Each swing high arms one signal; a newer confirmed
  swing high replaces it. A swing high that some close already exceeded
  between it and the touch is spent (the rally used it) and arms nothing.
- **For A and C:** entry at the signal bar's close. Taken only if
  (target − entry − spread) ÷ (entry − stop + spread) ≥ 3 (the owner's 1:3
  rule), computed with the final stop: if the stop is nearer the entry than
  0.10 ATR it first moves down to entry − 0.10 ATR (FRT-1 D's floor). Planned
  risk = entry − stop. A signal that fails 1:3, or whose risk is more than
  1.5 ATR, is passed (counted), and the next armed signal can still be taken.
- **Dies before entry (A and C)** if a bar trades at or below the stop line,
  or reaches the target, or the window ends. A bar that does either and also
  closes above the signal line counts as dying.

### 3.6 Exit (15-minute bars)
- **All out at the target** (the verdict). Stretch: all out at the stretch
  line on the same entries (side result).
- **Stop:** −1R plus costs. FRT-1 §3.6's rules on gaps and ties apply: a bar
  opening beyond the stop or target exits at its open; **a bar touching both
  counts the stop**. L is managed from its fill bar (an on-bar entry; a target
  on that bar counts only if the bar opened at or below Z); A and C from the
  bar after the signal.
- **Time exit:** the close of the last 15-minute bar ending by the close of
  the 120th archive 1-hour bar after the hour holding the entry bar (the
  fill bar for L, the signal bar for A and C), as FRT-1 S counts from its
  entry bar. An A or C signal on a :45 bar therefore holds 120 hours from the
  entry, one on a :00 bar 120¾ hours.

### 3.7 One position at a time, per cell
FRT-1 §3.7: each cell (L, A, C) has its own slot. A setup whose order time
falls while that cell is waiting on a setup or holding a trade is skipped
and counted. Trades are independent episodes by construction (M4). On a tie
the long goes first.

### 3.8 R
R = [±(exit − entry) − spread − financing] ÷ planned risk.

## 4. Verdicts

- **The family:** A and C, longs and shorts pooled. Šidák α = 1 − 0.95^½ =
  0.0253. L is reported with the same statistics and gets no verdict.
- **Statistics, the control and the rules:** FRT-1 §4.2–§4.4 unchanged.
  - **The control:** for every trade, the same side, the same planned risk
    and target distance in dollars, the same time exit and costs, entered at
    the close of a random 15-minute bar of the same calendar month (seed 7),
    not the trade's own.
  - **INSUFFICIENT** if N < 20.
  - **SUPPORTED** if the 97.47% lower bound of mean R > 0, the mean without
    the best trade > 0, **and** the 90% lower bound of (trade − control) > 0.
  - **REFUTED** if the 90% upper bound < +0.05R.
  - Otherwise **INCONCLUSIVE**.
- Every verdict line carries "placeholder costs; no venue (J5)". A SUPPORTED
  cell goes nowhere near the sealed exam until a venue is named and costed.

## 5. Expected trades (counted 2026-12-06; no outcome)

Run through `scripts/reality_run.py --no-env --code <worktree>`: exit 0,
stderr empty, live project UNCHANGED by hash. "Lower" holds the slot through
every setup's deadline and every entry's time exit; "upper" has no slot.

| | 2006–2013 STUDY | 2021–2026 USED |
|---|---|---|
| 4-hour setups (both sides) | 737 | 520 |
| Reached 38.2% | 590 | 430 |
| Died before a touch: target first / window | 36 / 107 | 21 / 65 |
| **L** entries, lower / upper | 198 / 561 | 137 / 424 |
| **A** entries, lower / upper | **63 / 203** | 49 / 161 |
| A: signals passed for 1:3 / too wide; killed at the stop line | 257 / 2; 300 | 171 / 1; 209 |
| **C** entries, lower / upper | **37 / 116** | 21 / 69 |
| C: signals passed for 1:3 / too wide; killed at the stop line | 910 / 123; 370 | 674 / 89; 282 |
| Reward:risk at entry, median (lower set) L / A / C | 3.97 / 4.20 / 3.95 | 4.13 / 4.03 / 3.77 |
| Risk in daily ATR, median L / A / C | 0.30 / 0.31 / 0.43 | 0.27 / 0.32 / 0.37 |

(Counts re-run after the review amendments; before them C was 38 / 118 and
23 / 76, A unchanged.)

C's signal (a close above the last 15-minute swing high) usually comes after
price is well off the low, so most C signals fail 1:3. The 2026 example
(owner's chart, forward data, grades nothing) shows it: L entered at 3,598.41
and A at 3,587.78 on the same setup; all nine C signals failed 1:3.

## 6. Power (Šidák α 0.0253, 80% power, `power_check.py`)

A zero-edge trade ending at its stop or its target has SD about √(reward:risk),
about 2.0R here; time exits shrink it. Range used: 1.5–2.2R.

| Cell | N (lower / upper) | Smallest detectable edge |
|---|---|---|
| A | 63 / 203 | +0.53–0.78R / +0.29–0.43R |
| C | 37 / 116 | +0.69–1.01R / +0.39–0.57R |

- **Neither cell can detect +0.15R** (power 19% at N 203, SD 2.0R).
- SUPPORTED also needs the drift bound and the without-best condition, so its
  real power is lower. C may well end INSUFFICIENT or INCONCLUSIVE on N alone;
  that would be a statement about the rule's frequency, not its edge.

## 7. Side results (reported; never change a verdict)

- **L vs A, L vs C on the same setups:** for setups where both entered, the
  mean of (A − L) and (C − L), with a 90% interval. This answers "does
  waiting for the 15-minute signal pay?"
- **The precise stop:** A and C again with the stop at the pullback's lowest
  low since the touch − 0.05 ATR (never nearer than 0.10 ATR), own slots.
  This is the tight stop that R50 found worse.
- The stretch target; longs and shorts; spread $1.00 and 0.012% of price; US
  news (jobs, CPI, Fed) in the hold or not; with or against the 13-week
  direction; entry hour in PT; hours from touch to signal; exits by kind.

## 8. Implementation decisions recorded here

- The touch, the signals and the exits are all read on 15-minute bars; the
  4-hour bars give only the break, the swing low for A, and the window
  lengths. Missing 15-minute bars (3.7% of hours partial) are treated as no
  trading in that quarter-hour.
- The FRT-1 runner (`studies/gold_fib_retest_study.py`, frozen) is imported
  for loading, swings, ATR, costs, exits and statistics. Nothing in it is
  changed.
- The 2026 example was run through the runner on live OANDA candles
  (2026-12-06, side effects neutralized), as a positive control that the code
  finds the setup the owner drew: A 3,426.805, B 3,704.49, Z 3,598.41, stop
  3,560.11, target 3,777.25 (OANDA mid prices). Forward data; grades nothing.
- Tests: `tests/test_gold_pullback_fib.py` (44). Mutants:
  `studies/gold_pullback_fib_mutants.py`, 38 named, all caught (five first
  survived and got a test each: G10, G23, G32, G33, G35; G37 and G38 cover
  the review amendments).
- Edge cases from the review, kept as the code has them:
  - a bar reaching both Z and the target before any touch counts as the
    touch (FRT-1's order): L can enter on it; A and C die on it (target);
  - the §7 precise stop may sit below the 50% stop; setups are still killed
    before entry only at the 50% stop line;
  - the US news calendar ends in 2013, so the news side result is empty for
    2021–2026;
  - an L control uses the planned risk (Z − stop) as its stop distance and
    the real entry's target distance (FRT-1's convention);
  - the control's month is the entry time's month (a signal on a month's
    last 23:45 bar draws from the next month).

## 9. Tests before the run

- Hand-built buys and sells for every path: touch, left without a pullback,
  window end, A signal, C signal, a signal failing 1:3 and a later one
  taken, killed at the stop line, stop floor, stop too wide; exits by
  target, stop, both on one bar, gaps and time.
- Truncation: every setup, signal and entry decided from bars up to its own
  time (no look-ahead), with a positive control.
- Independent re-implementations of the trade R and the control R.
- Named mutants of each rule, each caught by a test.

## 10. Run discipline

1. Spec draft (this file), the runner, tests and counts on the branch.
2. Owner sign-off; the spec's sha256 is pinned in the runner (FROZEN).
3. One run through `scripts/reality_run.py --no-env --code <worktree>`,
   output kept verbatim in `studies/gold_pullback_fib_result.md` and the
   validation_log. The runner refuses a second run.
