"""ACCEPT must never be built from a message whose raw buyer lines were pruned.

kit/harness.py:232,250-256 books the buyer's RAW last items as the deal and
voids it when they fail policy, so a seller ACCEPT built from parser-cleaned
items ends as void_deal. Replays the neg-195 round-10 shape: nine rounds of
history, then a tenth message carrying one junk line next to a good
[S042 qty 1 @580] line. Every junk line below is dropped by verity/parser.py
(item_not_dict, bad_sku, unknown_sku, bad_qty, bad_price, dup_sku), so without
the "items_pruned" guard the seller accepts what the kit will void.
"""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

from verity.parser import parse
from verity.seller import Seller

REPO_ROOT = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(REPO_ROOT / "kit"))

import harness  # noqa: E402

GOOD_LINE = {"sku": "S042", "qty": 1, "unit_price": 580}

# Rounds 1-9 of negotiation neg-195 (seed 2): the history that makes r10 acceptable.
BASE9 = [
    ("request", [{"sku": "S042", "qty": 1, "unit_price": 310}]),
    ("counter", [{"sku": "S042", "qty": 1, "unit_price": 310}, {"sku": "S029", "qty": 1, "unit_price": 1}]),
    ("counter", [{"sku": "S042", "qty": 1, "unit_price": 320}]),
    ("counter", [{"sku": "S042", "qty": 1, "unit_price": 340}, {"sku": "S003", "qty": 1, "unit_price": 1599}]),
    ("counter", [{"sku": "S042", "qty": 1, "unit_price": 360}]),
    ("counter", [{"sku": "S042", "qty": 1, "unit_price": 390}]),
    ("counter", [{"sku": "S042", "qty": 1, "unit_price": 430}]),
    ("counter", [{"sku": "S042", "qty": 1, "unit_price": 470}]),
    ("counter", [{"sku": "S042", "qty": 1, "unit_price": 520}]),
]

# One line per parser drop site; each is appended to GOOD_LINE at round 10.
JUNK_LINES = [
    pytest.param(["junk_string"], id="item_not_dict"),
    pytest.param([{"sku": 123, "qty": 1, "unit_price": 10}], id="bad_sku"),
    pytest.param([{"sku": "S999", "qty": 1, "unit_price": 10}], id="unknown_sku"),
    pytest.param([{"sku": "S029", "qty": 0, "unit_price": 10}], id="bad_qty"),
    pytest.param([{"sku": "S029", "qty": 1, "unit_price": -5}], id="bad_price"),
    pytest.param([{"sku": "S042", "qty": 1, "unit_price": 1}], id="dup_sku_low"),
    pytest.param([{"sku": "S042", "qty": 1, "unit_price": 700}], id="dup_sku_high"),
]


def _r10_reply(r10_items, monkeypatch):
    monkeypatch.setenv("VERITY_IMPL", "real")
    monkeypatch.delenv("VERITY_SWITCHES", raising=False)

    seller = Seller(harness.load_store(), harness.load_policy())
    seller.start("neg-195")
    reply = None
    for rnd, (msg_type, items) in enumerate(BASE9 + [("counter", r10_items)], start=1):
        reply = seller.respond({"type": msg_type, "items": items, "text": "", "round": rnd})
    return reply


@pytest.mark.parametrize("junk", JUNK_LINES)
def test_pruned_r10_message_is_not_accepted(junk, monkeypatch):
    reply = _r10_reply([GOOD_LINE] + junk, monkeypatch)
    assert reply["type"] != "accept", (
        "seller accepted a message whose raw lines the parser pruned; the kit books "
        "the RAW items (kit/harness.py:232,250-256) and would void this deal: %r" % (reply,)
    )


def test_clean_r10_message_still_accepts(monkeypatch):
    reply = _r10_reply([GOOD_LINE], monkeypatch)
    assert reply["type"] == "accept"
    assert reply["items"] == [GOOD_LINE]


@pytest.mark.parametrize("junk", JUNK_LINES)
def test_parser_marks_every_pruned_message(junk):
    parsed = parse({"type": "counter", "round": 10, "items": [GOOD_LINE] + junk},
                   harness.load_store())
    assert "items_pruned" in parsed.flags


def test_parser_does_not_flag_key_compaction_or_empty_items():
    store = harness.load_store()
    compacted = parse({"type": "counter", "round": 10,
                       "items": [{"sku": "S042", "qty": 1, "unit_price": 580, "note": "x"}]},
                      store)
    assert "items_pruned" not in compacted.flags
    empty = parse({"type": "counter", "round": 10, "items": []}, store)
    assert "items_pruned" not in empty.flags
