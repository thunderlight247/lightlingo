"""Convert a completed elicitation sheet into candidate benchmark records.

Only rows with Dagbanli text, a speaker_ref, an English prompt and recorded consent are
imported. Everything imported is a *candidate*: a volunteer's wording is not a verified reference.
"""
from __future__ import annotations

import csv
from pathlib import Path

CONSENT_COL = "consent_recorded(y/n)"


def _clean(value: str | None) -> str:
    return (value or "").strip()


def rows_to_records(rows) -> tuple[list[dict], dict[str, int]]:
    stats = {"rows": 0, "imported": 0, "skipped_no_text": 0,
             "skipped_no_consent": 0, "skipped_incomplete": 0}
    records: list[dict] = []
    for row in rows:
        stats["rows"] += 1
        text = _clean(row.get("dagbanli_translation"))
        if not text:
            stats["skipped_no_text"] += 1
            continue
        if _clean(row.get(CONSENT_COL)).lower() != "y":
            stats["skipped_no_consent"] += 1
            continue
        phrase_id = _clean(row.get("phrase_id"))
        speaker = _clean(row.get("speaker_ref"))
        english = _clean(row.get("english_text"))
        if not (phrase_id and speaker and english):
            stats["skipped_incomplete"] += 1
            continue
        records.append({
            "id": f"en-dag-{phrase_id}-{speaker}",
            "source_lang": "en",
            "target_lang": "dag",
            "source_text": english,
            "candidate_translation": text,
            "scenario": _clean(row.get("category")) or "unspecified",
            "dialect": _clean(row.get("dagbanli_dialect")) or None,
            "speech_register": _clean(row.get("register")) or None,
            "provenance": "volunteer elicitation (round 1)",
            "usage_rights": "consent recorded; permitted uses per speaker registry",
            "review_status": "candidate",
            "review_notes": _clean(row.get("notes")),
            "split": "unassigned",
            "eval_eligible": False,
        })
        stats["imported"] += 1
    return records, stats


def read_sheet(path: Path) -> list[dict]:
    with open(path, encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def rows_to_reference_lines(rows) -> list[str]:
    """Draft ASR references, one 'clip_id<TAB>text' per consented row with text.

    These are DRAFTS from the elicitation sheet, not verified transcripts.
    """
    lines: list[str] = []
    for row in rows:
        text = " ".join(_clean(row.get("dagbanli_translation")).split())
        phrase_id = _clean(row.get("phrase_id"))
        speaker = _clean(row.get("speaker_ref"))
        if not (text and phrase_id and speaker):
            continue
        if _clean(row.get(CONSENT_COL)).lower() != "y":
            continue
        lines.append(f"{speaker}_{phrase_id}\t{text}")
    return lines
