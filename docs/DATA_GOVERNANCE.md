# Data Governance

Status: Milestone 3. Rules below are enforced partly by code (src/lightlingo/benchmark.py,
scripts/validate_benchmark.py) and partly by process. Process rules are NOT yet exercised: no real
data or reviewers exist.

## Record states
candidate -> needs_review -> reviewed -> approved; rejected at any point.
- Only reviewed or approved records may hold a reference_translation (enforced by validator).
- approved additionally requires known provenance and known usage_rights (enforced).
- Machine-generated, scraped or dictionary-extracted text is a candidate until a qualified human reviews it.

## Provenance and rights
Every record carries provenance (where the text came from) and usage_rights. "unknown" is allowed
for candidates but blocks approval. A source's licence must be checked before its text is used
(see RESEARCH_REGISTER F3, F4: several Dagbani sources have unclear or research-only terms).

## Consent
User feedback is not training data. Contributors must give explicit, recorded consent for the
specific uses (evaluation, training, redistribution, commercial) before their text is approved.
Consent for one use does not grant the others. Reviewers are identified by an opaque reviewer_ref,
not by name, in dataset files.

## Splits
- Splits: train, dev, test (unassigned until decided).
- test is fixed once created and never used for training or repeated tuning; decisions are made on dev.
- The validator flags the same normalised source text appearing in different splits. It does NOT
  catch fuzzy near-duplicates or cross-direction duplicates; those need a separate check before
  the test set is frozen.
- Split by source sentence (and its paraphrases) so one idea never spans splits.

## Retention and access
Keep only what is needed. Do not log private translation text by default. No datasets, weights,
secrets or private user text in Git. Access to unreleased test references should be limited to
maintainers.

## Open items
Reviewer recruitment, consent wording (needs legal/community input), retention periods, hosting of private data.

## Storage decision, trial speaker S01 (2026-10-29)
Working copy and a local archive are kept on the project owner's laptop under data/private/ (git-ignored); the original clips
remain on the recording phone. No off-device backup yet. Review before round 1 expands. Online storage needs adviser approval.

## Storage decision, trial speaker S01 (2026-10-29)
Working copy and a local archive are kept on the project owner's laptop under data/private/ (git-ignored); the original clips
remain on the recording phone. No off-device backup yet. Review before round 1 expands. Online storage needs adviser approval.
