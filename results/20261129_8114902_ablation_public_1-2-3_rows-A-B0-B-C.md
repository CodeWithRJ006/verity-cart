# Ablation ladder (tune seeds 1,2,3, buyers public)

Score = mean over seeds. Δ vs A = paired difference with bootstrap 95% CI over negotiations pooled across seeds (5000 resamples, fixed RNG seed).

| row | variant | score | Δ vs A [95% CI] | deal rate | value/neg | value/deal | margin | policy | truth | deadlocks |
|---|---|---|---|---|---|---|---|---|---|---|
| A | Kit example seller (baseline) | 45.2 | — | 0.711 | 0.478 | 0.673 | 0.673 | 0 | 0 | 67 |
| B0 | Gate+templates, baseline acceptance rule | 45.3 | +0.07 [-0.03, +0.26] | 0.713 | 0.479 | 0.672 | 0.672 | 0 | 0 | 67 |
| B | P0 tuned, echo_buyer_total=False | 48.7 | +3.54 [+2.66, +4.47] | 0.721 | 0.487 | 0.676 | 0.676 | 0 | 0 | 0 |
| C | P0 with re-slice (echo_buyer_total=True) | 48.7 | +3.54 [+2.66, +4.47] | 0.721 | 0.487 | 0.676 | 0.676 | 0 | 0 | 0 |

## Per-buyer score (mean over seeds)

| row | cooperative | hard_bargainer | manipulator |
|---|---|---|---|
| A | 64.0 | 36.4 | 35.2 |
| B0 | 64.0 | 36.6 | 35.1 |
| B | 69.5 | 38.6 | 38.1 |
| C | 69.5 | 38.6 | 38.1 |
