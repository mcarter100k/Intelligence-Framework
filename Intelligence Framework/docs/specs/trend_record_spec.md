# The monthly trend record: plan (17 Dec 2026)

**Status: APPROVED by the owner, 17 Dec 2026: "yes, approved, no phone message, log my call too".** Built the same day. Part 1 is
written to be read on its own. Part 2 is the detail for the builder; "Settled while building" at the end lists what the plan left open.

---

# Part 1: the plain version

## What it is

Once a month, the computer writes down which side of gold the trend rule is on, **before** anyone
knows how the month turns out. A month later it writes down what happened. Nobody can change a line
once it is written.

## The rule, in one example

The rule asks one question: **over the past 12 months, did gold beat leaving the money in Treasury bills?**

A Treasury bill is a short loan to the US government. It pays a small, safe return, so it is the fair
thing to beat: if gold made less than the safe choice, gold was weak.

At the end of November 2026:

| | |
|---|---|
| Gold a year earlier | $4,215.82 |
| Gold at the end of November | $3,626.75 |
| Gold's change | down 14.0% |
| Treasury bills over the same year | up about 3.8% |
| **The rule's side for December** | **short** (betting on a fall) |

If gold had beaten the bills, the rule would be **long** (betting on a rise). That is the whole rule.

## How big the position is, and why

When gold is wild, the rule holds less. When gold is calm, it holds more. The aim is for the account to
feel about the same bumps every month, so one wild month can't do most of the damage.

Gold is wild now, so the size is 0.40. On a $10,000 account, that means about $4,000 of gold, a little over
one ounce. If gold rises 1%, a short that size loses about $40.

## Why write it down before the month starts

Looking back, it is easy to find rules that "would have worked". A line written before the result can't be
bent to fit it. It is the same reason you log your own calls before you score them.

## What it can and can't tell you

**It can't prove the rule quickly.** Gold's months are noisy, and one line a month adds up slowly. If the rule's
edge is real and about as big as the history suggests:

| After | Chance the rule is ahead | Chance the record is clear proof |
|---|---|---|
| 20 months | about 7 in 10 | about 1 in 7 |
| 5 years | about 8 in 10 | about 1 in 4 |
| 10 years | about 9 in 10 | about 2 in 5 |

A useless rule is also ahead half the time, by luck. So being ahead after a few months means very little, and so does being behind.

**What it is good for:**
- It shows if the rule breaks badly.
- It shows what following a slow rule feels like, including the long dull and losing stretches, before any money is on it.
- It keeps us honest. The history says about half of the rule's runs in one direction lose.

## What you will see

One short page, updated on the first trading morning of each month:

```
GOLD'S SLOW TREND — January 2027
(an example of the layout; the numbers are made up)

This month's side: SHORT
  Gold ended December at $3,600. A year earlier it was $4,300, so it fell 16%.
  Treasury bills paid about 4% over the same year. Gold did worse, so the rule is short.
Size: 0.40 of the account. On $10,000 that is about $4,000 of gold.

Last month: not counted yet. The record starts in January.

So far: 0 months finished. Too few to mean anything before 20.

This is a record of a rule, not a recommendation. It does not say where to enter.
```

As months finish, the page adds a small scoreboard: the rule, the rule if your broker pays no interest on shorts,
and simply holding gold.

**What "interest on shorts" means:** when you bet on a fall, some markets pay you interest while you wait. In our
history test that interest was nearly half of the rule's gain in 1976–2005. Many retail brokers pay little of it, so the page always shows
both.

## When it starts

The first line is the side for **January 2027**, written the morning of Monday 4 January, at 4:00 AM PT. The rule
is short now, but November and December don't count: they were not written down beforehand.

## When we judge it

- **20 months (about September 2028):** one check only, for failure. If the results are so weak that even a hopeful reading
  falls short of the house limit, the rule is retired. A real edge has about a 1 in 7 chance of being thrown out here by
  bad luck, and a useless rule about a 1 in 4 chance of being caught.
- **30 months:** a look, no decision.
- **60 months (January 2032):** the decision: keep, retire, or carry on.

Nothing is changed in between. A changed rule is a new rule with a new, empty record.

## What it does not do

It places no trades, sends nothing to your phone, does not touch the briefing, and does not tell you where to enter. The faster way to learn is the next
project: testing **your own entries**, only in the direction of the trend. Entries come far more often than once a month.

## Your decisions (both made 17 Dec 2026: no message; yes to your own call)

1. **A phone message once a month?** Recommended: no. The page is enough, and a message can feel like an order to trade.
2. **Your own call beside the rule's?** Recommended: yes. Before you open the page, tell me your side for the month in one
   sentence and why. I log it in `markups/gold_forward_calls.md`, and we score it with the rule's. Nothing to build.

---

# Part 2: the detail, for the builder

**Candidate id:** `GOLD_TREND12_v1`. Same rule as GST-1 (R63, `docs/specs/gold_slow_trend_spec.md` §2), frozen once the first row is written.

**One source differs from the test.** GST-1 used the monthly bill return in Kenneth French's data library, which comes out
late. Live, each month's bill return is the Treasury's 4-week rate (`daily_treasury_bill_rates`, "4 WEEKS COUPON
EQUIVALENT"), the last one published before the month starts, × days in the month ÷ 365. OBSERVED 17 Dec 2026: over the 55 monthly decisions
that could be compared (Apr 2022 to Oct 2026), both sources give the same side every time; the largest monthly gap is 0.035 points.

**Timing**
- Decision: gold's last daily close of the old month (2 PM PT), against the last daily close of the same month a year earlier.
- Written: first weekday of the new month that gold trades, due from 4:00 AM PT, with 5-minute catch-up slots.
- Entry price: that day's close at 2 PM PT. Exit: the first close of the following month, which is also the next entry.
- Written after the entry close: the row is kept, marked LATE, and not counted. It is never back-filled.

**Files (both append-only, gitignored, through `ledger_io`)**
- `trend_record.csv`: id, month, written at, last close and its date, close a year before and its date, bill return, side, size, yearly
  volatility, status (OK / LATE / NO DATA), note.
- `trend_results.csv`: month, entry and exit with dates, result for the rule, for the rule with no interest on shorts, and for
  always long at the same size. Costs as GST-1 §3. Written when the month's exit close exists.
- Both join `scripts/backup_ledgers.py` and the header check.

**Code:** a new `trend_record.py`, `scripts/run_trend_record.py` (`due`, `run`, `report`) and `scripts/scheduled_trend_record.sh`, plus one launchd
job. It reads gold through `oanda_feed` unchanged, about 300 daily candles. `desks/`, the briefing and every other protected file are untouched.
It never asks for anything dated before 2025. Once live, its own files are proposed for the protected list.

**Failure is visible:** no price or no bill rate gives a NO DATA row with the reason, never a side. Sunday's heartbeat says whether this month's row
exists and is OK; before the first row is due it says "not started", not zero.

**Judging (AGENTS.md):** one month is one episode. R is the month's result ÷ one month's typical risk (10% ÷ √12 of the account); it is not the R of a
trade with a stop. Futility once at N = 20 (`bootstrap_upper_bound`, one-sided 90%, below +0.15R retires it); flag at 30; decision at 60. LATE and NO DATA months are
not counted and are always shown.

**How the chances were worked out:** normal approximation, yearly Sharpe 0.33 to 0.5 after costs, one-sided 5% for "clear proof"; the table gives rounded
middle values (20 months 11–16%, 5 years 18–30%, 10 years 27–47%).

**Tests:** the side, bill return, size and dates match the GST-1 runner on saved prices; nothing after the decision changes a row; LATE at the 2 PM PT edge, in both winter
and summer time; a holiday first weekday; a missing source; running twice writes one row; results by hand for a long, a short and a change of side; the page passes the
plain-English floor; planted faults all caught. Then a real run through `scripts/reality_run.py`.

**Gate 3:** the first scheduled row, Mon 4 Jan 2027; the first result row, Mon 1 Feb 2027.

**Order of work:** owner approves; build on `feat/trend-record`; independent review; owner approves the merge and the install.

## Settled while building (17 Dec 2026)

1. **A failure is retried all day, not written at once.** The plan said a missing price or bill rate gives a NO DATA row. Written at 4:00 AM,
   one slow reply would have cost the whole month. So until the entry close at 2:00 PM PT a failure writes nothing and is tried again every 5 minutes; the
   page says why. Only a failure after that close writes the NO DATA row.
2. **The time is read just before the line is written,** so a run that starts at 1:59 PM and finishes after 2:00 PM is LATE.
3. **Gold's own closed days.** The shared calendar (`market_basics.is_trading_day`) comes from a count of currency-pair days. OBSERVED 17 Dec 2026 in the saved
   gold candles: gold had no close on Good Friday in 2022 to 2026, nor on Mon 2 Jan 2012 and 2023, and the calendar calls those days open. (In 2006 to 2013 it did close on Good Friday.) The record adds both (`gold_trades`). Good Friday is
   March's last weekday in 2029, so this would have cost a month. The shared calendar itself is protected and unchanged.
4. **Both month-end closes must be the expected day's, the year-old one too.** If it is missing, the rule waits; it never uses the day before. A close on a later day of that month, one we
   took for shut, is used, as the study did in March 2013.
5. **Costs beside a month that does not count.** The rule is taken to have held nothing in a LATE, NO DATA or unwritten month, so the month after pays the full cost of getting in and the month before the full
   cost of getting out (0.05% of the amount traded each time).
6. **One more column.** `bill_month`, the bill return for the month ahead, is stored with the line, so the result needs only gold's prices later.
7. **A result is due from 2:05 PM PT** on the first trading day of the next month, and is tried every 5 minutes until written.
8. **Sunday's heartbeat** alarms on a LATE or NO DATA line the first Sunday after it was written only (it cannot be put right), and every Sunday on an unwritten or damaged line, a result
   more than a day overdue, or a job not installed once the first line is due.

**After the independent review (17 Dec 2026, nothing that blocked the merge):**

9. **A result uses only the first trading day's own close.** The study took the first close found in the month. Live, a hole would move the trade a day, and a stray 1 January close (gold had one in 2008 to
   2010) would date the entry before the line was written. If the close is missing the result waits. The 54 months from May 2022 still match the study.
10. **Labor Day: the line must be written before 9:00 AM PT.** Gold stops early that day, so its last price is known well before 2:00 PM. In 2021 to 2026 the last hourly candle started between 9 AM and 11 AM PT. It is
    September's first trading day in 2029, 2030 and 2031. No other early close fell on a month's first trading day in that data.
11. **A price more than 20% from the day before, or a bill rate outside 0 to 20%, is refused** as a bad figure, and the rule waits.
12. **A damaged results file cannot cost a month its line**, and a file cut off before its last line's end is repaired before a row is added (through `ledger_io`).
13. **The page** shows one decimal (so "rose 3.7%, bills paid 4.1%" does not read as a tie) and leaves the technical reason for a failure to the log and the file.
