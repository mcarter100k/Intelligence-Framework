# GPF-5: testing your with-trend pullback on prices we have never used (plan, 17 Dec 2026)

**Status: CLOSED by the owner, 17 Dec 2026, before anything was bought, sent or run:** "we can easily use what we have, OANADA", then "cut all the unnecessary things like this sending email".
Earlier the same day the free steps 1a and 1b had been approved ("yes to both, write the forward record plan"); they are withdrawn with it. No data is bought. The work moved to a
search of every open year of our own data (2014-2021 stays shut, kept as the exam for whatever survives).
The forward record is planned in `pullback_record_spec.md`. Part 1 is written to be read on its own.
Part 2 is the detail for the builder.

---

# Part 1: the plain version

## Why we need fresh prices

Your pullback, taken only on the 12-month trend's side, made +0.41R a trade on 316 past trades (R is what you risk: if you
risk $100, +0.41R is $41). That is the best result your setup has had. But we had looked at those prices many
times before, and gold mostly rose in them. The fair test is prices that played no part in finding the idea.

The only ones I found for sale that are old enough: 1-minute gold futures from September 1987, sold by PortaraCQG for $220. Our own prices
start in 2006, so that adds about 18 years. The years 2014 to 2021 stay shut, as you ruled.

## Two things I have to correct

**1. I told you about 450 trades. It is probably about half that.** In those years gold futures mostly traded during the
New York trading floor's day, about 8:20 AM to 1:30 PM New York time (5:20 to 10:30 AM PT). A chart with only those hours shows fewer
pullbacks. I counted on our own prices, without looking at any results: about 12 a year instead of 27. Over 18 years, that is **about 225 trades**.

**2. Those years are not completely fresh.** We used daily prices from 1976 to 2005 to test the 12-month trend, so we
already know the trend's *side* did well then. What nobody here has seen is how your *pullback entry* did. So the test
must show the pullback beats getting in at random times on the same side. If it doesn't, we only learned about the trend again.

## It would be a hard test, and that is good

Gold fell or went sideways for much of 1987 to 2005. The trend rule was short in 143 of 218 months. So most of the trades would be
**sells**, and sells are the weak part: +0.08R on past prices, against +0.52R for buys. If your setup
only works when gold is rising, this is where it would show.

## What $220 would probably buy

Three answers are possible: **WORKS** (clearly above zero, and better than random entries), **NOT WORTH IT** (too small to bother
with), or **CAN'T TELL**. With about 225 trades:

| If the true average is | WORKS | NOT WORTH IT | CAN'T TELL |
|---|---|---|---|
| 0 (no edge) | 2 in 100 | 55 in 100 | 43 in 100 |
| +0.10R | 9 in 100 | 28 in 100 | 63 in 100 |
| +0.23R (my best guess, mostly sells) | 32 in 100 | 8 in 100 | **60 in 100** |
| +0.40R (as good as on past prices) | 72 in 100 | 1 in 100 | 27 in 100 |

So at my best guess, **the likeliest answer is "can't tell"**, and the price is not refundable. That is why I would not buy it yet.

## The plan: free checks first

**Step 1a: ask the seller (free).** Which hours does the file cover in each year? Which time zone? Can we see a small sample
from the early years? The email is written out in 2.8. You would send it, because it is your name and your purchase.

**Step 1b: a check on our own prices (free).** We cut our own charts down to the floor's hours and run your setup once.

- If it makes **+0.20R or more**, the short-day chart still shows your setup, and buying the old years makes sense.
- If it makes **less**, the old years can't answer the question, and we don't buy.

This check is rough. A setup that still makes +0.40R passes about 84 times in 100. A worthless one passes about 14 times in 100.

**Step 2: buy and test, only with your separate yes.** Drop 2014 to 2021 unread, check the file against prices we
trust, then run the test once and log the answer, whatever it is.

## The other way to get fresh prices: wait for them

Every new setup from today on is fresh. A **forward record** would write down each with-trend pullback before its result is known, the way the
monthly trend record will.

| | Buying 1987–2005 | Forward record |
|---|---|---|
| Cost | $220 | free |
| Trades | about 225 | about 27 a year |
| Time to an answer | days | over 2 years for 60 trades |
| Same chart as you trade? | no, part of the day only | **yes, exactly** |
| Same market as you trade? | no, $250 to $500 gold | **yes** |

Sixty trades can't prove much either: if the true average is +0.40R, 60 trades show it clearly about 1 time in 3. But the record
costs nothing, it teaches you the setup as it happens, and the only thing it needs is time. Each month we wait is a month lost.

## What I recommend

1. Do steps 1a and 1b now. Both are free.
2. Decide on the $220 after we see both answers.
3. Plan the forward record next, whatever happens with the $220.

---

# Part 2: the detail for the builder

## 2.1 What is fixed already

- **The rule is GPF-4's Way 1, unchanged** (`gold_fib_with_trend_spec.md`, frozen 0f6a7e2): setup, order at 38.2%, stop, target, 1:3 rule, 0.02% spread,
  side from GST-1. Its runner is imported, never edited. No other version is tried, and no setting is tuned.
- **Way 2 is described only.** It leaned on about ten trades and did not clearly beat random entries (R64).
- **Trades against the trend** are reported, never deciding.
- **Never read: 2014-01-01 to 2021-04-26**, in any file, sample or check.

## 2.2 The floor-hours chart (steps 1b and 2)

- Only bars inside the floor's hours, weekdays, New York time. Default 8:20 AM to 1:30 PM; on 15-minute bars the first is 8:15. **Frozen after the
  seller answers and before step 1b runs**: one set of hours, the shortest the file holds in every year. If overnight
  trading appears in later years, it is cut, so the chart means the same thing throughout.
- 1-hour, 4-hour and daily bars are rebuilt from these, on the same 5:00 PM New York 4-hour clock as today's charts. That gives 3 four-hour bars a day, two of them short.
  It is a distortion, and step 1b is there to measure it.
- Five trading days to fill and five to hold, as on the full chart: 30 and 120 bars there, 15 four-hour bars and 30 one-hour bars here.

Counts on our own prices (17 Dec 2026, through `reality_run.py`, exit 0, project UNCHANGED by hash, no results computed):

| Way 1 fills, least / most | 2006–2013 | 2022–2026 | A year |
|---|---|---|---|
| All hours | 150 / 314 | 81 / 169 | 19.6 / 40.9 (the real run: 26.8) |
| 8:15 AM to 2:30 PM | 84 / 121 | 45 / 61 | 10.9 / 15.4 |
| 8:15 AM to 1:30 PM | 77 / 118 | 45 / 62 | 10.3 / 15.3 |

The real run landed about a third of the way from least to most. The same here gives 12 a year, about 220 from October 1987 to December 2005 (least 187, most 279). INFERRED: the
old years may behave differently.

## 2.3 Step 1b: the translation check

- Data: the same pinned files as GPF-4. New runner, modes `counts` and `full`, tests and planted faults first, independent review, freeze, one run through `reality_run.py`.
- **PASS if Way 1's average on the floor-hours chart, both spans together, is +0.20R or more** (GPF-4's worth-having line). Otherwise **FAIL: don't buy.** Fewer than 100 trades: FAIL.
- It is a point estimate on seen prices. It can veto a purchase. It is not evidence that the setup works, and it never gets that label.
- Reported beside it: buys and sells, each span, trades against the trend, minus random same-side entries, how many floor trades match an all-hours trade on the same day.

## 2.4 Step 2: the purchase, the import, the checks

**What to buy.** Individual contracts, not a ready-made continuous series. A series adjusted back from today carries the roll gaps of 2014–2021 in every older price, which is a
trace of the shut years. We join the contracts ourselves, inside 1987–2005 only. A trade stays in the contract it was entered in.

**Import.** The seller says the history can't be split by date. The importer reads each line's date first and drops 2014-01-01 to 2021-04-26 before any price is parsed. It reports
only how many lines it dropped. The file as delivered is kept outside the repo, and only the importer may open it. The licence (read 17 Dec 2026) allows research and bars passing the data on, so no price from the file is committed.

**The file must pass all of these before any result is computed. One failure stops the study:**

| Check | Pass |
|---|---|
| Time zone: first floor bar of the day, New York time, summer and winter, each year | the known opening time, both seasons |
| 2006–2013 against our own prices, 15-minute changes inside floor hours | correlation 0.95 or more, highest with no time shift |
| 1987–2005 against the Perth Mint's daily prices, weekly changes | correlation 0.90 or more |
| Missing weekdays, holidays aside | 2% or fewer in every year |
| Days with fewer than half the usual 15-minute bars | 5% or fewer in every year |

**Known weak spots.** The seller says there is no real intraday volume before 3 January 2000. Futures moved in $0.10 steps, so in the quiet 1990s a stop could be only a few steps wide.
The counts mode reports how many trades risk under five steps, before any result.

**Costs.** 0.02% of price round trip, as in GPF-4, on the price at the time and not a joined one. Futures prices already contain the interest a spot
buyer pays, so a buy is charged the 1% a year markup only, and a sell is charged bills plus the markup, which matches GPF-4's "sells receive nothing". Half of Way 1's trades last under a day, so this is small.

## 2.5 Step 2's decision

Trades entered October 1987 to December 2005, floor-hours chart, Way 1, one run.

- **SUPPORTED ("WORKS")** needs all three:
  1. the one-sided 95% lower bound of the average is above zero;
  2. the average is above zero in both halves, 1987–1996 and 1997–2005;
  3. each trade minus the average of 200 random same-side entries after its fill (GPF-4 2.9.6): one-sided 90% lower bound above zero.
- **NOT WORTH IT:** the one-sided 90% upper bound is below +0.20R.
- **CAN'T TELL:** anything else. Fewer than 100 trades: CAN'T TELL.
- 20,000 resamples, seed 7. Also shown: ranges with whole runs on one side of the trend resampled together (19 runs), which may be wider.

**What each answer leads to.** SUPPORTED is not VALIDATED: it is one test on a different chart. It would make the setup the first entry rule here to pass, worth trading small while the forward
record runs. NOT WORTH IT: the setup is dropped. CAN'T TELL: nothing changes, and the forward record is the only way left.

## 2.6 Strength of the test (M40, M41)

| Trades | Smallest true average that clears condition 1 eight times in 10 (SD 2.35R) |
|---|---|
| 60 | +0.75R |
| 190 | +0.42R |
| 225 | +0.39R |
| 280 | +0.35R |

- **M41 on R64's own result:** upper bound +0.575R, above +0.39R. Not futile.
- **M41 on the side mix these years would have:** buys +0.515R and sells +0.076R, weighted 34 / 66 by month, give +0.23R with an upper bound near +0.44R (normal approximation). Barely above +0.39R, and at 190 trades barely
  above +0.42R. **It passes by a little, not comfortably.** If the counts mode or step 1b lowers either number, M41 is worked out again before the freeze, and the study may be shelved.
- Part 1's table: 8,000 made-up runs a row, winners about +4.0R, losers about −1.1R, random entries at +0.10R as measured in R64, 2.5's rules with normal bounds. The bootstrap may differ by a few points.

## 2.7 The forward record (its own plan, not part of this approval)

GPF-4's Way 1 on live all-hours charts, as a new frozen candidate with its own append-only ledger. The standing checkpoints apply: futility once at 20 trades, flag at 30, decision
at 60. At 27 a year that is about 9 months, 13 months and a bit over 2 years. If the setup truly makes +0.40R, the check at 20 would still retire it about 7 times in 100, and at 60 trades
conditions 1 and 2 together pass about 33 times in 100. Whether it should also send a phone message is the owner's choice in that plan (AGENTS rule 12).

## 2.8 The email to the seller (for the owner to send)

> Subject: Questions before buying Gold (Combined) GCA 1-minute data
>
> Hello,
>
> I'm a private trader and would like to buy the GCA 1-minute history for my own research. Before I order, could you tell me:
>
> 1. Which hours of the day does the 1-minute file cover in each period from 1987 to 2006? When does overnight electronic trading first appear in it?
> 2. Are the times in New York or Chicago time, and do they follow daylight saving? Your pages mention both.
> 3. Are there known gaps, or days with few bars, between 1987 and 2000?
> 4. Can I get individual, unadjusted contracts at the same price?
> 5. Could you send a small free sample: one week each from 1988, 1996 and 2003?
> 6. Can the delivery leave out 2014 to 2021? I need those years kept out of my research.
>
> Thank you.

## 2.9 Where the facts came from

- Price, start date, terms: [PortaraCQG gold page](https://portaracqg.com/futures/int/gca) and its [1-minute data page](https://portaracqg.com/?p=3568), read 17 Dec 2026. $220 was shown as a reduced price (usually $330) and may change. The two pages disagree on the
  time zone, and neither states the hours by period.
- Floor hours: from a web search, not from an exchange document. A 2:30 PM close in earlier years and the year overnight trading began are **not confirmed**. Hence question 1.
- Evening trading after the floor closed: a [CFTC filing](https://www.cftc.gov/sites/default/files/idc/groups/public/@lropinionsandadjudicaryorders/documents/legalpleading/ogcmagdy51710.pdf.pdf) describes gold trading from 2:00 PM on the exchange's electronic system. It does not say when that began.
- The trend's months, and its record in 1976–2005: R63. The pullback's numbers: R64.
- Planning scripts and their output: `~/intel_study_archives/gold_fresh_prices/plan_scripts/`, outside the repo.

## 2.10 Order of work

1. Owner's answer. The owner sends the email. The seller's answer is written in here.
2. Hours frozen. Step 1b built, reviewed, frozen, run once, logged with a finding number.
3. If it passes: the owner's separate yes to the $220. If not: this plan is closed.
4. Import and file checks; counts; M40 and M41 again; review; freeze; one run; logged whatever it says.

Free zone only: studies, tests and docs. No protected file, ledger or live job is touched.
