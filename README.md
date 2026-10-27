# LightLingo

A multilingual translation platform. The first target is English <-> Dagbanli (Dagbani).

## Current status: Milestones 1-4 complete; speech-translation research in progress

Exists today:
- Language registry (config/languages.json) with validation.
- Benchmark record schema and structural validator (scripts/validate_benchmark.py); no benchmark data yet.
- FastAPI service: GET /health, GET /v1/languages, POST /v1/translate.
- Provider interface (src/lightlingo/providers/base.py). NO real provider is connected.

With no provider, POST /v1/translate returns HTTP 503 with status "unavailable" and a null
translation. It never fabricates a translation. No model has been selected, and Dagbanli
translation quality has not been demonstrated. Do not use for any real translation.

## Setup (Linux, Python 3.10+)

    python3 -m venv .venv && source .venv/bin/activate
    pip install -e ".[dev]"
    pytest -q

## Run

    uvicorn lightlingo.main:app --port 8000

## API example (no provider configured)

    curl -s -X POST localhost:8000/v1/translate -H 'Content-Type: application/json' \
      -d '{"source_lang":"en","target_lang":"dag","text":"Good morning"}'
    # HTTP 503: {"status":"unavailable","translation":null,...}

Errors use {"error": {"code", "message"}}; submitted text is never echoed back.

## Known limitations

- Language codes are marked codes_verified: false until research confirms them.
- Max input 1000 characters (default). No rate limiting or request-log policy yet.
- Tests use a test-double provider that only tags its input; it is not a translation.

## Data and evaluation tools (no real data yet)

- `scripts/validate_benchmark.py`: structural validation of benchmark JSONL (candidate vs approved records).
- `scripts/import_elicitation.py`: converts a completed elicitation sheet into candidate records (consent-checked).
- `scripts/score_asr.py`: word/character error rates of ASR output against reviewed transcripts.
- Plans and decisions: `docs/DECISIONS.md`; research: `docs/RESEARCH_REGISTER.md`; field plan: `docs/FIELD_PROTOCOL.md`.

Scope: voice-first translation (ASR -> MT -> TTS), English<->Dagbanli first, Twi later. No component is connected yet.
