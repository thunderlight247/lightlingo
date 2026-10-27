# Evaluation Plan

Status: Milestone 3. The benchmark schema and structural validator exist. NO benchmark content,
metrics, or baseline results exist yet.

## Benchmark design
Evaluate English->Dagbanli and Dagbanli->English independently. Cover: greetings, everyday
conversation, questions, family/community, shopping and prices, directions/transport, time/dates/
numbers, school, work/business, everyday health communication, instructions, polite vs informal
register, ambiguity, negation and questions, varied grammar, orthographic variation.
These are categories, not reference translations: references come only from qualified reviewers.

## Metrics
- chrF/chrF++ and BLEU as supporting signals only (Khaya or other systems may score well on
  metrics and still read unnaturally, or the reverse).
- Structured native-speaker review of: meaning, fluency, grammar, orthography, dialect, register/
  politeness, names/dates/quantities/negation, additions or omissions, handling of ambiguity.
- Review sheet template: data/schemas/review_sheet_template.csv.

## Acceptance thresholds
Not set. Thresholds will be agreed with reviewers after a first baseline, then written here
before any candidate is compared. No accuracy claim is allowed until then.

## Known limitations
Small benchmarks give noisy scores. Dialect and orthography vary and may need multiple accepted
references. Automatic metrics do not prove correctness. Structural validation does not verify
translation quality.
