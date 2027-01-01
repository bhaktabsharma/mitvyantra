import sys
import types

import pytest

from app.copilot import respond
from app.reply import render

FACTS = {"spent": "₹5,000", "C001.price": "₹40,300"}


def test_code_fills_the_numbers():
    assert render("C001 costs {C001.price}. Spend is {spent}.", FACTS, {"C001"}) == "C001 costs ₹40,300. Spend is ₹5,000."


@pytest.mark.parametrize("text", ["You spend 5000.", "Three creators.", "{views} views.", "C002 costs {C001.price}.",
                                  "It costs {C001.price}.", "C009 is better.", "{ spent }"])
def test_bad_replies_are_rejected(text):
    assert render(text, FACTS, {"C001", "C002"}) is None


@pytest.mark.parametrize("written,expected", [("You would use {spent}.", "You would use ₹5,000. Avoiding: giveaway."),
                                              ("You would use 999.", "Plan uses ₹5,000 of ₹10,00,000. Avoiding: giveaway.")])
def test_reply_keeps_warnings(written, expected, monkeypatch):
    reply = types.SimpleNamespace(content=[types.SimpleNamespace(type="text", text=written)])
    client = types.SimpleNamespace(messages=types.SimpleNamespace(create=lambda **k: reply))
    monkeypatch.setitem(sys.modules, "anthropic", types.SimpleNamespace(Anthropic=lambda **k: client))
    monkeypatch.setenv("ANTHROPIC_API_KEY", "test")
    state = {"budget": None, "brand": ["skincare"], "avoid": [], "exclude": []}
    plan = {"picks": [], "spent": 5000, "budget": 1_000_000, "rough_total_views": 0}
    assert respond("budget 10 lakh, avoid giveaway", state, lambda s: plan)["reply"] == expected
