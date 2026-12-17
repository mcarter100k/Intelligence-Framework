# GST-1: does gold's own 12-month direction pay, after costs? (rev 2)

**Status: rev 2, 17 Dec 2026. FROZEN by hash in the runner before any rule result was
computed.** Owner, 16 Dec 2026: "i will manually tarde gold. more markets later, mastter
gold now", then "yes, approved, long and short".

- **Rev 1** settled what the build needed: exact days, the months each span holds, how every
  check is computed, and the simulated chance of each verdict.
- **Rev 2** (independent review: nothing Critical, 5 Important, 6 Minor, "freeze after fixes"): bad gold
  prices are found against London's fixes; the Feb 1985 text corrected; how much the short side leans
  on interest; a fairer statement of power and of what was already known.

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
- **The short side leans on interest.** The rule is short in 210 of 358 months, and being paid the bill rate on
  those positions is worth about 2.75% of the account a year, roughly 0.28 of yearly Sharpe (the
  review's figure). That is right in theory and how futures prices work, but a retail broker may
  pay much less. The result shows a line with no interest paid to shorts. It does not decide the verdict.
- These are placeholders. No broker is chosen, and neither OANDA account can trade gold
  (checked 16 Dec 2026), so no verdict here is a licence to trade.

## 4. Data

| Span | Prices | Seen before? |
|---|---|---|
| **A: 1976–2005** (primary) | Perth Mint daily, from Jan 1975 | **Partly blind.** We never ran it, but gold's 1980 peak and long decline are common knowledge, and published papers cover 1985 on |
| **B: 2006–2013**, and **May 2022–2026** | Our OANDA gold, as in DRH-1 | Yes, many times. A light check |
| 2014 – 26 Apr 2021 | **Sealed. Not read** | The first year after it only fills the look-back |

**Months held (counted, no outcomes):** span A 358, entered 2 Feb 1976 to 1 Nov 2005 (148 long, 210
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
- Against the World Bank's monthly averages the mean gap is under 0.5% in every period. Three of 372 months
  differ by more than 2%. London's afternoon fix settles them in our favour: Dec 1980 ours 600.5, London
  594.9, World Bank 538; Jul 1983 421.2, 422.7, 403; Mar 1985 303.5, 303.9, 314.
- No month from 1975 to 2005 has fewer than 15 priced weekdays.

**Faults the data step handles, by rule and before any result:**
1. **Bad gold prices.** A price more than 3% outside the range of London's fixes that day and the London day
   before is dropped. The rule looks at one price and never at what followed. It drops 9 days: 28 Mar 1978, 19
   Sep 1979, 7 Jan 1980, 30 Aug and 9 Sep 1982, 19 and 20 Feb and 28 May 1985, 30 Apr 1986. The last is a
   decision day and changes that decision from long to short. London's fixes are read from a republisher
   (SD Bullion), not from the LBMA, and are used for nothing else.
2. **Exchange rates.** The previous day's rate is used, because New York sets its rate after Perth's day. When a
   day's own rate is over 5% from the last one, that day's is used: the Australian devaluations of 29 Nov 1976 and 8 Mar
   1983, and 19 and 21 Feb 1985, which look like a two-day rate error (fault 1 removes the two wrong prices it makes).
   A one-day rate over 3% from both neighbours, which agree within 1%, is dropped: 8 Dec 1988 only.
3. Perth's price is its own time of day, not New York's. Harmless for a monthly rule, wrong for
   anything daily.
4. The "average" column is the price used. **There is no closing price**, so this file cannot
   test close-based breakouts.
5. Timing noise in the converted years makes 1984–1991 positions about 8–9% smaller than London's prices would.

The terms are "for reference only", with no accuracy guarantee. Private research only; the file
is not put in the repo.

## 5. What is measured

- **Primary:** average monthly return after all costs, span A, as a yearly Sharpe ratio.
- **Beside it, always:** holding gold throughout with the same costs and sizing, long/cash only,
  cash, share of winning months, average win against average loss, worst drop and how long it
  lasted, each year, longs and shorts apart, and the result without the best 12 months.
- **Stretches:** each run in one direction, in months of typical risk (10% ÷ √12). This is not the R of a trade
  with a stop, so the two are not comparable.

## 6. Verdicts

| Verdict | Needs |
|---|---|
| **SUPPORTED** | All five: (1) span A average above zero after costs, one-sided p at most 5%; (2) above zero in both halves, entries to 1990 and from 1991; (3) above zero without its best 12 months; (4) beats at least 95% of copies shifted in time; (5) span B above zero |
| **REFUTED** | Otherwise, the top of the 90% range of the yearly Sharpe is below 0.2 |
| **INCONCLUSIVE** | Anything else |

- **p and range:** 10,000 resamples of span A in circular blocks of 12 neighbouring months, seed
  20261217. p is the share of resampled averages at or below zero.
- **Shifted copies:** the rule's own long and short sequence moved around the circle by every shift of more than 12
  months back or at least 12 forward, with the same sizes and costs. It asks whether the timing matters, beyond how often it is short.
- **Costs in every check:** the 1% markup and the trading cost.

- **Check 3 mostly repeats check 1.** It trims only winners, and alone fails 2–5% of runs (review).

**Chance of each verdict (simulated: 1,000 runs a row, 3,000 for 0 and 0.33; made-up gold with fat tails, a
lean lasting 14 months on average; the runner's own checks with 1,000 resamples). The review's own generator
agreed within 4 points:**

| True yearly Sharpe, after costs | SUPPORTED | INCONCLUSIVE | REFUTED | SUPPORTED if check 5 is free |
|---|---|---|---|---|
| 0 | 1.4% | 68% | 31% | 3.5% |
| 0.2 | 17% | 78% | 5% | 24% |
| 0.3 | 40% | 59% | 1% | 45% |
| **0.33, the published edge less our costs** | **45%** | 53% | 1% | 52% |
| 0.4 | 61% | 39% | 1% | 67% |
| 0.5 | 79% | 21% | 0% | 83% |

- **Check 5 may be nearly free.** Span B was seen before, and the rule is long in 111 of its 143 months.
  The last column is the honest one to keep in mind: luck passes up to 3.5% of the time.
- **The published edge** (0.12 a month, 0.42 a year) is before costs. Our markup and trading take about 0.09.
  At what is left, the test misses a real edge **more than half the time**.
- **Smallest edge it can reliably see** (80% power, all checks): a yearly Sharpe of about 0.5 (M40).
- **Is it futile (M41)?** The published estimate's one-sided 90% upper bound is about 0.42 + 1.28 ÷ √31 = 0.65
  before costs, 0.56 after. That is above 0.5, so not futile, but only just. The estimate shares the years
  1985–2005 with span A, so this is not independent support.
- **INCONCLUSIVE is the likeliest answer** even if the published edge is real. It is not a "no".

**What to expect if it works:** a yearly Sharpe of 0.4 still loses money in about one year in
three, and goes through drops that last years.

## 7. What follows

- **SUPPORTED:** the direction becomes a candidate "big picture" read for hand trading, with its
  own frozen forward log. It is not an entry signal and is not VALIDATED: one market, one rule, partly
  blind, placeholder costs, and years of high interest rates that may not return. The sealed years open only
  under a separate spec and with the owner's explicit yes.
- **REFUTED or INCONCLUSIVE:** logged with the same care; no second look-back is tried on this data.

## 8. The run

Approved, built, tested and independently reviewed. One run through `scripts/reality_run.py`. The runner
refuses any sealed date, and any change to this spec, the data, or a project file it loads. It leaves a marker
so it runs once.

## 9. Owner's decisions (16 Dec 2026)

1. **Long and short is the main test.** Long and cash is shown beside it.
