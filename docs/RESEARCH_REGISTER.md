# Research Register

Access date for all entries: 2026-10-27. Status: Milestone 2 IN PROGRESS (first pass).
Labels: VERIFIED = read directly in the cited source; REPORTED = claimed by a model/dataset card, not independently checked; UNVERIFIED = not checked.

## Research questions
1. Does NLLB-200 natively support Dagbani/Dagbanli?
2. Do any existing English<->Dagbani MT models or datasets exist, and what are their provenance and licences?
3. What hosted APIs or community resources (Ghana NLP / Khaya) offer Dagbani translation?

## Findings

### F1. NLLB-200 has no native Dagbani code (VERIFIED, with one caveat)
- Source: https://github.com/facebookresearch/flores/blob/main/flores200/README.md (FLORES-200 language list; repo archived Nov 2023).
- The list contains twi_Latn, aka_Latn, ewe_Latn, hau_Latn, mos_Latn, kbp_Latn, yor_Latn, ibo_Latn among West African languages. It contains NO Dagbani entry (no dag_Latn) and no Ga entry.
- Caveat: this is the FLORES-200 list. Meta's announcement (https://about.fb.com/news/2022/07/new-meta-ai-model-translates-200-languages-making-technology-more-accessible/) says NLLB-200 covers 200 languages with FLORES-200 as its benchmark; I did not inspect the model tokenizer itself.
- Consequence: any NLLB-based Dagbani system must add or repurpose a language token and be fine-tuned. Base NLLB output for Dagbani must not be assumed to work.

### F2. Candidate: abdulhafis/en-dag-translator-nllb (REPORTED)
- Source: https://huggingface.co/abdulhafis/en-dag-translator-nllb
- LoRA adapter (r=16) on facebook/nllb-200-distilled-600M, with an extended tokenizer vocabulary; English -> Dagbani only (no reverse direction stated).
- Reported: BLEU 15.41, chrF++ 36.36 on a "Gold Standard Held-Out Test Set"; trained on a "clean" ~78k-pair corpus; code at https://github.com/pious2847/Dagbani-NLP_V2.
- Evidence still needed: test-set provenance and size, split/leakage controls, who translated the corpus, licence of the adapter and its training data, and actual output quality on our own benchmark.
- Note: a sibling model by the same author trained from scratch (https://huggingface.co/abdulhafis/en-dag-translator) reports BLEU 0.00 / chrF++ 0.00, so these cards are not uniformly strong evidence.
- Suitability: prototype/research candidate only.

### F3. Licensing risk in the same corpus lineage (REPORTED)
- Source: https://huggingface.co/abdulhafis/dagbani-gpt (same author/repo). Training text is described as public Dagbani text (Wikipedia CC BY-SA, GhanaNLP community corpora, Naden dictionary) PLUS "research-use-only text that is not redistributed".
- If the translation corpus shares this lineage, commercial use may be restricted. UNVERIFIED for the translation corpus specifically.

### F4. Dictionary-derived datasets are machine-extracted (REPORTED)
- Source: https://huggingface.co/datasets/mohammednuruddin/dagbani. Card says the data was extracted by llama3, Claude and GPT from Tony Naden's Dagbani Dictionary. Not human-verified parallel text; dictionary rights/licence unclear.
- Another dataset exists at https://huggingface.co/datasets/Wuninsu/english_to_dagbani (profile page seen only; card NOT read).
- Policy per project rules: treat as candidate data, never as verified references.

### F5. Ghana NLP community (PARTIALLY CHECKED)
- Source: https://huggingface.co/ghananlpcommunity/datasets (116 datasets listed at access time; many Twi/Ewe/speech-focused). A Space titled VoxCPM-Twi-Ewe-Dagbani exists (speech).
- No Ghana NLP English<->Dagbani MT dataset or model was confirmed in this pass. The org site is https://ghananlp.org. Next: check Khaya API docs for hosted translation language pairs.

### F6. Speech resources exist but are out of scope for now
- Khaya ASR model covering Dagbani and Sunbird Whisper (51 African languages incl. Dagbani, https://huggingface.co/Sunbird/asr-whisper-51-african-languages) are ASR, not translation.
- A third-party card reports a Dagbani speech set (waxal_dag, ~71 h) (https://huggingface.co/PrinceAlhassanNasamu/tekyerema-1-native-reply); licence stated there is CC BY-NC 4.0. REPORTED only.

### F7. Conflicting claim to resolve (UNVERIFIED)
- A community Space (https://huggingface.co/faithwarehouse/linguaVault) lists Dagbani as supported using stock NLLB-200 distilled 600M. This conflicts with F1; treat as unreliable until its code is inspected.

### F8. Text source
- Dagbani Wikipedia exists as monolingual text (Wikilangs dag models, https://huggingface.co/wikilangs/dag/blob/main/README.md; Wikipedia text is CC BY-SA per F3). Useful for tokenizer/monolingual work, not for parallel translation.

## Provisional shortlist (NOT a model selection)
1. F2 adapter: evaluate as a baseline after licence and provenance checks (en->dag only).
2. Ghana NLP / Khaya hosted API, if it offers en<->dag: check current docs, terms and privacy.
3. Own fine-tune of an NLLB variant on approved data: only after a reviewed benchmark and clear licences exist.

## Compute note (estimate, not measured)
A 600M-parameter model is roughly 2.4 GB of weights in fp32 (600M x 4 bytes), which is tight on a ~3.6 GiB laptop. Plan on quantised CPU inference or a cloud notebook; costs and quotas not yet researched.

## Evidence still needed
Khaya/Ghana NLP API coverage; Masakhane/Lanfrica/ACL Anthology search for en-dag MT work; licences for F2/F4 data; Dagbani orthography and dialect conventions; native-speaker reviewers.

## Second pass (access date 2026-10-27)

### F9. Khaya / GhanaNLP hosted translation API lists Dagbani (REPORTED)
- Sources: https://pypi.org/project/khaya/ (SDK README), https://github.com/Khaya-AI/khaya-claude-skills (README names Dagbani among translation languages), https://pypi.org/project/fasiri/ (a third-party wrapper that routes Dagbani to Khaya). Key signup: https://translation.ghananlp.org.
- The SDK README lists `dag` (Dagbani) among translation languages, with pair format "<source>-<target>" (e.g. "en-tw"). I have NOT read the official API docs, so whether both en->dag and dag->en are offered is UNVERIFIED, and so are pricing, rate limits, data-retention terms, and commercial-use terms.
- Translation quality is UNTESTED. Sending user text to a third party raises privacy questions for DATA_GOVERNANCE.
- Suitability: strongest prototype candidate because it is hosted (no 3.6 GiB RAM problem); needs terms review before any real use.

### F10. GhanaNLP human-translated parallel corpora do NOT include Dagbani (REPORTED, secondary summary)
- Source: arXiv 2603.13793 (summarised at https://api.emergentmind.com/papers/2603.13793; original paper not read). Reports 41,513 human-translated pairs for Twi, Fante, Ewe, Ga and Kusaal.
- Consequence: the best-documented human-translated Ghanaian corpora found so far are for other languages. Useful as future-language candidates (Milestone 9), not for English-Dagbani.

### F11. Literature search
- This pass found no peer-reviewed English-Dagbani MT paper. Found only general low-resource MT papers and "NLP for Ghanaian languages" (arXiv 2103.15475). Absence of results in one search is not evidence that none exist; Masakhane, Lanfrica and ACL Anthology still need targeted checks.

### Updated provisional shortlist (still NOT a selection)
1. Khaya API (F9): test only after reading official terms, pricing and privacy; judge on our reviewed benchmark.
2. F2 NLLB-LoRA adapter: baseline after licence and provenance check; en->dag only.
3. Own fine-tune: only after a reviewed benchmark and clear data licences exist.

## Third pass (access date 2026-10-27)

### F9 update. Khaya portal (VERIFIED for the claim; terms UNVERIFIED)
- Official developer portal is now https://developer.khaya.ai (translation.ghananlp.org is the older address used by SDK READMEs). The home page states Dagbani is supported and describes a Text Translation API covering English and "10+ Ghanaian languages"; the APIs page says a free API key is needed for the test console.
- Pricing, rate limits, data-retention terms, commercial-use terms and the exact en->dag / dag->en directions are NOT retrievable: the API catalogue and products pages render dynamically and showed no content. Still UNVERIFIED. Contact route listed on the portal: subscriptions@khaya.ai.

### F2 update. NLLB-LoRA adapter licence (VERIFIED on the card)
- https://huggingface.co/abdulhafis/en-dag-translator-nllb declares licence MIT for the adapter. This does not establish rights to the ~78k-pair training corpus (see F3), and the licence of the base model facebook/nllb-200-distilled-600M has NOT been checked here (to be verified before any commercial use).
- The card's usage code adds a "dag_Latn" token to the tokenizer, consistent with F1 (no native Dagbani in NLLB).
- Card defect: the usage snippet loads adapter "abdulhafis/en-dag-translator", which is the separate from-scratch repo (F2 note), not this "-nllb" repo. Use the "-nllb" repo name if testing.
- Downloads last month: 13 (low adoption signal; says nothing about quality).

### Milestone 2 closing note
Open questions carried forward (not blockers for Milestone 3): Khaya terms/pricing/directions, base NLLB licence, adapter corpus provenance, Masakhane/Lanfrica/ACL Anthology check, Dagbani orthography conventions, native-speaker reviewers.

### F13. Sunbird Whisper large-v3 for 51 African languages (VERIFIED on the model card, access date 2026-10-27)
- https://huggingface.co/Sunbird/asr-whisper-51-african-languages : ASR; Dagbani (dag) and Dagaare (dga) listed separately.
- Reported on the card: Dagbani WER 0.321, CER 0.109 on 100 dev-split clips from source datasets (Common Voice, Google Waxal);
  likely read speech; small sample; not our data. This CONTRADICTS the earlier third-party claim of ~87% WER (older/other source);
  the card's own figures are preferred but still only indicative.
- Licence on card: apache-2.0. Gated (login + contact-sharing agreement). Preview release: weights may change; card advises
  against production use. ~2B parameters (F32): will not fit the laptop; needs a cloud notebook (quotas unverified).
- Open: licence of Waxal Dagbani data (a third-party card claimed CC-BY-NC, unverified); real-world accuracy on Tamale-area
  spontaneous speech; whether the model is stable between releases.

### F13 run log: trial speaker S01 (2026-10-31)
- Sunbird Whisper, revision 4583c9dd251c422a4325fb0a0a509a3828097be2, transformers 5.16.1, torch 2.11.0+cu128, torch.float32, greedy decoding, Kaggle GPU. 43 clips transcribed, 0 skipped.
- Language-token check: forcing the English or Dagaare token instead of Dagbani changed the output on 8/8 test clips, so the Dagbani token is applied (model config forces no language of its own). This does not show the output is correct.
- One speaker is a pipeline test, not an accuracy estimate. Scoring against reviewed transcripts still pending.

### F14. Sunflower v2 coverage and API terms (access date 2026-11-08)
- Sunflower v2 ASR (SunflowerASR, 51 languages; the Sunbird article says 1.55B params, the HF page says 2B): the Sunbird API docs list Dagbani (`dag`) among the 51 supported ASR languages (REPORTED from a search snippet of https://api.sunbird.ai/docs; the live page did not render its text). The Sunbird speech benchmark dataset includes Dagbani clips (REPORTED from a search snippet of the HF dataset page).
- Sunflower v2 translation (SALT-69 covers 68 languages plus French): the Sunbird article does not list languages by code, and the API docs say "67 African languages plus English" without naming Dagbani. Dagbanli MT coverage is UNVERIFIED.
- Licence: Sunbird's article says all v2 models and datasets are open licence on Hugging Face (REPORTED). The SunflowerASR HF page text fetched here gave no licence. Check each model card before relying on it.
- API terms: the Sunbird API docs page did not expose its terms in the fetched text. Commercial use of the hosted API is UNVERIFIED.
- Caveat: the Sunbird article's ASR results are the vendor's own benchmarks. They are not evidence for Dagbanli on our data.
- Rough comparison for S01 against UNREVIEWED draft references (written during the session, not verified transcripts): 36 clips scored,
  corpus WER 0.891, CER 0.610; 7 clips with _a/_b variants unmatched. NOT an accuracy estimate (reference noise, short phrases, spelling
  variation, one speaker). Far above the model card's reported 0.321 on read speech from its source datasets; cause unknown until
  reviewed transcripts exist.
