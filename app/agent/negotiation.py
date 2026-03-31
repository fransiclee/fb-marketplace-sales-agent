"""Price negotiation: read item prices, evaluate offers, accept/reject with optional counter."""

import re
from typing import Optional

from app.utils.storage import load_items

# Default minimum as ratio of listing price when min_price not in item data
DEFAULT_MIN_PRICE_RATIO = 0.75


def parse_price(text: str) -> Optional[float]:
    """Extract first dollar amount from text, e.g. '$50' or '50 dollars'."""
    if not (text or text.strip()):
        return None
    # $50 or $50.00
    m = re.search(r"\$\s*(\d+(?:\.\d{1,2})?)", text)
    if m:
        return float(m.group(1))
    # 50 dollars or 50$
    m = re.search(r"(\d+(?:\.\d{1,2})?)\s*(?:dollars?|\$)", text, re.IGNORECASE)
    if m:
        return float(m.group(1))
    # plain number in context of price
    m = re.search(r"\b(\d{2,3}(?:\.\d{1,2})?)\b", text)
    if m:
        return float(m.group(1))
    return None


def get_listing_price(item_id: Optional[str] = None) -> float:
    """Get listing price from item data; if item_id given use that item else first item."""
    items = load_items()
    if not items:
        return 0.0
    item = _get_item(items, item_id)
    if not item:
        return 0.0
    return float(item.get("price", 0))


def get_min_price(item_id: Optional[str] = None) -> float:
    """Get minimum acceptable price from item data; falls back to DEFAULT_MIN_PRICE_RATIO * listing."""
    items = load_items()
    if not items:
        return 0.0
    item = _get_item(items, item_id)
    if not item:
        return 0.0
    listing = float(item.get("price", 0))
    if "min_price" in item:
        return float(item["min_price"])
    return round(listing * DEFAULT_MIN_PRICE_RATIO, 2)


def _get_item(items: list, item_id: Optional[str] = None):
    """Return item by id or first item."""
    if item_id:
        for it in items:
            if it.get("id") == item_id:
                return it
    return items[0] if items else None


def evaluate_offer(
    offer: float,
    listing_price: float,
    min_price: float,
) -> dict:
    """
    Evaluate a buyer offer and return a structured result.

    - Accept if offer >= min_price.
    - Reject if offer < min_price; include a reasonable counter_offer (min_price).

    Returns:
        {
            "decision": "accept" | "reject",
            "counter_offer": int | None,
            "message": str
        }
    """
    offer = round(offer, 2)
    listing_price = round(listing_price, 2)
    min_price = round(min_price, 2)

    if offer >= min_price:
        return {
            "decision": "accept",
            "counter_offer": None,
            "message": f"price {offer:.0f}",
        }

    # Reject and suggest counter (floor = min_price)
    counter = int(round(min_price))
    return {
        "decision": "reject",
        "counter_offer": counter,
        "message": f"lowest {counter}",
    }


def respond_to_offer(
    message: str,
    item_id: Optional[str] = None,
    last_offer: Optional[float] = None,
) -> tuple[dict, Optional[float]]:
    """
    Parse message for an offer, evaluate it using item data. Returns (structured_result, offer_for_state).
    The responder turns structured_result into a natural reply (e.g. via LLM); use "fallback_message" on failure.
    """
    listing_price = get_listing_price(item_id)
    min_price = get_min_price(item_id)

    offer = parse_price(message)
    if offer is None:
        structured = {
            "listing_price": listing_price,
            "fallback_message": (
                f"price {listing_price:.0f}"
            ),
        }
        return (structured, last_offer)

    result = evaluate_offer(offer, listing_price, min_price)
    new_last_offer = offer
    structured = {
        "decision": result["decision"],
        "offer": offer,
        "listing_price": listing_price,
        "min_price": min_price,
        "counter_offer": result["counter_offer"],
        "fallback_message": result["message"],
    }
    return (structured, new_last_offer)
