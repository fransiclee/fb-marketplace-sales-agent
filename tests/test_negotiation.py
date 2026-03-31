"""Unit tests for app.agent.negotiation."""

import pytest

from app.agent.negotiation import (
    parse_price,
    get_listing_price,
    get_min_price,
    evaluate_offer,
    respond_to_offer,
)


class TestParsePrice:
    """Tests for parse_price."""

    def test_dollar_prefix(self):
        assert parse_price("$50") == 50.0
        assert parse_price("I'll give you $75") == 75.0
        assert parse_price("$99.99") == 99.99

    def test_dollar_suffix(self):
        assert parse_price("50 dollars") == 50.0
        assert parse_price("100$") == 100.0

    def test_plain_number(self):
        assert parse_price("How about 60?") == 60.0
        assert parse_price("75 works for me") == 75.0

    def test_no_price_returns_none(self):
        assert parse_price("Is this available?") is None
        assert parse_price("") is None
        assert parse_price("   ") is None

    def test_first_amount_wins(self):
        assert parse_price("$30 or maybe $40") == 30.0


class TestGetItemPrices:
    """Tests for get_listing_price and get_min_price (use real items.json)."""

    def test_listing_price_first_item(self):
        # First item in items.json is bookshelf, price 85
        assert get_listing_price() == 85

    def test_listing_price_by_id(self):
        assert get_listing_price("item-1") == 85
        assert get_listing_price("item-2") == 320
        assert get_listing_price("item-3") == 45

    def test_min_price_from_data(self):
        # items have min_price set
        assert get_min_price("item-1") == 65
        assert get_min_price("item-2") == 260
        assert get_min_price("item-3") == 35

    def test_min_price_first_item_when_no_id(self):
        assert get_min_price() == 65


class TestEvaluateOffer:
    """Tests for evaluate_offer structured result."""

    def test_accept_at_min_price(self):
        r = evaluate_offer(65, listing_price=85, min_price=65)
        assert r["decision"] == "accept"
        assert r["counter_offer"] is None
        assert "65" in r["message"]

    def test_accept_above_listing(self):
        r = evaluate_offer(90, listing_price=85, min_price=65)
        assert r["decision"] == "accept"
        assert r["counter_offer"] is None

    def test_reject_below_min_includes_counter(self):
        r = evaluate_offer(50, listing_price=85, min_price=65)
        assert r["decision"] == "reject"
        assert r["counter_offer"] == 65
        assert "65" in r["message"]

    def test_reject_counter_is_integer(self):
        r = evaluate_offer(30, listing_price=85, min_price=65)
        assert r["decision"] == "reject"
        assert isinstance(r["counter_offer"], int)
        assert r["counter_offer"] == 65

    def test_accept_between_min_and_listing(self):
        r = evaluate_offer(70, listing_price=85, min_price=65)
        assert r["decision"] == "accept"
        assert r["counter_offer"] is None


class TestRespondToOffer:
    """Tests for respond_to_offer (structured result + last_offer out)."""

    def test_no_offer_in_message(self):
        structured, last = respond_to_offer("What's your best price?", item_id="item-1")
        assert "listing_price" in structured
        assert structured["listing_price"] == 85
        assert "fallback_message" in structured
        assert "85" in structured["fallback_message"]
        assert last is None

    def test_offer_above_min_accept(self):
        structured, last = respond_to_offer("I can do $70", item_id="item-1")
        assert structured["decision"] == "accept"
        assert structured["offer"] == 70
        assert "fallback_message" in structured
        assert "70" in structured["fallback_message"]
        assert last == 70

    def test_offer_below_min_reject_with_counter(self):
        structured, last = respond_to_offer("$50 cash today", item_id="item-1")
        assert structured["decision"] == "reject"
        assert structured["counter_offer"] == 65
        assert "65" in structured["fallback_message"]
        assert last == 50
