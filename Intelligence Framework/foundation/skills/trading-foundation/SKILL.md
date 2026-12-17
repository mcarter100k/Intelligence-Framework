---
name: trading-foundation
description: For gold/OANDA trading work only (XAU_USD), not the sports-edge Kalshi system (use daily-slip and pick-analysis there). A solo trader's proven research discipline and gold knowledge base, distilled from the Intelligence Framework (gold on OANDA). It covers honest evidence rules (non-overlapping N, INFORMED PRIOR vs VALIDATED, pre-registration, statistical power, costs and financing), 17 already-tested gold hypotheses (one SUPPORTED, none VALIDATED: don't re-test them), a one-page gold playbook, exact risk and trade-management rules, a top-down chart-reading method (structure, Fibonacci, zones; untested), and a catalogue of silent failures to avoid. Use this skill whenever the user evaluates a trade idea, setup, indicator or strategy; asks "does this work" or "is this an edge"; designs a backtest, study or forward test; reads a win rate or sample size; grades or journals trades or forward calls; sizes a position or sets stops and targets; marks up a chart or asks where to draw a Fibonacci or a level; asks how gold moves; or changes code that produces or grades trading evidence, even if they don't mention the framework by name.
---

# Trading Foundation

This skill holds what survived a hard audit of a solo trader's framework,
now focused on gold (XAU_USD on OANDA).
Two things survived: the **method** (how to know whether something works
without fooling yourself) and the **knowledge** (what has already been
tested, and what the data and the market are actually like). Everything
here was paid for, often with months of silently broken evidence, so use
it before spending effort again.

The trader's goal is to keep growing. That means turning ideas into honest
evidence quickly, and grading their own decisions, not only a model's.
Measure your help against that: is the user now closer to a real answer,
or holding a more confident-sounding guess?

## How to advise on the owner's work (applies everywhere)

When reviewing, critiquing or suggesting changes to anything the owner made
(code, configs, charts, docs, picks, plans):

1. **Ask what it's for before saying remove or change it.** If the purpose
   isn't clear from context, ask. Don't assume.
2. **Check the rule fits before citing it.** Every rule has a scope (near
   price, live path only, one instrument only, N ≥ 20...). Say why this case is
   inside that scope. If it isn't, the rule doesn't apply.
3. **Label every recommendation:**
   - **Required:** breaks a stated rule or evidence (cite it)
   - **Untested:** reasonable, but nobody has checked it
   - **Preference:** my judgement; the owner can ignore it
4. **When the owner pushes back, re-check the premise; don't defend it.** If
   the reason doesn't hold, say so plainly in the first line and give
   corrected advice.

## Reference files (read the one the task needs)

| File | Read when |
|---|---|
| `references/research_findings.md` | **Any new idea, before testing it.** 18 prior gold tests with honest N (R45, R47, R48: how gold's breaks hold, how far it moves, how deep pullbacks go; descriptive. R49: the 4–7 AM PT move, REFUTED both ways. R50: no 30/15/5-minute entry beat the 4-hour entry. R51: candlestick patterns on gold, mostly penny-driven or near zero; labelling declined. R52: the owner's gold break-and-retest with Fibonacci −0.27 targets, INCONCLUSIVE, no better than random same-direction entries. R53: the owner's pullback into 38.2% with a 15-minute entry, INCONCLUSIVE; the 15-minute signal added nothing over a resting order on the same setups. R54: the same on the 5-minute, 30-minute and 1-hour charts; no entry signal beat the resting order, 5-minute A REFUTED as an improvement. R55: the owner's 5- or 30-minute structure entry with a structure stop did not beat the resting order; REFUTED as pre-registered, but that paired comparison was biased against it, and across all setups the two were about even. R56: round numbers on gold, no barrier, bounces at the same rate as arbitrary prices. R57: gold around US releases, 5-minute ranges elevated to about +35 min after 8:30 AM ET data and from −5 to at least +175 min around the Fed, spread 2.7–4× just before, no direction carry-on; descriptive. R58/R59: Fibonacci levels on gold, weekly to 5-minute, hold no more often than the prices next to them. R61 (replacing R60): gold's 4-hour breaks hold no more often with the dollar or the 13-week trend behind them, once direction and size are allowed for; breakouts lean modestly toward release bars, and breaks after a quiet range held more (a hindsight lead). R62: the live desk rules for real rates, the dollar, positioning and the chart, all REFUTED as next-morning direction; the dollar and real rates move with gold the same day, not ahead of it. R63: gold's own 12-month direction, traded monthly, SUPPORTED on 1976–2005, Sharpe 0.53, or 0.28 if shorts are paid no interest; not VALIDATED. R64: the owner's 38.2% pullback taken only on that 12-month side, +0.41R a trade with it and −0.25R against it on prices already seen; a screen's GO ON, not proven) |
| `references/methodology.md` | Designing any study or backtest, judging any result, writing a verdict. 43 principles, each with the incident that produced it |
| `references/risk_and_execution.md` | Sizing, stops, targets, daily limits, in-trade management |
| `references/market_data_facts.md` | Touching OANDA data, bar times, sessions and DST, price scale, gold spreads, data feeds |
| `references/incident_catalogue.md` | Changing code that writes, grades or displays evidence, or runs unattended |
| `references/gold_playbook.md` | **Any gold (XAU/USD) question:** how far and when gold moves, levels, breaks vs fakeouts, pullback vs reversal, entries and stops, candles, news, what is closed and what is open. One page, every line labelled TESTED / DESCRIPTIVE / HINDSIGHT / UNTESTED with its finding |
| `references/chart_reading_method.md` | Marking up a chart: top-down order, swings, when and how to draw a Fibonacci, how deep gold's pullbacks go (R48), zones. A method, not a tested edge: each rule is tagged UNTESTED or with its finding |

## Tools

- `scripts/power_check.py`: can this N tell an edge from zero? Gives power
  at N, the N required, the smallest detectable edge, the false-pass rate,
  and a bootstrap lower bound on observed R values. Run it before agreeing
  to any sample-size gate, and on any set of observed R values. Standard
  library only.
- `scripts/episodes.py`: counts independent (non-overlapping) episodes on the
  instrument's own bar index, graded rows only.

## Working modes

### 1. "Is this idea / setup / indicator any good?"

1. **Check `research_findings.md` first.** If the idea, or a close cousin,
   was already tested, say so with its N and result. Re-testing a refuted
   premise without a genuinely new angle wastes the one scarce resource,
   independent observations.
2. State the idea as a **testable thesis**: entry rule, stop, exit or
   horizon, instruments and timeframe. "Buy strength" is not testable.
   "Enter on a new 12-bar H4 high when ADX ≥ 30 and rising; stop 1.5 ATR;
   exit at 30 bars" is.
3. Ask whether there is an a-priori reason for an edge (carry, documented
   1–12-month time-series momentum, a structural flow), or whether it was
   drawn from a few memorable charts. This framework's early candidates
   came from 3–4 hand-circled moves, and none showed an edge even
   in-sample. Say which case applies.
4. Give it a **status label**: REFUTED / INCONCLUSIVE / INFORMED PRIOR /
   VALIDATED / UNINFORMATIVE. Nothing is VALIDATED without honest,
   non-overlapping N that clears a pre-registered, adequately powered test.
   UNINFORMATIVE means correctly measured but within 2 SE of what chance alone
   produces (for example a random walk's arcsine baseline for "the high is
   already in by hour H"), so it supports no inference.
5. Propose the **fastest honest test** (mode 2). Usually that is a
   pre-registered historical run on OANDA data plus micro-size forward
   trades, not years of waiting on a forward ledger.

### 2. Designing a study, backtest or forward test

Pre-register the following before looking at results (details in
`methodology.md`):

- **Spec frozen:** exact rules, a candidate id, and the data span. Any later
  change means a new id and a fresh ledger.
- **Data partition:** keep study data separate from the one-shot exam
  data. Data already looked at is "learning only, never proof".
- **The sealed exam (2014–2021) is irreversible. Never propose spending it
  unless:**
  - the candidate is SUPPORTED on study data; AND
  - the spec states, before opening, the expected N and the minimum
    detectable edge at that N.
  - At swing frequency, +0.15R needs about 396 episodes, which the exam
    cannot supply.
  - Rule M40 in `methodology.md` (the data map §11.6).
- **Episodes, not rows:** set the horizon in bars on the real bar index. A
  30-bar H4 horizon is about 168 clock hours, not 120. Count graded
  episodes only.
- **Costs:** spread appropriate to the period, **plus financing/swap**
  (financing can reach ≈0.1R per 5-day hold, the same size as the edges
  being hunted; gold spreads are in `market_data_facts.md` §2g).
  Grade on the stop: a stopped trade is −1R, whatever happened later.
- **Power:** run `scripts/power_check.py`. With SD ≈ 1.2R, a 0.15R edge needs
  about 400 independent episodes for 80% power. The framework's old N=60 /
  0.15R gate had 16–36% power and let zero-edge strategies pass 17–28% of the
  time. If the required N is unreachable, say so plainly and suggest more
  instruments, more history, or a larger-effect hypothesis.
  An N=30 review flag is an attention trigger, not a validity verdict; per
  M10, validity requires the pre-registered lower-confidence-bound test at
  the N that power demands.
- **Success criteria as numbers:** a lower confidence bound on avg R above 0,
  median R beside avg R, avg R after removing the best episode, max drawdown
  in R, and a correction when testing several cells.
- **Feed validated** before any statistic. Two feeds of "the same" market
  disagree by pips.

### 3. Reading a result someone shows you

Ask, in this order:

1. Is N independent episodes or raw rows?
2. Is it in-sample? Did this same data choose the parameters?
3. Are costs and swap included?
4. What are the median R and the avg R without the best trade?
5. Did the result come from a path proven able to be non-zero? "A zero from
   an unverified path is not data."

Then state the status label and what would move it.

### 4. Grading trades and reviewing the trader

The owner's practice log is `markups/` (weekly markups and
`markups/gold_forward_calls.md`: calls written before the move, scored
after). Key points:

- Log **every idea**, taken or passed, and score passed ideas on paper too.
- Keep two scores per trade: outcome (R) and process (followed the plan).
- In the weekly review, allow one lesson and at most one rule change,
  decided before the next week begins.
- Below 20 trades, make no claims about edge. Process metrics are meaningful
  sooner.

### 5. Sizing, stops, targets and management

Use the exact rules in `risk_and_execution.md`:

- **Risk per trade by grade:** A+ 1.5%, A 1.0%, B+ 0.5%, B 0.25%, C = no
  trade.
- **Daily limits:** stop at 2R or 2%. Maximum 2 trades per session.
- **Stops:** between 0.3 and 1.5 daily ATR.
- **Reward:** ≥1.5R after spread.
- **Management:** at +1R move to breakeven and close 50%; from +1.5R trail
  0.5R behind price.

Note that these are INFORMED PRIORS that no real trade has exercised yet.
They are also UNENFORCED: no code in the repo applies them
(`risk_and_execution.md`), so nothing caps risk, daily loss or open
positions today. Never describe a limit as active. Gold is not tradeable on
the OANDA account yet (team ruling J5).
Where a tool contradicts them, flag it rather than pick one silently.

### 6. Changing code that produces, grades or displays evidence

Read `incident_catalogue.md` first. The recurring failure is **silent**: an
error that renders as "no setup", a writer that is never called, or a test
that passes for the wrong reason. The controls that work:

- **Neutralize every side effect** on a verification run. Tests redirect
  every ledger; they never write the real ones.
- **Test the wires, not just the components.** Check that the live entry
  point actually calls the writer.
- **Make errors distinguishable from quiet markets.** Use loud markers, keep
  health counters per job, and treat a crash as a failure.
- **Evidence ledgers are append-only.** Fix mistakes with exclusions and
  dated corrections, never by editing rows.
- **Run shell wrappers under the interpreter the scheduler actually uses.**
  launchd runs `/bin/bash` 3.2.
- **Get the price and scale right.** Use the real price at signal time,
  not the last closed bar. For gold, size distances in daily ATR or percent
  of price, never fixed dollars.
- **Fix the class of bug with a test,** not with another standing rule.

### 7. Marking up a chart

Use `chart_reading_method.md`. Read top-down (weekly, daily, 4-hour, hourly),
give each timeframe its direction, last break and the level where that read
fails, then build zones where several reasons overlap. Get exact swing
prices from OANDA candles, not a screenshot. Say plainly which parts are
tested (levels give location, not timing; most gold first pullbacks reach
38.2%; fib lines hold no better than the prices beside them; buying the touch
shows no edge) and which are judgement.

## Output shape for an idea or result evaluation

```
VERDICT: <status label> — <one line>
PRIOR WORK: <matching finding(s) from research_findings, or "none found">
THESIS: <testable rule set>
EVIDENCE: N=<independent> | avg R <x> | median R <y> | w/o best <z> | costs <incl/excl>
POWER: <what N is needed for the claimed edge; is it reachable?>
FASTEST HONEST TEST: <concrete next step>
RISKS / TRAPS: <which incidents or principles apply>
```

Keep it plain-English where the trader reads it. Internal names and indicator
jargon belong in logs, not in the verdict.
