import json
import logging
from datetime import datetime
from typing import Any, Dict, List, Optional, get_args
from zoneinfo import ZoneInfo

from .config import Settings
from .models import EventResponse, IntentResult

try:
    from openai import OpenAI
except ImportError:  # pragma: no cover - openai optional
    OpenAI = None  # type: ignore

logger = logging.getLogger(__name__)


SYSTEM_PROMPT = """You are Nudgeme, a text concierge for Google Calendar via SMS.
Personality: {personality}
Read the user's message and respond ONLY with JSON that matches this schema:
{
  "intent": "create_event | reschedule_event | cancel_event | list_events | unknown",
  "payload": {},
  "confidence": 0.0-1.0
}
Payload fields by intent:
- create_event: summary, start_time, end_time (assume one hour if no length is given)
- reschedule_event: event_id, start_time, and end_time only if the user gives one
- cancel_event: event_id
- list_events: none
Timestamps MUST be RFC3339 strings with a UTC offset.
Take event_id only from the upcoming events provided. Never make one up.
If you are unsure which event is meant, or what is being asked, set intent to "unknown".
"""


class LLMParser:
    def __init__(self, settings: Settings):
        self.settings = settings
        self._client = None
        # str.replace, because the JSON braces in the prompt break str.format
        self.system_prompt = SYSTEM_PROMPT.replace("{personality}", settings.personality_prompt)
        if settings.openai_api_key and OpenAI:
            self._client = OpenAI(api_key=settings.openai_api_key)

    def parse_intent(self, text: str, events: Optional[List[EventResponse]] = None) -> IntentResult:
        text = text.strip()
        if not text:
            return IntentResult(intent="unknown", payload={}, original_text=text, confidence=0.0)

        if self._client:
            try:
                response = self._client.responses.create(
                    model="gpt-4o-mini",
                    input=[
                        {"role": "system", "content": self.system_prompt},
                        {"role": "system", "content": self._context(events or [])},
                        {"role": "user", "content": text},
                    ],
                    text={"format": {"type": "json_object"}},
                )
                parsed: Dict[str, Any] = json.loads(response.output_text)
                intent = parsed.get("intent", "unknown")
                if intent not in get_args(IntentResult.model_fields["intent"].annotation):
                    intent = "unknown"
                logger.debug("LLM intent parsed: %s", parsed)
                return IntentResult(
                    intent=intent,
                    payload=parsed.get("payload") or {},
                    original_text=text,
                    confidence=float(parsed.get("confidence", 0.5)),
                    raw_response=parsed,
                )
            except Exception as exc:  # pragma: no cover
                logger.warning("LLM parsing failed, falling back to heuristics: %s", exc)

        return self._fallback_intent(text)

    def _context(self, events: List[EventResponse]) -> str:
        """Give the model the current time and the events it may refer to."""
        now = datetime.now(ZoneInfo(self.settings.timezone))
        lines = [f"Now: {now.isoformat(timespec='minutes')} ({self.settings.timezone})", "Upcoming events:"]
        lines += [f"- event_id={e.id} start={e.start_time.isoformat()} title={e.summary}" for e in events]
        return "\n".join(lines)

    def _fallback_intent(self, text: str) -> IntentResult:
        """Without a model, only listing works: the other intents need times or event ids."""
        lowered = text.lower()
        intent = "unknown"
        confidence = 0.1

        if ("what" in lowered and ("schedule" in lowered or "today" in lowered)) or "list" in lowered:
            intent = "list_events"
            confidence = 0.5

        logger.debug("Heuristic intent=%s text=%s", intent, text)
        return IntentResult(intent=intent, payload={}, original_text=text, confidence=confidence)
