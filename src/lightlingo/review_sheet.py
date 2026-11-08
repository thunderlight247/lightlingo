"""Reviewer sheet for checking draft transcripts against audio.

A reviewer hears each clip and records a decision. Only rows marked 'approve' with a
reviewed transcript become reviewed references. Nothing here fills in a transcript for the reviewer.
"""
from __future__ import annotations

import csv
from pathlib import Path

HEADER = [
    "clip_id",
    "draft_text",
    "reviewer_ref",
    "decision(approve/correct/reject)",
    "reviewed_text",
    "notes",
]
DECISIONS = {"approve", "correct", "reject"}


def read_drafts(path: Path) -> list[tuple[str, str]]:
    """Read 'clip_id<TAB>text' lines (as written by export_reference_tsv.py)."""
    rows: list[tuple[str, str]] = []
    with open(path, encoding="utf-8") as f:
        for n, line in enumerate(f, 1):
            if not line.strip():
                continue
            parts = line.rstrip("\n").split("\t", 1)
            if len(parts) != 2:
                raise ValueError(f"{path.name}:{n}: expected 'clip_id<TAB>text'")
            rows.append((parts[0].strip(), parts[1]))
    return rows


def build_sheet(drafts: list[tuple[str, str]], audio_ids: set[str], out: Path) -> tuple[int, list[str]]:
    """Write a CSV sheet with one row per draft clip that has audio. Returns (rows written, clips with no audio)."""
    missing = sorted(clip for clip, _ in drafts if clip not in audio_ids)
    with open(out, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(HEADER)
        count = 0
        for clip, text in drafts:
            if clip not in audio_ids:
                continue
            writer.writerow([clip, text, "", "", "", ""])
            count += 1
    return count, missing


def finished_references(sheet: Path) -> tuple[list[tuple[str, str]], list[str]]:
    """Return (clip_id, reviewed_text) for approved or corrected rows, and a list of problems found.

    Rows that are not reviewed, or that lack a reviewer reference, are skipped and reported.
    """
    refs: list[tuple[str, str]] = []
    problems: list[str] = []
    with open(sheet, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        key = "decision(approve/correct/reject)"
        for row in reader:
            clip = (row.get("clip_id") or "").strip()
            decision = (row.get(key) or "").strip().lower()
            if not clip or not decision:
                continue
            if decision not in DECISIONS:
                problems.append(f"{clip}: unknown decision '{decision}'")
                continue
            if decision == "reject":
                continue
            if not (row.get("reviewer_ref") or "").strip():
                problems.append(f"{clip}: reviewer_ref is required")
                continue
            text = (row.get("draft_text") or "") if decision == "approve" else (row.get("reviewed_text") or "")
            text = text.strip()
            if not text:
                problems.append(f"{clip}: no transcript text")
                continue
            refs.append((clip, text))
    return refs, problems
