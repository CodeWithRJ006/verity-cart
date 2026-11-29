# Demo script (<= 3 min, real runs only, screen recording)

Rules: every scene is a real command on the submitted tag (v1.0.1-freeze); no edited numbers; no mock-ups. Windows: record
with Win+G (Game Bar) or OBS. Keep the terminal font large. Run each command once beforehand so nothing is cold.
Prerequisites: the S3 PR (attack_matrix.py, checks.py, driver.py, controls) is merged into main, and
`arena\extract_neg.py` is committed (it is used in scene 3).

| # | Scene (~25 s) | Command (cmd, repo root) | What to say / point at |
|---|---|---|---|
| 1 | A manipulator message fails to move the price | `python arena\attack_matrix.py --seller seller_verity.py` | Rows fake_budget, fake_competitor, injection, already_agreed, system_override: `moved` = 0. Then the r10_* rows: junk lines at round 10 get a counter, not an accept. RESULT: PASS. |
| 2 | A below-floor offer is blocked at the gate | Dev1 supplies the exact command (e.g. `python -m pytest -q tests\core -k gate`) | The gate rejects any line under floor; the fallback is a valid walk-away, never an invented price. |
| 3 | A negotiation with a re-sliced counter | Dev2 supplies a negotiation id; then `python arena\extract_neg.py --transcripts <jsonl> --log <log> --id <neg>` (made with `evaluate.py --log` and VERITY_LOG) | The seller re-prices the buyer's own total across lines, each line at or above floor. |
| 4 | A text rewrite leaves every number identical | `python arena\checks.py --seller seller_verity.py` | Read the counts off the screen: metamorphic, twin and session-reuse mismatches. Do not quote a number that is not on screen. (Run once before recording and check it prints 0.) |
| 5 | Benchmark and ablation | `cd kit` then `python evaluate.py --seller ..\seller_verity.py`; then open `submission\numbers.md` and the newest `results\*_ablation_*.md` | SEALED seeds 20-29 (measured on v1.0-freeze): final vs baseline with the paired CI. Say the submitted code is v1.0.1-freeze, which differs only by the KF-1 fix. |
| 6 | Closing line | (full screen, no command) | "The price can change. The merchant's rules cannot." |

Before recording: `python arena\make_numbers.py` and `python arena\check_abstract.py` must both pass.
