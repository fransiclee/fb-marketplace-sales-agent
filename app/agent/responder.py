"""Generate responses for common questions and route by intent. Uses LLM to turn structured outputs into natural replies, with fallback to template text."""

from typing import Optional

from app.agent.classifier import classify, Intent
from app.agent.negotiation import respond_to_offer
from app.agent.response_generator import generate_reply
from app.agent.scheduler import suggest_available_slots
from app.utils.storage import load_items, load_availability


def _get_item(item_id: Optional[str] = None):
    """Return item by id or first item; None if no items."""
    items = load_items()
    if not items:
        return None
    if item_id:
        for i in items:
            if i.get("id") == item_id:
                return i
    return items[0]


def _answer_greeting(item_id: Optional[str] = None) -> tuple[str, str]:
    """Build structured greeting data and return (natural reply, source)."""
    item = _get_item(item_id)
    if not item:
        structured = {"fallback_message": "available, what do you want to know"}
        return generate_reply("greeting_no_item", structured)
    fallback = (
        f"available, price {item.get('price', 0):.0f}"
    )
    structured = {
        "item_title": item.get("title", "Item"),
        "price": float(item.get("price", 0)),
        "fallback_message": fallback,
    }
    return generate_reply("greeting", structured)


def _answer_question(message: str, item_id: Optional[str] = None) -> tuple[str, str]:
    """Decide question type and item facts; return (natural reply, source)."""
    item = _get_item(item_id)
    if not item:
        structured = {"fallback_message": "can answer price, condition, pickup"}
        return generate_reply("question_no_item", structured)

    text = message.lower()
    # Quickly handle clearly off-topic questions (e.g. weather) without calling the LLM.
    if any(k in text for k in ["weather", "forecast", "temperature"]):
        off_topic_reply = (
            "only answer item, price, pickup"
        )
        return off_topic_reply, "template"

    if "condition" in text or "how is" in text:
        question_type, fallback = "condition", f"condition {item.get('condition', 'good')}"
    elif "where" in text or "location" in text:
        question_type, fallback = "location", f"location {item.get('location', 'the area')}"
    elif "description" in text or "detail" in text or "what" in text:
        question_type, fallback = "description", item.get("description", "")
    elif "available" in text and "still" in text:
        question_type, fallback = "still_available", "available"
    else:
        question_type = "general"
        fallback = (
            f"condition {item.get('condition', 'good')}, "
            f"location {item.get('location', 'the area')}, "
            f"price {item.get('price', 0):.0f}"
        )

    structured = {
        "question_type": question_type,
        "item_title": item.get("title", "Item"),
        "condition": item.get("condition", "—"),
        "location": item.get("location", "—"),
        "description": item.get("description", "—")[:300],
        "price": float(item.get("price", 0)),
        "delivery_available": item.get("delivery_available", False),
        "hold_allowed": item.get("hold_allowed", False),
        "fallback_message": fallback,
    }
    return generate_reply("question", structured)


def respond(
    message: str,
    session_id: str,
    item_id: Optional[str] = None,
    last_offer: Optional[float] = None,
) -> tuple[str, dict, str]:
    """
    Classify the user message and return (assistant_reply, state_updates, reply_source).
    reply_source is "llm" (ChatGPT API) or "template" (fallback).
    """
    state_updates: dict = {}
    intent: Intent = classify(message)

    if intent == "greeting":
        reply, source = _answer_greeting(item_id)
        return reply, state_updates, source

    if intent == "negotiation":
        structured, new_offer = respond_to_offer(message, item_id=item_id, last_offer=last_offer)
        if new_offer is not None:
            state_updates["last_offer"] = new_offer
        reply_type = "negotiation_no_offer" if "decision" not in structured else "negotiation"
        # If this is a structured negotiation decision, attach default pickup location
        if "decision" in structured:
            availability = load_availability()
            structured["default_location"] = availability.get("default_location", "")
            # For accepted offers, keep it fully deterministic: "ok, price X, meet at <location>"
            if structured["decision"] == "accept":
                offer = int(structured.get("offer", 0))
                loc = structured.get("default_location") or ""
                reply = f"ok, price {offer}, meet at {loc}".strip().rstrip(",")
                return reply, state_updates, "template"
        reply, source = generate_reply(reply_type, structured)
        return reply, state_updates, source

    if intent == "pickup":
        result = suggest_available_slots(max_slots=2)
        structured = {
            "slots": result.get("slots", []),
            "default_location": result.get("default_location", ""),
            "empty": result.get("empty", False),
            "fallback_message": result.get("message", "Message me with times that work for you."),
        }
        reply, source = generate_reply("pickup_suggest", structured)
        return reply, state_updates, source

    if intent == "question" or intent == "other":
        reply, source = _answer_question(message, item_id)
        return reply, state_updates, source

    reply, source = _answer_question(message, item_id)
    return reply, state_updates, source
