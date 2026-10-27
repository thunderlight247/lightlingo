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

## 006 - Revised plan: component audit, then cascaded pilot (2026-10-27)
Stages and acceptance criteria:
1. Elicitation (data/elicitation_sheet_v1.csv): >= 2 native speakers per language complete the sheet with recorded consent;
   disagreements kept as separate records. Done when the validator accepts the resulting JSONL (candidate/needs_review).
2. Component audit: native speakers rate ASR, MT and TTS separately for Twi and Dagbanli on these phrases, using Khaya's free
   quota (cap 80 calls/month) and open models as comparators. Done when per-component results and error types are recorded.
3. Cascaded demo (ASR -> MT -> TTS), research-only. Done when it runs end to end and failures are logged per component.
4. Consented feedback loop and periodic retraining on approved data, gated by the protected benchmark (Milestone 8).
5. Small test-mode pilot. Further languages only after a meaningful evaluation exists for each.
Notes: Twi<->Dagbanli goes via English until direct reviewed data exists. All current models are non-commercial (F12).

## 007 - Dagbanli first; Twi as control and later cross-language demo (2026-10-27)
Context: owner asked why not Dagbanli first. Dagbanli is the charter's starting language and the least-resourced link.
Decision: stages 1-3 of decision 006 run for English<->Dagbanli first. Twi is registered but only enters work as (a) a
control for judging whether component weakness is Dagbanli-specific, and (b) the second language for the Twi<->Dagbanli demo.
Consequences: elicitation sheet unchanged (Dagbanli column may be filled alone); Dagbanli speakers are prioritised.

## 008 - Component audit starts with speech recognition (2026-10-27)
Context: owner did not choose; reversible default. Round-1 recordings double as ASR test audio; recognition is the first link.
Decision: audit ASR first (Sunbird Whisper via cloud notebook; Khaya ASR within quota), scored by WER/CER against
reviewer transcripts (src/lightlingo/metrics.py). TTS audited after, by native-speaker listening ratings.
