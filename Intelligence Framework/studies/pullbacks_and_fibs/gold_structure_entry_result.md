# GPF-3 result (run Tue 08 Dec 2026 06:38 PM PT)

Spec sha256 0c8c79b7552d9039d5b3bc10974e356b4143a9d8e359bfd65d440e122241cabb; runner sha256 f92869661296cda61306d92513d11736ebe8e1fd7ebed83813ac186d5506b204. D = R(S) - R(waiting order) on the same setup. Šidák family of two, lower bound 97.47%. placeholder costs; no venue (J5).

## STUDY (verdict data)

### M5
- **S**: N 272 pairs; mean D -0.488R; median -0.086R; SD 2.198R; mean without largest -0.522R; 97.47% lower -0.752R; 90% upper -0.320R
  - **VERDICT M5-S: REFUTED (placeholder costs; no venue (J5))**
  - S on the pairs: N 272; mean -0.161R; median -1.156R; SD 2.742R; win 15.1%; mean without best -0.211R; max drawdown 55.8R; 97.47% lower -0.472R; 90% upper +0.053R
  - waiting order on the pairs: N 272; mean +0.327R; median -1.078R; SD 2.334R; win 28.7%; mean without best +0.308R; max drawdown 20.1R; 97.47% lower +0.054R; 90% upper +0.508R
  - S, all its trades: N 278; mean -0.165R; median -1.157R; SD 2.732R; win 15.1%; mean without best -0.214R; max drawdown 52.6R; 97.47% lower -0.470R; 90% upper +0.050R; random control mean -0.222R
  - exits on the pairs: both target 33, both stopped 191, both timed out 7, differ 41
  - unpaired (waiting order did not enter or the data ended): {'below_1to3': 5, 'open_at_end': 1}; D > 0: 53, D < 0: 219, D = 0: 0
  - costs in R on the pairs (spread + financing over planned risk): S mean 0.210R, waiting order mean 0.123R; mean D before costs -0.401R
  - trigger higher_low: 197 pairs, mean D -0.658R
  - trigger break: 67 pairs, mean D -0.174R
  - trigger both: 8 pairs, mean D +1.081R
  - S planned risk, daily ATR: median 0.157, floor-bound 53 of 278
  - side, buffer 0.00 ATR: N 274 pairs; mean D -0.536R; median -0.108R; SD 2.508R; mean without largest -0.583R; 97.47% lower -0.827R; 90% upper -0.339R
  - side, buffer 0.10 ATR: N 259 pairs; mean D -0.512R; median -0.037R; SD 1.980R; mean without largest -0.540R; 97.47% lower -0.758R; 90% upper -0.358R

### M30
- **S**: N 165 pairs; mean D -0.871R; median -0.086R; SD 2.459R; mean without largest -0.929R; 97.47% lower -1.244R; 90% upper -0.626R
  - **VERDICT M30-S: REFUTED (placeholder costs; no venue (J5))**
  - S on the pairs: N 165; mean -0.029R; median -1.144R; SD 2.775R; win 17.6%; mean without best -0.112R; max drawdown 37.7R; 97.47% lower -0.426R; 90% upper +0.254R
  - waiting order on the pairs: N 165; mean +0.843R; median -1.074R; SD 2.530R; win 39.4%; mean without best +0.818R; max drawdown 10.1R; 97.47% lower +0.464R; 90% upper +1.092R
  - S, all its trades: N 167; mean -0.043R; median -1.144R; SD 2.762R; win 17.4%; mean without best -0.125R; max drawdown 37.7R; 97.47% lower -0.440R; 90% upper +0.238R; random control mean -0.229R
  - exits on the pairs: both target 26, both stopped 97, both timed out 2, differ 40
  - unpaired (waiting order did not enter or the data ended): {'below_1to3': 1, 'open_at_end': 1}; D > 0: 43, D < 0: 122, D = 0: 0
  - costs in R on the pairs (spread + financing over planned risk): S mean 0.177R, waiting order mean 0.136R; mean D before costs -0.830R
  - trigger higher_low: 138 pairs, mean D -0.979R
  - trigger break: 24 pairs, mean D +0.073R
  - trigger both: 3 pairs, mean D -3.463R
  - S planned risk, daily ATR: median 0.186, floor-bound 19 of 167
  - side, buffer 0.00 ATR: N 176 pairs; mean D -0.953R; median -0.115R; SD 2.789R; mean without largest -1.045R; 97.47% lower -1.359R; 90% upper -0.688R
  - side, buffer 0.10 ATR: N 152 pairs; mean D -0.825R; median -0.039R; SD 2.200R; mean without largest -0.865R; 97.47% lower -1.178R; 90% upper -0.598R

## USED (learning only, no verdict)

### M5
- **S**: N 202 pairs; mean D -0.700R; median -0.060R; SD 2.275R; mean without largest -0.762R; 97.47% lower -1.013R; 90% upper -0.496R
  - S on the pairs: N 202; mean -0.299R; median -1.116R; SD 2.509R; win 12.4%; mean without best -0.381R; max drawdown 67.6R; 97.47% lower -0.623R; 90% upper -0.068R
  - waiting order on the pairs: N 202; mean +0.401R; median -1.061R; SD 2.376R; win 29.2%; mean without best +0.378R; max drawdown 19.3R; 97.47% lower +0.081R; 90% upper +0.620R
  - S, all its trades: N 204; mean -0.308R; median -1.117R; SD 2.499R; win 12.3%; mean without best -0.389R; max drawdown 70.0R; 97.47% lower -0.634R; 90% upper -0.080R; random control mean -0.190R
  - exits on the pairs: both target 25, both stopped 143, both timed out 0, differ 34
  - unpaired (waiting order did not enter or the data ended): {'below_1to3': 2}; D > 0: 45, D < 0: 157, D = 0: 0
  - costs in R on the pairs (spread + financing over planned risk): S mean 0.170R, waiting order mean 0.118R; mean D before costs -0.648R
  - trigger higher_low: 136 pairs, mean D -0.835R
  - trigger break: 59 pairs, mean D -0.340R
  - trigger both: 7 pairs, mean D -1.115R
  - S planned risk, daily ATR: median 0.138, floor-bound 45 of 204
  - side, buffer 0.00 ATR: N 204 pairs; mean D -0.547R; median -0.066R; SD 2.558R; mean without largest -0.621R; 97.47% lower -0.888R; 90% upper -0.318R
  - side, buffer 0.10 ATR: N 196 pairs; mean D -0.679R; median -0.033R; SD 1.961R; mean without largest -0.718R; 97.47% lower -0.956R; 90% upper -0.502R

### M30
- **S**: N 102 pairs; mean D -0.861R; median -0.006R; SD 2.875R; mean without largest -0.976R; 97.47% lower -1.410R; 90% upper -0.500R
  - S on the pairs: N 102; mean +0.137R; median -1.084R; SD 3.142R; win 16.7%; mean without best -0.013R; max drawdown 33.3R; 97.47% lower -0.429R; 90% upper +0.542R
  - waiting order on the pairs: N 102; mean +0.998R; median -1.064R; SD 2.635R; win 40.2%; mean without best +0.960R; max drawdown 9.3R; 97.47% lower +0.502R; 90% upper +1.333R
  - S, all its trades: N 102; mean +0.137R; median -1.084R; SD 3.142R; win 16.7%; mean without best -0.013R; max drawdown 33.3R; 97.47% lower -0.429R; 90% upper +0.542R; random control mean +0.271R
  - exits on the pairs: both target 16, both stopped 61, both timed out 1, differ 24
  - unpaired (waiting order did not enter or the data ended): {}; D > 0: 47, D < 0: 55, D = 0: 0
  - costs in R on the pairs (spread + financing over planned risk): S mean 0.152R, waiting order mean 0.148R; mean D before costs -0.857R
  - trigger higher_low: 90 pairs, mean D -0.983R
  - trigger break: 9 pairs, mean D +0.123R
  - trigger both: 3 pairs, mean D -0.142R
  - S planned risk, daily ATR: median 0.164, floor-bound 12 of 102
  - side, buffer 0.00 ATR: N 111 pairs; mean D -0.721R; median -0.018R; SD 3.615R; mean without largest -0.894R; 97.47% lower -1.364R; 90% upper -0.275R
  - side, buffer 0.10 ATR: N 90 pairs; mean D -0.940R; median +0.001R; SD 2.479R; mean without largest -1.029R; 97.47% lower -1.456R; 90% upper -0.608R

