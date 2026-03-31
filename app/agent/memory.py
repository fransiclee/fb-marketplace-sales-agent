"""Simple in-memory and persisted conversation state."""

from typing import Any
from app.utils.storage import load_conversations, save_conversations


def get_session_messages(session_id: str) -> list[dict[str, Any]]:
    """Get message history for a session from disk."""
    convos = load_conversations()
    for c in convos:
        if c.get("session_id") == session_id:
            return c.get("messages", [])
    return []


def append_message(session_id: str, role: str, content: str) -> None:
    """Append a message to the session and persist."""
    convos = load_conversations()
    found = False
    for c in convos:
        if c.get("session_id") == session_id:
            c.setdefault("messages", []).append({"role": role, "content": content})
            found = True
            break
    if not found:
        convos.append({
            "session_id": session_id,
            "messages": [{"role": role, "content": content}],
        })
    save_conversations(convos)


def get_session_state(session_id: str) -> dict[str, Any]:
    """Get arbitrary state for a session (e.g. current item, last_offer)."""
    convos = load_conversations()
    for c in convos:
        if c.get("session_id") == session_id:
            return c.get("state", {})
    return {}


def set_session_state(session_id: str, key: str, value: Any) -> None:
    """Set one state key for the session and persist."""
    convos = load_conversations()
    for c in convos:
        if c.get("session_id") == session_id:
            c.setdefault("state", {})[key] = value
            save_conversations(convos)
            return
    convos.append({
        "session_id": session_id,
        "messages": [],
        "state": {key: value},
    })
    save_conversations(convos)
