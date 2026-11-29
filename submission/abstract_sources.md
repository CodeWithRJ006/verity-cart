# Abstract: number to source

| Number | Source |
|---|---|
| 50.19 mean, per seed 51.41, 49.51, 48.76, 48.69, 47.15, 52.09, 51.26, 49.70, 51.85, 51.47 | results/sealed_fbf77cc.json, final.per_seed[*].score |
| 46.14 mean, per seed 48.00, 45.21, 44.23, 44.53, 41.71, 48.12, 47.92, 44.87, 48.92, 47.89 | same file, baseline.per_seed[*].score |
| +4.05, CI 3.54 to 4.58 | same file, delta_vs_baseline |
| 0 / 0 violations, 0 deadlocks | same file, final.per_seed[*].policy, truth, deadlocks |
| 249 baseline deadlocks | same file, sum of baseline.per_seed[*].deadlocks |
| impl recorded as None; the tagged code defaults to real | results/sealed_fbf77cc.json, final.impl; verity/registry.py and verity/seller.py at tag v1.0-freeze; arena/run_arena.py at that tag drops inherited VERITY_ variables |
| 50.7 vs 47.0, +3.69 [2.88, 4.56], deadlocks 88 to 1 | results/20261129_8114902_ablation_public_0-7-8-9_rows-A-B0-B-C.json and .md, rows A and C (seller from clean worktree of v1.0.1-freeze) |
| 3 of 840 changed, mean +0.01, CI 0.00 to 0.02 | same JSON file, per_negotiation of rows B and C, compared with paired_bootstrap in arena/stats.py (default settings) |
| 48.7 vs 45.2 on tuning seeds 1,2,3 (not held out) | results/20261129_8114902_ablation_public_1-2-3_rows-A-B0-B-C.json and .md |
| p50 0.30 ms, p95 0.58 ms, 1,544 calls; peak Python allocation 0.43 MB | results/20261129_100922_8114902_perf_v101.json (impl and tag not recorded in the file) |
| 299 tests | pytest at 5bd4f41 (run 2026-11-29) |
| 840 negotiations identical before/after fix | results/20261129_fbf77cc_d2_prune_pre.json vs results/20261129_8114902_d2_prune_post.json, per_negotiation (all keys except git_sha, label equal) |
| 2.3 ms compute per negotiation (estimate) | same perf file, overall.mean_ms x overall.calls / n_negotiations |
| global re-tune judged partly on evaluation seeds, not adopted | experiments/LOG.md, entries of 2026-11-26 and 2026-11-28 |
