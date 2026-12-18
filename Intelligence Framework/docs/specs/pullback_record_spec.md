# GPF-6: the forward record of your with-trend pullback (plan, 17 Dec 2026)

**Status: PLAN ONLY, waiting for the owner.** Owner, 17 Dec 2026: "yes to both, write the forward record plan". Nothing is built.

**Update, 17 Dec 2026:** the owner answered (phone messages yes; buys and sells on the trend's side). This record is now built as part of GW-1, `gold_watcher_spec.md`, which keeps §2 below unchanged and replaces only the module names.
Part 1 is written to be read on its own. Part 2 is the detail for the builder.

---

# Part 1: the plain version

## What it is

From January on, the computer watches gold for your setup, taken only on the 12-month trend's side. When one appears, it writes
down the order: buy (or sell) at the 38.2% line, the stop and the target. Then the market decides what happens, and the computer writes that down too. Nobody can change a line once it is written.

It is the same rule as R64's Way 1, unchanged. Only the prices are new.

## Why it is worth doing

- **The prices can't have been seen.** They don't exist yet.
- **It is exactly what you trade:** today's gold, the full 24-hour chart, today's costs. The bought 1987–2005 test can't say that.
- **You learn the setup as it happens.** You can open the page, watch an order wait, fill, and win or lose, without money on it.
- **It costs nothing.** It needs only time.

## What a line looks like

```
GOLD PULLBACK RECORD — Thu 14 Jan 2027, 9:00 AM PT
(an example of the layout; the numbers are made up)

The trend's side this month: SHORT, so only sells.

Order waiting since 5:00 AM PT:
  Sell at $3,642.10 if gold bounces up to it.
  Stop $3,661.40 ($19.30 away). Target $3,580.55.
  Cancelled at 5:00 AM PT on Thu 21 Jan if not filled.
  With $100 at risk, that is about 5.2 ounces.

So far: 3 trades, +1.4R in total. Too few to mean anything before 20.

This is a record of a rule, not a recommendation.
```

## How fast it adds up

On past prices the rule made about 27 trades a year (INFERRED for the future: it depends on how gold moves).

| Trades | About when | What happens |
|---|---|---|
| 20 | autumn 2027 | One check, for failure only. If even a hopeful reading is below +0.15R, the rule is retired. |
| 30 | early 2028 | A look, no decision. |
| 60 | early 2029 | The decision: works, not worth it, or can't tell yet. |

## What it can and can't tell you

It is slow, and 60 trades is still a small number. On made-up trades shaped like the real ones:

| If the true average is | Retired at 20 | At 60: WORKS | NOT WORTH IT | CAN'T TELL |
|---|---|---|---|---|
| 0 (no edge) | 22 in 100 | 3 in 100 | 17 in 100 | 58 in 100 |
| +0.23R | 11 in 100 | 15 in 100 | 6 in 100 | 68 in 100 |
| +0.40R (as good as on past prices) | 6 in 100 | 33 in 100 | 2 in 100 | 59 in 100 |

**"Can't tell yet" is the most likely answer at 60, whatever the truth.** Then the record keeps going. At 120 trades (about 2031) a +0.40R
rule is shown to work about half the time. So this record alone won't settle the question quickly. It is still the only test on the chart you trade,
and with the bought years (if they come) it is the best we can do.

## What it does not do

It places no trades. It does not touch the morning briefing. It is not permission to trade real money: by our standing rule, no
real-money trade comes before risk limits are built into the code and tested, and none exist yet.

## Your decisions

1. **A phone message when an order is written?** That would let you follow along live, or practice on a demo account. But the rule isn't proven, and a message
   can feel like an instruction. Any message also needs its own tests of whether it should reach you (closed market, nothing new).
   *My pick: no message to start. The page is enough. A message can be added later as its own change.*
2. **Your way only, or Way 2 as well?** Way 2 (wide stop, held up to four weeks) would be a second record, with its own checks. It trades about half as often (about 13 a year, so 60 trades
   takes about four and a half years), and on past prices it leaned on about ten trades.
   *My pick: your way only.*

**My call, unless you say otherwise:** it starts with the trend record's first month. The first order can be written from 2:00 PM PT on Monday 4 January 2027.

---

# Part 2: the detail for the builder

## 2.1 The rule

- **Candidate id `GOLD_PULLBACK_TREND_v1`:** GPF-4's Way 1 (`gold_fib_with_trend_spec.md` §2.1–2.2 and 2.9, frozen 0f6a7e2), every number unchanged. Setup and swing from GPF-1 §3.1–3.4; the order rests
  at 38.2% for 30 four-hour bars; stop 0.05 daily ATR beyond 50%; target 0.02 ATR before −0.27; 1:3 rule at 0.02% spread; out at the close of the 120th 1-hour bar after the entry hour.
  One order or trade at a time. Frozen when the first row is written; any change is a new id and an empty ledger (AGENTS).
- **The side:** the trend record's line for the month (`trend_record.csv`), in force from that month's entry close at 2:00 PM PT. A line with a side counts, written late or not; a NO DATA month
  or a missing line means no new orders, a waiting order is cancelled, and an open trade carries on (GPF-4 2.9.2). The record never works out the side itself.
- **Costs:** mid prices, 0.02% of price round trip, the financing charge as in GPF-4. The real spread at the moment each order is written is stored beside it, for information.

## 2.2 Prices, and the live path

- Through `oanda_feed` unchanged: daily, 4-hour, 1-hour and 15-minute mid candles, by count only. 5,000 15-minute candles are about 52 trading days, enough for the 5 days of waiting and 5 of holding.
- The approved weekend rule (`study_weekend_candle_spec.md`) applied as in GPF-4.
- **The live path never imports from `studies/`.** The setup, levels, fill, exits, weekend rule and costs are copied into a new `pullback_record.py`.
  **The copy is proven the same:** fed the pinned 2006–2013 and 2022–2026 files in windows of 5,000 candles, stepping forward the way the job does, it must give GPF-4's 316 Way 1 trades
  exactly (entry, exit, R to 1e-9). It must also give the same trades as the full replay at the window's start, so the 5,000-candle window never changes a setup.
- 4-hour candles: the live 4-hour candles must match ones built from 15-minute candles on the 5:00 PM New York clock over the last 52 days, or the job builds its own (a Gate 2 check).

## 2.3 The job

- `scripts/run_pullback_record.py` (`due`, `run`, `report`) and `scripts/scheduled_pullback_record.sh`, launchd label `com.quis.intelligence.pullback-record`, every 15 minutes while gold trades. It
  sends nothing to the phone (unless decision 1 says otherwise). It checks the branch itself, like the trend record.
- Each run replays the frozen rule over the window from the last state in the ledgers, and appends only what is new.
- **Written late:** a row is stamped with the time it was written. A row written after its order time or its fill (the Mac was asleep) is marked LATE and **still counted**: the rule is mechanical
  and its code is frozen by hash, so a late row can't be bent. Both counts are always shown. *(My call. The trend record drops late months; here dropping them would only slow the record.)*
- **The window ran out** (the Mac was off for over about 40 trading days): the missing span is written as MISSED, with its dates, and never back-filled.
- **A row never changes.** If a later replay disagrees with a written row (OANDA revised a candle), the row stands, the disagreement is written to the log, and the heartbeat says so.
- **Code frozen by hash:** the job refuses to write if `pullback_record.py` differs from its pinned hash; the page and the heartbeat say why.

## 2.4 Files (append-only, gitignored, through `ledger_io`)

- `pullback_orders.csv`: one row per order. Candidate id, side, the swing and break times, A, B, daily ATR, entry, stop, target, cancel-by, order time, written at, LATE, live spread.
- `pullback_trades.csv`: one row per order's end. Order key, how it ended (cancelled, side changed, no pullback in time, left without a pullback, below 1:3, filled), fill and exit times and prices,
  how the trade ended, gross, costs, R, written at, LATE. Then, once 480 hours of trading have passed after the fill, the average R of 200 random same-side entries (GPF-4 2.9.6), in a row of its own.
- The page `logs/pullback/latest.txt`; the day's log `logs/pullback_<date>.log`.
- Both ledgers join `scripts/backup_ledgers.py`, the header check and `artifact_freshness.py`. AGENTS.md's ledger list and live entry points are updated when it merges. Its files are then proposed
  for the protected list.

## 2.5 Grading (AGENTS.md)

- One trade is one episode; trades never overlap, by the one-at-a-time rule.
- **Futility, once, at 20 trades:** one-sided 90% upper bound (`bootstrap_upper_bound`, 20,000 resamples, seed 7) below +0.15R retires it.
- **Flag at 30:** a look, no decision.
- **Decision at 60, and again at every further 60 while it says CAN'T TELL:**
  - WORKS: the one-sided 95% lower bound is above zero, both halves are above zero, and the trade minus its random entries has a one-sided 90% lower bound above zero.
  - NOT WORTH IT: the one-sided 90% upper bound is below +0.20R.
  - CAN'T TELL: anything else; the record carries on.
- WORKS is not VALIDATED. If GPF-5's bought years also run, the two are reported side by side, never pooled.
- The table in Part 1: 8,000 made-up runs a row, shaped like R64's Way 1 (winners about +4.0R, losers about −1.1R), random entries at +0.10R, normal bounds.
  Script and output: `~/intel_study_archives/gold_fresh_prices/plan_scripts/fwd_chances.py`.

## 2.6 Failure must be visible (AGENTS rules 8 and 9)

- Before the first order: the page and the heartbeat say "no setup yet since 4 Jan 2027", and show the job's last run, so "no setup" can't be confused with "not running".
- Sunday's heartbeat: the job installed and running, the last run's time, orders and trades this week, LATE and MISSED counts, any disagreement, and the code hash.
- No prices: nothing is written, the reason goes on the page and in the log, and the next slot tries again.

## 2.7 Tests (before any code)

- The copy gives GPF-4's 316 trades exactly, in 5,000-candle windows (2.2). Planted faults in the copy all caught.
- A buy and a sell by hand: order, fill, stop, target, time exit, gap through the stop, cancelled at 30 bars, a setup that runs to the target before any pullback.
- The side: a change while waiting (cancelled), while holding (kept), a NO DATA month, the 2:00 PM PT edge in winter and summer time.
- Run twice, one row. Late rows marked. A window that ran out gives MISSED. A revised candle never changes a written row. The hash check refuses a changed copy.
- The page passes the plain-English floor. The wrapper under `/bin/bash` 3.2.
- Then a real run through `scripts/reality_run.py`, from the branch, against live prices.

## 2.8 Gate 3 (PENDING LIVE CONFIRMATION)

The first scheduled run after install; the first order row; the first trade row; the first random-entry row.

## 2.9 Order of work

Owner's answers written in here; build on its own branch; independent review; the owner approves the merge and the install. It must be installed before Monday 4 January 2027, 2:00 PM PT,
or the first days are simply not recorded. No protected file is changed. It reads `oanda_feed`, `ledger_io` and `trend_record.csv` without changing them.
