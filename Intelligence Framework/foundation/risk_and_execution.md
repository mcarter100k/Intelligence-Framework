# Risk and execution rules

Exact values and their status. Sound rules, but **unexercised**: no real trade has run through them yet.

> Citations: `VL:n` = `validation_log.md` line n; `AUDIT §n` = the 2026-09-29 audit (`docs/audit_2026-09-29.md`, in git history). Line numbers are as of the 2026-09-29 audit (commit efd293e) — search by content if they have drifted.

> **Status (2026-12-10, owner ruling: gold only):** the code that held these rules was written for the framework's earlier, removed instruments and was removed with them. **Nothing in the repo enforces any rule below.** They are the owner's written rules, INFORMED PRIORS, to apply by hand. Never describe a limit as active. The removed scoring heuristics, the shared-currency-leg rule, the pip-based spread assumption and the instrument-specific rows are in git history.
>
> **Gold:** gold is not tradeable on the OANDA account (team ruling J5), so no rule here has a live gold venue yet. Express every distance in daily ATR or percent of price, not dollars (R47); gold's measured spreads are in `market_data_facts.md` §2g.

## 4a. Grade → risk

| Grade | Risk % of account | Stated frequency |
|---|---|---|
| A+ | **1.5%** | "1–2x per week maximum" |
| A | **1.0%** | "3–4x per week on good weeks" |
| B+ | **0.5%** (base) | "Most common tradeable setup" |
| B | **0.25%** | "Take only when B+ conditions are close" |
| C | **0.0%, NO TRADE** | "Never trade these" |

The grades are a judgement of setup quality. The point scores that once assigned them were unvalidated heuristics and are gone; no grading rule has been tested.

## 4b. Hard limits and risk rules

| Rule | Value | Note |
|---|---|---|
| Max daily loss (R) | **2.0R**, peak-to-trough of today's realized R curve → stop for the day | |
| Max daily loss (%) | **2.0%** | |
| Trades per session | **2** | |
| Realized R | `sign·(close−open)/\|open−stop\|` per closed trade. UTC day boundary. Paper trades count | |
| Fail mode | If the day's record is unreadable, stop trading: "A broken circuit breaker must stop trading, not permit it" | |
| Min R:R after spread | **1.5**. Effective = (reward − spread) / (risk + spread) | |
| Max open risk | **2.0%** | |
| Event lockout | **2.0h before, 0.5h after** a high-impact release | For gold, R57 measured the disturbed window: jobs and CPI to about +30–35 min, the Fed from −5 to at least +175 min (`gold_playbook.md` §8) |
| News gate (live code) | `news_gate.py` stands aside within **120 min** of a HIGH-impact event in the gated currencies; a calendar more than **7 days** old makes the gate INACTIVE with an honest note ("stale data never gates and never pretends coverage") | VL:1307-1319. Audit: staleness is judged by the newest event, not coverage (fail-open, AUDIT §2 #14) |
| Context expiry | Discard framework output older than **4h** | |
| Stop ATR multiplier (default) | **1.5×ATR** | |
| Max stop width | **1.5× daily ATR** (wider = oversized: "size down or find closer structure") | |
| Min stop width (noise flag) | **0.3× daily ATR** (INFORMED PRIOR). Closer = "hit by accident, not by being wrong"; a flattering R:R follows | On gold, 84–88% of 5-minute structure stops were under it (R50) |
| Extreme ATR spike | ratio **≥2.0x** → hard block | VL:586-591 |
| Counter-trend override | Needs all 5 conditions; **size 0.35x**, conviction capped at **45**, confidence LOW. Status: UNVALIDATED; it met all five, fired 2026-05-15, and lost on a 280-pip rally | VL:593-602, VL:743 |
| Targets | "The framework does not generate targets. Set your own; it must pay ≥1.5x after the spread" | VL:2141-2144 |
| Position size | size = (balance × risk%) / ((stop distance + spread) × value per unit of price). The spread is added to the stop. Warn when the size is below the broker's minimum | |

## 4c. In-trade management

| Step | Trigger | Action |
|---|---|---|
| 1 | **+1.0R** | Stop to breakeven **and** close **50%** |
| 2 | **+1.5R** | Start the trailing stop **0.5R** behind price |
| 3 | Target | Close the remainder |
| Invalidation | A **15-minute close back through the entry key level** | Exit immediately, regardless of P&L |

- A+/A grades: consider skipping the Step-1 partial.
- B+/B grades: always take it.
- Refuse a plan whose geometry is incoherent: stop on the wrong side, target on the wrong side, zero risk, or effective R:R <1.5.

## 4d. Pre-trade discipline

- **The play must be nameable** (for example coil-break, base-break, first-pullback or retest-fade). Otherwise: "If you can't name it, it's a feeling, not a trade."
- **The verdict:** blanks or a stop in noise mean "Nothing here says NOW."

---
