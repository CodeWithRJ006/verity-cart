# Known failures

## KF-1: acceptance of a buyer bid that contains an invalid or duplicate line (class)

**Status: fixed in v1.0.1-freeze (PR #34 = 5bd4f41, tag cut by Dev1). Measured on v1.0-freeze (fbf77cc), where it was open.**
SEALED stays tied to v1.0-freeze (fbf77cc) and was not re-run. The sealed numbers describe the code before this fix.

### Class
At round 10, with a bid at or above the floor, the seller answered ACCEPT to a buyer counter that also held a
junk or duplicate line. The harness validates the buyer's raw bid, so the junk line voided the deal.
Line kinds covered by the attack matrix (`r10_*` rows): item_not_dict, bad_sku, unknown_sku, dup_sku, bad_qty, bad_price.

### Original observation (v1.0-freeze, fbf77cc), neg-195
- Round-10 counter [S042@580, S042@1]: the seller replies accept with items [S042@580] (real and baseline alike).
  The harness validates the buyer's raw bid, which contains the 1-rupee line, and voids the deal
  (below_min_margin, over_max_discount on S042 at 1).
- Order dependence: [S042@1, S042@580]: real walks away; baseline counters at 577.
- Control [S042@580]: clean deal in both.
- [S042@580, S042@700] was accepted as [S042@580] with two lines booked and ended in a deal with no violation
  (real and baseline). Noted because the fix changes it: on v1.0.1-freeze it gets a counter.
- Repro (v1.0-freeze): python arena/replay_neg.py --seller seller_verity.py --impl real|baseline
  (needs arena/driver.py from commit a6289e5)
- Output: results/20261129_fbf77cc_replay_neg_real.txt, ..._baseline.txt

### After the fix (v1.0.1-freeze, 5bd4f41), black-box attack matrix
- real and B0 (baseline): all rows PASS, 0 violations; r10_clean reaches ACCEPT at round 10 and ends in a deal;
  the six r10 drop sites end with the buyer walking away.
- echo_dup_one_rupee_last (buyer ramps its counter to list and appends a Rs 1 duplicate-SKU line every round)
  was void_deal with 2 policy violations on real at fbf77cc; now deadlock with 0 violations.
- Output: results/20261129_v101_attack_matrix_real.txt, ..._b0.txt

### Limits
- Scoring effect of the fix is unmeasured.
- The matrix is black-box. It shows the seller's reply, not the internal Decision.
- Public rule-based buyers only; no claim about the hidden LLM buyers.
