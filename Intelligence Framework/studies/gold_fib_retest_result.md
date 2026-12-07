# FRT-1 result (run Sun 06 Dec 2026 07:59 PM PT)

Spec sha256 7e9f46d9fa7b0da888f875c636cbd45848f18d58e0fb1bed84bac86e48d5d152. Costs: spread $0.50 round trip; financing longs Fed target + 2.5%, shorts 2.5%. placeholder costs; no venue (J5).

## STUDY (verdict data)

### Cell S

Counts: breaks 737; cancel_tp 97; cancel_window 75; entered 178; entered_long 86; entered_short 92; gap_fills 1; killed_stop_line 178; no_atr 4; orders 528; skip_slot 205

- TP1 (-0.27), all trades: N 178; mean -0.054R; median -1.086R; SD 2.196R; win 20.2%; mean without best -0.099R; max drawdown 28.0R; 97.47% lower -0.361R; 90% upper +0.160R
- TP1 hit: 30 of 178
- Control (random entry, same month, side and distances): N 178; mean +0.192R; trade minus control mean -0.246R; 90% lower bound -0.540R
- **VERDICT S-TP1: INCONCLUSIVE (placeholder costs; no venue (J5))**

Side results (never change a verdict):
- long: N 86; mean -0.045R; median -1.090R; SD 2.165R; win 20.9%; mean without best -0.115R; max drawdown 22.6R; 97.47% lower -0.479R; 90% upper +0.254R; control mean +0.357R
- short: N 92; mean -0.062R; median -1.084R; SD 2.236R; win 19.6%; mean without best -0.150R; max drawdown 19.5R; 97.47% lower -0.491R; 90% upper +0.242R; control mean +0.038R
- TP2 (-0.618) stretch exit, same entries: N 178; mean +0.042R; median -1.088R; SD 2.614R; win 18.5%; mean without best -0.005R; max drawdown 27.1R; 97.47% lower -0.323R; 90% upper +0.295R
- spread $1.00: N 178; mean -0.149R; median -1.169R; SD 2.201R; win 20.2%; mean without best -0.194R; max drawdown 42.1R; 97.47% lower -0.458R; 90% upper +0.065R
- spread 0.012% of price: N 178; mean +0.017R; median -1.025R; SD 2.191R; win 20.2%; mean without best -0.028R; max drawdown 22.9R; 97.47% lower -0.290R; 90% upper +0.231R
- literal bid/ask triggers (own entries): N 175; mean -0.002R; median -1.000R; SD 2.155R; win 19.4%; mean without best -0.048R; max drawdown 25.2R; 97.47% lower -0.309R; 90% upper +0.212R
- Ran beyond B before the stop or time exit: -0.27 16.9%; -0.618 9.0%; -1.0 5.6%
- news in hold: N 21; mean +0.072R; median -1.095R; SD 2.163R; win 28.6%; mean without best -0.206R; max drawdown 10.7R; 97.47% lower -0.768R; 90% upper +0.673R
- no news in hold: N 157; mean -0.071R; median -1.086R; SD 2.206R; win 19.1%; mean without best -0.122R; max drawdown 26.8R; 97.47% lower -0.403R; 90% upper +0.157R
- with 13-week direction: N 88; mean -0.082R; median -1.085R; SD 2.135R; win 20.5%; mean without best -0.151R; max drawdown 23.9R; 97.47% lower -0.507R; 90% upper +0.212R
- against 13-week direction: N 88; mean -0.002R; median -1.088R; SD 2.285R; win 20.5%; mean without best -0.092R; max drawdown 23.3R; 97.47% lower -0.450R; 90% upper +0.314R
- entries 3-9 PM PT: N 21; mean -0.389R; median -1.074R; SD 1.738R; win 14.3%; mean without best -0.617R; max drawdown 11.5R; 97.47% lower -1.076R; 90% upper +0.088R
- entries 9 PM-3 AM PT: N 27; mean +0.113R; median -1.087R; SD 2.365R; win 22.2%; mean without best -0.110R; max drawdown 9.9R; 97.47% lower -0.694R; 90% upper +0.703R
- entries 3-9 AM PT: N 93; mean +0.247R; median -1.084R; SD 2.464R; win 25.8%; mean without best +0.164R; max drawdown 17.8R; 97.47% lower -0.230R; 90% upper +0.583R
- entries 9 AM-3 PM PT: N 37; mean -0.741R; median -1.103R; SD 1.293R; win 8.1%; mean without best -0.871R; max drawdown 29.2R; 97.47% lower -1.117R; 90% upper -0.477R
- hours from order to entry: median 42; reward:risk at entry median 4.13; exits stop 141, stop_gap 1, target 30, time 6

### Cell D

Counts: below_1to3 1121; breaks 2266; cancel_tp 380; cancel_window 203; end_of_data 1; entered 111; entered_long 53; entered_short 58; killed_origin 277; no_atr 15; orders 2093; skip_slot 158

- TP1 (-0.27), all trades: N 111; mean -0.217R; median -1.165R; SD 2.221R; win 19.8%; mean without best -0.298R; max drawdown 36.9R; 97.47% lower -0.608R; 90% upper +0.057R
- TP1 hit: 12 of 111
- Control (random entry, same month, side and distances): N 111; mean -0.028R; trade minus control mean -0.189R; 90% lower bound -0.564R
- **VERDICT D-TP1: INCONCLUSIVE (placeholder costs; no venue (J5))**

Side results (never change a verdict):
- long: N 53; mean -0.729R; median -1.176R; SD 1.321R; win 13.2%; mean without best -0.835R; max drawdown 38.6R; 97.47% lower -1.044R; 90% upper -0.493R; control mean +0.176R
- short: N 58; mean +0.251R; median -1.139R; SD 2.731R; win 25.9%; mean without best +0.103R; max drawdown 12.9R; 97.47% lower -0.405R; 90% upper +0.722R; control mean -0.214R
- TP2 (-0.618) stretch exit, same entries: N 111; mean -0.236R; median -1.166R; SD 2.416R; win 18.0%; mean without best -0.338R; max drawdown 39.3R; 97.47% lower -0.649R; 90% upper +0.063R
- spread $1.00: N 111; mean -0.405R; median -1.329R; SD 2.240R; win 19.8%; mean without best -0.486R; max drawdown 48.0R; 97.47% lower -0.800R; 90% upper -0.129R
- spread 0.012% of price: N 111; mean -0.081R; median -1.041R; SD 2.206R; win 19.8%; mean without best -0.162R; max drawdown 30.8R; 97.47% lower -0.470R; 90% upper +0.192R
- literal bid/ask triggers (own entries): N 71; mean +0.021R; median -1.000R; SD 2.277R; win 21.1%; mean without best -0.089R; max drawdown 26.3R; 97.47% lower -0.471R; 90% upper +0.371R
- Ran beyond B before the stop or time exit: -0.27 10.8%; -0.618 5.4%; -1.0 2.7%
- news in hold: N 6; mean -1.227R; median -1.220R; SD 0.104R; win 0.0%; mean without best -1.257R; max drawdown 7.4R
- no news in hold: N 105; mean -0.159R; median -1.163R; SD 2.270R; win 21.0%; mean without best -0.244R; max drawdown 34.5R; 97.47% lower -0.567R; 90% upper +0.131R
- with 13-week direction: N 48; mean -0.559R; median -1.170R; SD 1.717R; win 14.6%; mean without best -0.731R; max drawdown 26.9R; 97.47% lower -0.981R; 90% upper -0.233R
- against 13-week direction: N 60; mean +0.105R; median -1.164R; SD 2.569R; win 25.0%; mean without best -0.041R; max drawdown 17.9R; 97.47% lower -0.499R; 90% upper +0.547R
- entries 3-9 PM PT: N 16; mean -0.904R; median -1.186R; SD 1.214R; win 6.2%; mean without best -1.207R; max drawdown 14.5R
- entries 9 PM-3 AM PT: N 19; mean -0.307R; median -1.176R; SD 2.685R; win 10.5%; mean without best -0.807R; max drawdown 13.4R
- entries 3-9 AM PT: N 49; mean -0.019R; median -1.169R; SD 2.480R; win 22.4%; mean without best -0.177R; max drawdown 12.9R; 97.47% lower -0.648R; 90% upper +0.440R
- entries 9 AM-3 PM PT: N 27; mean -0.105R; median -1.104R; SD 1.812R; win 29.6%; mean without best -0.284R; max drawdown 9.1R; 97.47% lower -0.721R; 90% upper +0.348R
- hours from order to entry: median 5; reward:risk at entry median 3.87; exits stop 86, target 12, time 13

## USED (learning only, no verdict)

### Cell S

Counts: breaks 520; cancel_tp 54; cancel_window 50; entered 133; entered_long 73; entered_short 60; gap_through_stop 2; killed_stop_line 144; no_atr 4; orders 383; skip_slot 133

- TP1 (-0.27), all trades: N 133; mean +0.041R; median -1.068R; SD 2.213R; win 24.1%; mean without best -0.013R; max drawdown 25.9R; 97.47% lower -0.329R; 90% upper +0.286R
- TP1 hit: 25 of 133
- Control (random entry, same month, side and distances): N 133; mean +0.266R; trade minus control mean -0.226R; 90% lower bound -0.597R

Side results (never change a verdict):
- long: N 73; mean +0.143R; median -1.067R; SD 2.275R; win 24.7%; mean without best +0.063R; max drawdown 19.7R; 97.47% lower -0.352R; 90% upper +0.484R; control mean +0.310R
- short: N 60; mean -0.084R; median -1.070R; SD 2.148R; win 23.3%; mean without best -0.207R; max drawdown 21.2R; 97.47% lower -0.593R; 90% upper +0.274R; control mean +0.214R
- TP2 (-0.618) stretch exit, same entries: N 133; mean +0.120R; median -1.071R; SD 2.759R; win 20.3%; mean without best +0.040R; max drawdown 25.9R; 97.47% lower -0.337R; 90% upper +0.428R
- spread $1.00: N 133; mean -0.020R; median -1.133R; SD 2.215R; win 24.1%; mean without best -0.074R; max drawdown 27.4R; 97.47% lower -0.390R; 90% upper +0.225R
- spread 0.012% of price: N 133; mean +0.071R; median -1.036R; SD 2.212R; win 24.1%; mean without best +0.017R; max drawdown 25.0R; 97.47% lower -0.299R; 90% upper +0.316R
- literal bid/ask triggers (own entries): N 130; mean -0.102R; median -1.000R; SD 2.075R; win 19.2%; mean without best -0.159R; max drawdown 25.2R; 97.47% lower -0.442R; 90% upper +0.131R
- Ran beyond B before the stop or time exit: -0.27 18.8%; -0.618 13.5%; -1.0 6.0%
- news in hold: N 0
- no news in hold: N 133; mean +0.041R; median -1.068R; SD 2.213R; win 24.1%; mean without best -0.013R; max drawdown 25.9R; 97.47% lower -0.329R; 90% upper +0.286R
- with 13-week direction: N 67; mean +0.198R; median -1.067R; SD 2.385R; win 23.9%; mean without best +0.093R; max drawdown 12.0R; 97.47% lower -0.336R; 90% upper +0.573R
- against 13-week direction: N 60; mean -0.142R; median -1.069R; SD 2.058R; win 23.3%; mean without best -0.245R; max drawdown 17.1R; 97.47% lower -0.630R; 90% upper +0.199R
- entries 3-9 PM PT: N 19; mean +1.254R; median -1.049R; SD 2.843R; win 42.1%; mean without best +1.042R; max drawdown 4.3R
- entries 9 PM-3 AM PT: N 20; mean -0.013R; median -1.066R; SD 2.040R; win 25.0%; mean without best -0.228R; max drawdown 6.5R; 97.47% lower -0.827R; 90% upper +0.568R
- entries 3-9 AM PT: N 67; mean -0.233R; median -1.070R; SD 2.122R; win 17.9%; mean without best -0.345R; max drawdown 21.4R; 97.47% lower -0.708R; 90% upper +0.097R
- entries 9 AM-3 PM PT: N 27; mean -0.094R; median -1.075R; SD 1.872R; win 25.9%; mean without best -0.299R; max drawdown 9.4R; 97.47% lower -0.722R; 90% upper +0.365R
- hours from order to entry: median 29; reward:risk at entry median 3.97; exits stop 100, stop_gap 1, target 25, time 7

### Cell D

Counts: below_1to3 707; breaks 1461; cancel_tp 218; cancel_window 160; entered 104; entered_long 35; entered_short 69; killed_origin 164; no_atr 14; orders 1355; skip_slot 92; stop_too_wide 2

- TP1 (-0.27), all trades: N 104; mean -0.400R; median -1.101R; SD 1.760R; win 17.3%; mean without best -0.463R; max drawdown 43.7R; 97.47% lower -0.716R; 90% upper -0.177R
- TP1 hit: 9 of 104
- Control (random entry, same month, side and distances): N 104; mean -0.111R; trade minus control mean -0.289R; 90% lower bound -0.639R

Side results (never change a verdict):
- long: N 35; mean -0.274R; median -1.122R; SD 1.994R; win 17.1%; mean without best -0.463R; max drawdown 21.1R; 97.47% lower -0.881R; 90% upper +0.166R; control mean +0.266R
- short: N 69; mean -0.463R; median -1.100R; SD 1.640R; win 17.4%; mean without best -0.560R; max drawdown 32.0R; 97.47% lower -0.818R; 90% upper -0.203R; control mean -0.302R
- TP2 (-0.618) stretch exit, same entries: N 104; mean -0.551R; median -1.114R; SD 1.659R; win 14.4%; mean without best -0.639R; max drawdown 59.5R; 97.47% lower -0.842R; 90% upper -0.342R
- spread $1.00: N 104; mean -0.514R; median -1.203R; SD 1.765R; win 17.3%; mean without best -0.577R; max drawdown 55.5R; 97.47% lower -0.832R; 90% upper -0.290R
- spread 0.012% of price: N 104; mean -0.350R; median -1.064R; SD 1.758R; win 17.3%; mean without best -0.414R; max drawdown 38.5R; 97.47% lower -0.665R; 90% upper -0.128R
- literal bid/ask triggers (own entries): N 75; mean -0.424R; median -1.000R; SD 1.523R; win 16.0%; mean without best -0.508R; max drawdown 33.9R; 97.47% lower -0.739R; 90% upper -0.194R
- Ran beyond B before the stop or time exit: -0.27 8.7%; -0.618 2.9%; -1.0 1.9%
- news in hold: N 0
- no news in hold: N 104; mean -0.400R; median -1.101R; SD 1.760R; win 17.3%; mean without best -0.463R; max drawdown 43.7R; 97.47% lower -0.716R; 90% upper -0.177R
- with 13-week direction: N 33; mean -0.289R; median -1.122R; SD 1.955R; win 18.2%; mean without best -0.491R; max drawdown 16.8R; 97.47% lower -0.888R; 90% upper +0.152R
- against 13-week direction: N 66; mean -0.395R; median -1.092R; SD 1.724R; win 18.2%; mean without best -0.495R; max drawdown 28.2R; 97.47% lower -0.778R; 90% upper -0.118R
- entries 3-9 PM PT: N 11; mean -1.153R; median -1.170R; SD 0.068R; win 0.0%; mean without best -1.164R; max drawdown 12.7R
- entries 9 PM-3 AM PT: N 32; mean -0.271R; median -1.094R; SD 1.731R; win 25.0%; mean without best -0.443R; max drawdown 12.7R; 97.47% lower -0.802R; 90% upper +0.134R
- entries 3-9 AM PT: N 31; mean +0.092R; median -1.091R; SD 2.358R; win 22.6%; mean without best -0.110R; max drawdown 12.4R; 97.47% lower -0.681R; 90% upper +0.640R
- entries 9 AM-3 PM PT: N 30; mean -0.769R; median -1.116R; SD 1.186R; win 10.0%; mean without best -0.951R; max drawdown 23.1R; 97.47% lower -1.107R; 90% upper -0.478R
- hours from order to entry: median 4; reward:risk at entry median 3.98; exits stop 84, target 9, time 11

