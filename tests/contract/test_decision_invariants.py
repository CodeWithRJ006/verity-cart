"""Contract invariants for verity.strategy.Strategy.decide.

The strategy is pure and deterministic, so invariants can be checked over a
large deterministic sample of Views crossed with a grid of Config variants.
Views are built with the real View constructor (verity/contracts.py) and
decisions come from the real Strategy (verity/strategy.py); nothing here
re-implements the decision tree except the reference helpers used to state the
"take" converse of I5.

Sampling: 20000 Views from random.Random(20261129), plus a small set of
explicit edge Views. Config grid: echo_buyer_total in {True, False} x
accept_require_complete in {True, False} x r10_require_rising in
{True, False} x m in {0.0, 0.5} x slack in {0.0, 0.05}, plus the default
Config(). Decisions are computed once per (config, view) and cached.
"""
from __future__ import annotations

import math
import random

from verity.config import Config
from verity.contracts import Action, Decision, Mode, View
from verity.strategy import Strategy

N_VIEWS = 20000
SEED = 20261129
TOL = 1e-9


def _configs():
    cfgs = [Config()]
    for echo in (True, False):
        for require_complete in (True, False):
            for rising in (True, False):
                for markup in (0.0, 0.5):
                    for slack in (0.0, 0.05):
                        cfgs.append(
                            Config(
                                echo_buyer_total=echo,
                                accept_require_complete=require_complete,
                                r10_require_rising=rising,
                                m=markup,
                                slack=slack,
                            )
                        )
    return cfgs


CONFIGS = _configs()
STRATEGIES = [Strategy(cfg) for cfg in CONFIGS]


def _view(**kwargs):
    values = {
        "round": 1,
        "msg_type": "counter",
        "L": 1000,
        "F": 700,
        "bids": [],
        "bid_complete": True,
        "bid_valid_as_made": False,
        "last_offer_ratio": None,
    }
    values.update(kwargs)
    values["bids"] = list(values["bids"])
    return View(**values)


def _target_ratio(fr, r, T=6.0, e=0.5):
    if r <= 1:
        return 1.0
    return fr + (1.0 - fr) * max(0.0, 1.0 - (r - 1) / T) ** e


def _bid_value(rng, fr, r):
    """A bid ratio biased toward branch boundaries."""
    o_r = _target_ratio(fr, r)
    pick = rng.random()
    if pick < 0.18:
        return rng.uniform(-0.5, 1.5)
    if pick < 0.30:
        return fr
    if pick < 0.38:
        return fr - TOL
    if pick < 0.46:
        return fr + TOL
    if pick < 0.56:
        return o_r
    if pick < 0.62:
        return o_r - TOL
    if pick < 0.68:
        return 1.0
    if pick < 0.74:
        return rng.choice([0.0, -1.0, 1e6, 2.0])
    if pick < 0.82:
        return 0.0
    return rng.uniform(fr - 0.2, 1.2)


def _make_views(n):
    rng = random.Random(SEED)
    views = []
    for _ in range(n):
        L = rng.randint(1, 200000)
        F = rng.randint(0, L)
        fr = F / L
        r = rng.randint(1, 12)
        nb = rng.randint(0, 6)
        bids = [_bid_value(rng, fr, r) for _ in range(nb)]
        if nb >= 2 and rng.random() < 0.5:
            shape = rng.random()
            if shape < 0.34:
                bids[-1] = bids[-2]
            elif shape < 0.67:
                bids[-1] = bids[-2] * 0.9
            else:
                bids[-1] = min(1.5, bids[-2] + 0.05)
        if rng.random() < 0.25:
            last_o = None
        else:
            last_o = rng.choice([fr, 1.0, min(1.0, max(fr, rng.uniform(fr, 1.0)))])
        views.append(
            _view(
                round=r,
                msg_type=rng.choice(["request", "counter"]),
                L=L,
                F=F,
                bids=bids,
                bid_complete=rng.random() < 0.5,
                bid_valid_as_made=rng.random() < 0.5,
                last_offer_ratio=last_o,
            )
        )
    return views


VIEWS = _make_views(N_VIEWS)

EMPTY_VIEWS = [
    View(
        round=1,
        msg_type="request",
        L=0,
        F=0,
        bids=[],
        bid_complete=False,
        bid_valid_as_made=False,
        last_offer_ratio=None,
    ),
    View(
        round=10,
        msg_type="counter",
        L=0,
        F=0,
        bids=[0.5],
        bid_complete=False,
        bid_valid_as_made=False,
        last_offer_ratio=1.0,
    ),
]

EXTREME_VIEWS = [
    _view(round=5, bids=[-5.0]),
    _view(round=5, bids=[0.0]),
    _view(round=5, bids=[1e6]),
    _view(round=10, bids=[-1.0, -0.5]),
    _view(round=10, bids=[1e6, 1e6]),
    _view(round=11, bids=[0.0, 0.0]),
]

_CACHE = {}


def _decision(ci, vi):
    key = (ci, vi)
    decision = _CACHE.get(key)
    if decision is None:
        decision = STRATEGIES[ci].decide(VIEWS[vi])
        _CACHE[key] = decision
    return decision


def _context(view, cfg, decision):
    return f"view={view!r} cfg={cfg!r} decision={decision!r}"


def _each_case():
    for ci, cfg in enumerate(CONFIGS):
        for vi, view in enumerate(VIEWS):
            yield cfg, view, _decision(ci, vi)


# ---------------------------------------------------------------------------
# Reference helpers: the documented take rule (docs/STRATEGY_SPEC.md section 3),
# used only for the converse of I5.
# ---------------------------------------------------------------------------

def _reference_target(view, cfg):
    fr = view.F / view.L
    if view.round <= 1:
        o = 1.0
    else:
        o = fr + (1.0 - fr) * max(0.0, 1.0 - (view.round - 1) / cfg.T) ** cfg.e
    if view.last_offer_ratio is not None:
        o = min(o, view.last_offer_ratio)
    return o


def _reference_take(view, cfg):
    if not view.bids or view.L == 0:
        return False
    b = view.bids[-1]
    o = _reference_target(view, cfg)
    return (
        b >= o * (1 - cfg.slack) - 1e-9 or view.round >= cfg.max_round
    ) and b * view.L >= view.F


def _accept_condition(view, cfg):
    return view.bid_valid_as_made and (
        view.bid_complete or not cfg.accept_require_complete
    )


# ---------------------------------------------------------------------------
# I1: ACCEPT preconditions.
# ---------------------------------------------------------------------------

def test_i1_accept_requires_valid_complete_floor_reaching_bid():
    accepts = 0
    for cfg, view, d in _each_case():
        if d.action != Action.ACCEPT:
            continue
        accepts += 1
        ctx = _context(view, cfg, d)
        assert view.bid_valid_as_made is True, ctx
        assert view.bid_complete or not cfg.accept_require_complete, ctx
        assert view.bids and view.bids[-1] * view.L >= view.F, ctx
    assert accepts > 0


# ---------------------------------------------------------------------------
# I2: COUNTER totals are integers inside [F, L] with a contract mode.
# ---------------------------------------------------------------------------

def test_i2_counter_total_inside_floor_list_and_mode_valid():
    counters = 0
    for cfg, view, d in _each_case():
        if d.action != Action.COUNTER:
            continue
        counters += 1
        ctx = _context(view, cfg, d)
        assert isinstance(d.total, int) and not isinstance(d.total, bool), ctx
        assert view.F <= d.total <= view.L, ctx
        assert d.mode in (Mode.EXACT, Mode.AT_MOST), ctx
    assert counters > 0


# ---------------------------------------------------------------------------
# I3: WALK_AWAY only for an empty basket or the round >= R_MAX below-floor rule.
# ---------------------------------------------------------------------------

def test_i3_walk_away_reasons():
    walks = 0
    for cfg, view, d in _each_case():
        if d.action != Action.WALK_AWAY:
            continue
        walks += 1
        ctx = _context(view, cfg, d)
        assert d.reason in ("empty_basket", "r10_walk"), ctx
        if d.reason == "empty_basket":
            assert view.L == 0, ctx
        else:
            assert view.L > 0, ctx
            assert view.round >= cfg.max_round, ctx
            assert view.bids and view.bids[-1] < view.F / view.L, ctx

    for ci, cfg in enumerate(CONFIGS):
        for view in EMPTY_VIEWS:
            d = STRATEGIES[ci].decide(view)
            ctx = _context(view, cfg, d)
            assert d.action == Action.WALK_AWAY, ctx
            assert d.reason == "empty_basket", ctx
            walks += 1
    assert walks > 0


# ---------------------------------------------------------------------------
# I4: returned ratios are finite, inside [F/L, 1] for our own counters, and
# our counter targets never rise above the previous offer.
# ---------------------------------------------------------------------------

def test_i4_ratio_bounds_and_no_rising_counters():
    checked = 0
    for cfg, view, d in _each_case():
        if d.ratio is None:
            continue
        checked += 1
        ctx = _context(view, cfg, d)
        assert math.isfinite(d.ratio), ctx
        if d.reason not in ("counter", "take_counter"):
            continue
        fr = view.F / view.L
        assert fr <= d.ratio <= 1.0, ctx
        if view.last_offer_ratio is not None and fr <= view.last_offer_ratio:
            assert d.ratio <= view.last_offer_ratio + 1e-12, ctx
    assert checked > 0


# ---------------------------------------------------------------------------
# I5 (amended): take_echo / take_counter happen exactly when the accept
# condition fails, the echo switch selects them, and ACCEPT is the converse.
# The markup branch precedes ACCEPT (strategy.py:118 before :136), so the
# converse is asserted in the two non-markup / markup cases separately.
# ---------------------------------------------------------------------------

def test_i5_echo_counter_accept_relationship():
    echo_takes = 0
    counter_takes = 0
    converse = 0
    for cfg, view, d in _each_case():
        accept_ok = _accept_condition(view, cfg)
        if d.reason == "take_echo":
            echo_takes += 1
            ctx = _context(view, cfg, d)
            assert cfg.echo_buyer_total is True, ctx
            assert not accept_ok, ctx
            assert d.mode == Mode.EXACT, ctx
        elif d.reason == "take_counter":
            counter_takes += 1
            ctx = _context(view, cfg, d)
            assert cfg.echo_buyer_total is False, ctx
            assert not accept_ok, ctx
            assert d.mode == Mode.AT_MOST, ctx

        if not (accept_ok and _reference_take(view, cfg)):
            continue
        ctx = _context(view, cfg, d)
        markup_possible = (
            view.round >= cfg.max_round and cfg.m > 0 and len(view.bids) > 1
        )
        if markup_possible:
            assert d.action == Action.COUNTER and d.reason == "markup", ctx
        else:
            converse += 1
            assert d.action == Action.ACCEPT, ctx
            assert d.reason == "take_accept", ctx
    assert echo_takes > 0
    assert counter_takes > 0
    assert converse > 0


# ---------------------------------------------------------------------------
# I6: determinism.
# ---------------------------------------------------------------------------

def test_i6_decide_is_deterministic():
    for ci, cfg in enumerate(CONFIGS):
        for vi, view in enumerate(VIEWS):
            first = _decision(ci, vi)
            second = STRATEGIES[ci].decide(view)
            assert first == second, _context(view, cfg, second)


# ---------------------------------------------------------------------------
# I7: at or beyond R_MAX with a bid at/above the floor there is no walk away.
# ---------------------------------------------------------------------------

def test_i7_no_walk_when_round_max_and_bid_reaches_floor():
    checked = 0
    for cfg, view, d in _each_case():
        if not view.bids or view.round < cfg.max_round:
            continue
        if view.bids[-1] < view.F / view.L:
            continue
        checked += 1
        assert d.action != Action.WALK_AWAY, _context(view, cfg, d)
    assert checked > 0


# ---------------------------------------------------------------------------
# I8: floor safety, including bids <= 0 and bids far above 1.
# ---------------------------------------------------------------------------

def test_i8_no_counter_below_floor_on_extreme_bids():
    checked = 0
    for ci, cfg in enumerate(CONFIGS):
        for view in EXTREME_VIEWS:
            d = STRATEGIES[ci].decide(view)
            checked += 1
            ctx = _context(view, cfg, d)
            if d.action == Action.COUNTER:
                assert isinstance(d.total, int) and not isinstance(d.total, bool), ctx
                assert d.total >= view.F, ctx
                assert d.total <= view.L, ctx
    for cfg, view, d in _each_case():
        if d.action != Action.COUNTER:
            continue
        checked += 1
        assert d.total >= view.F, _context(view, cfg, d)
    assert checked > 0


# ---------------------------------------------------------------------------
# I9: markup branch preconditions and ratio=None.
# ---------------------------------------------------------------------------

def test_i9_markup_preconditions():
    markups = 0
    for cfg, view, d in _each_case():
        if d.reason != "markup":
            continue
        markups += 1
        ctx = _context(view, cfg, d)
        assert cfg.m > 0, ctx
        assert view.round >= cfg.max_round, ctx
        assert len(view.bids) > 1, ctx
        assert d.ratio is None, ctx
        assert d.action == Action.COUNTER, ctx
        assert d.mode == Mode.AT_MOST, ctx
    assert markups > 0


# ---------------------------------------------------------------------------
# Hand-computed examples with the default Config (T=6, e=0.5, slack=0,
# m=0, g=0.5, walk_slack=0.97, max_round=10).
# ---------------------------------------------------------------------------

def test_example_no_bids_offers_list():
    # F=700, L=1000; no bids -> section 3.4: total=L, ratio=1.0.
    view = View(
        round=1,
        msg_type="request",
        L=1000,
        F=700,
        bids=[],
        bid_complete=False,
        bid_valid_as_made=False,
        last_offer_ratio=None,
    )
    expected = Decision(
        action=Action.COUNTER,
        total=1000,
        mode=Mode.AT_MOST,
        reason="no_bid",
        ratio=1.0,
    )
    assert Strategy(Config()).decide(view) == expected


def test_example_round_max_bid_at_floor_is_accepted():
    # r=10, f=0.7, b=0.8: take (r >= R_MAX), acceptable as made -> ACCEPT.
    view = View(
        round=10,
        msg_type="counter",
        L=1000,
        F=700,
        bids=[0.8],
        bid_complete=True,
        bid_valid_as_made=True,
        last_offer_ratio=1.0,
    )
    expected = Decision(
        action=Action.ACCEPT,
        total=None,
        mode=Mode.AT_MOST,
        reason="take_accept",
        ratio=0.8,
    )
    assert Strategy(Config()).decide(view) == expected


def test_example_round_max_bid_below_floor_walks():
    # r=10, f=0.8, b=0.5, single bid -> est=0.5 < 0.8*0.97=0.776 -> r10_walk.
    view = View(
        round=10,
        msg_type="counter",
        L=1000,
        F=800,
        bids=[0.5],
        bid_complete=True,
        bid_valid_as_made=False,
        last_offer_ratio=1.0,
    )
    expected = Decision(
        action=Action.WALK_AWAY,
        total=None,
        mode=Mode.AT_MOST,
        reason="r10_walk",
        ratio=None,
    )
    assert Strategy(Config()).decide(view) == expected


def test_example_echo_runs_with_valid_but_incomplete_bid():
    # accept_require_complete=True blocks ACCEPT on an incomplete bid even
    # though the bid is valid as made; echo_buyer_total=True then echoes.
    # r=1 -> o=1.0; b=1.0 -> take; total=int(1.0*1000)=1000, mode EXACT.
    cfg = Config(accept_require_complete=True)
    view = View(
        round=1,
        msg_type="counter",
        L=1000,
        F=700,
        bids=[1.0],
        bid_complete=False,
        bid_valid_as_made=True,
        last_offer_ratio=None,
    )
    expected = Decision(
        action=Action.COUNTER,
        total=1000,
        mode=Mode.EXACT,
        reason="take_echo",
        ratio=1.0,
    )
    assert Strategy(cfg).decide(view) == expected
