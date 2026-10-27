# Decisions

## 001 - Python with src layout, pydantic, pytest
Context: lightweight NLP/backend prototype on a low-memory laptop.
Alternatives: other languages/frameworks (not evaluated in depth).
Consequences: FastAPI to be added in Milestone 4; no database yet.

## 002 - Language registry as JSON config
Context: new languages must not require code changes.
Evidence: registry validation tests pass (5 tests, run locally).
Consequences: language codes are unverified until Milestone 2 research.
