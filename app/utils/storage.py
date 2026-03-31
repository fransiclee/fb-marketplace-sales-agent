"""Load and save JSON data and conversation state."""

import json
from pathlib import Path

# Base paths relative to this file
_DATA_DIR = Path(__file__).resolve().parent.parent / "data"
ITEMS_PATH = _DATA_DIR / "items.json"
AVAILABILITY_PATH = _DATA_DIR / "availability.json"
CONVERSATIONS_PATH = _DATA_DIR / "conversations.json"


def load_json(path: Path, default=None):
    """Load JSON from path; return default if file missing or invalid."""
    if default is None:
        default = [] if "conversations" in path.name else {}
    try:
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        return default


def save_json(path: Path, data) -> None:
    """Write data as JSON to path."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)


def load_items():
    """Load marketplace items list."""
    return load_json(ITEMS_PATH, default=[])


def load_availability():
    """Load pickup availability (available_slots, booked_slots, timezone, default_location)."""
    return load_json(
        AVAILABILITY_PATH,
        default={"available_slots": [], "booked_slots": [], "timezone": "UTC", "default_location": ""},
    )


def save_availability(data: dict) -> None:
    """Persist availability data to disk."""
    save_json(AVAILABILITY_PATH, data)


def load_conversations():
    """Load all stored conversations."""
    return load_json(CONVERSATIONS_PATH, default=[])


def save_conversations(conversations: list) -> None:
    """Persist conversations to disk."""
    save_json(CONVERSATIONS_PATH, conversations)
