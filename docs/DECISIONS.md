# Decisions

## 001 - Python with src layout, pydantic, pytest
Context: lightweight NLP/backend prototype on a low-memory laptop.
Alternatives: other languages/frameworks (not evaluated in depth).
Consequences: FastAPI to be added in Milestone 4; no database yet.

## 002 - Language registry as JSON config
Context: new languages must not require code changes.
Evidence: registry validation tests pass (5 tests, run locally).
Consequences: language codes are unverified until Milestone 2 research.

## 005 - Voice-first scope; supersedes the "speech deferred" part of 004 (2026-10-27)
Context: project owner clarified the goal: people who cannot read must be able to speak in one Ghanaian language and be
understood in another. First pair: Twi <-> Dagbanli, with English as bridge; test mode with native-speaker volunteers.
Decision: scope is cascaded speech translation (ASR -> MT -> TTS) per language, evaluated per component. Improvement
comes from consented, native-speaker-reviewed data and periodic retraining against a protected benchmark, never from live
learning on raw conversations. Style, tone and register are captured as reviewed data fields.
Alternatives: end-to-end speech-to-speech (rejected for now: data requirements); text-only (rejected: excludes non-readers).
Consequences: add ASR/TTS provider interfaces, a Twi language entry, and a component audit before building more.
