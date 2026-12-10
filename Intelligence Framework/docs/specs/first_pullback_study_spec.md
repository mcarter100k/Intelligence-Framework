# Spec: the first-pullback leg detector and its 13-week trend (definitions)

**What this file is now (2026-12-10).** It began as the pre-registered spec
of a study run on 2026-11-03 on the retired currency-pair data (commit
87ed920). That study, its data, costs, cells and verdicts were removed on
2026-12-10 (owner ruling: the repo is gold only); the full original is in
git history at 9e97244. Kept here, unchanged except where noted, are the
definitions gold work still uses, under their original section numbers so
existing citations stay valid:

- **§4: the leg detector** (a 2-ATR H4 impulse off a new 120-bar extreme,
  the first touch of 38.2% / 50%). Gold's pullback-depth study (R48), the
  gold program screen and the 30/15/5-minute structure study (GLS-1, R50)
  reuse it unchanged.
- **§4.3: the 13-week direction.** The gold week-ahead plan
  (`scripts/week_ahead.py`) uses it.
- **§6: episodes.**

Edits made on 2026-12-10, nothing else: two clauses citing the retired
studies or instruments were dropped from §4.3 and §4.5, and "the pair's"
became "the instrument's" in §6.

## 4. The rule (long side; the short side is the exact mirror)

### 4.1 The range extreme (anchor)

- An H4 bar whose low is **strictly lower than every low of the previous 119
  H4 bars**: a new low over 120 bars, about 20 trading sessions.
- This bar is the anchor. Its low is the impulse origin A.

### 4.2 The impulse

- The extreme B is the highest high of the bars **after** the anchor bar.
  The anchor bar's own high is excluded, because on that bar the high may
  have come before the low.
- The leg **qualifies** once B − A ≥ **2.0 × D1 ATR**.
  - D1 ATR is the simple mean of the true range of the **14 sessions completed
    before the anchor's session**.
  - The ATR is fixed at the anchor.
- **Lifetime:** the fill must come on one of the 60 H4 bars after the anchor
  bar (about 10 sessions). Otherwise the leg expires.
- **Replacement:** a new 120-bar low replaces the current leg. The move
  failed, and a new leg starts from the new low.

### 4.3 With the bigger trend

- The **13-week direction**: the sign of the close of the last completed D1
  session minus the close 65 sessions before it. It uses only sessions
  completed before the fill bar's session.
  - Longs need it **> 0**; shorts need it **< 0**.
  - A flat reading (0) is neither.
- **Why this measure:** it is the time-series momentum horizon (1–12 months)
  for which there is published evidence. Three months is "bigger" than a
  one-week trade. It is known at the time and does not lag like a
  swing-structure label.

### 4.4 Entry: the first pullback

- At each H4 close at which the leg is qualified, a buy limit rests for the
  next bar at **level = B − f × (B − A)**:
  - **f = 0.382**: the 38.2% cell, the owner's entry;
  - **f = 0.5**: the 50% cell, the pre-declared second cell.
  - B is the extreme as of that close. A new high on the next bar does not
    move the order during the bar.
- **The first bar whose low reaches the level is THE pullback.** It fills at
  **min(open, level)**: the level, or the open if the bar gaps below it.
- **That first touch consumes the leg.** If the 13-week direction is not with
  the trade at that moment, there is no trade, and later touches of the same
  leg are not taken. This is the "first pullback" rule; a second or third
  pullback is a different setup.
- No order rests before the leg qualifies. A dip on the bar that qualifies
  the leg is not an entry.
- Each cell runs its own detector. The 50% cell does not see the 38.2% cell's
  touches.

### 4.5 The short side

- The short side is the exact mirror: a new 120-bar high, an impulse down of
  at least 2 ATR, a sell limit at B + f × (A − B), and a 13-week direction
  < 0.
- The runner implements this by negating prices. That guarantees the mirror
  and is checked by the self-test.
- **Why the short side is included:** the owner's logic (turn off a range
  extreme, then the first pullback with the bigger trend) does not depend on
  direction. Long and short episodes are pooled in each cell and reported
  separately as a secondary result.

## 6. Episodes

- Per cell, long and short trades are pooled on the instrument's converted H4 bar
  index and sorted by fill bar.
- A trade starts a new episode only if its fill bar is **30 or more bars
  after the current episode's first fill**. This is the
  `foundation/tools/episodes.count_episodes` rule, and the self-test checks
  the two agree.
- **An episode's R is the R of its first trade**: the one that would have
  been taken.
- Same-bar ties (a long and a short on one bar) are ordered long first. This
  is expected to be vanishingly rare, and the counts stage reports it if it
  happens.
