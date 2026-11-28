# FlagFlight

**A release copilot for Flagsmith · Toggle Wars Track 02.** Describe a change in plain English, inspect the exact flag change, and approve it yourself. FlagFlight re-reads the flag before writing and verifies the result after writing. It also provides the previous state as a manual rollback instruction.

FlagFlight is a prototype for use on your own computer and a dedicated **non-production** Flagsmith environment. It changes the environment-default enabled state, not a staged percentage rollout. It does not automatically roll back, evaluate health metrics, manage segments, or prove that an enable operation is safe. Segment and identity overrides may behave differently. A change by another actor between the final read and PATCH remains possible because the API operation is not an atomic compare-and-swap. Always inspect the actual environment and state before approval.

## How it works

1. Fetch default feature states from the [Flagsmith Management API](https://docs.flagsmith.com/integrating-with-flagsmith/flagsmith-api-overview/management-api), using an organisation token stored only in local environment variables.
2. Send the user's request and a minimal list of flag names, IDs and enabled states to OpenRouter's `openrouter/free` model. The AI suggests **one** existing flag and a boolean state. It has no write tool or credentials.
3. Validate the selected ID against the fresh inventory, show before/after and rollback, and require the human to type the exact change. Plans expire after five minutes and can be used once.
4. On approval, re-read the state and reject a changed plan; PATCH the Flagsmith feature-state endpoint and re-read the result. A verification failure must be investigated in Flagsmith before retrying.

The free provider is rate-limited and model quality varies. Flag names and the typed request are shared with OpenRouter and its routed model providers; use synthetic test names and avoid secrets. No OpenAI calls or paid-model fallback are configured.

## Start locally

Requires Python 3.11 and a Flagsmith Cloud account. Create a **dedicated test environment** with a simple on/off feature flag. Obtain its environment key from Flagsmith and an organisation API key with only the permissions available and appropriate for your test. Free plans may not support granular permissions; organisation-admin tokens can have broad access. Never use a production token or commit credentials.

```sh
python3.11 -m venv .venv
.venv/bin/pip install -r requirements.txt
cp .env.example .env
# Edit .env locally: FLAGSMITH_ENVIRONMENT_KEY, FLAGSMITH_MANAGEMENT_TOKEN,
# OPENROUTER_API_KEY. Never share or commit these values.
.venv/bin/python -m uvicorn app:app --host 127.0.0.1 --port 8765
```

Open http://127.0.0.1:8765/. The management token is never exposed to the browser. The server is designed for localhost, not internet deployment. Keep it on a trusted machine. The current implementation fails closed when an environment has more than one page of flags.

## Demo

To explore without credentials, run `FLAGFLIGHT_DEMO=true .venv/bin/python -m uvicorn app:app --host 127.0.0.1 --port 8765`. This runs a deterministic, in-memory simulation: it calls neither Flagsmith nor an AI model, resets on restart, and is visibly labelled. Use “Enable checkout_test”, type `checkout_test ON`, then request the reverse. This demonstrates the UI and approval logic only; it is not evidence of the live integration.

For the real integration:

1. In Flagsmith, create a test flag such as `checkout_test` in a dedicated non-production environment and leave it disabled.
2. Connect your test environment locally and refresh the flag list.
3. Request “Enable checkout_test”. Inspect the proposed environment-default change and rollback instruction.
4. Type `checkout_test ON` to approve. The interface reports success only after re-reading Flagsmith. Open Flagsmith to independently check the state.
5. Request the reverse change and approve `checkout_test OFF` to restore the original state. The rollback instruction is guidance; it is not an automatic rollback.

The tests use mocks for Flagsmith and the AI model; they are not evidence of a live integration. Run `pytest -q` from this directory. A live demo requires the credentials and test flag described above.

## Status

The local interface and safety tests are implemented. Live Flagsmith and AI verification, public repository, and a short demo video are still required for a completed hackathon submission.
