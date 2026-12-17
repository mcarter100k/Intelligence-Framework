# GST-1 result: does gold's own 12-month direction pay, after costs?

Spec sha256 `35f8932758ebe6ef926aebb66072cb29e228fae44d00731bb76e7a8c303a2315`; runner sha256 `1de99cd45b18b1f96a1972f19d449089f900b3c846ff83170e4074f903377c49`. 10,000 resamples, seed 20261217. Run 17 Dec 2026 12:15 AM PT.

## Verdict: SUPPORTED

REFUTED means a yearly Sharpe of 0.2 or more is ruled out; a smaller one is not. Costs are placeholders.

- Span A, 358 months: +5.96% a year above Treasury bills, yearly Sharpe +0.53 (90% range +0.26 to +0.80), one-sided p 0.0013

| Check | Result | Passes |
|---|---|---|
| above zero after costs (one-sided 5%) | p 0.0013 | yes |
| above zero in both halves | +7.50% a year to 1990, +4.42% after | yes |
| above zero without its best 12 months | +2.76% a year | yes |
| beats 95% of copies shifted in time | 100.0% of 334 | yes |
| span B above zero | +8.34% a year over 143 months | yes |

```
A: entered 1976-02-02, last left 2005-12-01, 358 months: long 148, short 210, not known 0; 26 stretches; size 0.12 to 1.50, median 0.67, at the cap 23
B1: entered 2006-07-03, last left 2013-12-02, 89 months: long 66, short 21, not known 2; 17 stretches; size 0.22 to 1.00, median 0.57, at the cap 0
B2: entered 2022-05-02, last left 2026-11-02, 54 months: long 45, short 9, not known 0; 7 stretches; size 0.25 to 1.19, median 0.63, at the cap 0
```

## Span A, the test: 1976-02-02 to 2005-12-01, 358 months

| | A year, above Treasury bills | Yearly Sharpe | Months up | Average up / down month | Worst drop | Longest below a high |
|---|---|---|---|---|---|---|
| **The rule, long and short** | +6.0% | +0.53 | 58% | +2.52% / -2.34% | -29% | 74 months |
| The rule, if shorts are paid no interest | +3.2% | +0.28 | 53% | +2.49% / -2.28% | -34% | 121 months |
| Long or cash | +2.7% | +0.36 | 48% | +3.02% / -1.78% | -24% | 288 months |
| Always long, same sizing | -1.7% | -0.14 | 42% | +2.75% / -2.27% | -81% | 302 months |
| Always long, one times the account | -0.5% | -0.03 | 42% | +4.55% / -3.43% | -93% | 310 months |

Markup a year, yearly Sharpe: 0.0% +0.59, 1.0% +0.53, 2.5% +0.43.
- Long months: 148, average +0.54% a month.
- Short months: 210, average +0.47% a month.
- Stretches in one direction: 26; 13 made money, average +5.8 against -1.0 for the rest (in months of typical risk); median +0.0.
- By year: 1976 +10%, 1977 +6%, 1978 +16%, 1979 +33%, 1980 +2%, 1981 +6%, 1982 +1%, 1983 +2%, 1984 +20%, 1985 +1%, 1986 +0%, 1987 +8%, 1988 +4%, 1989 +2%, 1990 +1%, 1991 +9%, 1992 +8%, 1993 -4%, 1994 -7%, 1995 +5%, 1996 +2%, 1997 +28%, 1998 +3%, 1999 -1%, 2000 -6%, 2001 -7%, 2002 +15%, 2003 +11%, 2004 +2%, 2005 +8%.

## Span B, first part: 2006-07-03 to 2013-12-02, 89 months

| | A year, above Treasury bills | Yearly Sharpe | Months up | Average up / down month | Worst drop | Longest below a high |
|---|---|---|---|---|---|---|
| **The rule, long and short** | +9.6% | +0.87 | 56% | +2.94% / -1.87% | -16% | 26 months |
| The rule, if shorts are paid no interest | +9.5% | +0.85 | 56% | +2.93% / -1.88% | -16% | 26 months |
| Long or cash | +7.9% | +0.78 | 52% | +2.92% / -1.54% | -11% | 27 months |
| Always long, same sizing | +5.8% | +0.51 | 56% | +2.61% / -2.24% | -24% | 27 months |
| Always long, one times the account | +8.8% | +0.44 | 56% | +4.64% / -4.27% | -35% | 27 months |

Markup a year, yearly Sharpe: 0.0% +0.91, 1.0% +0.87, 2.5% +0.79.
- Long months: 66, average +0.89% a month.
- Short months: 21, average +0.62% a month.
- Stretches in one direction: 17; 11 made money, average +2.7 against -0.8 for the rest (in months of typical risk); median +0.3.
- By year: 2006 +0%, 2007 +19%, 2008 -2%, 2009 +14%, 2010 +16%, 2011 +17%, 2012 -10%, 2013 +18%.

## Span B, second part: 2022-05-02 to 2026-11-02, 54 months

| | A year, above Treasury bills | Yearly Sharpe | Months up | Average up / down month | Worst drop | Longest below a high |
|---|---|---|---|---|---|---|
| **The rule, long and short** | +6.2% | +0.54 | 57% | +2.64% / -2.34% | -28% | 28 months |
| The rule, if shorts are paid no interest | +5.9% | +0.51 | 57% | +2.62% / -2.38% | -28% | 28 months |
| Long or cash | +8.4% | +0.82 | 56% | +2.77% / -1.75% | -16% | 22 months |
| Always long, same sizing | +10.4% | +0.93 | 57% | +2.94% / -1.93% | -10% | 8 months |
| Always long, one times the account | +13.1% | +0.75 | 57% | +4.43% / -3.39% | -28% | 8 months |

Markup a year, yearly Sharpe: 0.0% +0.60, 1.0% +0.54, 2.5% +0.46.
- Long months: 45, average +0.85% a month.
- Short months: 9, average -1.11% a month.
- Stretches in one direction: 7; 2 made money, average +8.0 against -1.2 for the rest (in months of typical risk); median -0.6.
- By year: 2022 -3%, 2023 -12%, 2024 +15%, 2025 +30%, 2026 -3%.
