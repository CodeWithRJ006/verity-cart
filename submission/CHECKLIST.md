# Submission checklist (target: submit Mon 30 Nov ~6 PM IST; portal closes 11:59 PM IST)

Two tags matter. `v1.0-freeze` (fbf77cc) is where the SEALED run was measured. `v1.0.1-freeze` (5bd4f41, PR #34) is the
submitted code: it fixes KF-1 (docs/known_failures.md). Dev2 measured 0 of 840 public negotiations differ between them.
The abstract must say which tag each number was measured on.

## Before anything is uploaded
- [ ] Team registration confirmed (closes 30 Nov 11:59 PM IST)
- [ ] Re-read `kit/README.md` (29 Nov): weights, schema or rules changed? If yes, re-run everything
- [ ] `python arena\make_numbers.py` -> `submission/numbers.md`, `cost_estimate.md` regenerated from `results/`
- [ ] `submission/abstract.md` <= 500 words (Dev2 drafts)
- [ ] `python arena\check_abstract.py` -> RESULT: PASS (every number comes from `results/*.json`; allow-list only for non-results)
- [ ] `submission/doubt_portal.md` answers filled in
- [ ] Architecture note (1 page): diagram (Dev1) + text (Dev2)
- [ ] `agent_card.json` and README commands (Dev1); fresh-clone verify (`tools/verify_fresh_clone.sh`) passes

## Evidence pack (Drive folder, "anyone with the link")
- [ ] abstract.md, architecture note, cost_estimate.md, numbers.md
- [ ] SEALED result `results/sealed_fbf77cc.json` (measured on v1.0-freeze, once; marker `results/SEALED_RUN.json`)
- [ ] Ablation on v1.0.1-freeze: `results/20261129_8114902_ablation_public_*_rows-A-B0-B-C.md` (+ provenance in the .json)
- [ ] Perf on v1.0.1-freeze: `results/20261129_100922_8114902_perf_v101.json`
- [ ] Attack matrix on v1.0.1-freeze: `results/20261129_v101_attack_matrix_real.txt` and `_b0.txt`
- [ ] Known failures: `docs/known_failures.md` (KF-1 as a class, fixed in v1.0.1-freeze, scoring effect unmeasured)
- [ ] Personas report `results/lopo.md`, labelled "live LLM, non-reproducible" (spike and example_seller only, not real)
- [ ] Default-run transcript from `--log`
- [ ] Demo video (<= 3 min, real run only)
- [ ] Stdlib-only note (no model or network call at runtime)

## Final checks
- [ ] Open the Drive link in a private window, logged out; test on a phone
- [ ] Tag `v1.0-submit` placed by Dev1; `v1.0-freeze` and `v1.0.1-freeze` unchanged
- [ ] Submit by ~6 PM, not at 11:50 PM; screenshot the confirmation
