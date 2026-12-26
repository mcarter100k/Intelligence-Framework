# Gold toolbox: more tools, each proven before use (design, 25 Dec 2026)

**Status: APPROVED by the owner, 25 Dec 2026.** The owner said "So let's be flexible. Let's look into making this more flexible by adding more tools. But
before we add more tools, let's make sure everything is tested thoroughly before we implement anything." The design below was offered and they answered
"yes, start with the 1-hour pullback tool".

## Intent

Today the framework has one tool. That tool is the owner's 38.2% pullback on the 4-hour chart, taken only on the 12-month trend's side (R64, GPF-4; recorded
forward by the gold watcher as `GOLD_PULLBACK_TREND_v1`). The owner wants a toolbox: several tools, each made for a kind of market, so the framework can adapt
to the market. The goal is still the owner's: steady weekly profit from few, selective, quality trades (about $100–300 a week).

## Goals, non-goals, anti-goals

- **Goal:** more ways in, each with its own record and its own label for the market it serves (trend up or down; 1-hour or 4-hour).
- **Non-goal:** adjusting one tool by feel. A changed tool is a new tool with a new id and a fresh record (AGENTS.md, frozen candidates).
- **Anti-goal:** a tool that "worked" on prices already seen and then trades money. That would be a failure even if the code works. Every year of usable
  intraday gold history (2006–2013, 2021–2026) has already been studied, so history can only screen a tool, never prove it.

## Approaches considered

1. **Ladder, one tool at a time (chosen).** Each tool goes through a written test plan, a single history screen, a practice forward record, and only then
   real money. It is slow, but every tool's record is honest and separate.
2. **Search many tools at once and keep the best.** This is faster, but it is how R65 found 55 rules and 0 survivors: the best of many looks on seen prices
   is mostly luck. Rejected.
3. **Judgment, not rules (read the market each week).** This is already running as the Sunday plan and the forward-calls file, and it is scored there. It
   cannot be measured trade by trade, so it is not a tool. It stays alongside the tools.

## The ladder (every tool)

1. **Written test plan.** The rules, the years used and what counts as pass or fail are written down. The owner approves it, an independent reviewer
   checks it, and then it is frozen by sha256 before any result. A count of how often the tool fires comes first, with no outcomes seen.
2. **History screen, run once,** after costs, through `scripts/reality_run.py`. It answers STOP or GO ON, never SUPPORTED. A STOP retires the tool and
   is logged with a finding number. It is never re-tuned.
3. **Practice forward record.** A recorder like the watcher records the tool on live prices, practice first, then graded. It is a protected-path change,
   so it needs its own spec and team review. It is judged at the AGENTS.md checkpoints: futility at 20 episodes, flag at 30, decision at 60.
4. **Real money,** only after the circuit breaker exists (AGENTS.md prerequisite), and only for a tool its forward record supports. The sealed years
   2014–2021 stay shut, kept as a one-time exam for a tool strong enough to deserve it (methodology M40).

## The order

- **Tool 1 (this branch):** the same pullback on the 1-hour chart, trend side only. It should fire more often, so it can be judged sooner, and it will
  give a larger sample of sells, the weak half of the 4-hour tool. Its test plan is `docs/specs/gold_h1_pullback_spec.md` (GPF-7).
- **The circuit breaker** (risk limits in code) is needed before any real money, whichever tool wins. Offered, not started.
- **Next tools,** chosen after tool 1's screen: a sell-side version, the daily chart, a tool for choppy weeks (the R65 search found the lowest odds for this
  one).

## What the owner sees

Each tool carries its own record: trades, average result, and what stage of the ladder it is at. Nothing is offered as a way to trade until step 4.

## Left to the builder

- The runner and tests for each tool, following the frozen study pattern (`studies/pullbacks_and_fibs/`).
- The implementation plan is written after the owner approves the tool's test plan, not before, because the plan must follow the frozen rules.
