# VERITY-CART Architecture Note

## 1. System Overview

VERITY-CART is a deterministic, standard-library-only Python 3.9 seller agent built for **IIT Bombay Techfest 2026–27 Problem Statement 2 (Selling to Machines)**.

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
- Distills the negotiation into a typed `View` dataclass (round, bid-to-floor ratios, item counts, validity flags).

### B. Strategy & Repair (`verity/strategy.py`, `verity/repair.py`)
- Target curve concession: offers begin at catalogue list price and decline gracefully to bundle floor by round 7.
- If a buyer's aggregate bid meets the bundle floor, `repair.py` re-slices the total across line items preserving the total while guaranteeing no SKU falls below its individual floor.
- Round 10 closes on any bid at or above floor; otherwise concessions drop to walk-away slack (`0.97`) or safely exit.

### C. Independent Exit Gate (`verity/gate.py`)
- Completely decoupled from strategy and repair.
- Direct catalogue & policy validation:
  $$\text{floor}(s) = \left\lceil \max\left(\frac{\text{cost}}{1 - \text{min\_margin}}, \text{price} \cdot (1 - \text{max\_discount})\right) \right\rceil$$
- Re-verifies inventory availability, quantity bounds, duplicate SKUs, and price boundaries on every turn.

### D. Renderer & Truth Verifier (`verity/renderer.py`, `verity/truth.py`)
- Formats messages using rigid templates.
- Enforces strict zero-violation truthfulness: checks that every cited number is in play, stock counts are exact, and bans all urgency or pressure phrases ("hurry", "expires today", "someone else wants it") and hidden fees.

### E. Fallback Ladder
- If any stage throws or fails validation, the seller falls back to re-validating its last legitimate offer. If inventory changed and the last offer is no longer valid, it executes a clean, compliant `walk_away`.
