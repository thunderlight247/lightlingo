# LightLingo

A multilingual translation platform. The first target is English <-> Dagbanli (Dagbani).

## Current status: Milestone 1 (foundation)

Exists today:
- A language registry (`config/languages.json`, loaded by `src/lightlingo/languages.py`) with validation.
- Unit tests for the registry.

Does NOT exist yet: any translation provider, API, benchmark data, or evaluation.
No model has been selected. Dagbanli translation quality has not been demonstrated.

## Setup (Linux, Python 3.10+)

    python3 -m venv .venv && source .venv/bin/activate
    pip install -e ".[dev]"
    pytest -q

## Known limitations

- Language codes in the registry are marked `codes_verified: false` until research confirms them.
- This project is not suitable for any real translation use yet.
