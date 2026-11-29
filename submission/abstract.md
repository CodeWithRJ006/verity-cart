# VERITY-CART: a seller whose price can move but whose rules cannot

## Impact

A merchant that lets an agent negotiate needs one guarantee: the price can change, the merchant's rules cannot. VERITY-CART never offers a line below its floor or above list, states nothing the catalogue does not support, and cannot be talked into a different price, because buyer text never reaches the code that sets prices.

## Cost estimate

The seller is a deterministic, standard-library-only Python 3.9 class. It makes no model or network call at runtime, so inference cost per negotiation is zero. Per-turn latency (1,544 calls over 210 negotiations, public buyers): p50 0.30 ms, p95 0.58 ms; peak Python allocation 0.43 MB (tracemalloc; process memory not measured). Estimate: about 2.3 ms compute per negotiation.

## Innovation

1. Text-isolated decision core: the strategy sees only a typed summary of structured fields (round, bid ratio, validity flags), never free text.

2. Independent exit gate: imports no strategy or repair code and rechecks floor, list, stock, quantity and duplicates on every offer and accept. A failed check falls back to a re-validated last offer, then to a walk-away.

3. Fixed message templates, checked by a port of the kit's text rules.

4. Total-preserving re-slice of a buyer's total across lines within floors. On evaluation seeds it changed 3 of 840 negotiations: mean +0.01, 95% CI 0.00 to 0.02, not distinguishable from zero.

5. A parametric buyer arena with deliberately faulty control sellers that the tests must catch.

## Build summary

Pipeline: parser, state, strategy, repair, gate, renderer, text check. The target price falls from list to the bundle floor by round 7, a bid at or above the target is taken (accepted if valid as made, otherwise countered at its total), and round 10 takes any bid at or above the floor, else offers the floor or walks away. 299 tests pass at tag v1.0.1-freeze. After the first freeze we found that a bid with malformed lines could be accepted from its cleaned items, a deal the kit voids. Such bids are no longer accepted. On the real pipeline, public seeds 0, 7, 8 and 9 (840 negotiations) give identical per-negotiation scores before and after the fix.

## Results

On ten sealed seeds (20-29), run once on tag v1.0-freeze, the mean score was 50.19 against 46.14 for the kit example seller: paired difference +4.05, 95% CI 3.54 to 4.58. There were 0 policy and 0 truth violations on every seed, and 0 deadlocks against 249. On evaluation seeds 0, 7, 8 and 9 (tag v1.0.1-freeze, public buyers) the mean was 50.7 against 47.0 for the baseline (+3.69, 95% CI 2.88 to 4.56), with deadlocks falling from 88 to 1. Limits: the buyers are the kit's three public bots, not LLM buyers; the sealed run's metadata records no implementation name (the tagged code defaults to the real pipeline); the sealed run was not repeated after the later fix; a global re-tune, judged partly on the evaluation seeds, was not adopted.
