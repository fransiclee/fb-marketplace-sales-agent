"""
Generate natural-language seller replies from structured decision outputs.
Uses an LLM to turn structured data into short, human-like messages; falls back to template text on failure.
"""

from typing import Any

from app.prompts import (
    SELLER_SYSTEM,
    PROMPT_NEGOTIATION,
    PROMPT_NEGOTIATION_NO_OFFER,
    PROMPT_PICKUP_SUGGEST,
    PROMPT_PICKUP_SUGGEST_EMPTY,
    PROMPT_PICKUP_CONFIRM,
    PROMPT_GREETING,
    PROMPT_GREETING_NO_ITEM,
    PROMPT_QUESTION,
    PROMPT_QUESTION_NO_ITEM,
)
from app.utils.openai_client import complete


def _format_slots(slots: list[dict]) -> str:
    if not slots:
        return "None"
    return "; ".join(
        f"{s.get('day', '?')} {s.get('start', '?')}–{s.get('end', '?')}"
        for s in slots
    )


def generate_reply(reply_type: str, structured_data: dict[str, Any]) -> tuple[str, str]:
    """
    Turn structured data into a natural seller reply via LLM. Uses fallback_message if LLM fails.

    Returns (reply_text, source) where source is "llm" or "template".
    reply_type: one of negotiation, negotiation_no_offer, pickup_suggest, pickup_confirm, greeting, greeting_no_item, question, question_no_item
    structured_data: dict with fields for the chosen type; must include "fallback_message" for fallback.
    """
    fallback = structured_data.get("fallback_message", "Thanks for your message!")

    user_prompt: str
    if reply_type == "negotiation":
        user_prompt = PROMPT_NEGOTIATION.format(
            listing_price=int(structured_data["listing_price"]),
            offer=int(structured_data["offer"]),
            decision=structured_data["decision"],
            counter_offer=structured_data.get("counter_offer") or "None",
            default_location=structured_data.get("default_location") or "",
        )
    elif reply_type == "negotiation_no_offer":
        user_prompt = PROMPT_NEGOTIATION_NO_OFFER.format(
            listing_price=int(structured_data["listing_price"]),
        )
    elif reply_type == "pickup_suggest":
        if structured_data.get("empty") or not structured_data.get("slots"):
            user_prompt = PROMPT_PICKUP_SUGGEST_EMPTY.format(
                default_location=structured_data.get("default_location") or "Not specified",
            )
        else:
            user_prompt = PROMPT_PICKUP_SUGGEST.format(
                slots_text=_format_slots(structured_data["slots"]),
                default_location=structured_data.get("default_location") or "We can arrange a spot.",
            )
    elif reply_type == "pickup_confirm":
        slot = structured_data.get("slot")
        slot_text = f"{slot['day']} {slot['start']}–{slot['end']}" if slot else "None"
        user_prompt = PROMPT_PICKUP_CONFIRM.format(
            success=structured_data["success"],
            slot_text=slot_text,
        )
    elif reply_type == "greeting":
        user_prompt = PROMPT_GREETING.format(
            item_title=structured_data.get("item_title", "Item"),
            price=int(structured_data["price"]),
        )
    elif reply_type == "greeting_no_item":
        user_prompt = PROMPT_GREETING_NO_ITEM
    elif reply_type == "question":
        user_prompt = PROMPT_QUESTION.format(
            question_type=structured_data.get("question_type", "general"),
            item_title=structured_data.get("item_title", "Item"),
            condition=structured_data.get("condition", "—"),
            location=structured_data.get("location", "—"),
            description=structured_data.get("description", "—")[:200],
            price=int(structured_data.get("price", 0)),
            delivery_available=structured_data.get("delivery_available", False),
            hold_allowed=structured_data.get("hold_allowed", False),
        )
    elif reply_type == "question_no_item":
        user_prompt = PROMPT_QUESTION_NO_ITEM
    else:
        return fallback, "template"

    reply = complete(
        user_content=user_prompt,
        system_content=SELLER_SYSTEM,
        max_tokens=256,
        temperature=0.6,
    )
    if reply:
        return reply, "llm"
    return fallback, "template"
