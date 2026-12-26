# GPF-7: your pullback on the 1-hour chart, on the 12-month trend's side (test plan, 26 Dec 2026)

**Status: APPROVED rev 0 by the owner, 26 Dec 2026:** "Let's go with the 30 hours. Let's test the newer years as well. Let's make sure we
can test some history. But we also have to be mindful that the market changes every year ... So let's make sure we're testing
thoroughly and making sure that we're getting accurate output." Question 2 was not answered on its own, and no change to the pads
was asked for, so they stay the owner's own (the plan's default). Built; check and counts run (26 Dec 2026); not frozen; the full
run not done. The first tool of the toolbox (`docs/superpowers/specs/2026-12-25-gold-toolbox-design.md`, approved 25 Dec 2026: "yes, start
with the 1-hour pullback tool"). After approval: the counts step (2.6), then an independent review, then the freeze, then one
run. Part 1 is written to be read on its own. Part 2 is the detail for the builder.

---

# Part 1: the plain version

## The question

Your pullback on the 4-hour chart, taken only on the 12-month trend's side, fired about 27 times a year in the history we have (316 trades in about 11.9 years), and 7 times from 10 Nov to 21 Dec 2026 in the watcher's practice record. **Is the same setup on the
1-hour chart worth trading?** If it is, it gives more chances a week, and it can be judged on live prices sooner.

## What stays the same

Everything except the chart:

- **Side:** the same monthly side the trend record writes down. Buys only when gold beat Treasury bills over the past 12 months,
  sells only when it didn't.
- **Setup:** a 1-hour candle closes past the last 1-hour swing. The fib is drawn from the bottom of the move to its running top,
  and freezes when price first touches 38.2%.
- **Order:** an order resting at 38.2%. (Waiting for a 5-, 15-, 30-minute or 1-hour signal never beat the resting order: R53, R54,
  R55.)
- **Exits:** stop 0.05 of a day's range past 50%; target 0.02 of a day short of −27%; at least 3 to 1 after the spread.
- **Swings on the 1-hour chart:** your swing rule for that chart, 5 candles each side (the 4-hour uses 4).

## What changes: the clock

On the 4-hour chart the setup waits up to 30 candles for the pullback, and a trade lasts up to 120 hours. On the 1-hour chart I
propose the same 30 candles: **30 hours to wait, 30 hours to hold.** It is the same tool on a smaller chart. (Question 1.)

## One thing the arithmetic already shows

Your stop and target pads are fixed shares of **a day's** range, not of the chart's. With a $100 day, $0.72 spread and your 3-to-1
rule, a move must be at least **about $67** from bottom to top before the trade is allowed. That is two-thirds of a day, or
about four hours of gold's usual hourly movement.

So the 1-hour tool will only take the bigger 1-hour moves, and some of them will be the same moves the 4-hour tool sees. The counts
step (below) measures how many trades it would take and how many overlap, before any result is looked at. (Question 2.)

## What we already know

| From earlier tests | Trades | Average (R = what you risk) |
|---|---|---|
| 4-hour tool, buys (R64) | 239 | +0.52R |
| 4-hour tool, sells (R64) | 77 | +0.08R |
| 4-hour tool, sells in 2022–2026 only (R65's reference row) | 24 | −0.40R |
| Sells on the trend's side, any entry, 1980–2005 (R65, family F) | many | about 0R |

- **Sells are the weak half.** The 1-hour tool gives a bigger sample of them, but there is no reason yet to expect sells to do better.
- **Nothing here has tested a 1-hour version of your setup.** R58 tested whether 1-hour pullbacks turn at fib lines more than at
  the prices beside them (they don't), not whether the trade pays. R65's search tried daily dips, not your setup.

## The plan

1. **Count first, no results.** How many setups, how many fills, how many buys and sells, how many a year, and how many overlap the
   4-hour tool. If there are fewer than 20 trades, we stop there (TOO FEW), as CNF-1 did.
2. **One screen on the history we have (2006–2013 and 2022–2026), after costs.** It says **STOP** or **GO ON**, never "this works":
   we have studied these prices before. STOP retires the tool.
3. **Only after GO ON:** a practice record on live prices, like the watcher, under its own plan and your separate yes. Real money
   only after its record supports it and the risk limits exist in code.

## How good is good enough?

The line grows with how rarely the tool trades. A tool that trades often can be worth having at a smaller average per trade:

| Trades a year | Average needed per trade |
|---|---|
| 20 | +0.23R ($23 per $100 risked) |
| 40 | +0.17R |
| 80 or more | +0.12R, with a floor of +0.10R |

The line is fixed from the count in step 1, before any result. (The formula and where it comes from: 2.7.)

## Markets change, so the result has to hold up in different ones

The two stretches of history are different markets. 2006–2013 holds gold's climb to 2011 and the fall after it; 2022–2026 is mostly
a strong rise. A result that only works in one of them is not one to trade.

- **GO ON needs both:** the bar above on all trades together, **and** an average above zero in 2006–2013 and in 2022–2026, each on
  its own. If one stretch is at or below zero, the answer is **MIXED**, and nothing moves on to a practice record.
- **Shown year by year,** with whether gold rose or fell that year and how busy it was, and buys (rising trend) apart from sells
  (falling trend).
- **How the tool adjusts to the market:** its side flips with the 12-month trend, and its fib redraws with every new swing. Its rules
  do not change by feel; a changed rule is a new tool, tested again.

## What I expect

- **Buys:** unknown. The trend helped the 4-hour buys, but a 30-hour trade gives the trend little time to help.
- **Sells:** probably weak, as on the 4-hour chart.
- **Overall: most likely near zero.** The spread and the fixed pads are a bigger share of a small trade. A STOP is a real possibility,
  and it would be worth knowing.

## Your answers (26 Dec 2026)

1. **How long to wait and hold:** *answered: 30 hours.* 30 hours, the same 30 candles as the 4-hour tool (*my pick: it keeps the tool the same, just on
   a smaller chart*), or the 4-hour tool's 120 hours?
2. **The pads:** *kept as yours (no change asked for).* Keep yours, 0.05 and 0.02 of a day (*my pick: changing them makes a different tool, and smaller pads let the spread
   eat the trade*)? The cost is that only moves of about two-thirds of a day or more qualify.

3. **Test the newer years as well, and check different markets:** *added: the both-stretches rule above, and the year-by-year view.*

Approving this plan also approves the counts step. Nothing is frozen or run until the counts are back and the independent review is
done.

---

# Part 2: the detail for the builder

## 2.1 Reused, unchanged

- **GPF-1** (`gold_pullback_fib_spec.md` §3.1–3.8), cell **L** (the order resting at Z): the fib (A, running B frozen at the first
  15-minute touch of 38.2%), stop B − 0.5(B − A) − 0.05 ATR, target B + 0.27(B − A) − 0.02 ATR, fill rules, the 1:3 rule, gaps and
  ties (a bar touching both counts the stop), "left without a pullback", and one position at a time. ATR = FRT-1's daily ATR(14) for
  the order time's session. A sell is the exact mirror.
- **GPF-4** (`gold_fib_with_trend_spec.md`) Way 1 only: the trend filter (§2.2), the side's clock and unknown side (§2.9 items 1–2), a
  flip cancelling a waiting order but not closing a trade, costs at 0.02% of price round trip with $0.50 flat and 0.013% shown
  beside (§2.2), the overnight charge as in R53, the weekend rule on every timeframe (§2.9 item 8), the 1:3 rule at this plan's
  spread (§2.9 item 3), trades open at a span's end left out and counted (§2.9 item 7).
- The frozen GPF-1 and GPF-4 runners are imported, not edited.

## 2.2 What changes

| | GPF-4 Way 1 | GPF-7 |
|---|---|---|
| Swing and break chart | 4-hour, strict swing k = 4 | **1-hour, strict swing k = 5** (`markup_swings.py` FRAMES and R58's K for H1), confirmed at the close of the 5th 1-hour bar after it |
| A (the bottom of the move) | lowest low from the last confirmed 4-hour swing low before the broken swing high's bar, to the break bar | the same on 1-hour swings |
| Wait for the touch | 30 four-hour bars from the order time | **30 one-hour bars** (Question 1) |
| Time exit | close of the 120th archive 1-hour bar after the fill hour | **close of the 30th** (Question 1) |
| Random-entry window | 480 archive hours after the fill | **120 archive hours** (the same 4-to-1 ratio to the hold) |

The touch, fill and exits are still read on 15-minute bars. One slot for this tool, independent of the 4-hour tool's.

## 2.3 Data

- The 1-hour, 15-minute and daily files GPF-4 used, with the approved weekend rule (`leg_data/` and GPF-1's pinned 15-minute files,
  converted as GPF-4 §2.9 item 8). Setups from 3 Jul 2006 to Dec 2013 and from May 2022 to 9 Sep 2026 (about 11.86 years); the
  earlier months of the second span have no 12-month look-back outside the sealed years.
- **Never read: 2014-01-01 to 2021-04-26.** The loaders refuse it, shown on a planted row.

## 2.4 First check, before any new number

The runner, set to the 4-hour chart (k = 4, 30-bar wait, 120-hour hold, 480-hour random window), must give GPF-4 Way 1 trade for
trade: 316 trades, +0.408R; 2006–2013 194 trades, +0.336R; 2022–2026 122 trades, +0.522R. The same code then runs with the 1-hour
settings. Only the settings in 2.2 may differ between the two runs.

## 2.5 Decision (step 2)

- **Statistic:** average R after costs, both spans together. Upper bound: one-sided 90%, 20,000 resamples, seed 7
  (`power_check.bootstrap_upper_bound`).
- **STOP** if the upper bound is below the line (2.7). Otherwise **GO ON**. Fewer than 20 trades: **TOO FEW**.
- **Both spans (owner, 26 Dec 2026):** GO ON also needs the average R above zero in 2006–2013 and in 2022–2026, each on its own. If
  the bound clears the line but a span's average is at or below zero, or a span has no trades: **MIXED**, treated as STOP for the
  next step (no practice record) and logged as MIXED.
- **Never SUPPORTED:** these prices were studied before (R53–R59, R61, R64, R65).
- **Reported beside it, never deciding:** each span; buys and sells apart, each with its own upper bound against the same line;
  against the trend; without the best trade and the best ten; worst drop and longest losing streak; exits by kind; hours held; the
  other two cost levels; by year, with the year's change in gold's price (up or down) and its median daily range as a share of price;
  random entries (200 a trade at random 15-minute closes in the 120 archive hours after the fill,
  drawn without repeats, same side, stop and target distances, exits and costs, as GPF-4 §2.9 item 6) and the trade minus random;
  **overlap**: the share of 1-hour trades filled while a GPF-4 Way 1 trade on the same side was open, and both tools together, by month.

## 2.6 The counts step (no outcomes)

Run first, through `reality_run.py`, reading no exit, R or price after a fill:

- Setups with the trend / against / side unknown, by span.
- Fills, the most (every setup fills, no slot) and the least (every trade held the full 30 hours), by span; buys and sells.
- Setups dropped by the 1:3 rule, and the median leg (the break bar's top, or its low for a sell, minus A) in dollars and in days'
  ranges.
- Setups whose break bar falls inside a GPF-4 Way 1 setup's window on the same side.
- **Trades a year** = (least + most) ÷ 2 ÷ the years of setups, by the runner. It fixes the line (2.7) and is written into this file
  before the freeze.
- **TOO FEW** if the least is under 20: the plan stops at the counts, as CNF-1 did (R66).
- Sells are judged too few to report a bound on if their least is under 20.

**Counts rev 0 (no outcomes), 26 Dec 2026.** Run from the live project folder:
`venv/bin/python scripts/reality_run.py --no-env --code "/Users/quis/wt-tb/Intelligence Framework" script
".../studies/pullbacks_and_fibs/gold_h1_pullback_study.py" counts ~/intel_study_archives`. Exit code 0; "project files: UNCHANGED
(verified by hash)". Run three times, the spot printout widened twice in between (last bullet); the counts lines were the same each
time. Before it, `check` gave GPF-4 Way 1 trade for trade (2.4): 2006–2013 194 trades +0.336R, 2022–2026 122 trades +0.522R, both
"same trade for trade: True"; 316 trades +0.408R.

| | 2006–2013 | 2022–2026 | Both |
|---|---|---|---|
| Bars (daily, 4-hour, 1-hour, 15-minute) | 2,024; 12,105; 47,967; 188,378 | 1,389; 8,322; 31,816; 127,112 | |
| Years of setups | 7.49 (2006-07-03 to 2013-12-30) | 4.36 (2022-05-02 to 2026-09-09) | 11.85 |
| Setups with the trend / against / side unknown | 1,149 / 980 / 122 | 630 / 565 / 252 | 1,779 / 1,545 / 374 |
| Fills, most (buys, sells) | 616 (496, 120) | 335 (281, 54) | 951 (777, 174) |
| Fills, least (buys, sells) | 351 (277, 74) | 198 (165, 33) | 549 (442, 107) |
| Dropped by the 1:3 rule | 199 | 117 | 316 |
| Median leg (the break bar's top, low for a sell, minus A) | $17.56, 0.9 days' ranges | $33.75, 0.9 days' ranges | |
| 1-hour setups inside a same-side 4-hour setup's window | 804 of 1,149 | 441 of 630 | 1,245 of 1,779 (70%) |

- **Trades a year: 63.3** ((549 + 951) ÷ 2 ÷ 11.85). **The line is +0.13R** (0.5 × 2.1 ÷ √63.3 = 0.132, above the floor).
- **Not TOO FEW:** the least is 549. **Sells are not too few:** their least is 107, so sells get their own bound.
- **Five fills worked by hand** (seed 7, from the printed raw 1-hour and 15-minute rows; every one: the swing is a strict 5-each-side
  1-hour extreme, the break bar is the first close beyond it after the swing is confirmed, A is the extreme from the prior opposite swing
  to the break, B the running extreme before the touch bar, the fill bar reaches Z, its open is not past the stop, and the 1:3 check
  passes with 0.02% of Z as spread; Z, stop and target agree with the printout to 0.0001; the ATR and the month's side were taken
  from the run's printout, not worked out by hand):
  - Buy, filled 6 Aug 2010 17:30 UTC: A 1190.04, B 1211.07, Z 1203.0365, stop 1199.7393, target 1216.4218 (ATR 16.3139); 1:3 at 3.72.
  - Buy, filled 3 Jul 2008 12:30 UTC: A 922.35, B 946.715, Z 937.4076, stop 933.5225, target 952.8895 (ATR 20.2007); 1:3 at 3.76.
  - Buy, filled 20 Apr 2011 17:00 UTC: A 1489.017, B 1506.035, Z 1499.5341, stop 1496.6474, target 1510.2784 (ATR 17.5713); 1:3 at 3.28.
  - Sell, filled 13 Dec 2022 07:30 UTC: A 1806.16, B 1777.685, Z 1788.5624, stop 1793.0065, target 1770.4304 (ATR 21.6804); 1:3 at 3.70.
  - Buy, filled 25 Jan 2007 19:30 UTC: A 632.35, B 654.80, Z 646.2241, stop 643.0489, target 660.6511 (ATR 10.5214); 1:3 at 4.33.
- The spot printout was widened for this check, counts unchanged: its 1-hour rows now start 5 bars before the prior opposite swing (A is
  measured from it, and it can lie before the swing's own 5 bars), and prices print as stored. The archive keeps three decimals (B
  946.715); rounded to cents, three of the five fills looked a cent off.

## 2.7 The line

- **Worth having** = as steady a yearly return as simply following the monthly side (a yearly Sharpe, return divided by the size of its
  swings, of about 0.5), as GPF-4 §2.5 set it: line = 0.5 × SD ÷ √(trades a year), with SD = 2.1R (GPF-4's planning SD). Floor
  **+0.10R**, because the costs are placeholders and a smaller edge on a short trade would not survive a real spread. Rounded to 0.01R.
- At 25 trades a year this gives +0.21R, GPF-4's own line.

## 2.8 Strength of the test (M40, M41)

| Trades | Smallest average seen 8 times in 10 (one-sided 5%, SD 2.1R) |
|---|---|
| 100 | +0.52R |
| 200 | +0.37R |
| 400 | +0.26R |
| 800 | +0.18R |

- Filled in from the counts before the freeze. If the line is far below what the count can see, the screen is weak, as GPF-4 Way 1's
  was, and the owner is told so before the run.
- **M41:** no prior estimate of a 1-hour version exists, so the futility condition does not apply. GPF-4's sells (+0.08R, 77 trades)
  are the closest guide for the sell side.

**From the counts (26 Dec 2026)**, (1.645 + 0.8416) × 2.1 ÷ √N, rounded to 0.01 (the same formula gives the rows above):

| Trades | Smallest average seen 8 times in 10 (one-sided 5%, SD 2.1R) |
|---|---|
| 549 (the least) | +0.22R |
| 750 (planning: least and most, halfway) | +0.19R |
| 951 (the most) | +0.17R |

- The line (+0.13R) is below what even the most can see (+0.17R): the screen is weak, as GPF-4 Way 1's was, and the owner is told so
  before the run.

## 2.9 Build and run

1. The owner's answers are written in here. Free zone only: a study, its tests and docs. No protected file, ledger or live job is touched.
2. Runner `gold_h1_pullback_study.py` beside the other pullback studies, modes `counts` and `full`, with the chart settings of 2.2 as one
   table so 2.4's check runs the same code.
3. Tests first: buys and sells by hand on 1-hour swings with k = 5, the 30-bar wait and 30-hour exit, the 1:3 rule at the $67 edge,
   the filter and a flip while waiting, unknown side, every exit kind, gaps and ties, no look-ahead, the sealed-years refusal, 2.4's
   reproduction, the line's formula and floor, TOO FEW, MIXED. Planted faults, all caught, with a clean copy passing before and after.
4. The counts step (2.6) through `reality_run.py`; its numbers and the line written into this file.
   **Accuracy check on real prices:** five fills drawn at random (fixed seed) are worked again by hand from the raw 1-hour and
   15-minute candles, from the swing to the fill. After the run, five trades drawn the same way are worked again from the swing to
   the exit (printed, and written into the report under "Five trades to check by hand"). Any mismatch stops the work until it is
   explained and fixed.
5. Independent review, fixes, then the freeze: spec, data and code pinned by sha256.
6. One run through `scripts/reality_run.py`. The result is logged with a finding number whatever it says (`validation_log.md`,
   `foundation/research_findings.md`, `studies/README.md`).
7. If GO ON: the practice forward record gets its own spec (a new candidate id, a protected-path change, team review). Not part of this plan.
