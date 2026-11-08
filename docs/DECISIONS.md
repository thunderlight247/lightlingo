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

## 009 - App-first TEST BUILD scope (PROPOSED, not yet accepted by owner) (2026-11-03)
Context: owner requires the first version to be an app that real people can test, with real progress and several languages.
REMEMBER.md parts 9-12 describe the proposal; no provider with commercially usable licence exists yet (see F12, Khaya EULA).
Decision (proposed):
- The first app is a clearly labelled TEST BUILD, not a finished product. It makes no accuracy claims.
- Each stage (ASR, MT, TTS) reports its own status: ok, unavailable, error, or skipped. Nothing is faked; a missing provider is
  reported as unavailable.
- Each language and direction shows an honest status badge taken from evidence (not_supported, partial, experimental,
  baseline_measured, pilot_ready), per REMEMBER.md 12.2.
- Feedback from testers is stored as candidate data only. It is never used for training until a reviewer approves it and consent
  covers training.
- Core screen is voice-first (large microphone control) with icons and spoken prompts, so people who cannot read can use it.
- Target platform: installable web app (PWA), mobile-first for Android Chrome, on the existing FastAPI backend. Not finalised.
- Non-goals for v1: accounts and payments, app-store release, on-device models, end-to-end speech-to-speech, languages without an
  evaluation plan, any commercial launch.
Alternatives: native Android app first (slower to test, app-store review); text-only web app (excludes non-readers).
Consequences: A1 (provider interfaces, capability registry, quota guard, /v1/speech-translate) is the backend for this build.
A2 (real providers) and hosting stay blocked until the owner accepts this decision and answers REMEMBER.md part 18.
Acceptance: owner review of REMEMBER.md parts 9-18. Change Status to ACCEPTED when that review is done.
