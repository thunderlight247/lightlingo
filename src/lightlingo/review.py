"""Reviewer queue and training export for feedback (REMEMBER.md part 13, A4).

Rules:
- Only records with status "approved" can enter a dataset version.
- A record is approved by two independent approvals from different reviewers, or by one senior approval.
- Any rejection or clarification request is kept as its own decision. Decisions are never overwritten, and a
  record with any open disagreement is not approved.
- Dataset versions are numbered and immutable once written. Each export records the record IDs it contains.
"""
from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable, Literal

from pydantic import BaseModel

from lightlingo.feedback import FeedbackRecord

Verdict = Literal["approve", "reject", "clarify"]


class ReviewDecision(BaseModel):
    record_id: str
    reviewer_id: str
    verdict: Verdict
    senior: bool = False
    notes: str | None = None


def record_state(decisions: Iterable[ReviewDecision]) -> str:
    """Return "approved", "rejected", "disputed" or "pending" for one record's decisions."""
    decisions = list(decisions)
    if not decisions:
        return "pending"
    verdicts = {d.verdict for d in decisions}
    if "reject" in verdicts:
        return "rejected"
    if "clarify" in verdicts:
        return "disputed"
    approvers = {d.reviewer_id for d in decisions if d.verdict == "approve"}
    senior_approved = any(d.verdict == "approve" and d.senior for d in decisions)
    if senior_approved or len(approvers) >= 2:
        return "approved"
    return "pending"


class PostgresReviewStore:
    """Append-only review decisions in Postgres. Decisions are never updated or deleted."""

    def __init__(self, dsn: str) -> None:
        import psycopg

        self._dsn = dsn
        with psycopg.connect(self._dsn, autocommit=True) as conn:
            conn.execute(
                """CREATE TABLE IF NOT EXISTS review_decisions (
                    id BIGSERIAL PRIMARY KEY,
                    record_id TEXT NOT NULL,
                    reviewer_id TEXT NOT NULL,
                    verdict TEXT NOT NULL,
                    senior BOOLEAN NOT NULL,
                    notes TEXT,
                    decided_at TIMESTAMPTZ NOT NULL DEFAULT now()
                )"""
            )

    def add(self, decision: ReviewDecision) -> None:
        import psycopg

        with psycopg.connect(self._dsn, autocommit=True) as conn:
            conn.execute(
                "INSERT INTO review_decisions (record_id, reviewer_id, verdict, senior, notes) VALUES (%s, %s, %s, %s, %s)",
                (decision.record_id, decision.reviewer_id, decision.verdict, decision.senior, decision.notes),
            )

    def all(self) -> list[ReviewDecision]:
        import psycopg

        with psycopg.connect(self._dsn, autocommit=True) as conn:
            rows = conn.execute(
                "SELECT record_id, reviewer_id, verdict, senior, notes FROM review_decisions ORDER BY id"
            ).fetchall()
        return [ReviewDecision(record_id=r[0], reviewer_id=r[1], verdict=r[2], senior=r[3], notes=r[4]) for r in rows]


@dataclass(frozen=True)
class DatasetVersion:
    version: int
    record_ids: tuple[str, ...]


def export_dataset(
    records: Iterable[FeedbackRecord],
    decisions: Iterable[ReviewDecision],
    out_dir: str | Path,
    version: int,
) -> DatasetVersion:
    """Write approved records to dataset_v{version}.jsonl. Refuses to overwrite an existing version."""
    by_record: dict[str, list[ReviewDecision]] = {}
    for d in decisions:
        by_record.setdefault(d.record_id, []).append(d)

    approved = [
        r
        for r in records
        if r.consent.use_for_training and record_state(by_record.get(r.id, [])) == "approved"
    ]

    out = Path(out_dir) / f"dataset_v{version}.jsonl"
    if out.exists():
        raise FileExistsError(f"{out} already exists; dataset versions are immutable")
    out.parent.mkdir(parents=True, exist_ok=True)
    with out.open("x", encoding="utf-8") as f:
        for r in approved:
            f.write(json.dumps(r.model_dump(), ensure_ascii=False) + "\n")
    return DatasetVersion(version=version, record_ids=tuple(r.id for r in approved))
