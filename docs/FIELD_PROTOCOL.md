# Field Protocol, Round 1 (Dagbanli)

Status: draft for review by native speakers and a community/legal adviser. Nothing here has been run.

## Goal
Test the collection process and measure variation. Round 1 is NOT a training set.

## Participants
6-8 speakers: mixed ages (>= 2 elders), gender balance, >= 2 who do not read/write Dagbanli,
>= 2 literate reviewers, different towns/dialect areas where possible. Dialect names come from the speakers.

## Procedure (per speaker)
1. Explain the project and uses in Dagbanli and English; record consent (spoken or written) for each use separately,
   including audio. Consent wording is TO BE WRITTEN with community/legal input.
2. Read each English phrase from data/elicitation/elicitation_sheet_v1.csv; speaker answers in Dagbanli.
3. Record audio on a phone in a quiet place; name files <speaker_ref>_<phrase_id>.wav (or the phone's format, noted).
4. Interviewer notes dialect, register (formal/casual/to an elder) and hesitations. Do not correct or "improve" answers.
5. A literate reviewer later transcribes using the orthography they recognise as standard; disagreements are kept.

## Rules
- Speaker names are never stored in dataset files; use speaker_ref. The registry and audio stay outside Git.
- Disagreeing answers are kept as separate records. No answer is overwritten by another.
- Nothing from a speaker is used for training unless that speaker consented to training.
- All collected text is "candidate" status until reviewed (see DATA_GOVERNANCE.md).

## Round 1 outputs
Candidate records for the validator, a private speaker registry, private audio, and a short note of what went wrong.

## Coverage note
Round 1 speakers are in the Tamale area and describe their dialect as mostly the same. Results describe Tamale-area
Dagbanli as the speakers named it; do not claim they represent Dagbanli in other areas until tested there.
Keep completed sheets, the speaker registry and audio in data/private/ (git-ignored).
