import pytest

from app import main
from app.config import Settings, get_settings


@pytest.fixture(autouse=True)
def fake_environment(monkeypatch, tmp_path):
    """Fake credentials and temp data files, so tests never touch a real .env or account."""
    monkeypatch.setitem(Settings.model_config, "env_file", None)
    values = {
        "TZ": "UTC",
        "GOOGLE_CLIENT_ID": "test-client",
        "GOOGLE_CLIENT_SECRET": "test-secret",
        "GOOGLE_TOKEN_PATH": str(tmp_path / "token.json"),
        "REMINDER_STATE_PATH": str(tmp_path / "reminders.json"),
        "TWILIO_ACCOUNT_SID": "AC" + "0" * 32,
        "TWILIO_AUTH_TOKEN": "test-token",
        "TWILIO_FROM_NUMBER": "+15550000000",
        "USER_PHONE_NUMBER": "+15550000001",
    }
    for name, value in values.items():
        monkeypatch.setenv(name, value)
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    monkeypatch.setattr(main, "_container", None)
    get_settings.cache_clear()
    yield
    get_settings.cache_clear()
