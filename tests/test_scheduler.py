"""Unit tests for app.agent.scheduler."""

import json
from pathlib import Path

import pytest

from app.agent import scheduler
from app.utils.storage import AVAILABILITY_PATH, load_availability, save_availability


# Sample data for tests
ORIGINAL_AVAILABILITY = {
    "timezone": "America/New_York",
    "default_location": "Meet at my place or neutral spot nearby",
    "available_slots": [
        {"id": "sat-10", "day": "Saturday", "start": "10:00", "end": "12:00"},
        {"id": "sat-14", "day": "Saturday", "start": "14:00", "end": "16:00"},
        {"id": "sun-11", "day": "Sunday", "start": "11:00", "end": "13:00"},
    ],
    "booked_slots": [],
}


@pytest.fixture(autouse=True)
def reset_availability():
    """Restore availability.json after each test that modifies it."""
    try:
        with open(AVAILABILITY_PATH, "r", encoding="utf-8") as f:
            saved = json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        saved = None
    yield
    if saved is not None:
        save_availability(saved)
    else:
        save_availability(ORIGINAL_AVAILABILITY)


def test_suggest_returns_at_most_two_slots():
    save_availability(ORIGINAL_AVAILABILITY)
    result = scheduler.suggest_available_slots(max_slots=2)
    assert "slots" in result
    assert "message" in result
    assert len(result["slots"]) <= 2
    assert len(result["slots"]) == 2
    for s in result["slots"]:
        assert "id" in s
        assert "day" in s
        assert "start" in s
        assert "end" in s


def test_suggest_structured_output():
    save_availability(ORIGINAL_AVAILABILITY)
    result = scheduler.suggest_available_slots(max_slots=2)
    assert isinstance(result["slots"], list)
    assert isinstance(result["message"], str)
    assert "Saturday" in result["message"]
    assert result["slots"][0]["day"] == "Saturday"
    assert result["slots"][0]["start"] == "10:00"


def test_suggest_respects_max_slots():
    save_availability(ORIGINAL_AVAILABILITY)
    result_one = scheduler.suggest_available_slots(max_slots=1)
    assert len(result_one["slots"]) == 1
    result_three = scheduler.suggest_available_slots(max_slots=3)
    assert len(result_three["slots"]) == 3


def test_suggest_no_slots_message_when_empty():
    save_availability({
        "timezone": "UTC",
        "default_location": "Somewhere",
        "available_slots": [],
        "booked_slots": [],
    })
    result = scheduler.suggest_available_slots(max_slots=2)
    assert result["slots"] == []
    assert "message" in result
    assert "open slots" in result["message"].lower() or "no" in result["message"].lower()


def test_confirm_slot_success_structured():
    save_availability(ORIGINAL_AVAILABILITY)
    result = scheduler.confirm_slot("sat-10")
    assert result["success"] is True
    assert result["slot"] is not None
    assert result["slot"]["id"] == "sat-10"
    assert result["slot"]["day"] == "Saturday"
    assert result["slot"]["start"] == "10:00"
    assert "message" in result
    assert "confirmed" in result["message"].lower() or "10" in result["message"]


def test_confirm_slot_moves_from_available_to_booked():
    save_availability(ORIGINAL_AVAILABILITY)
    before = load_availability()
    assert len(before["available_slots"]) == 3
    assert len(before["booked_slots"]) == 0

    scheduler.confirm_slot("sat-10")

    after = load_availability()
    available_ids = [s["id"] for s in after["available_slots"]]
    booked_ids = [s["id"] for s in after["booked_slots"]]
    assert "sat-10" not in available_ids
    assert "sat-10" in booked_ids
    assert len(after["available_slots"]) == 2
    assert len(after["booked_slots"]) == 1


def test_confirm_slot_by_day_and_time():
    save_availability(ORIGINAL_AVAILABILITY)
    result = scheduler.confirm_slot("Saturday 10:00")
    assert result["success"] is True
    assert result["slot"]["id"] == "sat-10"
    after = load_availability()
    assert any(s["id"] == "sat-10" for s in after["booked_slots"])


def test_confirm_slot_invalid_selection():
    save_availability(ORIGINAL_AVAILABILITY)
    result = scheduler.confirm_slot("Tuesday 3pm")
    assert result["success"] is False
    assert result["slot"] is None
    assert "message" in result
    after = load_availability()
    assert len(after["available_slots"]) == 3
    assert len(after["booked_slots"]) == 0


def test_confirm_slot_empty_available():
    save_availability({
        "timezone": "UTC",
        "default_location": "",
        "available_slots": [],
        "booked_slots": [{"id": "sat-10", "day": "Saturday", "start": "10:00", "end": "12:00"}],
    })
    result = scheduler.confirm_slot("sat-10")
    assert result["success"] is False
    assert result["slot"] is None
    assert "no available" in result["message"].lower() or "no" in result["message"].lower()


def test_get_pickup_suggestions_returns_string():
    save_availability(ORIGINAL_AVAILABILITY)
    msg = scheduler.get_pickup_suggestions()
    assert isinstance(msg, str)
    assert "Saturday" in msg or "pickup" in msg.lower()
