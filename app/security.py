"""Access checks for the HTTP API and the Twilio webhook."""

from __future__ import annotations

import secrets
from typing import Mapping, Optional

from fastapi import Depends, Header, HTTPException
from twilio.request_validator import RequestValidator

from .config import Settings, get_settings


def require_api_key(
    x_api_key: Optional[str] = Header(default=None),
    settings: Settings = Depends(get_settings),
) -> None:
    """Reject requests without the API key. With no key configured, reject everything."""
    if not settings.api_key:
        raise HTTPException(status_code=503, detail="Set API_KEY to use this endpoint")
    if not x_api_key or not secrets.compare_digest(x_api_key.encode(), settings.api_key.encode()):
        raise HTTPException(status_code=401, detail="Missing or wrong X-API-Key")


def is_from_twilio(settings: Settings, path: str, form: Mapping[str, str], signature: str) -> bool:
    """Check Twilio's signature against the public URL that Twilio was given."""
    url = settings.public_base_url.rstrip("/") + path
    return RequestValidator(settings.twilio_auth_token).validate(url, dict(form), signature)
