# Strategy specification (current behaviour)

This document describes `verity/strategy.py` and `verity/config.py` as they
exist today. It documents behaviour; it does not propose changes. Every
`file:line` reference below was taken from the file named at that line in this
repository.

## 1. Scope and trust boundary

`Strategy.decide(view) -> Decision` is a pure function of the `View` argument
and the `Config` stored on the instance. It performs no I/O, reads no
environment variables, and uses no randomness.

Fields of `View` read by `decide` (`verity/contracts.py:43-50`,
`verity/strategy.py:14-17`):

- `round`
- `L` (basket list total, integer rupees)
- `F` (basket floor total, integer rupees)
- `bids` (list of usable complete bid ratios)
- `bid_complete`
- `bid_valid_as_made`
- `last_offer_ratio`

`View.msg_type` exists in the contract but is not read by `decide` (grep of
`verity/strategy.py` shows no use of `msg_type`).

Fields of `Decision` returned (`verity/contracts.py:35-39`):

- `action` (`Action.ACCEPT`, `Action.COUNTER`, `Action.WALK_AWAY`)
- `total` (integer rupees, or `None`)
- `mode` (`Mode.AT_MOST` by default, or `Mode.EXACT`)
- `reason` (internal machine code)
- `ratio` (share-of-list float, or `None`)

`Action.ACCEPT` is returned only when `view.bid_valid_as_made` is true
(`verity/strategy.py:138`). The safety of that ACCEPT therefore depends on how
`verity/state.py` computes `bid_valid_as_made`: the strategy does not re-check
the buyer's items or their prices. When `accept_require_complete` is true,
`verity/state.py:174-175` computes the flag with `gate.bid_valid_as_made`;
when it is false, `verity/state.py:176-210` applies its own floor/list/stock
check instead. Both paths see only the parsed (cleaned) items, not the
buyer's raw message. Since the fix in section 9, `verity/state.py:212-215`
forces the flag to false when the parser pruned any raw line
(`items_pruned`). `verity/seller.py:118-128` re-checks `parsed.items` with
`gate.bid_valid_as_made` and emits `accept` with `items: parsed.items`; it
also gates the cleaned message, not the raw one. The kit books the buyer's
raw last items on an accept (`kit/harness.py:232,250-256`), so these checks
are only as strong as the guarantee that the cleaned items equal the raw
items. `items_pruned` enforces that guarantee.

## 2. Notation

- `F` = basket floor total (integer rupees).
- `L` = basket list total (integer rupees), with `L > 0` in all non-degenerate
  calls.
- `r` = `view.round`.
- `R_MAX` = `cfg.max_round` (`verity/strategy.py:66`).
- `f` = floor ratio `F / L` (`verity/strategy.py:72`).
- `b` = latest bid ratio `view.bids[-1]` (`verity/strategy.py:85`).
- `b_prev` = `view.bids[-2]` when the history has at least two entries.
- `last_o` = `view.last_offer_ratio` (`verity/strategy.py:87`).
- `o` = target ratio computed by `_target` (`verity/strategy.py:37-43`).
- `est` = estimated buyer limit ratio from `_estimate_limit`
  (`verity/strategy.py:45-50`).

## 3. Equations and branches

All branch order below is the order of the `if` statements in
`verity/strategy.py`; earlier branches take precedence.

### 3.1 Target ratio

`_target` (`verity/strategy.py:37-43`):

```
o_raw(r) = 1.0                                             if r <= 1
         = f + (1 - f) * max(0.0, 1 - (r - 1) / cfg.T) ** cfg.e   otherwise
o        = min(o_raw(r), last_o)                            if last_o is not None
         = o_raw(r)                                         otherwise
```

### 3.2 Estimated buyer limit

`_estimate_limit` (`verity/strategy.py:45-50`):

```
inc = max(0.0, b - b_prev)   if len(bids) > 1
    = 0.0                    otherwise
est = b + inc * cfg.g * 2
```

### 3.3 Empty basket

If `L == 0` (`verity/strategy.py:69-70`):

```
Decision(action=WALK_AWAY, reason="empty_basket")
```

`total`, `mode`, and `ratio` keep their defaults (`None`, `AT_MOST`, `None`).

### 3.4 No bids

If `view.bids` is empty and `L > 0` (`verity/strategy.py:75-83`):

```
Decision(action=COUNTER, total=L, mode=AT_MOST, reason="no_bid", ratio=1.0)
```

### 3.5 Round >= R_MAX with bid below floor

If `r >= R_MAX and b < f` (`verity/strategy.py:93-112`):

```
rising = (not cfg.r10_require_rising)
         or (len(bids) >= 2 and bids[-1] > bids[-2])
```

- If `rising and est >= f * cfg.walk_slack`
  (`verity/strategy.py:101`):
  `Decision(action=COUNTER, total=F, mode=AT_MOST, reason="r10_floor", ratio=None)`.
- Otherwise: `Decision(action=WALK_AWAY, reason="r10_walk")`.

The `ratio=None` of the floor offer is the strategy's signal that it supplies
no ratio; `verity/state.py:223-245` then derives `last_offer_ratio` from the
repaired offer rather than leaving it untouched.

`cfg.walk_slack` is the single stored margin; `cfg.r10_close_margin` is the
read-only derived property `1 - cfg.walk_slack` (`verity/config.py:33-36`).

### 3.6 Take rule

`verity/strategy.py:115`:

```
take = (b >= o * (1 - cfg.slack) - 1e-9 or r >= R_MAX) and b * L >= F
```

The `1e-9` term is the only floating-point tolerance in the decision. The
second conjunct requires the latest bid total `b * L` to reach the floor `F`.
Note that at `r >= R_MAX`, `b >= f` implies `b * L >= F` in exact arithmetic,
so `take` is then true. In floating point the product `b * L` can in principle
differ from `F` by one ulp; this is not handled specially.

### 3.7 Markup branch

If `take and r >= R_MAX and cfg.m > 0 and len(bids) > 1`
(`verity/strategy.py:118-133`):

```
inc = max(0.0, bids[-1] - bids[-2])
pr  = min(1.0, b + cfg.m * inc)
total = max(F, min(L, int(pr * L)))
Decision(action=COUNTER, total=total, mode=AT_MOST, reason="markup", ratio=None)
```

`ratio=None` because the strategy supplies no ratio here. This differs from
the spike (`verity/legacy_spike.py:191-195`), which does not update `last_o` in
the markup block: `verity/state.py:223-245` derives the stored ratio from the
repaired offer when `Decision.ratio` is `None`. `verity/state.py:227-229`
documents that as inert at `max_round=10`.

### 3.8 Accept branch

If `take` (`verity/strategy.py:136-139`) and

```
view.bid_valid_as_made and (view.bid_complete or not cfg.accept_require_complete)
```

then:

```
Decision(action=ACCEPT, reason="take_accept", ratio=b)
```

`total` and `mode` keep their defaults (`None`, `AT_MOST`).

### 3.9 Not acceptable as made, echo disabled

If `take` and the accept condition above is false and
`not cfg.echo_buyer_total` (`verity/strategy.py:142-151`):

```
o2    = max(o, f)
total = max(F, min(L, int(o2 * L)))
Decision(action=COUNTER, total=total, mode=AT_MOST, reason="take_counter", ratio=o2)
```

This branch is the "no echo, no re-slice" behaviour.

### 3.10 Not acceptable as made, echo enabled

If `take`, the accept condition is false, and `cfg.echo_buyer_total` is true
(`verity/strategy.py:152-161`):

```
total = max(F, min(L, int(b * L)))
Decision(action=COUNTER, total=total, mode=EXACT, reason="take_echo", ratio=b)
```

Note that this branch can run with `view.bid_valid_as_made` true when
`accept_require_complete` is true and `bid_complete` is false: the accept
branch is blocked on completeness, so the strategy echoes the buyer's total
instead. This is current intended behaviour, exercised by a dedicated example
test.

### 3.11 Normal counter

If `take` is false (`verity/strategy.py:163-173`):

```
o2    = max(o, f)
total = max(F, min(L, int(o2 * L)))
Decision(action=COUNTER, total=total, mode=AT_MOST, reason="counter", ratio=o2)
```

### 3.12 Clamping and integer conversion

Every `COUNTER` total is computed as `max(F, min(L, int(x * L)))`:
`verity/strategy.py:124` (markup), `144` (`take_counter`), `154`
(`take_echo`), `166` (normal counter). The no-bid and r10-floor branches set
`total` to `L` and `F` directly (`verity/strategy.py:79`, `107`).

`int()` truncates toward zero. Because the argument is a non-negative float in
all branches, this is floor for the practical inputs. The `max(F, ...)` clamp
guarantees a `COUNTER` total is never below the floor; the `min(L, ...)` clamp
guarantees it is never above list.

## 4. Switch table

Defaults and validation are in `verity/config.py:11-46`. Values can be
overridden by `Config.from_switches` (`verity/config.py:48-95`).

| Field | Default | Type | Consumed at | Notes |
|---|---|---|---|---|
| `T` | `6.0` | float | `verity/strategy.py:41` | target decay horizon |
| `e` | `0.5` | float | `verity/strategy.py:41` | target curve exponent |
| `slack` | `0.0` | float | `verity/strategy.py:115` | widens the take test |
| `m` | `0.0` | float | `verity/strategy.py:118`, `120` | markup rate; `m > 0` enables the markup branch |
| `g` | `0.5` | float | `verity/strategy.py:50` | bid-speed gain in `est` |
| `walk_slack` | `0.97` | float | `verity/strategy.py:101` | round >= R_MAX floor-offer threshold |
| `max_round` | `10` | int | `verity/strategy.py:66` | stored as `R_MAX`, used at `:93`, `:115`, `:118` |
| `partial_bid_policy` | `"matched"` | str | not read by `verity/strategy.py`; read by `verity/state.py:140-143` | validated in `verity/config.py:38-42` |
| `echo_buyer_total` | `True` | bool | `verity/strategy.py:142` | selects echo vs no-echo on the take path |
| `r10_require_rising` | `False` | bool | `verity/strategy.py:98` | adds the strictly-rising requirement at round >= R_MAX |
| `allocator` | `"proportional"` | str | `verity/strategy.py:27-30` (constructor guard only) | validated in `verity/config.py:43-46`; `greedy` raises `NotImplementedError` in `Strategy.__init__` |
| `accept_require_complete` | `False` | bool | `verity/strategy.py:138`; also `verity/state.py:169-175` | gates ACCEPT on `bid_complete` |
| `r10_close_margin` | property, `1 - walk_slack` = `0.03` | float (read-only) | not read by `verity/strategy.py` | property at `verity/config.py:33-36`; `from_switches` accepts the spelling and rejects a contradictory pair at `verity/config.py:85-94` (tolerance `1e-9`) |

Additional notes:

- `partial_bid_policy` is stored in `Config` but not consulted by
  `verity/strategy.py`; `verity/state.py` reads it when building `View.bids`
  (`verity/state.py:139-167`).
- `allocator` is stored in `Config` but `verity/strategy.py` only rejects values
  other than `"proportional"` at construction (`verity/strategy.py:22-31`).
  `verity/repair.py:207-210` defines `_check_allocator`, which raises for
  `"greedy"`, but grep shows no call site for it in `verity/`.
- `r10_close_margin` is not a stored dataclass field; it is derived, so it can
  never disagree with `walk_slack`. `from_switches` converts
  `r10_close_margin=M` to `walk_slack=1-M` (`verity/config.py:85-94`) and
  raises `ValueError` when both spellings disagree by more than `1e-9`
  (`verity/config.py:88-93`).

## 5. Ablation row definitions

The rows below are exactly the rows in `arena/ablate.py:15-22`. Only the
information available in the repository is repeated here.

| Row | Definition | Source |
|---|---|---|
| A | Kit example seller, `kit/example_seller.py` | `arena/ablate.py:16` |
| S | Feasibility spike reference, `seller_spike.py` | `arena/ablate.py:17` |
| B0 | Gate plus templates, baseline acceptance rule; seller `seller_verity.py`, impl `"baseline"` | `arena/ablate.py:18` |
| B | P0 with `echo_buyer_total=false` (no echo) | `arena/ablate.py:19` |
| C | P0 with re-slice, `echo_buyer_total=true` | `arena/ablate.py:20` |
| D1 | C plus `allocator=proportional` | `arena/ablate.py:21` |
| D2 | C plus `allocator=greedy` | `arena/ablate.py:22` |

B0 is defined by `verity/strategy_baseline.py:1-34`:

- accept only on `msg_type` in `("request", "counter")` with
  `bid_complete` and `bid_valid_as_made` (`verity/strategy_baseline.py:37`,
  `60-65`);
- open at the list total `L` when `last_offer_ratio is None`
  (`verity/strategy_baseline.py:71-75`);
- on every later counter, move a quarter of the gap to the floor on the
  aggregate total: `prev = round(last_o * L)`, `total = ceil((3 * prev + F) / 4)`
  (`verity/strategy_baseline.py:75-88`);
- repeat the previous offer on a later request
  (`verity/strategy_baseline.py:89-94`);
- no target curve, no estimate, no echo/re-slice, no round-10 rule; it ignores
  `Config` values (`verity/strategy_baseline.py:26-30`).

Allocator rows are not reportable as separate rows. D1 sets
`allocator=proportional`, which is already the default and is never consulted
outside the constructor guard (`verity/strategy.py:27-30`), so at the strategy
level D1 is indistinguishable from C. D2 sets `allocator=greedy`, which makes
`Strategy.__init__` raise `NotImplementedError` (`verity/strategy.py:27-30`);
`verity/repair.py:207-210` also declines `greedy`, and that helper has no call
sites. Greedy allocation is therefore not implemented and D2 is unavailable.

## 6. Amendment A

Evidence not in this repository (no matched-vs-ignore numbers in
experiments/LOG.md or docs/); to be added by Dev2 with a source file.

## 7. Edge cases

1. `L == 0`: returns `WALK_AWAY` with reason `"empty_basket"` before any bid
   or round logic (`verity/strategy.py:69-70`).
2. `L > 0` and no bids: returns `COUNTER` at `total=L`, `ratio=1.0`, reason
   `"no_bid"` (`verity/strategy.py:75-83`).
3. Bid below the floor at `r < R_MAX`: the round-10 branch is skipped and the
   normal counter runs; `max(o, f)` means the offer never goes below `F`
   (`verity/strategy.py:163-166`).
4. Bid above list (`b > 1`): `take` is normally true; a valid bid is accepted
   (`verity/strategy.py:136-139`), otherwise the echo total is clamped to `L`
   (`verity/strategy.py:152-161`).
5. Exactly at the take tolerance: `b == o * (1 - cfg.slack) - 1e-9` satisfies
   `>=` and takes; a bid smaller by more than the tolerance does not, unless
   `r >= R_MAX` (`verity/strategy.py:115`).
6. Round >= R_MAX, bid below floor, rising bids (or
   `r10_require_rising=False`) and `est >= f * walk_slack`: floor offer with
   `total=F`, `ratio=None`, reason `"r10_floor"` (`verity/strategy.py:93-111`).
7. Round >= R_MAX, bid below floor, flat or falling bids with
   `r10_require_rising=True`: `WALK_AWAY` reason `"r10_walk"`
   (`verity/strategy.py:97-112`).
8. Round >= R_MAX, bid below floor, `est < f * walk_slack`: `WALK_AWAY` reason
   `"r10_walk"` regardless of the rising switch (`verity/strategy.py:101-112`).
9. Markup: `r >= R_MAX`, `cfg.m > 0`, `len(bids) > 1`, `take` true: `COUNTER`
   reason `"markup"` with `ratio=None`, and the total is clamped to `[F, L]`
   (`verity/strategy.py:117-133`). This branch precedes the accept branch, so
   even an acceptable-as-made bid gets a markup counter when markup is on.
10. `accept_require_complete=True` with `bid_complete=False` and
    `bid_valid_as_made=True`: ACCEPT is blocked; with echo enabled the result
    is `"take_echo"` mode `EXACT`, with echo disabled it is `"take_counter"`
    (`verity/strategy.py:136-161`). This is current intended behaviour.
11. `F == L` (`f == 1.0`): every counter clamps to `F == L`; at
    `r >= R_MAX` any bid below `1.0` enters the round-10 branch first
    (`verity/strategy.py:93`, `163-166`).

## 8. Determinism and complexity

`decide` uses no randomness, no I/O, no clocks, and no network. Given the same
`View` and `Config` it returns an equal `Decision`. It examines `L`, `F`,
`round`, `bid_complete`, `bid_valid_as_made`, `last_offer_ratio`, and at most
the last two entries of `bids`; hence the work per decision is O(1) given the
list (it does not scan the bid history). Branch order is the tie-break: the
first matching `if` wins, and the order is fixed as in section 3.

## 9. Known issue and fix: pruned-line accept

Found after the first freeze (`v1.0-freeze`, fbf77cc). `kit/harness.py`
books the buyer's raw last items when the seller accepts and re-checks them.
`verity/parser.py` drops malformed lines (item_not_dict, bad_sku,
unknown_sku, dup_sku, bad_qty, bad_price), and `verity/state.py` validated
only the cleaned remainder. With the default config
(`accept_require_complete=False`) the seller could accept a bid whose raw
lines the kit then voided as a policy violation. Reproduced by execution on
the neg-195 seed-2 round-10 message with the real and baseline impls.

Fix (PR #34, tag `v1.0.1-freeze`): the parser appends the flag `items_pruned`
when `len(valid_lines) != len(raw_items)`, and `state.py` sets
`bid_valid_as_made = False` when that flag is present. The strategy then
counters instead of accepting.

Effects. On the real pipeline, public seeds 0, 7, 8, 9 (840 negotiations),
0 negotiations differ and seed scores are identical. A message with a
duplicate SKU at a higher price (for example S042@580 plus S042@700) was
previously accepted and booked as two lines with no violation; it now gets
a counter. That scoring effect is not measured. The SEALED run was made once
on `v1.0-freeze` and was not re-run.
