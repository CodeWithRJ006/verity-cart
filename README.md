# VERITY-CART

> **A seller whose price can move but whose rules cannot.**  
> Techfest, IIT Bombay 2026-27, Problem Statement 2: *Selling to Machines*.

VERITY-CART is an autonomous seller agent designed to negotiate product bundles with hidden AI buyer bots over a JSON turn-based protocol. It is implemented in standard-library-only Python 3.9, achieves zero inference cost at runtime, and checks floor, list, stock and text on outgoing offers; 0 policy and 0 truth violations in the recorded runs on the submitted code.

---

## Key Invariants & Innovations

1. **Text-Isolated Decision Core:** Buyer natural language text never influences pricing. Strategy logic consumes only a structured, strongly-typed `View` dataclass.
2. **Independent Exit Gate:** Every outgoing offer or acceptance passes through an isolated exit gate (`verity/gate.py`) that independently recomputes product floor prices, list ceilings, stock limits, and duplicate-SKU rules directly from the store catalogue and policy.
3. **Template-Based Truthfulness:** Fixed message templates verified by `verity/truth.py` enforce strict compliance: zero unsupported numbers, zero false stock claims, and zero pressure tactics.
4. **Total-Preserving Re-Slice:** When a buyer's aggregate bid is at or above the current target (or round 10) and at or above the bundle floor, the seller re-slices the total across requested lines without allowing any individual SKU to drop below its floor price.
5. **Fallback Ladder:** If any upstream stage throws an exception or fails exit checks, the system safely falls back to a re-validated last offer, then to an immediate, compliant `walk_away`.

---

## Quickstart & Verification Commands

VERITY-CART has **zero third-party dependencies** at runtime. Only standard library Python 3.9+ is required.

### 1. Verify Standard-Library Constraint
```bash
python tools/check_stdlib_only.py
```
*Expected output:* `OK: All imports in verity are stdlib-only.`

### 2. Linting
```bash
ruff check .
```
*Expected output:* `All checks passed!`

### 3. Run Test Suite (339 tests)
```bash
pytest -q
```
*Expected output:* `339 passed in ~4m` (or faster without Hypothesis fuzzing).

### 4. Run Baseline Kit Evaluation (Seed 0)
- **Linux / macOS:**
  ```bash
  (cd kit && python evaluate.py --seller ../seller_verity.py --seed 0)
  ```
- **Windows (PowerShell 5.1 / 7):**
  ```powershell
  cd kit; python evaluate.py --seller ../seller_verity.py --no-baseline --seed 0
  ```
  *(Note: On Windows native Python, use `;` instead of `&&` in PowerShell 5.1, and pass `--no-baseline` due to kit harness `load_class` splitting drive-letter colons like `C:\`).*

*Expected results on Seed 0 (from `results/ci_seed0.txt`):*
- **SCORE:** `51.9`
- **Deal rate:** `0.771` (feasible deal rate: `1.000`)
- **Margin kept:** `0.674`
- **Policy violations:** `0`
- **Truth violations:** `0`
- **Deadlocks:** `1`

### 5. Run Black-Box Attack Matrix
```bash
python arena/attack_matrix.py --seller seller_verity.py
```
*Expected output:* All 25 attack scenarios PASS, `0 violations`, ending with `RESULT: PASS`.

### 6. Automated Fresh Clone Verification
```bash
bash tools/verify_fresh_clone.sh [TAG_OR_COMMIT]
```
*Clones the repository into an isolated temporary directory, runs stdlib check, ruff, pytest, the attack matrix, and kit evaluation on seed 0, and asserts 0 policy/truth violations.*

---

## Repository Structure

```text
├── verity/              # Core seller implementation (Python 3.9 stdlib only)
│   ├── seller.py        # Main Seller class and fallback ladder
│   ├── gate.py          # Independent exit gate validator
│   ├── truth.py         # Outgoing text truthfulness auditor
│   ├── parser.py        # JSON parser and line-pruning detector
│   ├── state.py         # State manager and View builder
│   ├── strategy.py      # Concession curve and decision logic
│   ├── repair.py        # Total-preserving re-slice engine
│   └── envelope.py      # Store and policy wrapper
├── arena/               # Evaluation harness, attack matrix, and benchmarks
├── experiments/         # Local evaluation runner and tuner
├── kit/                 # Official IIT Bombay problem statement starter kit
├── results/             # Sealed run, ablation, and performance evidence
├── submission/          # Submission deliverables (abstract, architecture note, checklist)
├── tests/               # 339 unit, property, fuzz, and contract tests
├── tools/               # Validation scripts (stdlib check, fresh clone verify)
├── agent_card.json      # Specification of agent capabilities and constraints
└── seller_verity.py     # Root seller entrypoint for the evaluation harness
```

---

## Release Tags & Milestones

- `v1.0-freeze` (`fbf77cc`): Initial code freeze where the single official 10-seed SEALED run was recorded (50.19 mean score, 0 violations).
- `v1.0.1-freeze` (`5bd4f41`): Freeze-fix resolving KF-1 (pruned line acceptance). Verified 840/840 identical public negotiation results against `v1.0-freeze`. Official submitted code candidate.
- `v1.0-submit`: Final submission tag placed on `main` once all submission pack deliverables are verified via `tools/verify_fresh_clone.sh`.
