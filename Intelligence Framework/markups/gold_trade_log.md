# Gold trade log: every idea, taken or passed, written before the result

**Why this file exists (owner, Fri 18 Dec 2026):**
- The owner draws fibs on every timeframe (often the 1-hour) and looks for
  entries on the lower timeframes around a fib level (23.6% and the other
  common levels, not only 38.2%) or a level in the market.
- "We have to just react to what the market gives us."
- The trigger is "a rejection candle or a break of structure on M5".
- For an entry at 23.6%, the stop goes "past 38.2%".

The tests so far (R50, R53–R55, R58/R59) only covered the 4-hour fib at
38.2%, plus fib levels in general. They never covered this way of trading
or the owner's eye for which rejection or break counts. This log is how we
find out whether it has an edge.

**Rules for this file:**
- **Write the idea down before the result is known.** Either the owner
  writes it, or the owner tells Claude in chat and Claude writes it with
  the time it was told. The commit time proves which came first.
- **Log every idea, taken or passed.** A passed idea is scored on paper
  exactly as if it had been taken. Logging only the taken trades hides the
  ones the eye got right by staying out.
- **An entry is never edited after it is committed.** A correction is a new
  dated line under it, as in `gold_forward_calls.md`.
- **Score every idea, including the bad ones.**
- **Two scores per idea:** the result in R, and whether the plan was
  followed. R means the amount risked: risking $100, a +2 R trade made $200
  and a stopped trade is −1 R.
- **No conclusions before 20 scored ideas.** Below that, one good week and
  one bad week look the same as luck (AGENTS.md rule 3). The Friday review
  (`markups/README.md` §1) can change at most one thing a week.
- **Prices** are OANDA mid in US dollars. **Times** are 12-hour PT, and a
  candle is named by when it started. **Daily range** is the markup tool's
  14-day ATR.
- **R after costs:** a $0.50 spread is taken off every trade, the same as
  the forward calls. For a buy, R = (exit − entry − 0.50) ÷ (entry − stop).
- **Real money:** AGENTS.md requires a code circuit breaker before the
  framework's first real-money trade, and none exists. Every idea says
  whether it was practice or real.

## Stop placement: past the next level

| Entry at | Stop goes past | Whose rule |
|---|---|---|
| 23.6% | 38.2% | Owner, Fri 18 Dec 2026 |
| 38.2% | 50% | The tested rule (R54, R64) |
| 50% | 61.8% | Owner, Sat 19 Dec 2026 ("past the next fib for all") |
| 61.8% | 78.6% | Owner, Sat 19 Dec 2026 ("past the next fib for all") |
| 78.6% | the start of the move (100%) | Owner, Sat 19 Dec 2026 ("past the next fib for all") |
| A market level (not a fib) | the next market level beyond it | Owner, Sat 19 Dec 2026 ("past the market level too", then "b sounds good to me") |

"Past" means 0.05 of the daily range beyond the line, the same margin as
the tested rule (about $5.90 when the daily range is $118). Confirmed by the
owner, Sat 19 Dec 2026, with the worked example of a $100 move.

**Market levels work the same way.** The stop does not go just past the
level you entered at; it goes past the next market level beyond it. Example:
a buy at an old swing high of $3,700 with last week's low at $3,660 below
it puts the stop at $3,654.10, a risk of $45.90 (0.39 of a $118 day). A stop
just past $3,700 itself ($3,694.10, risk $5.90) was turned down because a
usual 1-hour candle was about $15 on 18 Dec, so one normal wiggle could hit
it. Every idea names the next level and its price.

**The stop's size depends on the size of the move the fib is drawn on.**
On a $100 move, a 23.6% entry risks $20.50 (0.17 of a $118 day); on a $40
1-hour swing, $11.74 (0.10); on a $212.77 4-hour move, $36.96 (0.31). On a
small swing, "past the next fib" can be as tight as the 5-minute stops that
were hit by winners in R50. That is arithmetic, not a test of these
entries, and it is why every idea records the stop as a share of the daily
range.

**Why this placement:** tight stops were the problem in the tests.
- A 5-minute structure stop was hit by 63–88% of trades that would have
  won, and those trades then kept going without you (R50).
- 84–88% of 5-minute stops were closer than 0.3 of the daily range (R50).
- With the wide stop, a 5-minute signal did about as well as an order
  resting at the line (R54).

**The other two stops are recorded but not used.** Every idea also records
where the stop would have gone under the M5 swing and under the rejection
wick. After the trade, we check whether each of those would have been hit
first. That answers, from the owner's own trades, which of the three stops
works best for the owner's own way of trading.

## The fields for each idea

```
### Idea N: <day date>, <time PT> (written <time PT>, by owner / by Claude from chat)

BEFORE (written before the result)
- Account: practice / real
- Side: buy / sell. 12-month trend side: up / down / not yet set. With or against it?
- Level: fib or market level
  - Fib: drawn on <timeframe>, from <price> to <price>; level <23.6 / 38.2 / 50 / 61.8 / 78.6>% at <price>
  - Market level: what it is (old swing high, last week's low, ...) at <price>; the next market level beyond it (for the stop): what it is at <price>
- Lines stacked: <n>, counting the entry's own line and one line per other move or market level within 0.07 of the daily range ($<x>) of the entry: <each, with its price>. (Owner, Sun 20 Dec 2026: confluence is recorded on every idea so the debriefs can compare stacked zones with single lines.)
- Trigger on M5: rejection candle (shape, candle time) / break of structure (swing price broken, candle time)
- Entry: <price> at <time>
- Stop: <price>, past <level>. Distance $<x> = <x> of the daily range ($<ATR>)
- Shadow stops (not used): under the M5 swing <price>; under the rejection wick <price>
- Target: <price>, and why. Reward ÷ risk: <x>
- News due before the trade could end: <event, time> / none
- Taken or passed. If passed, why:

AFTER (scored when it ends)
- How it ended: target / stop / closed by hand / still open. Price and time
- R after the $0.50 spread:
- Furthest for: $<x> (<x> R). Furthest against: $<x> (<x> R)
- Shadow stops: M5 swing hit first? yes / no. Rejection wick hit first? yes / no
  (if yes: what the trade would have scored with that stop)
- Plan followed? yes / no. What was different:
- One line on what the chart did that the idea didn't expect:
```

---

## Ideas

(None yet. The first is logged when the owner sends one.)
