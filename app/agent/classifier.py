"""Classify user messages into intent categories for routing."""

import re
from typing import Literal

Intent = Literal["question", "negotiation", "pickup", "greeting", "other"]


# Keywords for intent detection (case-insensitive)
QUESTION_KEYWORDS = [
    "condition", "where", "location", "available", "still have",
    "description", "details", "what", "how", "why", "when", "which",
    "does it", "is it", "can you", "do you have", "size", "color",
]
NEGOTIATION_KEYWORDS = [
    "price", "offer", "lower", "discount", "deal", "negotiate",
    "how much", "best price", "can you do", "can we do", "would you take",
    "cash", "firm", "flexible", "reduce", "cheaper", "$", "dollars",
]
PICKUP_KEYWORDS = [
    "pick up", "pickup", "meet", "when can", "available to meet",
    "time", "schedule", "today", "tomorrow", "weekend", "evening",
    "morning", "afternoon", "come get", "get it",
]
GREETING_PATTERNS = [
    r"^\s*(hi|hey|hello|howdy|yo)\s*[!.]?\s*$",
    r"^\s*(hi|hey|hello)\s+,?\s*",
    r"^(is this still available|still available)\s*[?]?\s*$",
]


def classify(message: str) -> Intent:
    """
    Classify a user message into one of: question, negotiation, pickup, greeting, other.
    """
    if not message or not message.strip():
        return "other"

    text = message.strip().lower()

    # Greeting / "is this still available"
    for pattern in GREETING_PATTERNS:
        if re.search(pattern, text, re.IGNORECASE):
            return "greeting"

    # Negotiation (numbers + price-related phrases)
    if any(k in text for k in NEGOTIATION_KEYWORDS):
        return "negotiation"
    # Heuristic: bare number or simple numeric offer like "300" should be treated as negotiation
    if re.fullmatch(r"\s*\d{2,4}\s*", text):
        return "negotiation"
    # Heuristic: if message has a number and contains "can" and "do" or "take", treat as negotiation
    if re.search(r"\d", text) and ("can" in text) and ("do" in text or "take" in text):
        return "negotiation"

    # Pickup / meet times
    if any(k in text for k in PICKUP_KEYWORDS):
        return "pickup"

    # General question
    if any(k in text for k in QUESTION_KEYWORDS) or "?" in message:
        return "question"

    return "other"
