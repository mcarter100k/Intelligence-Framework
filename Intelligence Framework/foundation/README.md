# foundation/ — what is proven good in this framework

Distilled from the 2026-09-29 full audit (`docs/audit_2026-09-29.md`, in git
history) and every gold study since. The audit found the framework had
little value as a *trading tool*. Its lasting value is a rigorous research
**method** and a body of hard-won **knowledge**, most of it negative. This
folder keeps exactly that, and nothing found broken is presented here as
evidence; broken things appear only as lessons.

**2026-12-10 (owner ruling: gold only).** The framework now covers gold
(XAU_USD on OANDA) only. Findings, facts and files about the earlier
instruments were removed (they stay in git history); lessons first learned
there are kept in general form.

## The short version

The method is worth keeping. **No gold edge has been proven.** Every gold
entry rule tested properly came out REFUTED, INCONCLUSIVE or too thin to judge: the 4–7 AM PT move
(R49), the owner's break-and-retest (R52), the pullback into 38.2% on any
entry chart (R53–R55). One is still open: the same pullback taken only on the
12-month trend's side did well on prices already seen (R64), which is not proof.
What survives is descriptive:
- A typical gold day is about 1.4–1.6% of price; size in daily ranges, not dollars (R47).
- A wick through a daily swing is usually not a break; even a daily close beyond came back inside about 4 times in 10 (R45).
- Most first pullbacks reach 38.2%; 61.8% is a coin flip (R48). Fibonacci lines and round numbers hold no better than the prices beside them (R56, R58).
- 4–8 AM PT carries a median 67% of the day's range (`studies/timing_and_move_size/gold_session_report.md`).
- US releases disturb gold for about 30–35 minutes (jobs, CPI) and hours around the Fed (R57).

The owner's written risk rules (not enforced by any code):
- Risk: 0.25–1.5% by grade; 2R / 2% daily stop; 2 trades per session.
- Stops: between 0.3 and 1.5 daily ATR.
- Reward: ≥1.5R after the spread.
- Management: breakeven plus 50% at +1R, trail 0.5R from +1.5R.

Gold is not tradeable on the OANDA account yet (team ruling J5), so no gold
verdict can be acted on until a venue is chosen.

## Contents

| File | What it holds |
|---|---|
| `methodology.md` | 43 evidence-discipline principles, each with the incident that forced it |
| `research_findings.md` | 15 tested gold hypotheses with honest N. **Check here before testing any idea** |
| `gold_playbook.md` | Everything measured about gold on one page: move size, timing, levels, breaks, pullbacks, entries, candles, news, closed ideas and open work, each line labelled with its evidence |
| `chart_reading_method.md` | How to mark up a chart: top-down order, swings, Fibonacci anchors, pullback depth (R48), zones. A method, not a tested edge |
| `market_data_facts.md` | OANDA candle conventions, sessions and DST, price-scale bugs, data feeds, gold spreads |
| `risk_and_execution.md` | Exact risk, stop, target and management rules (written rules; no code enforces them) |
| `incident_catalogue.md` | 32 silent failures and contamination events, with the control each produced |
| `tools/power_check.py` | Is this N enough? Power, required N, false-pass rate, bootstrap bound |
| `tools/episodes.py` | Honest non-overlapping episode counting on the real bar index |
| `skills/trading-foundation/SKILL.md` | Source of the `trading-foundation` skill built from this folder |
| `skills/evidence-validation/` | Source of the `evidence-validation` skill: no claim without observed evidence (owner rule, 2026-09-29), with the audit-hook probe |

## The skills

`build_skill.sh` builds every skill under `skills/` and installs it to
`~/.claude/skills/<name>/`, so each is available in every Claude session:
- **trading-foundation**: `SKILL.md`, plus this folder's `.md` files as
  `references/` and `tools/` as `scripts/`.
- **evidence-validation**: `SKILL.md` plus its own `scripts/`.

This folder is the single source of truth. Edit here, then rebuild:

    ./foundation/build_skill.sh             # installs to ~/.claude/skills/<name>
    ./foundation/build_skill.sh <dest-root> # or anywhere else

## Keeping it honest

- When a new study, incident or rule lands in `validation_log.md`, add it here
  with its citation.
- Status labels are the framework's own: REFUTED, INCONCLUSIVE,
  INFORMED PRIOR, VALIDATED, and UNINFORMATIVE (added 2026-11-16: correctly
  measured, but within 2 SE of what chance alone produces, so it supports no
  inference). Nothing here is VALIDATED yet.
- Citations point at repo line numbers as of the audit; search by content
  if they drift.
