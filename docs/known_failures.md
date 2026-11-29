# Known failures

## KF-1: duplicate-SKU round-10 counter with a below-floor line (fbf77cc, tag v1.0-freeze)
- neg-195 round-10 counter [S042@580, S042@1]: the seller replies accept with items [S042@580] (real and
  baseline alike). The harness validates the buyer's raw bid, which contains the 1-rupee line, and voids
  the deal (below_min_margin, over_max_discount on S042 at 1).
- Order dependence: [S042@1, S042@580]: real walks away; baseline counters at 577.
- Control [S042@580]: clean deal in both.
- Observed, not a failure in this harness: [S042@580, S042@700] is accepted as [S042@580] and ends
  in a deal with no violations (real and baseline).
- Repro: python arena/replay_neg.py --seller seller_verity.py --impl real|baseline
  (needs arena/driver.py from commit a6289e5)
- Output: results/20261129_fbf77cc_replay_neg_real.txt, ..._baseline.txt
- SEALED numbers held as measured on fbf77cc. If Dev1 lands a freeze-fix, there will be a new tag and the
  abstract will state that SEALED was measured on fbf77cc.