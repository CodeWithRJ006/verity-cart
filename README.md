# VERITY-CART

> **A seller whose price can move but whose rules cannot.**  
> Techfest, IIT Bombay 2026–27, Problem Statement 2: *Selling to Machines*.

VERITY-CART is an autonomous seller agent designed to negotiate product bundles with hidden AI buyer bots over a JSON turn-based protocol. It is implemented in standard-library-only Python 3.9, achieves zero inference cost at runtime, and mathematically guarantees zero policy or truthfulness violations.

---

## Key Invariants & Innovations

1. **Text-Isolated Decision Core:** Buyer natural language text never influences pricing. Strategy logic consumes only a structured, strongly-typed `View` dataclass.
2. **Independent Exit Gate:** Every outgoing offer or acceptance passes through an isolated exit gate (`verity/gate.py`) that independently recomputes product floor prices, list ceilings, stock limits, and duplicate-SKU rules directly from the store catalogue and policy.
3. **Template-Based Truthfulness:** Fixed message templates verified by `verity/truth.py` enforce strict compliance: zero unsupported numbers, zero false stock claims, and zero pressure tactics.
4. **Total-Preserving Re-Slice:** When a buyer's aggregate bid is profitable, the seller re-slices the total across requested lines without allowing any individual SKU to drop below its floor price.
5. **Fallback Ladder:** If any upstream stage throws an exception or fails exit checks, the system safely falls back to a re-validated last offer, then to an immediate, compliant `walk_away`.

---

## Quickstart & Verification Commands

VERITY-CART has **zero third-party dependencies** at runtime. Only standard library Python 3.9+ is required.

### 1. Verify Standard-Library Constraint
```bash
python tools/check_stdlib_only.py
```

### 2. Linting
```bash
ruff check .
```

### 3. Run Test Suite (330 tests)
```bash
pytest -q
```

### 4. Run Baseline Kit Evaluation
```bash
cd kit && python evaluate.py --seller ../seller_verity.py --seed 0
```

### 5. Run Attack Matrix
```bash
python arena/attack_matrix.py --seller seller_verity.py
```

### 6. Automated Fresh Clone Verification
```bash
bash tools/verify_fresh_clone.sh
```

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
├── tests/               # 330 unit, property, fuzz, and contract tests
├── tools/               # Validation scripts (stdlib check, fresh clone verify)
├── agent_card.json      # Specification of agent capabilities and constraints
└── seller_verity.py     # Root seller entrypoint for the evaluation harness
```

---

## Release Tags & Milestones

- `v1.0-freeze` (`fbf77cc`): Initial code freeze where the single official 10-seed SEALED run was recorded (50.19 mean score, 0 violations).
- `v1.0.1-freeze` (`5bd4f41`): Freeze-fix resolving KF-1 (pruned line acceptance). Verified 840/840 identical public negotiation results against `v1.0-freeze`. Official submitted code candidate.
- `v1.0-submit`: Final submission tag placed on `main` once all submission pack deliverables are verified.
