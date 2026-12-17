# GPF-4: your pullback entries, only in the direction of the 12-month trend (plan, 17 Dec 2026)

**Status: APPROVED by the owner, 17 Dec 2026: "yes, approved, include both ways, go ahead".** Way 1 runs as a STOP or GO ON
screen, an exception to the too-weak-to-run rule (M41) that the owner allowed. **FROZEN 17 Dec 2026, before any result:** this file, the data and the code are pinned by sha256 in the runner. It runs once. Part 1 is written to be read on its
own. Part 2 is the detail for the builder; 2.9 lists what was settled while building, before any result.

---

# Part 1: the plain version

## The question

You buy pullbacks: gold jumps, falls back to the 38.2% line, and you get in. On its own that setup made about
nothing in our tests. Separately, the 12-month trend is the first gold rule here to pass a test. **If you take
your pullbacks only on the trend's side, is the setup worth trading?**

## What "with the trend" means

The same side the monthly trend record writes down: long if gold beat Treasury bills (short, safe loans to the US
government) over the past 12 months, short if it didn't. Long: only buy pullbacks. Short: only sell bounces.

**Your own example would have been skipped.** You drew the 25 Nov to 3 Dec buy. The rule's side was short in both
November and December. So this would change which trades you take, not just tidy them up.

## What we already know

We already split your setup by trend once, using gold's 13-week direction (tests from 7 December). R is the
amount you risk on a trade: if you risk $100, +0.06R is $6.

| An order waiting at 38.2%, 2006–2013 and 2021–2026, after costs ($0.50 spread) | Trades | Average |
|---|---|---|
| With the 13-week direction | 324 | +0.06R |
| Against it | 283 | −0.08R |
| All buys | 316 | +0.18R |
| All sells | 309 | −0.21R |

- **The hint is good:** with the trend beat against it in both periods, and with both 15-minute entries too.
- **The hint is small,** and well inside what luck can do.
- **This data isn't fresh.** Gold mostly rose in these years and the 12-month rule was long in about 8 months of every 10.
  So "with the trend" here mostly means "buys", and we have already seen that buys did well.

## Why the trend can't help your tight stop much

Your stop sits just under the 50% line, close to your entry. A trade like that is usually over in about a day. The
trend is a slow push, worth under 1% a month in the old test, so in one day it hardly moves the trade.

I made up gold prices with the trend's push in them, and **nothing** from the entry itself, then took the trades:

| How the trade is taken | If there were no trend | With the trend's push | Costs |
|---|---|---|---|
| **Way 1, yours:** stop under 50%, target just before −0.27, up to 5 days | −0.07R | −0.02R to +0.05R | 0.06R |
| **Way 2, with room:** stop under the bottom of the whole move, no target, up to 20 trading days | −0.06R | +0.06R to +0.27R | 0.06R |

So with your stop, the trend roughly pays the costs and little more. Anything better has to come from the pullback
itself. With room, the trend has time to work. Way 2 comes from this reasoning, not from looking at results.

**The same trade both ways,** on a $10,000 account risking $100, with your December numbers (as if buying were allowed):

| | Way 1 | Way 2 |
|---|---|---|
| Buy at | $3,598.41 | $3,598.41 |
| Stop | $3,560.11 ($38 away) | $3,421.27 ($177 away) |
| Size that risks $100 | 2.6 ounces | 0.56 ounces |
| Way out with a profit | target $3,777.25, about $467 before costs | after 20 trading days, or when the monthly side changes |

The wider stop does not risk more money. You hold fewer ounces.

## How good is good enough?

Just above zero isn't enough. You could simply follow the monthly side, which takes one decision a month. With swings
about as big as Way 1's, that made about 6% a year above Treasury bills in the old test (4.4% after 1990).

- **Way 1 needs about +0.20R a trade:** $20 for each $100 risked, roughly 25 trades a year, about 5% a year.
- **Way 2 needs about +0.25R a trade.** It trades about half as often.

## The plan: two steps, and the first is free

**Step 1: a screen on the data we have.** It can say **STOP** or **GO ON**. It can't say "this works", because we have
seen this data. STOP means the results make the needed size unlikely, and we drop that way of trading. GO ON means only "not ruled out".

| If the true average is | Way 1 gets STOP | Way 2 gets STOP |
|---|---|---|
| 0 | about 6 in 10 | about 2 in 3 |
| +0.10R | about 1 in 3 | about 4 in 10 |
| +0.20R | about 1 in 10 | about 1 in 6 |
| +0.30R | about 1 in 50 | about 1 in 20 |

**Step 2: only after GO ON, a real test on years nobody here has looked at.** I found a seller, PortaraCQG, that lists
1-minute gold futures from 3 September 1987 to today for $220 (read 17 Dec 2026). That would give about 18 fresh years,
to early 2006. It needs its own plan, your separate yes to the purchase, and a look at a free sample first if they offer one. Two cautions:

- In the early years gold futures may have traded only part of the day, which could change what a 4-hour candle is. Not checked.
- The file would also hold 2014–2021, the years you want kept shut. We would remove them unread, as we did with the Perth file.

**One catch, found by the reviewer before the run.** That table is right for trades nobody has seen. We have seen most of these. About 8 in 10 are
buys, and buys did well, so Way 1 will probably get GO ON: its chance of STOP is nearer 1 in 6, whatever the truth is. So a STOP for
Way 1 would be real news, and a GO ON would be very little news.

## What I expect

- **Way 1: most likely too small to be worth it.** It may still get GO ON by luck or because buys did well.
- **Way 2: more promising, not proven.** It may only be the trend in another form. So we also compare it with getting
  in at random times on the same side. If random does as well, waiting for the pullback adds nothing.

## Questions for you (both answered yes, 17 Dec 2026)

1. **Run Way 1 as a screen?** We have a rule: don't run a test that is too weak to see the edge it is looking for. Way 1
   is caught by it. It could reliably see about +0.31R, and our best guess tops out near +0.22R. I think a screen that
   can only say STOP or GO ON is still fair, because you will be trading this by hand. But it is an exception, so it's your call.
   *My pick: yes, as a screen only.*
2. **Include Way 2?** It is a different trade from yours: smaller size, wider stop, held for weeks.
   *My pick: yes. It is the one the trend has a real chance to help.*

Step 2 and the $220 are **not** part of this approval.

---

# Part 2: the detail for the builder

## 2.1 What is reused, unchanged

- The setup: GPF-1 (`gold_pullback_fib_spec.md` §3.1–3.4): 4-hour swing k = 4, a 4-hour close beyond it, Fibonacci from the
  bottom of the move to its running top, frozen at the first 15-minute touch of 38.2%, 30 four-hour bars to get there.
- The fill: GPF-1's cell L, an order resting at 38.2%. The 5-, 15-, 30- and 60-minute entries are not re-tested: they gave the
  same result as the order (R53, R54), and the structure entry did not beat it (R55).
- The direction: GST-1's monthly side (`gold_slow_trend_study.months`), in force from 2:00 PM PT on the day it is entered.
- Loading, ATR, costs, exits and statistics: the frozen FRT-1 and GPF-1 runners, imported and not edited.

## 2.2 What is new

- **Filter:** a setup is taken only if its side equals the monthly side at the order time. An order still waiting when the side
  flips against it is cancelled. Side unknown: not taken, and counted.
- **Way 1:** GPF-1's stop, target (−0.27 less 0.02 ATR), 1:3 rule and 120-hour time exit. A side flip does not close it.
- **Way 2:** stop at A − 0.05 daily ATR (A = the bottom of the move). No target, so no 1:3 rule. Out at the close of the 480th
  archive 1-hour bar after the entry hour, or at the first 2:00 PM PT close of a month whose side differs, whichever is first.
  Twenty trading days is one month, the trend rule's own holding time. No other length is tried.
- A sell is the mirror. One position at a time, each way with its own slot (GPF-1 §3.7).
- **Costs (placeholders, no broker chosen):** spread 0.02% of price round trip. That is about $0.73 at today's price, against the $0.47
  median quote measured in Oct–Nov 2026, to leave room for slippage. It is a share of price because the question is about trading today, and a
  flat $0.50 was a far bigger share of $600 gold. Shown also at $0.50 flat (R53's figure) and 0.013%. Overnight charge as in R53.

## 2.3 Data

- Prices 2006–2013 and 2021–2026: the 4-hour, 1-hour and daily files with the approved weekend rule applied (`leg_data/`), and the
  pinned 15-minute files GPF-1 used. Setups from 3 Jul 2006 to Dec 2013, and May 2022 to 9 Sep 2026: the earlier months of the second span have no
  12-month look-back outside the sealed years.
- **Never read: 2014-01-01 to 2021-04-26.** The loaders refuse it.
- First check, before any new number: on R53's own files, with no filter, the runner must give R53's cell L exactly (350 and 275 trades, +0.013R and −0.039R).

## 2.4 Counts so far (no results; 17 Dec 2026, through `reality_run.py`, project UNCHANGED by hash)

On R53's raw files. The weekend rule will move them a little.

| | 2006–2013 | 2022–2026 | Both |
|---|---|---|---|
| Setups with the trend / against / side unknown | 391 / 304 / 38 | 222 / 197 / 97 | 613 / 501 / 135 |
| Way 1 fills, every setup (the most possible) | 302 | 171 | 473 |
| Way 1 fills, every trade held 120 hours (the least) | 145 | 81 | 226 |
| Fills when every trade is held 480 hours (Way 2's least) | 68 | 39 | 107 |
| Buys / sells, of the most possible | 236 / 66 | 141 / 30 | 377 / 96 |
| 13-week direction agrees | 207 of 302 | 132 of 171 | 339 of 473 |

Planning numbers: Way 1 about 290 (R53's order took 62% of its most possible), Way 2 about 150 (my guess between its least and 473). The
"side unknown" group in the second span is mostly the months before May 2022. The counts applied GPF-1's 1:3 rule to both ways; Way 2 drops it, which adds at most 15 fills.

## 2.5 Step 1's decision

- **Statistic:** average R after costs, both spans together, each way on its own. Upper bound: one-sided 90%, 20,000 resamples, seed 7
  (`power_check.bootstrap_upper_bound`).
- **STOP** if the upper bound is below the line: **+0.20R for Way 1, +0.25R for Way 2.** Otherwise **GO ON**. Fewer than 20 trades: TOO FEW.
- **Never SUPPORTED.** The idea came partly from R53's split of the same trades. GO ON is not evidence that the setup pays.
- **Where the lines come from:** at 1% risk, the average that gives the trend rule's kind of yearly Sharpe (return for the size of the swings),
  about 0.5: 0.21R at 25 trades a year and SD 2.1R; 0.26R at 13 a year and SD 1.85R. Rounded, and fixed now.
- Planning on those counts, Way 1 stops if its average comes in below about +0.04R, and Way 2 below about +0.06R.

**Reported beside it, never deciding:** each span; buys and sells apart; the trades against the trend; the average without the best trade; the worst
drop; exits by kind; days held; the other costs; by year. And **random entries:** for each trade, 200 entries at random 15-minute closes
in the 480 hours of trading after its fill, same side, stop and exit distances and costs, averaged. Trade minus random shows what the pullback adds to being on the trend's side.

## 2.6 Strength of the test (M40, M41)

| | Trades | Smallest average seen 8 times in 10 (one-sided 5%) |
|---|---|---|
| Way 1, SD 2.1R | 226 / 290 / 473 | +0.35R / +0.31R / +0.24R |
| Way 2, SD 1.85R | 107 / 150 / 200 | +0.44R / +0.38R / +0.33R |

- **M41, Way 1:** best estimate is R53's "with 13-week direction", a pre-registered side group: +0.063R on 324 trades, 90% upper bound +0.22R
  (normal approximation). That is below +0.31R, so **as a test of proof Way 1 is futile by our rule.** It runs only if the owner allows a stop-only screen
  (question 1). The estimate also comes from the same trades, so it is not independent.
- **M41, Way 2:** no estimate exists, so the condition does not apply.
- Step 2, if it comes: about 18 fresh years at the same pace would be near 450 Way 1 trades (+0.25R) and 230 Way 2 trades (+0.30R). Part-day trading in
  the early years would cut both. Its plan must face M41 again, and may well be refused.

## 2.7 The made-up prices behind Part 1

Trade shapes from the 473 counted fills; daily SD 0.72 × ATR; 15-minute steps with the standard correction for moves between steps; 200,000 trades a row; costs as in 2.2 with the 2.5% a
year holding charge. Push: 0.52%, 0.83% and 1.28% a month, GST-1's unsized monthly gain in 1988–2005, 1976–2005 and 1976–1987. **Control:** no push and no
spread gives −0.007R after adding back the holding charge (SE 0.005). A first version without the correction gave +0.06R there and was thrown out.

These scripts and the counts' output are in `~/intel_study_archives/gold_fib_with_trend/plan_scripts/`, outside the repo. They are planning sketches: the
counts and the simulation are rebuilt in the runner, with tests, before the freeze.

## 2.8 Build and run

1. Owner's answers written in here. Free zone only: a study, its tests and docs. No protected file, ledger or live job is touched.
2. Runner `gold_fib_with_trend_study.py` beside the other pullback studies, with modes `counts` and `full`.
3. Tests first: both ways by hand for buys and sells, the filter, a side flip while waiting and while holding, the 2:00 PM PT edge, unknown side, every exit, gaps, no look-ahead,
   the sealed-years refusal, R53 reproduced, both decision lines. Planted faults, all caught, with a clean copy passing before and after.
4. Independent review, fixes, then the freeze: spec, data and code pinned by sha256.
5. One run through `scripts/reality_run.py`. The result is logged whatever it says, with a finding number.

GTP-1 (`gold_trend_pullback_spec.md`) stays shelved. It used a 6-month trend, only very large moves and a different trigger.

## 2.9 Settled while building (before any result)

1. **The side's clock.** A month's side starts at 2:00 PM PT on its first priced weekday. An order placed at exactly that moment uses the new side.
   The sides are GST-1's own, plus December 2013, which GST-1 leaves out only because it needs a price from January 2014 to score it.
2. **Unknown side** (February and March 2007): no new orders, a waiting order is cancelled, and a Way 2 trade is closed, as if the side had changed.
3. **1:3 rule (Way 1)** uses this plan's spread, not $0.50. The other spreads re-price the same trades.
4. **Way 2 has no limit on stop distance.** GPF-1's 1.5 ATR limit was for signal entries; here the wide stop is the point.
5. **Both ways** drop a setup whose price reaches the −0.27 target before ever pulling back, as GPF-1 does.
6. **Random entries** are drawn without repeats from 15-minute closes in the 480 archive hours after the trade's fill, while the side was the trade's own. They use the trade's
   own stop and target distances in dollars, its exit rules and its costs. One that could run past the data is skipped. (First written as "the same calendar month", as R53 did. The
   review showed that is unfair: days before the fill are known to hold a rise that fell back. On made-up prices with no edge it flattered Way 2 by +0.08R. The
   new window gives −0.005R (SE 0.009) for Way 2 and +0.005R (SE 0.010) for Way 1 on fine made-up prices, where zero is right.)
7. **A trade still open when a span's data ends** is counted and left out, even if a side change is on the calendar after the last price. A trade stopped before the end is kept, as R53 did;
   that leans against the setup by at most one trade a way in each span.
8. **The weekend rule** is applied to all four timeframes of 2006–2013, each together with the daily bars, as GFH-2 did. 2021–2026 goes through the same code.
9. **Final counts, by the runner with the weekend rule** (17 Dec 2026, no results, project UNCHANGED by hash). They replace 2.4's:

   | | 2006–2013 | 2022–2026 | Both |
   |---|---|---|---|
   | Way 1, the least / the most | 150 / 314 | 81 / 169 | 231 / 483 |
   | Way 2, the least / the most | 71 / 316 | 41 / 170 | 112 / 486 |
   | Buys among the most, Way 1 | 243 | 139 | 382 (79%) |

10. **Check passed:** on GPF-1's own files with no filter and $0.50, Way 1 is its resting order trade for trade (350 trades, +0.013R; 275 trades, −0.039R).
11. **Independent review, 17 Dec 2026:** nothing Critical, 3 Important, 6 Minor, "freeze after fixes". No look-ahead found. The reviewer rewrote the trade loop from this plan and matched about
    4,400 made-up trades. Fixed: Way 2 trades open at the data's end (item 7), the random entries (item 6), what Way 1's STOP table means (Part 1), the report's wording, and 22 faults
    the tests had let through. No decision line, stop, exit, cost or date changed. The runner's hash is in the freeze commit's message.
12. **M41 at this plan's costs:** R53's +0.063R was at $0.50. The reviewer puts it near +0.09R at 0.02% of price, upper bound near +0.25R. Still below +0.31R, so 2.6 stands.
