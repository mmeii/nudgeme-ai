# Nudgeme AI

An SMS assistant for Google Calendar, built with FastAPI, Twilio and OpenAI.

> Work in progress: a single-user prototype.

## What it does

- Answers "what's on today?" by text
- Creates, moves and cancels events from plain-language messages (needs OpenAI)
- Sends a reminder 2 hours and 10 minutes before each event

## Run it

You need Python 3.11+, a Google Cloud project with the Calendar API enabled, a Twilio number and an OpenAI API key.

```bash
./scripts/setup.sh          # creates .venv and .env
# fill in .env, including API_KEY and PUBLIC_BASE_URL
source .venv/bin/activate
uvicorn app.main:app --reload
```

1. Connect your calendar by opening the URL returned by:
   ```bash
   curl -H "X-API-Key: <your key>" http://localhost:8000/oauth/google/start
   ```
2. Expose the server (for example, `ngrok http 8000`) and set `PUBLIC_BASE_URL` to that address.
3. In Twilio, set the messaging webhook to `<PUBLIC_BASE_URL>/twilio/webhook`.

## Security

- The `/events` and `/oauth/google/start` endpoints require the `X-API-Key` header.
- The webhook checks Twilio's signature and only acts on messages from your own number.

## License

[MIT](LICENSE)
