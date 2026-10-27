# Evaluation Plan

Status: Milestone 3. The benchmark schema and structural validator exist. NO benchmark content,
metrics, or baseline results exist yet.

## Benchmark design
Evaluate English->Dagbanli and Dagbanli->English independently. Categories: greetings, everyday
conversation, questions, family/community, shopping and prices, directions/transport, time/dates/
numbers, school, work/business, everyday health communication, instructions, polite vs informal
register, ambiguity, negation, varied grammar, orthographic variation. These are categories, not
reference translations: references come only from qualified reviewers.

## Metrics
chrF/chrF++ and BLEU are supporting signals only. Structured native-speaker review covers meaning,
fluency, grammar, orthography, dialect, register/politeness, names/dates/quantities/negation,
additions or omissions, and handling of ambiguity. Review sheet: data/schemas/review_sheet_template.csv.

## Acceptance thresholds
Not set. They will be agreed with reviewers after a first baseline and written here before any
candidate is compared. No accuracy claim is allowed until then.

## Known limitations
Small benchmarks give noisy scores. Dialect and orthography vary and may need multiple accepted
references. Automatic metrics do not prove correctness. Structural validation does not verify
translation quality.
