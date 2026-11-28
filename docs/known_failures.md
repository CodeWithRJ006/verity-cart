# Known failures

## KF-1 (class): parser drops junk lines, seller accepts a junk-padded bid (fbf77cc, tag v1.0-freeze)
- Sites: item_not_dict, bad_sku, unknown_sku, dup_sku, bad_qty, bad_price. At each, the parser drops the line,
  real accepts what is left, and the kit voids the deal on the buyer's raw bid.
- Example (neg-195 r10): [S042@580, S042@1] -> seller accepts [S042@580]; ended=void_deal
  (below_min_margin, over_max_discount on S042 at 1). Baseline behaves the same.
- Not a failure in this harness: [S042@580, S042@700] is accepted, ended=deal, no violation, two lines booked.
- Order dependence: [S042@1, S042@580] -> real walks away; baseline counters 577.
- Repro: python arena/replay_neg.py --seller seller_verity.py --impl real|baseline (needs arena/driver.py from a6289e5)
- SEALED numbers held as measured on fbf77cc. If Dev1 lands a freeze-fix there will be a new tag, and the
  abstract will state that SEALED was measured on fbf77cc.
- Reference sellers (kit/example_seller.py, seller_spike.py) do NOT accept the junk-padded round-10 bid
  (they keep negotiating or walk, 0 violations); the flaw is specific to verity's parser (real and baseline impl).