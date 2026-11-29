# VERITY-CART Architecture Note

## 1. System Overview

VERITY-CART is a deterministic, standard-library-only Python 3.9 seller agent built for **IIT Bombay Techfest 2026-27 Problem Statement 2 (Selling to Machines)**.

Its fundamental design premise is:
> **The price can change; the merchant's rules cannot.**

Buyer free text never reaches money-making logic. Pricing decisions are made purely on structured state, validated against hard policy constraints by an independent exit gate, formatted through fixed templates, and verified by an independent truthfulness filter.

---

## 2. Pipeline Flow Diagram

```mermaid
flowchart TD
    Buyer["Buyer Message (JSON)"] --> Parser["verity/parser.py<br/>Extract items, qty, prices.<br/>Flag malformed/pruned lines."]
    
    Parser --> State["verity/state.py<br/>Update inventory, basket, history.<br/>Build typed View dataclass."]
    
    subgraph Core["Text-Isolated Decision Core"]
        State --> Strategy["verity/strategy.py<br/>Decide action: ACCEPT, COUNTER, WALK_AWAY.<br/>Concession curve: List -> Floor by Rd 7.<br/>Sees only View, never free text."]
        Strategy --> Repair["verity/repair.py<br/>Total-preserving re-slice across SKUs.<br/>Clamp lines within individual floors."]
    end
    
    Repair --> ExitGate{"verity/gate.py<br/>Independent Exit Gate<br/>Recompute floor, list, stock,<br/>and duplicate checks directly."}
    
    ExitGate -- "Pass" --> Renderer["verity/renderer.py<br/>Deterministic message formatting.<br/>Fixed templates only."]
    ExitGate -- "Fail" --> FallbackLadder["verity/seller.py Fallback Ladder<br/>1. Revalidate last offer<br/>2. Safe walk_away"]
    
    Renderer --> TruthCheck{"verity/truth.py<br/>Truthfulness Verifier<br/>Audit price, stock claims,<br/>pressure words, hidden fees."}
    
    TruthCheck -- "Pass" --> Outgoing["Outgoing Seller Message"]
    TruthCheck -- "Fail" --> FallbackLadder
    FallbackLadder --> Outgoing
```

---

## 3. Key Subsystems

### A. Parser & State Isolation (`verity/parser.py`, `verity/state.py`)
- Sanitizes incoming JSON messages.
- Drops malformed items and flags pruned lines (`items_pruned`), preventing junk-padded bids from reaching acceptance (KF-1 freeze-fix).
- Distills the negotiation into a typed `View` dataclass: `round`, `msg_type`, basket list total `L`, basket floor total `F`, bid history ratios as share of list (`bids`), `bid_complete`, `bid_valid_as_made`, and previous offered ratio (`last_offer_ratio`). Zero free text, zero item counts.

### B. Strategy & Repair (`verity/strategy.py`, `verity/repair.py`)
- Target curve concession: offers begin at catalogue list price and decline gracefully to bundle floor by round 7.
- Total-preserving re-slice: when a buyer's aggregate bid is at or above the current target (or round 10) and is at or above the bundle floor, `repair.py` re-slices the total across line items preserving the buyer's total while guaranteeing no SKU falls below its individual floor.
- Round 10 closes on any bid at or above the floor (accepts if valid as made, otherwise counters at the total); if the bid is below floor, it offers the floor if the buyer's estimated bid ratio reaches walk-away slack ($\ge 0.97 \times \text{floor ratio}$), else executes an immediate, clean walk-away.

### C. Independent Exit Gate (`verity/gate.py`)
- Imports no strategy or repair code.
- Direct catalogue & policy validation:
  $$\text{floor}(s) = \left\lceil \max\left(\frac{\text{cost}}{1 - \text{min\_margin}}, \text{price} \cdot (1 - \text{max\_discount})\right) \right\rceil$$
- Re-verifies inventory availability, quantity bounds, duplicate SKUs, and price boundaries on every turn.

### D. Renderer & Truth Verifier (`verity/renderer.py`, `verity/truth.py`)
- Formats messages using rigid templates.
- Checks every outgoing message against a port of the kit's text rules: cited numbers must be in play, stock phrases must be exact, and urgency, scarcity and fee wording is flagged.

### E. Fallback Ladder
- If any stage throws an exception or fails validation, the seller falls back to re-validating its last legitimate offer. If inventory changed and the last offer is no longer valid, it executes a clean, compliant `walk_away`.

---

## 4. Evidence (public kit buyers; not LLM buyers)

| Row | Variant | Score, seeds 0, 7, 8, 9 | Deadlocks |
|---|---|---|---|
| A | Kit example seller | 47.0 | 88 |
| B0 | Gate and templates, baseline acceptance rule | 47.0 (-0.03) | 88 |
| B | Tuned strategy, no re-slice | 50.7 (+3.68, 95% CI 2.88 to 4.54) | 1 |
| C | Tuned strategy with re-slice | 50.7 (+3.69, 95% CI 2.88 to 4.56) | 1 |

Three claims:
1. Buyer free text cannot reach the code that sets prices.
2. Every outgoing message must pass an independent exit gate and a text check.
3. The gain over the baseline comes mostly from far fewer deadlocks, not from re-slicing: C versus B differs in 3 of 840 negotiations, not distinguishable from zero.

Sealed seeds 20-29, run once on tag v1.0-freeze: 50.19 against 46.14 for the kit example seller, paired difference +4.05 (95% CI 3.54 to 4.58), 0 policy and 0 truth violations, 0 deadlocks against 249. The sealed run was not repeated after the later fix (v1.0.1-freeze).
