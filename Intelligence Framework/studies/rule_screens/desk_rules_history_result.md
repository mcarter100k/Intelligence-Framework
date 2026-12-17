# DRH-1 result: do the four desk rules say where gold goes next?

Spec sha256 `dfb041ff07c79bc870f4aefffba2b7437bae49e8d832a0f29568ee52da033180`; runner sha256 `181b71c90f31fe88f12105a7fe02149cefe0dd1227a5260c2bec770d128b8d24`. 10,000 resamples, seed 20261216. Run 16 Dec 2026 10:43 PM PT.

Rules tested (sha256): `desks/rates.py` a55ee6b93228, `desks/dollar.py` 1d65ca7a2d60, `desks/positioning.py` a58a3b61b34b, `desks/chart.py` 319f5e2a7d50, `desks/report.py` d4c74d205813, `desks/sources.py` ee2fe4569790, `studies/shared_tools/history_study_convert.py` 584ff76da113.

## Verdicts

REFUTED means an edge of 0.07 ATR a day or more (positioning: 0.35 a week) is ruled out; a smaller one is not. A rule with no edge still points the right way in stage 2 half the time.

| Rule | Verdict | Stage 1 edge | Holm | Stage 2 edge |
|---|---|---|---|---|
| RATES_v1 | **REFUTED** | +0.019 ATR a day | does not pass | +0.001 |
| DOLLAR_v1 | **REFUTED** | -0.000 ATR a day | does not pass | -0.025 |
| POSITIONING_v1 | **REFUTED** | +0.111 ATR a week | does not pass | -0.194 |
| CHART_v1 | **REFUTED** | +0.017 ATR a day | does not pass | +0.025 |

## Stage 1

```
stage 1: 2006-06-01 to 2013-12-30, 1960 mornings, 1959 with a next morning
  RATES_v1        up 684, down 601, no view 675, STALE 0, NO DATA 0
  DOLLAR_v1       up 673, down 616, no view 671, STALE 0, NO DATA 0
  POSITIONING_v1  up 612, down 649, no view 625, STALE 57, NO DATA 17
  CHART_v1        up 1196, down 749, no view 2, STALE 0, NO DATA 13
  positioning by week: 396 weeks, up 114, down 126, none 156
```

| Rule | Leans (up / down) | Edge, ATR | 95% range | p | Hit rate | Chance | Raw average | Median | More extreme than shifted copies | Without its 5 strongest |
|---|---|---|---|---|---|---|---|---|---|---|
| RATES_v1, per day | 1285 (684 / 601) | +0.019 | -0.023 to +0.061 | 0.3732 | 49.6% | 50.1% | +0.021 | -0.005 | 83.6% of 1840 | +0.005 |
| DOLLAR_v1, per day | 1289 (673 / 616) | -0.000 | -0.036 to +0.034 | 0.9663 | 49.0% | 50.1% | +0.001 | -0.015 | 47.9% of 1840 | +0.011 |
| POSITIONING_v1, per week | 240 (114 / 126) | +0.111 | -0.094 to +0.317 | 0.2790 | 49.2% | 49.7% | +0.106 | -0.010 | 85.8% of 381 | -0.002 |
| CHART_v1, per day | 1944 (1196 / 748) | +0.017 | -0.014 to +0.048 | 0.3080 | 50.5% | 50.6% | +0.022 | +0.005 | 88.6% of 1840 | +0.007 |

Edge by year (leans):

- RATES_v1: 2006 -0.04 (92), 2007 -0.02 (167), 2008 -0.06 (198), 2009 +0.09 (190), 2010 +0.02 (152), 2011 +0.11 (164), 2012 -0.06 (151), 2013 +0.09 (171)
- DOLLAR_v1: 2006 +0.12 (88), 2007 -0.06 (138), 2008 -0.02 (202), 2009 +0.03 (189), 2010 -0.01 (187), 2011 +0.01 (189), 2012 -0.07 (136), 2013 +0.03 (160)
- POSITIONING_v1: 2006 -0.44 (18), 2007 +0.23 (38), 2008 -0.20 (28), 2009 -0.09 (28), 2010 +0.20 (25), 2011 +0.30 (35), 2012 +0.22 (36), 2013 +0.34 (32)
- CHART_v1: 2006 -0.03 (138), 2007 +0.02 (258), 2008 -0.01 (257), 2009 -0.02 (259), 2010 +0.00 (260), 2011 +0.04 (259), 2012 +0.02 (257), 2013 +0.08 (256)

Up leans and down leans apart (edge, count):

- RATES_v1: up +0.017 (684), down +0.022 (601)
- DOLLAR_v1: up +0.001 (673), down -0.001 (616)
- POSITIONING_v1: up +0.196 (114), down +0.034 (126)
- CHART_v1: up +0.015 (1196), down +0.020 (748)

**Same time or ahead?** Correlation of gold's daily change with the driver's change, close to close (about 2 PM PT), so this is not the rules' own 3:30 AM outcome:

| Driver | Same day | The day before | The five days before | Days | Two standard errors |
|---|---|---|---|---|---|
| the dollar | -0.400 | -0.024 | -0.024 | 1966 | 0.045 |
| the real rate | -0.156 | -0.005 | -0.030 | 1893 | 0.046 |

**Old news?** Edge on a lean's first row against its later ones (± one standard error):

- RATES_v1: first -0.010 ± 0.039 (376), later +0.031 ± 0.024 (909)
- DOLLAR_v1: first -0.031 ± 0.032 (350), later +0.011 ± 0.024 (939)
- POSITIONING_v1: first +0.026 ± 0.122 (153), later +0.261 ± 0.184 (87)
- CHART_v1: first -0.060 ± 0.050 (113), later +0.021 ± 0.017 (1831)

**Agreement** (three or more rules lean one way): edge +0.017 ± 0.029 on 714 mornings (438 up, 276 down), hit rate 50.1% against 50.6% by chance. Not a signal.

## Stage 2

```
stage 2: 2021-05-17 to 2026-09-09, 1374 mornings, 1373 with a next morning
  RATES_v1        up 388, down 500, no view 486, STALE 0, NO DATA 0
  DOLLAR_v1       up 359, down 434, no view 581, STALE 0, NO DATA 0
  POSITIONING_v1  up 449, down 457, no view 356, STALE 112, NO DATA 0
  CHART_v1        up 904, down 418, no view 0, STALE 0, NO DATA 52
  positioning by week: 277 weeks, up 82, down 88, none 107
```

| Rule | Leans (up / down) | Edge, ATR | 95% range | p | Hit rate | Chance | Raw average | Median | More extreme than shifted copies | Without its 5 strongest |
|---|---|---|---|---|---|---|---|---|---|---|
| RATES_v1, per day | 888 (388 / 500) | +0.001 | -0.047 to +0.047 | 0.9887 | 51.7% | 49.7% | -0.005 | +0.022 | 52.3% of 1254 | -0.013 |
| DOLLAR_v1, per day | 792 (358 / 434) | -0.025 | -0.070 to +0.018 | 0.2346 | 49.7% | 49.8% | -0.030 | -0.005 | 83.9% of 1254 | -0.008 |
| POSITIONING_v1, per week | 170 (82 / 88) | -0.194 | -0.420 to +0.022 | 0.0776 | 45.3% | 49.5% | -0.202 | -0.106 | 93.9% of 262 | -0.075 |
| CHART_v1, per day | 1321 (903 / 418) | +0.025 | -0.014 to +0.061 | 0.2098 | 54.9% | 50.9% | +0.043 | +0.054 | 92.7% of 1254 | +0.014 |

Edge by year (leans):

- RATES_v1: 2021 -0.03 (97), 2022 +0.00 (203), 2023 +0.01 (185), 2024 +0.03 (172), 2025 -0.08 (149), 2026 +0.08 (82)
- DOLLAR_v1: 2021 -0.10 (65), 2022 +0.06 (175), 2023 -0.02 (165), 2024 -0.03 (149), 2025 -0.13 (147), 2026 +0.02 (91)
- POSITIONING_v1: 2021 -0.11 (20), 2022 +0.12 (39), 2023 -0.49 (35), 2024 -0.11 (38), 2025 -0.39 (21), 2026 -0.34 (17)
- CHART_v1: 2021 +0.01 (112), 2022 -0.01 (258), 2023 +0.01 (257), 2024 +0.03 (259), 2025 +0.09 (258), 2026 +0.00 (177)

Up leans and down leans apart (edge, count):

- RATES_v1: up -0.008 (388), down +0.008 (500)
- DOLLAR_v1: up -0.030 (358), down -0.022 (434)
- POSITIONING_v1: up -0.321 (82), down -0.076 (88)
- CHART_v1: up +0.021 (903), down +0.033 (418)

**Same time or ahead?** Correlation of gold's daily change with the driver's change, close to close (about 2 PM PT), so this is not the rules' own 3:30 AM outcome:

| Driver | Same day | The day before | The five days before | Days | Two standard errors |
|---|---|---|---|---|---|
| the dollar | -0.484 | +0.007 | +0.011 | 1381 | 0.054 |
| the real rate | -0.313 | +0.019 | +0.020 | 1334 | 0.055 |

**Old news?** Edge on a lean's first row against its later ones (± one standard error):

- RATES_v1: first -0.042 ± 0.046 (251), later +0.018 ± 0.026 (637)
- DOLLAR_v1: first -0.055 ± 0.042 (245), later -0.012 ± 0.030 (547)
- POSITIONING_v1: first -0.253 ± 0.143 (103), later -0.103 ± 0.179 (67)
- CHART_v1: first -0.062 ± 0.133 (41), later +0.027 ± 0.019 (1280)

**Agreement** (three or more rules lean one way): edge -0.006 ± 0.032 on 464 mornings (238 up, 226 down), hit rate 53.7% against 50.1% by chance. Not a signal.

## Stage 2b (no verdict: partly examined before the spec)

```
stage 2b: 2026-09-10 to 2026-12-16, 70 mornings, 69 with a next morning
  RATES_v1        up 24, down 27, no view 19, STALE 0, NO DATA 0
  DOLLAR_v1       up 4, down 35, no view 31, STALE 0, NO DATA 0
  POSITIONING_v1  up 11, down 30, no view 27, STALE 2, NO DATA 0
  CHART_v1        up 29, down 41, no view 0, STALE 0, NO DATA 0
  positioning by week: 14 weeks, up 0, down 6, none 8
```

- RATES_v1: edge +0.032 ATR a day on 50 leans
- DOLLAR_v1: edge +0.033 ATR a day on 38 leans
- POSITIONING_v1: edge -0.024 ATR a week on 6 leans (INSUFFICIENT: fewer than 20)
- CHART_v1: edge -0.051 ATR a day on 69 leans
