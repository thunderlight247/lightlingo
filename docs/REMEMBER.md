# LightLingo: remember.md (project record, start to last step)

Last updated: 2026-11-03 (v2: adds the app-first plan, parts 9-18). Repo: ~/lightlingo (Linux Mint laptop, ~3.6 GiB RAM). Write only what is verified; "UNVERIFIED" means not checked.
To resume work in a new chat, paste this file first, then say what you are on.

---------------------------------------------------------------------

## 1. What LightLingo is

A voice-first translation platform so a person who speaks one Ghanaian language can speak and be understood in another, including
people who cannot read. Pilot pair: Dagbanli (Dagbani) first, with English as the bridge; Twi is registered as the second language
(control and later Twi<->Dagbanli demo). More languages only after each has a real evaluation.

Pipeline: speech recognition (ASR) -> translation (MT) -> speech output (TTS), judged per component, per language, per direction.
Improvement comes from consented, native-speaker-reviewed data and periodic retraining against a protected benchmark, not from live
learning on raw conversations. Style and tone are captured as reviewed data fields (register, dialect).

APP-FIRST GOAL (owner requirement, 2026-11-03): the first version must land as an APP that real people can test, with real
progress and several languages. It is a TEST BUILD, not a finished product: each language and direction shows an honest status badge
from evidence, and the app doubles as the tool that collects consented feedback from native speakers. See parts 9 to 18.

Principles: research before building; evidence over assumption; small tested steps; never treat machine output as ground truth;
protect volunteers' data; stay cost-conscious; make no accuracy claims without evidence.

---------------------------------------------------------------------

## 2. Steps done, in order (with what was verified)

### Milestone 1: Project foundation  [COMPLETE]
- Created repo, Python venv, pyproject.toml (pydantic; dev: pytest, httpx), .gitignore, src layout.
- Language registry: config/languages.json + src/lightlingo/languages.py (validation: unique ids, pairs reference known languages,
  no identical source/target). Docs: README, PROJECT_CHARTER, DECISIONS, RESEARCH_REGISTER, DATA_GOVERNANCE, EVALUATION_PLAN.
- Verified: tests passed on the laptop.

### Milestone 2: Research existing solutions  [COMPLETE, open questions carried forward]
Findings (all in docs/RESEARCH_REGISTER.md, F1 to F13):
- F1 VERIFIED: NLLB-200 / FLORES-200 list has no Dagbani (no dag_Latn) and no Ga. Twi (twi_Latn), Akan, Ewe, Hausa, Mossi are listed.
- F2 REPORTED: abdulhafis/en-dag-translator-nllb (LoRA on NLLB-600M, en->dag only). Card reports BLEU 15.41, chrF++ 36.36; test-set
  provenance unknown. Adapter licence MIT on card, but base model is CC-BY-NC-4.0 (F12). Card usage snippet points at the wrong repo.
- F3/F4: corpus lineage includes research-use-only text; dictionary-derived Dagbani datasets were machine-extracted by LLMs (not verified
  human translations).
- F9 Khaya (hosted): portal https://developer.khaya.ai lists Dagbani. Translation API v2 is current (v1 deprecated). Free Developer tier:
  100 calls/month, 10 requests/min. Enterprise: $749/month, 200,000 calls, 3500 req/min. Khaya App EULA (reviewed): personal,
  non-commercial licence; outputs may not be used to build competing models; data sent is non-confidential and reusable by the provider;
  fees/limits/availability can change without notice; no accuracy warranty. Separate "Terms of Use" on the subscribe form NOT reviewed.
  Direction support (en<->dag), retention periods: UNVERIFIED. Owner's informal test: Khaya text looked somewhat accurate; its speech
  output was not accurate.
- F10 REPORTED: GhanaNLP human-translated parallel corpora cover Twi, Fante, Ewe, Ga, Kusaal, NOT Dagbanli.
- F11: no peer-reviewed English-Dagbanli MT paper found in one pass (absence not proof). Masakhane/Lanfrica/ACL not yet checked.
- F12 VERIFIED on model card: facebook/nllb-200-distilled-600M is CC-BY-NC-4.0, a research model not for production. So NO verified
  commercially usable en<->dag translation option exists yet. MMS-TTS checkpoints seen are CC-BY-NC-4.0; whether a Dagbani one exists UNVERIFIED.
  Dagaare (dga) is a DIFFERENT language from Dagbani (dag).
- F13 Sunbird/asr-whisper-51-african-languages (Whisper large-v3, ~2B params, apache-2.0 on card, gated, preview). Card reports Dagbani
  WER 0.321 / CER 0.109 on 100 dev-split clips (read speech from source datasets: Common Voice, Google Waxal). Waxal licence UNVERIFIED.
  Language token for Dagbani on the card: 50348 (Dagaare 50347, English 50259). A related model name `SunflowerASR-51-african-languages`
  appeared in search results: UNVERIFIED, not used.

### Milestone 3: Benchmark and data governance  [COMPLETE]
- src/lightlingo/benchmark.py + scripts/validate_benchmark.py. Record statuses: candidate, needs_review, reviewed, approved, rejected.
  Rules enforced: reference_translation only when reviewed/approved (with reviewer_ref); approved needs known provenance and usage_rights;
  eval_eligible needs approved + dev/test split; unknown language ids, identical languages, duplicate ids, malformed JSON rejected;
  same normalised source text across different splits flagged (exact-match leakage only, not fuzzy).
- docs/DATA_GOVERNANCE.md, docs/EVALUATION_PLAN.md rewritten to match. data/schemas/review_sheet_template.csv.
- Verified: 16 tests at the end of this milestone.

### Milestone 4: API foundation  [COMPLETE]
- FastAPI: GET /health, GET /v1/languages, POST /v1/translate. Provider interface (providers/base.py). With no provider configured,
  /v1/translate returns HTTP 503 status "unavailable", translation null: it never fabricates. Errors use {"error":{"code","message"}};
  submitted text is never echoed. Max text 1000 chars (default). Rate limiting and log policy NOT implemented (planned Milestone 10).
- Verified: tests passed; live smoke test (uvicorn + curl) showed the 503 behaviour.

### Scope change and planning decisions (docs/DECISIONS.md)
- 003 Khaya only as an experimental, personal, non-commercial baseline; never send reference translations or real user text; never use
  its output as training data, pseudo-labels or benchmark references.
- 004 Text first, speech deferred; current candidates are research comparators.  (speech-deferral part SUPERSEDED by 005)
- 005 Voice-first scope (ASR -> MT -> TTS), Twi<->Dagbanli goal, test mode with native-speaker volunteers.
- 006 Revised plan, stages 1-5 (see section 5). 007 Dagbanli first; Twi as control/second language.
- 008 Component audit starts with speech recognition; TTS audited later by native-speaker listening ratings.

### Data collection tooling
- data/elicitation/elicitation_sheet_v1.csv: 40 English prompt phrases (greetings, shopping, directions, health, numbers, instructions,
  politeness, negation/ambiguity). Columns include dagbanli_translation, dagbanli_dialect, register (casual/formal/to_elder),
  speaker_ref, consent_recorded(y/n), notes. Twi column optional.
- src/lightlingo/elicitation.py + scripts/import_elicitation.py: converts consented rows to CANDIDATE records (never references).
  scripts/export_reference_tsv.py writes DRAFT reference transcripts (clip_id<TAB>text).
- docs/FIELD_PROTOCOL.md (draft, round 1 = 6-8 speakers, Tamale area; oral collection for people who do not read; consent per use),
  data/schemas/speaker_registry_template.csv. Volunteer briefing and reviewer guide were drafted as separate files (not in repo yet):
  consent wording is NOT written and needs community/legal input.
- Data coverage statement: round 1 describes Tamale-area Dagbanli as speakers named it; owner says local dialect is mostly the same.

### Trial speaker S01 (1 volunteer)
- 40 phrases filled, 43 audio clips (.mp4 from phone; 3 phrases have _a/_b variants). Importer: 40 rows, 40 valid candidate records,
  0 skipped. Audio copied with matching checksums into data/private/audio/S01/. Converted copies (16 kHz mono WAV) in
  data/private/audio_16k/S01/ using ffmpeg (already installed). Local archive ~/lightlingo_private_backup_S01.tar.gz (3.9 MB, 43 clips
  verified inside). Originals on the phone. Storage decision (docs/DATA_GOVERNANCE.md): working copy + archive on the laptop only,
  no off-device backup yet; review before round 1 expands.
- Audio privacy rules: data/private/ is git-ignored (also *.wav, *.m4a, *.mp3, *.ogg, *.opus). Never push it; never send audio by WhatsApp/email.

### ASR evaluation tools (all tested)
- src/lightlingo/metrics.py (WER/CER; NFC, casefold, punctuation removed, apostrophes kept; spelling variants NOT unified, deliberately).
- src/lightlingo/asr_eval.py + scripts/score_asr.py (micro-averaged corpus WER/CER, reports missing/unmatched clips),
  scripts/asr_diagnostics.py (statistics only, never prints transcript text).
- Reviewer tooling (rewritten 2026-11-08, after the originals could not be recovered): src/lightlingo/review_sheet.py,
  scripts/make_review_sheet.py (drafts + audio dir -> CSV sheet), scripts/finish_review.py (completed sheet -> reviewed TSV; writes nothing
  if any row is invalid), tests/test_review_sheet.py. The originals' behaviour is NOT known to match. Columns follow
  data/schemas/review_sheet_template.csv only in spirit; the sheet has its own simpler header.

### First real ASR run on S01 (Kaggle notebook, Sunbird model)
- Setup lessons: Kaggle needs phone verification before Internet and GPU can be enabled; dataset must be attached via Add Input ->
  Datasets (not Notebooks); secret HF_TOKEN stored in Add-ons -> Secrets; paths looked like /kaggle/input/datasets/<user>/<name>;
  output files must be copied into /kaggle/working to be downloadable; accept the model's gate on huggingface.co.
- Result: 43 clips transcribed, 0 skipped, ~1-2 s per clip on GPU. Model revision recorded in data/private/run_info_S01.json.
- Language-token check (VALID): forcing the English or Dagaare token instead of Dagbani changed the output on 8/8 clips, so the Dagbani
  token is applied and the model config forces no language of its own. (An earlier check I proposed was invalid; ignore it.)
- Rough comparison against UNREVIEWED draft references: 36 clips scored, corpus WER 0.891, CER 0.610; 7 clips (_a/_b) unmatched.
  Diagnostics: 0 empty outputs, mean length ratio 1.09, per-clip WER buckets exact 1 / 0-0.5: 5 / 0.5-1.0: 6 / >=1.0: 24,
  no repeated outputs. NOT an accuracy estimate: the draft text may not match what was said, phrases are very short, spelling varies, one speaker.
  The cause is unknown until reviewed transcripts exist.

---------------------------------------------------------------------

## 3. Current state and blockers (as of 2026-11-03)

- Last test count seen by the owner: 52 passed (commit f729b68 was the last confirmed). The working tree had 72 passing tests on 2026-11-08 (A1 backend, fake providers only).
- Done: foundation, research (first passes), benchmark schema, API skeleton, collection tooling, one-speaker audio pipeline.
- NOT done: any reviewed transcript; any verified accuracy number; any translation component connected; any TTS test; consent wording;
  volunteer briefing review by the community adviser; off-device backup; commercial-licence route.
- Biggest blockers: (1) a literate Dagbanli reviewer to produce verified transcripts; (2) consent/ethics with the community adviser;
  (3) no commercially usable base model identified.
- Pending owner actions: confirm S01 agreed to cloud processing of their audio; clean up Kaggle (delete dataset lightlingo-s01-16k, clear
  notebook outputs, delete HF_TOKEN secret/token if not reused); 5-clip spot-check of draft vs audio (report only how many match).

---------------------------------------------------------------------

## 4. How to run things (laptop, always inside ~/lightlingo)

    source .venv/bin/activate
    pytest -q                                   # run all tests
    uvicorn lightlingo.main:app --port 8000     # run the API
    python scripts/validate_benchmark.py        # validate benchmark JSONL
    python scripts/import_elicitation.py data/private/elicitation_S01.csv
    python scripts/export_reference_tsv.py data/private/elicitation_S01.csv
    python scripts/make_review_sheet.py data/private/references_draft.tsv data/private/audio/S01 data/private/review_sheet_S01.csv
    python scripts/finish_review.py data/private/review_sheet_S01.csv data/private/references_reviewed.tsv
    python scripts/score_asr.py REFERENCES.tsv HYPOTHESES.tsv
    python scripts/asr_diagnostics.py REFERENCES.tsv HYPOTHESES.tsv

Git: commit only code and docs. Run `git status --short` before `git add -A`; nothing under data/private/ should ever appear.

Dependencies: pydantic, fastapi, uvicorn (runtime); pytest, httpx (dev). No ML libraries are installed locally. Model work runs in a cloud
notebook (Kaggle free GPU, ~30 GPU-h/week commonly reported, not documented; Colab free has no published quota).

---------------------------------------------------------------------

## 5. Steps still to do, through to the last step

NOTE: stages 1 to 6 below are the research/data track. The app track (parts 9 to 18) runs alongside and uses the same pipeline,
registry, providers and consent rules. The app is the delivery vehicle for stages 3 to 6.

### Stage 1: Round 1 data collection (Dagbanli)  [IN PROGRESS: S01 done]
1. Talk to the community adviser: who to consult first, spoken vs written consent, compensation, storage rules, legal review.
2. Write consent wording WITH the adviser (not by Claude); translate the briefing into Dagbanli; allow per-use consent (evaluation,
   training, sharing, commercial) and audio consent.
3. Recruit 6-8 Tamale-area speakers: mixed ages (>=2 elders), genders, >=2 who do not read Dagbanli, >=2 literate reviewers.
4. Collect per speaker: filled sheet + one clip per phrase (+ 2-3 natural-speech clips). Name files S0N_P00X.ext. One folder per speaker.
5. Decide off-device backup (separate device) before the group grows.
Done when: >=2 speakers per language have completed sheets with recorded consent; the validator accepts the candidate records.

### Stage 2: Component audit (Dagbanli first, Twi as control)  [IN PROGRESS]
1. Reviewer produces verified transcripts for S01 (review sheet + reviewer guide). Score Sunbird against them; repeat per speaker.
2. Compare other ASR (Khaya ASR within quota; any other open model after licence check). Look at spontaneous speech, not only read phrases.
3. Audit TTS by native-speaker listening ratings (intelligibility, naturalness, pronunciation): Khaya TTS, any open model (licence check).
4. Audit MT: Khaya within a quota cap (planned 80 of 100 calls/month, throttle 10/min) and the NLLB-LoRA adapter on a cloud notebook; never send
   reference translations; judge against reviewed references with chrF/BLEU as supporting signals only plus native-speaker review.
5. Record per-component error types and costs. Done when each component has a reproducible baseline and listed strengths/weaknesses.

### Stage 3: Cascaded demo (research only)
Connect ASR -> MT -> TTS behind the provider interface (add ASR/TTS interfaces). Log failures per component; show clear uncertainty
messages; no accuracy claims. Done when it runs end to end and logs where it breaks.

### Stage 4: Consented feedback loop and retraining (original Milestones 7-8)
Contribution workflow with consent, human review, provenance/versioning; separate feedback from approved training data; no automatic
training on raw conversations; train on approved data only; evaluate on a protected test set; release only if it beats the old version;
keep rollback. Compare options (terminology resources, prompting, fine-tuning) with documented hypotheses and no test-set leakage.

### Stage 5: Licensing and commercial path (start in parallel now)
- Research permissively licensed base models and their Dagbanli coverage (UNVERIFIED which exist). Verify Waxal and Common Voice terms.
- Write to Khaya/Ghana NLP about commercial terms, retention and collaboration (subscriptions@khaya.ai is the portal's contact).
- Until a verified commercial route exists: no commercial claims and no production use.

### Stage 6: Small test-mode pilot, then more languages (original Milestones 9-10)
Pilot with a small group; add Twi<->Dagbanli demo; onboard a new language only with an evaluation plan and reviewers. Before any deployment:
security review, rate limiting, logging policy without private text, retention policy, monitoring, cost review, failure/rollback tests,
and claims limited to what evaluation supports. For medical/legal/emergency use, communicate limits and recommend qualified human help.

---------------------------------------------------------------------

## 6. Decisions the owner still has to make

- Compensation/thanks for volunteers and reviewers. Where recordings are stored long-term; whether to use any online storage (needs adviser approval).
- Whether commercial use is offered to volunteers at all; how to explain that data cannot be removed from a trained model.
- Spelling/orthography convention for reviewers (ask the adviser; keep disagreements as separate records).
- Whether to pursue a paid Khaya tier (not justified now: volume, not quality, and paid terms are unseen).
- Which Twi variety (Asante, Akuapem, Fante) when Twi work begins.

---------------------------------------------------------------------

## 7. Corrections log (things earlier said that were wrong or changed)

- Earlier claim that Dagbanli ASR errs on ~87% of words came from a third-party card; Sunbird's own card reports 32.1%. Card figures remain only indicative.
- My predicted CER for a demo was wrong (it was 0.100, not 0.167); the code was right.
- A first language-token test was invalid (new transformers omit the prompt from outputs); replaced by the 8/8 switch test.
- "Speech deferred" (decision 004) was reversed by 005 once the voice-first goal was clear.
- Hardware note: the original files in ~/Downloads/lightlingo were the owner's real work; copies in data/private/ are identical by checksum.

---------------------------------------------------------------------

## 8. File map

    README.md, pyproject.toml, .gitignore
    config/languages.json
    docs/  PROJECT_CHARTER, DECISIONS, RESEARCH_REGISTER, DATA_GOVERNANCE, EVALUATION_PLAN, FIELD_PROTOCOL
    src/lightlingo/  languages, schemas, main, benchmark, elicitation, metrics, asr_eval, capabilities, quota, providers/base
    scripts/  validate_benchmark, import_elicitation, export_reference_tsv, score_asr, asr_diagnostics
    tests/  test_languages, test_api, test_benchmark, test_elicitation, test_metrics, test_asr_eval, test_capabilities, test_speech
    data/  benchmark/ elicitation/ manifests/ schemas/ private/ (git-ignored: sheets, audio, drafts, hypotheses, run info, archive)


=====================================================================
# PART TWO: APP-FIRST PLAN (added in v2; everything here is PROPOSED unless marked VERIFIED)
=====================================================================

## 9. What changed and what it implies

Owner requirement: the first version should be an app, testable for real, with real progress, with multiple languages.

What the evidence says about that today:
- VERIFIED by our own work: the pipeline pieces run (API skeleton, recording and conversion, Sunbird ASR on a cloud GPU, scoring tools).
- NOT yet known: whether Dagbanli ASR, MT and TTS are good enough to be useful. Only unreviewed rough numbers exist (WER 0.891 vs draft text).
- NOT available: a verified commercially usable translation model. Everything found so far is non-commercial (see F12, Khaya EULA).
- So the app v1 must be a clearly labelled TEST BUILD whose purpose is (a) to let real users try it, (b) to measure what works, and
  (c) to collect consented, reviewable feedback that improves it. It must not claim accuracy it has not earned.

Why an app helps the data problem: volunteers and testers interact daily, and each "that was wrong, here is the right way" becomes a
candidate example that a native-speaker reviewer can approve. That is the learning loop from the original vision, done safely.

## 10. App v1 definition

### 10.1 Users
1. Traveller/visitor: speaks Twi or English, meets someone who speaks only Dagbanli (the owner's example).
2. Non-literate user: must be able to use it with voice and icons only. No reading required for the core loop.
3. Volunteer/reviewer: native speaker who corrects translations and approves examples.
4. Admin (project owner): sees quality, costs, consent status, review queue.

### 10.2 Must-have features (v1)
- Language choice from the registry, shown as names (and later spoken names/icons for non-readers).
- Big hold-to-talk button: record -> upload -> show what was heard (transcript) -> show translation -> play translated voice if a TTS exists,
  otherwise show text and say plainly "voice not available yet for this language".
- Two-way conversation mode: swap speakers with one tap.
- Each stage reports its own status (ASR ok/unavailable/low-confidence, MT ok/unavailable, TTS ok/unavailable); nothing is ever faked.
- "Was this right?" yes/no, and "say it correctly" (record or type) as feedback. Feedback is stored as candidate data, never used for
  training until a reviewer approves it and consent covers training.
- Per-session consent screen: separate switches for evaluation, training, sharing; audio saved only if allowed. Wording needs community/legal review.
- Honest status badge per language pair and direction (see 12.2).
- Safety note on screen: not for medical, legal, financial or emergency use; ask a qualified human.
- Works on low-end Android phones and weak mobile data: small downloads, compressed audio, retries, clear progress, graceful failure.

### 10.3 Non-goals for v1
Accounts and payments, app-store release, on-device models, end-to-end speech-to-speech models, languages without an evaluation plan,
any commercial launch, any accuracy marketing.

### 10.4 Platform recommendation (PROPOSED)
Installable web app (PWA), mobile-first for Android Chrome, built with Next.js, TypeScript and Tailwind, talking to the FastAPI backend.
Why: fastest route to real testers, no app-store review, instant updates, one codebase. Risks to test early: microphone and recording
support in mobile browsers, background audio, low-end device performance, iOS limits (not a priority). A native Android app can come later
if the PWA proves limiting.
UI rules from the owner's standing frontend preferences: Lenis smooth scrolling, GSAP with ScrollTrigger, and React Bits components will
be used where appropriate, within a performance budget for low-end phones. Any effect that hurts recording reliability, battery or load
time is dropped. The core screen is a single big microphone control, not a scroll-heavy page.

## 11. Architecture (PROPOSED)

    Phone PWA --(compressed audio, text)--> API (FastAPI, exists today)
         API -> Orchestrator -> ASR provider(s) -> MT provider(s) -> TTS provider(s)   (chosen per language and capability)
         API -> Feedback store (database) -> Reviewer queue -> Approved dataset versions
         Approved data -> evaluation + training jobs (cloud notebooks) -> model registry -> provider configuration

### 11.1 Endpoints
Exist today (VERIFIED, tested): GET /health, GET /v1/languages, POST /v1/translate.
Added in A1 (tested with fake providers): POST /v1/asr (audio -> transcript, with status), POST /v1/tts (text -> audio, with status), POST /v1/speech-translate (audio -> transcript + translation + audio, with per-stage status). Each stage now reports latency_ms. POST /v1/feedback (A1, part 13) stores candidates with a consent snapshot in Neon Postgres (table feedback_candidates) when DATABASE_URL is set, else in an append-only JSON Lines file when LIGHTLINGO_FEEDBACK_FILE is set, and returns 503 with neither. Nothing is trained on it. Neon was connected and verified end to end (project lightlingo, production branch). Still to add: reviewer/admin endpoints. GET /v1/capability-matrix (added in A1) lists asr, mt and tts status per configured pair; ASR and MT
are read from the source language and TTS from the target, as in /v1/speech-translate. It is separate from /v1/languages.

### 11.2 Provider design
- Keep the existing TranslationProvider; add ASRProvider and TTSProvider with the same rules: real output or an explicit unavailable/error.
- Capability registry (config): language -> {asr, mt, tts} -> provider name, model version, status, evidence link.
- Cost and quota guards: persisted call counters, hard caps per day/month, circuit breaker after 5 consecutive failures (paused 60 s,
  in-memory, one trial call after the pause), fallback to "unavailable" without fabricating. Not yet built: throttle for the Khaya
  free tier (10 requests/minute).
- Every response records provider, model version and latency, so quality can be traced to a component.

### 11.3 Data model (tables, PROPOSED)
testers (code only, no names), sessions (consent flags per use), utterances (language, optional audio reference, transcript),
translations (provider, version, text), feedback (type, correction, consent snapshot), review_tasks (status, reviewers, notes),
approved_examples (version, provenance, rights), dataset_versions, provider_registry, audit_log. Retention rule: delete raw audio after
a set period unless consent allows keeping it. Database: Neon Postgres (chosen; see DECISIONS.md). Hosting not decided.

### 11.4 Hosting (UNVERIFIED, to research before deciding)
Frontend and API hosting options, GPU serving options for Sunbird ASR (about 2B parameters; roughly 8 GB in float32 by arithmetic,
about 4 GB in float16), cold-start behaviour, monthly cost, storage and bandwidth costs. Kaggle and Colab free GPUs are for batch
evaluation only, not for serving users.

## 12. Multi-language strategy

### 12.1 Capability matrix today (evidence level in brackets)
- English: ASR, TTS widely available (not yet researched here, UNVERIFIED); MT via providers.
- Twi: MT in NLLB natively (VERIFIED, twi_Latn); Khaya lists Twi (REPORTED); ASR and TTS options not yet audited; whether Sunbird's
  51-language ASR covers Twi: UNVERIFIED.
- Dagbanli: ASR Sunbird (card 0.321 WER on read speech, REPORTED; our rough 0.891 vs unreviewed drafts) and Khaya ASR (listed); MT Khaya
  (claimed) and an NLLB-LoRA adapter for en->dag only (REPORTED, non-commercial base); TTS Khaya (owner found it inaccurate).
- Twi <-> Dagbanli: via English in the middle until direct reviewed data exists; errors compound, so measure it separately.

### 12.2 Status badges (rules)
not_supported: no provider for a needed stage.
partial: some stages exist (for example text only, no voice).
experimental: all three stages have a provider, but quality is unmeasured or poor.
baseline_measured: reviewed benchmark and published scores exist.
pilot_ready: thresholds agreed with reviewers are met and consent/review workflow is live.
A badge may only be raised by evidence recorded in the research register.

### 12.3 Language onboarding checklist
Registry entry with verified codes; provider coverage per capability; reviewed benchmark of agreed size; at least two native reviewers;
consent flow in that language; orthography and dialect notes; status badge set from evidence; known limitations written down.
Likely next candidates (GhanaNLP reports human-translated corpora for Twi, Fante, Ewe, Ga and Kusaal, REPORTED): decide after the
Dagbanli/Twi pilot, not before.

## 13. Data engine: feedback to review to improvement
1. User gives feedback or a correction in the app, with consent switches shown plainly.
2. It is stored as status candidate with provenance and consent snapshot. Never auto-trained on.
3. Reviewers (native speakers) approve, reject or ask for clarification; two independent approvals or one senior approval before
   a record becomes approved (PROPOSED); disagreements are kept as separate records, not overwritten.
4. Approved records go into a versioned dataset. A fixed, protected test set is never used for training or repeated tuning.
5. Candidate models are evaluated on the protected benchmark; release only if they beat the current version by agreed thresholds; keep rollback.
6. Reviewers are credited/compensated as decided; privacy: no names in data files, avoid personal information, retention limits.
Do not assume feedback consent equals training, redistribution or commercial rights.

## 14. Evaluation and acceptance
- ASR: WER and CER against reviewer transcripts, separately for read and spontaneous speech.
- MT: chrF/BLEU as supporting signals, plus native-speaker ratings of meaning, fluency, grammar, orthography, register, names/numbers/negation.
- TTS: native listeners rate intelligibility, naturalness and pronunciation (1 to 5).
- End to end: pairs of real speakers complete simple tasks (greet, ask price, ask directions); measure "was the message understood",
  time taken, retries, and tester satisfaction.
- Latency and reliability: record per-stage and total latency, failure rate, offline/weak-network behaviour. Targets not set yet.
- Thresholds are NOT set; they will be agreed with reviewers after a first baseline and written down before any comparison.
- Alpha test plan (PROPOSED): 5 to 10 testers for about 2 weeks, scripted tasks plus free use, weekly feedback review, a written report.

## 15. Costs and the quota problem (important)
- VERIFIED from the Khaya portal (pasted by the owner): free tier 100 calls/month; Enterprise $749/month for 200,000 calls.
- Arithmetic: one spoken exchange needs up to three calls (recognise, translate, speak). If each counts as one call (how Khaya counts is
  UNVERIFIED), the free tier supports roughly 33 exchanges per month. That cannot support a real tester group.
- Therefore the alpha needs a decision: (a) a paid Khaya tier (cost, and its terms for an app are unseen; the EULA we read is non-commercial),
  (b) self-hosting open models on a paid cloud GPU (cost unresearched; NLLB base is non-commercial, Sunbird ASR is apache-2.0 but its data
  has unclear parts), or (c) a smaller alpha built around the components we can run ourselves, using Khaya only for comparison.
- Unknown and to research: GPU serving price, hosting, storage, bandwidth, reviewer compensation. Reviewer/volunteer compensation is the owner's call.

## 16. Risks and mitigations
- Licensing: current candidates are non-commercial. Mitigation: no commercial claims; research permissive models; seek written permission/collaboration.
- Quality: Dagbanli components may be poor. Mitigation: honest badges, per-stage statuses, measure before promising.
- Consent and harm: voices and corrections are personal data. Mitigation: per-use consent, no names, adviser review, retention limits, delete on request where possible.
- Vendor limits: quotas, price changes, shutdowns. Mitigation: provider interface, caps, fallbacks, no hard dependency.
- Bandwidth and devices: slow networks, low-end phones. Mitigation: small audio, retries, light UI, test on real phones early.
- Non-literate usability: Mitigation: voice-first flow, icons, spoken prompts, test with non-readers.
- Dialect and register variation: Mitigation: keep variants, label dialects, include elders and different ages.
- High-stakes misuse: Mitigation: on-screen limits, no medical/legal/emergency claims.
- Reviewer scarcity: Mitigation: small review batches, clear guide, recognition/compensation, adviser network.
- Scope creep (too many languages too soon): Mitigation: a language is added only through the onboarding checklist.

## 17. App roadmap with acceptance criteria
A0 Spec and decisions (this file; add decision 009). Done when the owner confirms the scope in parts 9 to 12.
A1 Backend orchestration: ASR/TTS provider interfaces, capability registry, quota guard, /v1/speech-translate with per-stage status,
   tests with fake providers. Done when tests pass offline and "unavailable" is returned honestly when a stage has no provider.
A2 Real providers: Khaya adapter (needs the v2 request/response format and terms), Sunbird ASR behind a hosted endpoint (needs hosting
   decision and cost). Done when real calls run within quotas, with latency and cost logged.
A3 PWA shell: record, upload, show transcript and translation, play audio when available, feedback button, installable, private preview. [PARTLY DONE: web/ shell served at /app (hold-to-talk, language pickers, per-stage status, yes/no feedback with all consent off, manifest, service worker caching the shell only). Tests: tests/test_web_shell.py. NOT YET DONE: the device test on 3 Android phones over mobile data, offline check, and a private preview link. Recording in a real mobile browser is untested.]
   Done when it works on a low-end Android phone over mobile data (test on at least 3 devices) and fails gracefully offline.
A4 Consent, feedback storage, reviewer queue, dataset versioning. Done when tests prove unreviewed feedback never reaches a training set. [DONE: review.py (approval rule, immutable versions, export only approved records with training consent); reviewer endpoints POST /v1/review/decisions, GET /v1/review/queue, POST /v1/review/export guarded by per-reviewer tokens (X-Reviewer-Token; only SHA-256 hashes stored in Neon table reviewers; issue and revoke with scripts/reviewers.py); reviewer identity and seniority come from the token, never the request body; export is senior-only; queue lists only records with use_for_review consent and includes correction/note text; reviewer page at /app/review.html (test build); decisions stored append-only in Neon table review_decisions. Tests: tests/test_review.py, tests/test_review_api.py. Verified end to end against Neon.]
A5 Private alpha with 5 to 10 testers. Done when a written report exists: what worked, what failed, errors by component, latency, cost.
A6 Iterate: first improvement cycle on approved data, gated by the protected benchmark; third language only with evidence.
A7 Hardening: security review, rate limiting, privacy policy and retention, monitoring, cost review, rollback, failure testing, and a decision
   on public beta versus licensing route.

## 18. Decisions needed from the owner for the app
1. Target phones and who the first testers are (how many, where, which languages).
2. Budget for hosting, GPU and any paid API tier, and who pays.
3. Which languages in the first test build (proposal: English, Twi, Dagbanli), and which directions.
4. Reviewer plan: who, how many, how thanked or paid.
5. Consent and privacy wording (with the community adviser), data retention, where data lives.
6. App name/branding, privacy policy author, and who is the legal contact.
7. Timeline: when the private alpha should start (do not promise dates until A1 and A2 are done).
8. Whether to contact Khaya/Ghana NLP now about commercial terms and collaboration.

## 19. Next actions (in order)
1. Owner: read parts 9 to 18, say what is wrong or missing (this file was reported as lacking detail; tell Claude which aspects).
2. Claude: add decision 009 to docs/DECISIONS.md and copy this file into docs/REMEMBER.md.
3. Claude: build A1 (backend orchestration, fake providers, tests) which needs nothing from outside.
4. Owner: get Khaya v2 request/response examples and read the Terms of Use; decide the budget route in part 15.
5. Both: confirm the reviewer, finish the reviewed transcripts for S01, then re-score the ASR properly.
6. Claude: research hosting and GPU serving costs and permissive-licence base models, and report with sources. (Done in the chat report; Sunflower v2 findings are in docs/RESEARCH_REGISTER.md F14.)
7. Owner: confirm whether Sunflower v2 translation covers Dagbanli (the API docs do not name Dagbani for MT), and confirm the commercial status of the product (NLLB is CC-BY-NC).
8. Owner: add a git remote (`git remote add origin <url>`) so the commits can be pushed.
9. Reviewer: S01 review sheet is generated at data/private/review_sheet_S01.csv (36 rows; 4 draft phrases S01_P004, S01_P006, S01_P012, S01_P017 have no audio and need a re-record or removal). Fill decision and reviewed_text per clip, then run scripts/finish_review.py. Nothing in the sheet has been reviewed yet.
