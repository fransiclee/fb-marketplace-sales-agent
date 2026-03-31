"""Pickup scheduling: suggest available slots and confirm bookings."""

from typing import Any

from app.utils.storage import load_availability, save_availability

MAX_SUGGESTED_SLOTS = 2


def _slot_id(slot: dict) -> str:
    """Get or derive a stable id for a slot."""
    if slot.get("id"):
        return slot["id"]
    day = (slot.get("day") or "").replace(" ", "").lower()
    start = (slot.get("start") or "").replace(":", "")
    return f"{day}-{start}" if day and start else ""


def _normalize_slots(slots: list[dict]) -> list[dict]:
    """Ensure each slot has an id; return new list."""
    out = []
    for s in slots:
        s = dict(s)
        if not s.get("id"):
            s["id"] = _slot_id(s)
        out.append(s)
    return out


def _load_data() -> dict[str, Any]:
    """Load availability and normalize slot ids. Supports legacy 'slots' as available_slots."""
    data = load_availability()
    available = data.get("available_slots")
    if available is None and "slots" in data:
        available = data["slots"]
    available = _normalize_slots(available or [])
    booked = _normalize_slots(data.get("booked_slots") or [])
    return {
        "timezone": data.get("timezone", "UTC"),
        "default_location": data.get("default_location", ""),
        "available_slots": available,
        "booked_slots": booked,
    }


def _save_data(data: dict[str, Any]) -> None:
    """Persist availability (available_slots, booked_slots, timezone, default_location)."""
    save_availability({
        "timezone": data["timezone"],
        "default_location": data["default_location"],
        "available_slots": data["available_slots"],
        "booked_slots": data["booked_slots"],
    })


def _slot_matches(slot: dict, selection: str) -> bool:
    """True if selection refers to this slot (id, or day + start)."""
    sel = selection.strip().lower().replace(":", "")
    if not sel:
        return False
    sid = (_slot_id(slot) or "").lower().replace(":", "")
    if sid and (sel in sid or sid in sel):
        return True
    day = (slot.get("day") or "").lower()
    start = (slot.get("start") or "").lower().replace(":", "")
    # "saturday 10" or "sat 10" or "10 saturday"
    if day and start:
        combined = f"{day} {start}"
        if sel in combined or combined.replace(" ", "").startswith(sel.replace(" ", "")):
            return True
    if day and sel in day:
        return True
    if start and sel in start:
        return True
    return False


def suggest_available_slots(max_slots: int = MAX_SUGGESTED_SLOTS) -> dict[str, Any]:
    """
    Suggest up to max_slots available pickup slots.

    Returns:
        {
            "slots": [ {"id": str, "day": str, "start": str, "end": str}, ... ],
            "message": str
        }
    """
    data = _load_data()
    available = data["available_slots"]
    location = data["default_location"]
    suggested = available[: max(0, max_slots)]

    if not suggested:
        message = (
            "I don't have any open slots right now. "
            "Message me with times that work for you and we'll figure it out."
        )
        if location:
            message += " " + location
        return {"slots": [], "message": message, "default_location": location, "empty": True}

    lines = ["Here are some times I'm free for pickup:"]
    for s in suggested:
        lines.append(f"• {s.get('day', '?')}: {s.get('start', '?')}–{s.get('end', '?')}")
    if location:
        lines.append("")
        lines.append(location)
    return {
        "slots": suggested,
        "message": "\n".join(lines),
        "default_location": location,
        "empty": False,
    }


def confirm_slot(selection: str) -> dict[str, Any]:
    """
    Confirm a selected slot if it exists in available_slots; move it to booked_slots.

    selection: user input such as "Saturday 10:00", "sat-10", or "the first one".

    Returns:
        {
            "success": bool,
            "slot": {"id": str, "day": str, "start": str, "end": str} | None,
            "message": str
        }
    """
    data = _load_data()
    available = data["available_slots"]
    booked = data["booked_slots"]

    if not available:
        return {
            "success": False,
            "slot": None,
            "message": "There are no available slots to confirm.",
        }

    # Find first matching slot
    match_idx = -1
    matched_slot = None
    for i, s in enumerate(available):
        if _slot_matches(s, selection):
            match_idx = i
            matched_slot = dict(s)
            break

    if match_idx < 0 or not matched_slot:
        return {
            "success": False,
            "slot": None,
            "message": f"I couldn't find a slot matching \"{selection.strip()}\". Reply with one of the suggested times (e.g. Saturday 10:00).",
        }

    # Move from available to booked
    available_new = [s for j, s in enumerate(available) if j != match_idx]
    booked_new = booked + [matched_slot]
    data["available_slots"] = available_new
    data["booked_slots"] = booked_new
    _save_data(data)

    day = matched_slot.get("day", "?")
    start = matched_slot.get("start", "?")
    end = matched_slot.get("end", "?")
    return {
        "success": True,
        "slot": matched_slot,
        "message": f"Done! You're confirmed for {day} {start}–{end}. See you then!",
    }


def get_pickup_suggestions() -> str:
    """Return a human-readable message suggesting up to 2 available pickup slots (for responder)."""
    result = suggest_available_slots(max_slots=MAX_SUGGESTED_SLOTS)
    return result["message"]
