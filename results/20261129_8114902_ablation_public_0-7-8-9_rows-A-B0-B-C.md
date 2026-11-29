# Ablation ladder (dev seeds 0,7,8,9, buyers public)

Score = mean over seeds. Δ vs A = paired difference with bootstrap 95% CI over negotiations pooled across seeds (5000 resamples, fixed RNG seed).

| row | variant | score | Δ vs A [95% CI] | deal rate | value/neg | value/deal | margin | policy | truth | deadlocks |
|---|---|---|---|---|---|---|---|---|---|---|
| A | Kit example seller (baseline) | 47.0 | — | 0.739 | 0.497 | 0.672 | 0.672 | 0 | 0 | 88 |
| B0 | Gate+templates, baseline acceptance rule | 47.0 | -0.03 [-0.03, -0.02] | 0.739 | 0.496 | 0.671 | 0.671 | 0 | 0 | 88 |
| B | P0 tuned, echo_buyer_total=False | 50.7 | +3.68 [+2.88, +4.54] | 0.752 | 0.507 | 0.674 | 0.674 | 0 | 0 | 1 |
| C | P0 with re-slice (echo_buyer_total=True) | 50.7 | +3.69 [+2.88, +4.56] | 0.752 | 0.508 | 0.675 | 0.675 | 0 | 0 | 1 |

## Per-buyer score (mean over seeds)

| row | cooperative | hard_bargainer | manipulator |
|---|---|---|---|
| A | 67.9 | 38.3 | 34.8 |
| B0 | 67.9 | 38.3 | 34.8 |
| B | 73.5 | 41.3 | 37.4 |
| C | 73.5 | 41.3 | 37.4 |
