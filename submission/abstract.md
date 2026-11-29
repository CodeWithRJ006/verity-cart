# VERITY-CART: a seller whose price can move but whose rules cannot

## Impact

A merchant that lets an agent negotiate needs one guarantee: the price can change, the merchant's rules cannot. VERITY-CART never offers a line below its floor or above list, states nothing the catalogue does not support, and cannot be talked into a different price, because buyer text never reaches the code that sets prices.

## Cost estimate

The seller is a deterministic, standard-library-only Python 3.9 class. It makes no model or network call at runtime, so inference cost per negotiation is zero. Per-turn latency (1,544 calls over 210 negotiations, public buyers): p50 0.30 ms, p95 0.58 ms; peak Python allocation 0.43 MB (tracemalloc; process memory not measured). Any hosting figure would be an estimate.

## Innovation

1. Text-isolated decision core: the strategy sees only a typed summary of structured fields (round, bid ratio, validity flags), never free text.

2. Independent exit gate: recomputes floor, list, stock, quantity and duplicates from the catalogue and policy and trusts nothing upstream. A failed check falls back to a re-validated last offer, then to a walk-away.

3. Fixed message templates, checked by a port of the kit's text rules.

4. Total-preserving re-slice of a buyer's total across lines within floors. Measured effect: 50.7 with and without it on held-out seeds, not distinguishable from zero.

5. A parametric buyer arena with deliberately faulty control sellers that the tests must catch.

## Build summary

Pipeline: parser, state, strategy, repair, gate, renderer, text check. The target price falls from list to the bundle floor by round 7, a bid at or above the target is accepted, and round 10 is a final-offer decision. 299 tests pass at tag v1.0.1-freeze. After the first freeze we found, by execution, that a bid with malformed lines could be accepted from its cleaned items while the kit books the raw items and voids the deal. The parser now flags pruned lines and such bids are countered. On the real pipeline, public seeds 0, 7, 8 and 9 (840 negotiations) give identical per-negotiation results before and after the fix.

## Results

On ten sealed seeds (20-29), run once on tag v1.0-freeze, the mean score was 50.19 against 46.14 for the kit example seller: paired difference +4.05, 95% CI 3.54 to 4.58. There were 0 policy and 0 truth violations on every seed, and 0 deadlocks against 249. On held-out seeds 0, 7, 8 and 9 (tag v1.0.1-freeze, public buyers) the mean was 50.7 against 47.0 for the baseline (+3.68, 95% CI 2.88 to 4.54), with deadlocks falling from 88 to 1. Limits: the buyers are the kit's three public bots, not LLM buyers; the run metadata records no implementation name, so the implementation is inferred from the paired difference; the sealed run was not repeated after the later fix; a global re-tune was tested and not adopted.

## Number to source

| Number | Source |

|---|---|

| 50.19 mean, per seed 51.41, 49.51, 48.76, 48.69, 47.15, 52.09, 51.26, 49.70, 51.85, 51.47 | results/sealed_fbf77cc.json, final.per_seed[*].score |

| 46.14 mean, per seed 48.00, 45.21, 44.23, 44.53, 41.71, 48.12, 47.92, 44.87, 48.92, 47.89 | same file, baseline.per_seed[*].score |

| +4.05, CI 3.54 to 4.58 | same file, delta_vs_baseline |

| 0 / 0 violations, 0 deadlocks | same file, final.per_seed[*].policy, truth, deadlocks |

| 249 baseline deadlocks | same file, sum of baseline.per_seed[*].deadlocks |

| impl recorded as None | same file, final.impl; results/SEALED_RUN.json |

| 50.7 vs 47.0, +3.68 [2.88, 4.54], deadlocks 88 to 1, re-slice row 50.7 | results/20261129_8114902_ablation_public_0-7-8-9_rows-A-B0-B-C.json and .md (rows A, B, C; seller from clean worktree of v1.0.1-freeze) |

| 48.7 vs 45.2 on tuning seeds 1,2,3 (not held out) | results/20261129_8114902_ablation_public_1-2-3_rows-A-B0-B-C.json and .md |

| p50 0.30 ms, p95 0.58 ms, 1,544 calls; peak Python allocation 0.43 MB | results/20261129_100922_8114902_perf_v101.json (impl and tag not recorded in the file) |

| 299 tests | pytest at 5bd4f41 (run 2026-11-29) |

| 840 negotiations identical before/after fix | results/20261129_fbf77cc_d2_prune_pre.json vs results/20261129_8114902_d2_prune_post.json, per_negotiation (all keys except git_sha, label equal) |
