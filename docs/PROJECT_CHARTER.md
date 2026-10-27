# Project Charter

## Vision
Help people communicate across language barriers in everyday situations.

## Scope
- Initial pair: English <-> Dagbanli (Dagbani), evaluated independently in each direction.
- Future candidates (not promises): Twi, Ewe, Ga, other Ghanaian/African and international languages.
- Adding a language should be configuration plus data and evaluation work, not scattered code changes.

## Principles
1. Research before building; prefer adopting existing work to duplicating it.
2. Separate verified facts from assumptions.
3. Build small, tested increments.
4. Never treat machine-generated, scraped or unreviewed text as verified ground truth.
5. Keep local development light (Linux Mint laptop, ~3.6 GiB RAM).

## Non-goals (for now)
- Training a translation model from scratch by default.
- Production use, high-stakes (medical/legal/emergency) translation, or accuracy claims without evidence.
- Databases, queues or frontends before a concrete need exists.
