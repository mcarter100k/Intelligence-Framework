# GST-1: does gold's own 12-month direction pay, after costs? (rev 1)

**Status: rev 1, 17 Dec 2026. Built and tested; not yet reviewed, frozen or run.** No
rule result has been computed. Owner, 16 Dec 2026: "i will manually tarde gold. more
markets later, mastter gold now", then "yes, approved, long and short".

Rev 1 settles what the build needed: exact entry and exit days, the months each span
holds, how every check is computed, and the simulated chance of each verdict.

## 1. Why

- Every gold test with a verdict so far held for minutes to about a week. None
  held for months.
- The best-supported published gold rule is a 12-month trend: Huang, Li, Wang and
  Zhou, "Time series momentum: Is it there?" (working paper, table read 16 Dec
  2026) give gold +0.55% a month, monthly Sharpe 0.12, 1985–2015, before costs.
  Their regression on gold alone is weak (t = 1.43), and it beats a simpler rule
  only at the 10% level. A fair prior is "small if real".
- DRH-1 could see only very large edges. This one uses 30 more years.

## 2. The rule (one rule, nothing searched)

- **When:** decided on the last priced weekday of a month. Entered at the next priced
  weekday, held until the first priced weekday after the following month ends, when the
  next decision takes over. No gaps and no overlaps.
- **Direction:** gold's return from the same month's last price a year earlier, minus the
  Treasury bill return compounded over those 12 months. Above zero: long. Below: short.
- **Size:** equal risk. Position = 10% a year ÷ gold's yearly volatility over the past 60
  daily changes (× √252), capped at 1.5 times the account.
- **No view:** if the price a year earlier is missing, cash. This happens twice, for the
  decisions of Jan and Feb 2007, because our gold starts on 20 Mar 2006.
- **Between months:** no change, no stop. This tests the direction, not trade
  management. A stop is a later question with its own id.

Twelve months is the published look-back. No other is tried: 24 months reportedly did
best in one paper's search of over 4,000 rules (NOT CHECKED in the paper), and a winner
picked that way proves little.

## 3. Costs

- **Holding gold:** a long pays the Treasury bill rate and a short receives it, plus a
  broker's markup of **1% a year** on the position, against you either way. Shown also
  at 0% and 2.5%.
- **Trading:** 0.05% of the amount traded at each change, counted from one month's position to
  the next. Profit or loss changing the position's size inside a month is ignored.
- These are placeholders. No broker is chosen, and neither OANDA account can trade gold
  (checked 16 Dec 2026), so no verdict here is a licence to trade.

## 4. Data

| Span | Prices | Seen before? |
|---|---|---|
| **A: 1976–2005** (primary) | Perth Mint daily, from Jan 1975 | Not by us. Published papers cover 1985 on |
| **B: 2006–2013**, and **May 2022–2026** | Our OANDA gold, as in DRH-1 | Yes, many times. A light check |
| 2014 – 26 Apr 2021 | **Sealed. Not read** | The first year after it only fills the look-back |

**Months held (counted, no outcomes):** span A 358, entered 2 Feb 1976 to 1 Nov 2005 (149 long, 209
short, 26 stretches). Span B 89, entered 3 Jul 2006 to 1 Nov 2013 (66 long, 21 short, 2 no view), and
54, entered 2 May 2022 to 1 Oct 2026 (45 long, 9 short). It ends there because bill returns are published to
Oct 2026.

Bills: the one-month Treasury bill return in Kenneth French's data library. Built by
`studies/getting_data/gold_slow_trend_data.py` into `~/intel_study_archives/gold_slow_trend/`; hashes are pinned at the freeze. The Perth Mint
file runs to 2015; rows after 2005 were dropped during the download, never saved or shown.

**Checked so far (prices and faults only, no returns by direction):**
- Jan 1975 to mid-1991 is in Australian dollars, one price a day. It is converted with the
  Federal Reserve Board's daily rates. On 3,693 days from 1991 to 2005 that have both
  currencies, the conversion is off by 0.18% (median), 0.72% (95th percentile), 3.1% at worst.
- Against the World Bank's monthly averages the mean gap is under 0.5% in every period. Three
  of 372 months differ by more than 2%: Dec 1980 (11.6%), Jul 1983 (4.5%), Mar 1985 (3.3%). In Dec 1980
  our lowest daily price is about $554 and the World Bank's average is $538, so the two
  cannot both be right. Cause not settled.
- No month from 1975 to 2005 has fewer than 15 priced weekdays.

**Faults the data step must handle, by rule and before any result:**
1. Australian devaluations (29 Nov 1976, 8 Mar 1983): the previous day's rate makes a false
   one-day jump of 11–20%. Use the same day's rate when it differs from the previous one by over 5%.
2. One-day exchange-rate errors (8 Dec 1988: 0.8275 between 0.8640 and 0.8677): drop a rate
   over 3% away from both neighbours when the neighbours agree within 1%.
   This also fires on 19 and 21 Feb 1985, when the currency was falling fast. Neither is a day the rule trades or decides on.
3. Perth's price is its own time of day, not New York's. Harmless for a monthly rule, wrong for
   anything daily.
4. The "average" column is the price used. **There is no closing price**, so this file cannot
   test close-based breakouts.

The terms are "for reference only", with no accuracy guarantee. Private research only; the file
is not put in the repo.

## 5. What is measured

- **Primary:** average monthly return after all costs, span A, as a yearly Sharpe ratio.
- **Beside it, always:** holding gold throughout with the same costs and sizing, long/cash only,
  cash, share of winning months, average win against average loss, worst drop and how long it
  lasted, each year, longs and shorts apart, and the result without the best 12 months.
- **In trades:** each stretch in one direction, as a multiple of the risk taken, so it can be
  compared with a hand-placed trade.

## 6. Verdicts

| Verdict | Needs |
|---|---|
| **SUPPORTED** | All five: (1) span A average above zero after costs, one-sided p at most 5%; (2) above zero in both halves, entries to 1990 and from 1991; (3) above zero without its best 12 months; (4) beats at least 95% of copies shifted in time; (5) span B above zero |
| **REFUTED** | Otherwise, the top of the 90% range of the yearly Sharpe is below 0.2 |
| **INCONCLUSIVE** | Anything else |

- **p and range:** 10,000 resamples of span A in circular blocks of 12 neighbouring months, seed
  20261217. p is the share of resampled averages at or below zero.
- **Shifted copies:** the rule's own long and short sequence moved around the circle by every shift of 12
  months or more, with the same sizes and costs. It asks whether the timing matters, beyond how often it is short.
- **Costs in every check:** the 1% markup and the trading cost.

**Chance of each verdict (simulated, 1,000 runs each, made-up gold with fat tails, a lean lasting 14 months
on average, the runner's own checks with 1,000 resamples):**

| True yearly Sharpe, after costs | SUPPORTED | INCONCLUSIVE | REFUTED | Check 1 alone |
|---|---|---|---|---|
| 0 | 2% | 68% | 30% | 7% |
| 0.2 | 17% | 77% | 6% | 29% |
| 0.3 | 39% | 59% | 2% | 51% |
| 0.4 | 57% | 42% | 0% | 68% |
| 0.5 | 80% | 20% | 0% | 86% |

So a pass is rarely luck, a typical trend edge is missed about four times in ten, and INCONCLUSIVE
is the likeliest answer if the edge is small or absent.

**What to expect if it works:** a yearly Sharpe of 0.4 still loses money in about one year in
three, and goes through drops that last years.

## 7. What follows

- **SUPPORTED:** the direction becomes a candidate "big picture" read for hand trading, with its
  own frozen forward log. It is not an entry signal and is not VALIDATED. The sealed years open only
  under a separate spec and with the owner's explicit yes.
- **REFUTED or INCONCLUSIVE:** logged with the same care; no second look-back is tried on this data.

## 8. Before it runs

1. Done: approved by the owner, built, tested.
2. Independent review, then the freeze by hash, then one run through `scripts/reality_run.py`. The runner
   refuses any sealed date and any changed file, and leaves a marker so it runs once.

## 9. Owner's decisions (16 Dec 2026)

1. **Long and short is the main test.** Long and cash is shown beside it.
