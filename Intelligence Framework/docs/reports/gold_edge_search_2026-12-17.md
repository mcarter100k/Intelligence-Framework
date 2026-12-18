# The edge search, 17 Dec 2026: six families, 55 frozen rules, no survivor (R65)

Owner, 17 Dec 2026: "look into each and every year that we have available ... find out what's our edge ... we have the agents ... go and do it."
Six research agents, one family each, worked under one rulebook (`~/intel_study_archives/edge_search/RULES.md`, outside the repo). The sealed years
2014-01-01 to 2021-04-25 were not read: gold was loaded only through a shared loader that refuses them, shown to refuse a planted 2017 row.

## How each family worked

1. **Explore** freely on 2006-2013 (OANDA, 5-minute to daily).
2. **Freeze** at most 12 exact rules, with sha256 hashes written down before any later number existed.
3. **Confirm once**, unchanged, on 2021-04-26 to 2026-09-09 (OANDA, real quoted spreads), and on Perth Mint daily prices 1975-2005 for rules
   needing one price a day.

A rule survived only with a one-sided p below 0.05 after Holm across its family, the same sign in any second span, and at least +0.10R a trade or
a yearly Sharpe of 0.3.

## Results

| Family | Looked at in 2006-2013 | Frozen | Survived | Closest |
|---|---|---|---|---|
| A. When gold moves (hours, days, weekends, the London fixes, holidays, months) | about 250 | 10 | 0 | holidays and Sep/Nov positive in both spans, nowhere near significant |
| B. Trend at every speed (1 week to 6 months, blends, 200-day average, 55/20 breakouts, hourly) | 218 | 6 | 0 | none beat holding gold at the same risk in 2022-2026 |
| C. Overshoot and snap-back (big hours and days, streaks, 2-day RSI) | about 440 | 7 | 0 | 3-day dip on the trend's side, Perth +0.15 vol units, Holm p 0.53 |
| D. News days, real yields, positioning | 168 | 8 | 0 | fading the CPI-day move the next day, +0.24R (62 trades), Holm p 0.21 |
| E. Quiet ranges and breakouts (NR4/NR7, quiet days and weeks, Asian range, ATR stops) | about 600 | 12 | 0 | NR4 on the trend's side, +0.085R, raw p 0.10 |
| F. Entries and exits on the 12-month trend's side | about 400 | 12 | 0 | 20-day-high breakout, Perth +0.30R, Holm p 0.13 |

## What it showed

- **What looked strong in 2006-2013 faded or reversed in 2021-2026, in every family.** Examples:
  - The weekly rhythm: Friday up, the weekend up, Monday down, in every year from 2006 to 2013. It lost money in 2021-2026.
  - Hourly momentum.
  - The quiet-day breakout, which was mostly the 12-month trend's drift.
  - The dip on the trend's side.
- **Trends faster than about 9 months made nothing over 1976-2005.** Being long or out beat being long or short in every pair the trend family
  tested. Short trades on the trend's side made about 0R a trade from 1980 to 2005 (family F).
- **Fading big hourly moves lost money** in both spans. In 2021-2026 no single New York hour moved more, on average, than the spread.
- **What still stands, unchanged:**
  - R63: the 12-month trend, SUPPORTED.
  - R64: the owner's pullback on the trend's side, GO ON, not proven. On 2022-2026 with real spreads it made +0.54R, 122 trades (family F's reference, the
    same prices R64 used).

## Leads only (seen prices, not candidates)

- The CPI next-day fade (D2).
- Holding gold only 7 PM to 8:20 AM New York. In 2021-2026, +3.34 of the +6.31 average daily basis points came then and +0.10 in the New York day
  (t 1.72). It must beat simply holding gold, and only the sealed years could test it.

## Limits

- Placeholder costs in 2006-2013 and on Perth.
- Perth is one price a day at Perth's time.
- The 12-month side starts only in May 2022 in the second span.
- Most rules had 40-300 trades, so edges of about +0.15 to +0.30R could still be hidden.
- No independent code review, and no planted-fault tests. Because nothing survived, a bug could only have hidden an edge, not created one.
- Two agents read the first or last lines of permitted price files directly, outside the loader, before writing code. No sealed row was read, and no
  result used those lines.

Every rule, trade, hash and output: `~/intel_study_archives/edge_search/<family>/` (`report.md`, `hypotheses.md`, `log.txt`, `explore_log.md`).
