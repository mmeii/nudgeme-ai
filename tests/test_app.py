from datetime import datetime, timezone
from unittest.mock import MagicMock

import pytest
from fastapi.testclient import TestClient

from app import main, oauth
from app.config import get_settings
from app.llm_parser import LLMParser
from app.models import EventResponse


def test_app_starts_and_stops_reminder_engine():
    with TestClient(main.app):
        engine = main.get_container().reminder_engine
        assert engine.scheduler.running
    assert not engine._running


def test_parser_builds_prompt_with_personality():
    settings = get_settings()
    prompt = LLMParser(settings).system_prompt
    assert settings.personality_prompt in prompt
    assert '"payload": {' in prompt


@pytest.mark.parametrize(
    "text, intent",
    [
        ("What's on my schedule?", "list_events"),
        ("What’s on my schedule?", "list_events"),
        ("show today's schedule", "list_events"),
        ("list events", "list_events"),
        ("Add lunch tomorrow at noon", "create_event"),
        ("Schedule a call at 2pm", "create_event"),
        ("add movie night to my schedule", "create_event"),
        ("Move my dentist appointment to 3pm", "reschedule_event"),
        ("reschedule dentist to 3pm", "reschedule_event"),
        ("cancel lunch", "cancel_event"),
        ("hello", "unknown"),
    ],
)
def test_fallback_intent(text, intent):
    assert LLMParser(get_settings()).parse_intent(text).intent == intent


def test_sms_webhook_lists_todays_events():
    start = datetime(2030, 1, 1, 12, tzinfo=timezone.utc)
    container = main.get_container()
    container.calendar_client = MagicMock()
    container.calendar_client.list_events_today.return_value = [
        EventResponse(
            id="1", summary="Lunch", description=None, start_time=start,
            end_time=start.replace(hour=13), timezone="UTC", status="confirmed",
        )
    ]

    response = TestClient(main.app).post(
        "/twilio/webhook", data={"From": "+15550000001", "Body": "What's on my schedule?"}
    )

    assert response.status_code == 200
    assert "Lunch" in response.text


def test_oauth_callback_reuses_pkce_verifier(monkeypatch):
    used = {}

    def fake_fetch_token(flow, code):
        used["verifier"] = flow.code_verifier

    monkeypatch.setattr(oauth.Flow, "fetch_token", fake_fetch_token)
    monkeypatch.setattr(oauth.Flow, "credentials", MagicMock())
    monkeypatch.setattr(oauth.TokenStore, "save_credentials", MagicMock())
    client = TestClient(main.app)
    state = client.get("/oauth/google/start").json()["state"]
    verifier = oauth._state_cache[state]

    response = client.get("/oauth/google/callback", params={"code": "abc", "state": state})

    assert response.status_code == 200
    assert verifier and used["verifier"] == verifier
