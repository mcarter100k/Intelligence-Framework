# GRL-1 result (run Wed 09 Dec 2026 08:06 AM PT)

Spec sha256 5ac5ead3b1d37d1d1ff7f8e82184e7e58334e42e71cd70a29cf9da965f1ac8a4; runner sha256 20bcfbaee93639633fc47aa2f461b3eb5c800d3e760ae8d4d6a8b6965885c17f. USED 2021-04-27 -> 2026-09-09, learning only. Descriptive: no trading rule, no verdict.

Bars 381285, 2021-04-27 -> 2026-09-09 UTC; sessions 1387. Bootstrap: 10000 session resamples, seed 20261208.
- round: events 5842; excluded first approaches: time gap 179, gap open 3; usable at 15/30/60 min 5831/5814/5790; no ATR (fewer than 14 sessions before) 30
- c337: events 5888; excluded first approaches: time gap 182, gap open 2; usable at 15/30/60 min 5878/5868/5837; no ATR (fewer than 14 sessions before) 33
- c663: events 5929; excluded first approaches: time gap 181, gap open 2; usable at 15/30/60 min 5912/5897/5866; no ATR (fewer than 14 sessions before) 33

## Primary cells (spec §5)

- **Q1 bounce, 15 min, Osler's rule, all round tiers vs the fixed pair:** round 55.50 vs control 54.95: difference +0.54 points, 90% interval -0.62 to +1.69 (events 5831 / 11790; sessions 1373 / 1385)
  - week-block sensitivity: 90% interval -0.59 to +1.63 points
  - bootstrap SE +0.70 points; two-sided p 0.4338
- **Q2 clean-break run share ($1.25 beyond L within 15 min):** round 64.02 vs control 64.62: difference -0.61 points, 90% interval -4.07 to +2.90 (events 742 / 1744; sessions 606 / 1024)
  - week-block sensitivity: 90% interval -4.33 to +3.03 points

## Per tier, Holm across the three tiers at a family-wide 10% (spec §5)

| Tier | Q1 | Q1 passes Holm | Q2 | Q2 passes Holm |
|---|---|---|---|---|
| $100 | round 52.16 vs control 54.95: difference -2.80 points, 90% interval -6.47 to +0.78 (events 556 / 11790; sessions 491 / 1385) | no | round 71.88 vs control 64.62: difference +7.25 points, 90% interval -2.51 to +16.64 (events 64 / 1744; sessions 64 / 1024) | no |
| $50 | round 55.67 vs control 54.95: difference +0.72 points, 90% interval -2.90 to +4.21 (events 564 / 11790; sessions 501 / 1385) | no | round 65.08 vs control 64.62: difference +0.46 points, 90% interval -9.99 to +10.48 (events 63 / 1744; sessions 63 / 1024) | no |
| $10 | round 55.87 vs control 54.95: difference +0.92 points, 90% interval -0.35 to +2.16 (events 4711 / 11790; sessions 1343 / 1385) | no | round 63.09 vs control 64.62: difference -1.53 points, 90% interval -5.17 to +2.11 (events 615 / 1744; sessions 524 / 1024) | no |

## Money metric (spec §6)

- Mean signed mid move to the 15-minute close (positive = back to the original side): round $-0.127 vs control $-0.298; difference $+0.171, 90% interval $-0.038 to $+0.382
- In % of price: difference +0.0026%, 90% interval -0.0025% to +0.0075%
- Median per-event spread at bar t's close, round events: $0.590 (5831 events with a spread)
- The spread at a close is a lower bound on the bar's widest spread.

## Gate to a pre-registered STUDY trading test (spec §6)

- Q1 primary 90% interval above zero: no
- Money metric round-minus-control interval above zero: no
- Mean signed move at round levels above the median spread: no
- **GATE: CLOSED.** Q2 is reported beside it and does not open it.

## Descriptive cells (spec §5: none of these opens the gate)

- Q1 30 min, Osler's rule: round 54.28 vs control 54.17: difference +0.11 points, 90% interval -0.99 to +1.21 (events 5814 / 11765; sessions 1373 / 1385)
- Q1 60 min, Osler's rule: round 52.83 vs control 53.25: difference -0.42 points, 90% interval -1.46 to +0.61 (events 5790 / 11703; sessions 1373 / 1385)
- Q1 15 min, path-strict rule: round 38.52 vs control 36.41: difference +2.11 points, 90% interval +0.91 to +3.31 (events 5831 / 11790; sessions 1373 / 1385)
- Q1 30 min, path-strict rule: round 30.62 vs control 29.02: difference +1.60 points, 90% interval +0.46 to +2.75 (events 5814 / 11765; sessions 1373 / 1385)
- Q1 60 min, path-strict rule: round 23.63 vs control 22.49: difference +1.14 points, 90% interval +0.07 to +2.18 (events 5790 / 11703; sessions 1373 / 1385)
- Q1 15 min, from below: round 54.65 vs control 52.02: difference +2.63 points, 90% interval +0.99 to +4.28 (events 2988 / 5938; sessions 1086 / 1241)
- Q1 15 min, from above: round 56.38 vs control 57.93: difference -1.54 points, 90% interval -3.24 to +0.13 (events 2843 / 5852; sessions 1051 / 1268)
- Q1 15 min, 4-8 AM PT: round 53.58 vs control 51.67: difference +1.91 points, 90% interval -0.33 to +4.10 (events 1592 / 3077; sessions 877 / 1031)
- Q1 15 min, rest of the day: round 56.22 vs control 56.11: difference +0.10 points, 90% interval -1.25 to +1.46 (events 4239 / 8713; sessions 1248 / 1352)
- Q1 15 min, price below $2,500: round 56.62 vs control 56.13: difference +0.49 points, 90% interval -1.66 to +2.64 (events 2031 / 4133; sessions 848 / 864)
- Q1 15 min, price $2,500 and above: round 54.89 vs control 54.32: difference +0.58 points, 90% interval -0.78 to +1.91 (events 3800 / 7657; sessions 532 / 532)
- Q1 15 min, resolution subset (bar range under $3.37): round 62.16 vs control 61.62: difference +0.54 points, 90% interval -1.91 to +2.98 (events 1612 / 3189; sessions 1017 / 1170)
- Q1 15 min, within 15 min of a release: round 53.08 vs control 49.63: difference +3.44 points, 90% interval -3.16 to +10.10 (events 130 / 272; sessions 99 / 116)
- Q1 15 min, away from releases: round 55.55 vs control 55.08: difference +0.47 points, 90% interval -0.71 to +1.65 (events 5701 / 11518; sessions 1369 / 1383)
- Q1 15 min, year 2021: round 56.57 vs control 58.94: difference -2.37 points, 90% interval -7.17 to +2.44 (events 350 / 738; sessions 174 / 177)
- Q1 15 min, year 2022: round 55.52 vs control 55.11: difference +0.41 points, 90% interval -3.61 to +4.29 (events 616 / 1243; sessions 256 / 256)
- Q1 15 min, year 2023: round 60.07 vs control 56.60: difference +3.47 points, 90% interval -0.63 to +7.59 (events 556 / 1129; sessions 249 / 257)
- Q1 15 min, year 2024: round 53.14 vs control 55.59: difference -2.45 points, 90% interval -5.75 to +0.84 (events 796 / 1619; sessions 258 / 259)
- Q1 15 min, year 2025: round 55.90 vs control 54.85: difference +1.05 points, 90% interval -1.17 to +3.30 (events 1440 / 2915; sessions 258 / 258)
- Q1 15 min, year 2026: round 54.70 vs control 53.57: difference +1.13 points, 90% interval -0.62 to +2.88 (events 2073 / 4146; sessions 178 / 178)

- 20 descriptive cells; expected chance exclusions of zero about 2.0; observed 4.

## Random control sets (robustness only, spec §3)

- Round rate minus each random set's rate, 20 sets: median +1.05, range -0.05 to +1.72 points

## Q2 descriptive: further excursion beyond the break close (spacing caveat, spec §4)

- 15 min, session ATR: median round 0.059 (N 3504) vs control 0.055 (N 7338)
- 60 min, session ATR: median round 0.109 (N 3484) vs control 0.103 (N 7285)
- 15 min, $: median round 3.480 (N 3526) vs control 3.190 (N 7365)
- 60 min, $: median round 6.175 (N 3505) vs control 5.885 (N 7310)

## Forward check inputs (spec §10.3)

FORWARD INPUTS: d_used=0.0054313401114717275 se_used=0.006967420267428932 n_used=1387 n_fwd=14118 capped=yes positive=yes

- Needed 14118 forward sessions, above the cap of 774: **unable to confirm** at the USED effect size; one descriptive look at 774 sessions, labelled INSUFFICIENT.

**Hindsight warning:** 2021-2026 has been looked at many times. A difference here is a hypothesis, not evidence.
