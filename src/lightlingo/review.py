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


def hash_token(token: str) -> str:
    import hashlib

    return hashlib.sha256(token.encode("utf-8")).hexdigest()


class ReviewDecision(BaseModel):
    record_id: str
    reviewer_id: str
    verdict: Verdict
    senior: bool = False
    notes: str | None = None


class Reviewer(BaseModel):
    reviewer_id: str
    senior: bool = False


class DecisionIn(BaseModel):
    """What a reviewer sends. Identity and seniority come from the verified token, never from the body."""

    record_id: str
    verdict: Verdict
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
            conn.execute(
                """CREATE TABLE IF NOT EXISTS dataset_versions (
                    version INTEGER PRIMARY KEY,
                    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
                    record_ids JSONB NOT NULL,
                    content TEXT NOT NULL
                )"""
            )
            conn.execute(
                """CREATE TABLE IF NOT EXISTS reviewers (
                    reviewer_id TEXT PRIMARY KEY,
                    token_hash TEXT NOT NULL UNIQUE,
                    senior BOOLEAN NOT NULL DEFAULT false,
                    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
                    revoked_at TIMESTAMPTZ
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

    def save_dataset(self, version: int, record_ids: list[str], content: str) -> None:
        """Store one immutable dataset version. Raises FileExistsError if the version already exists."""
        import psycopg
        from psycopg.types.json import Jsonb

        with psycopg.connect(self._dsn, autocommit=True) as conn:
            row = conn.execute(
                "INSERT INTO dataset_versions (version, record_ids, content) VALUES (%s, %s, %s) "
                "ON CONFLICT (version) DO NOTHING RETURNING version",
                (version, Jsonb(record_ids), content),
            ).fetchone()
        if row is None:
            raise FileExistsError(f"dataset version {version} already exists; versions are immutable")

    def get_dataset(self, version: int) -> str | None:
        import psycopg

        with psycopg.connect(self._dsn, autocommit=True) as conn:
            row = conn.execute("SELECT content FROM dataset_versions WHERE version = %s", (version,)).fetchone()
        return row[0] if row else None

    def add_reviewer(self, reviewer_id: str, token: str, senior: bool) -> None:
        import psycopg

        with psycopg.connect(self._dsn, autocommit=True) as conn:
            conn.execute(
                "INSERT INTO reviewers (reviewer_id, token_hash, senior) VALUES (%s, %s, %s)",
                (reviewer_id, hash_token(token), senior),
            )

    def reviewer_for_token(self, token: str) -> Reviewer | None:
        import psycopg

        with psycopg.connect(self._dsn, autocommit=True) as conn:
            row = conn.execute(
                "SELECT reviewer_id, senior FROM reviewers WHERE token_hash = %s AND revoked_at IS NULL",
                (hash_token(token),),
            ).fetchone()
        return Reviewer(reviewer_id=row[0], senior=row[1]) if row else None

    def revoke_reviewer(self, reviewer_id: str) -> int:
        import psycopg

        with psycopg.connect(self._dsn, autocommit=True) as conn:
            return conn.execute(
                "UPDATE reviewers SET revoked_at = now() WHERE reviewer_id = %s AND revoked_at IS NULL",
                (reviewer_id,),
            ).rowcount


@dataclass(frozen=True)
class DatasetVersion:
    version: int
    record_ids: tuple[str, ...]


def build_dataset(
    records: Iterable[FeedbackRecord], decisions: Iterable[ReviewDecision]
) -> tuple[list[str], str]:
    """Return (record_ids, JSON Lines text) for approved records whose users consented to training."""
    by_record: dict[str, list[ReviewDecision]] = {}
    for d in decisions:
        by_record.setdefault(d.record_id, []).append(d)
    approved = [
        r
        for r in records
        if r.consent.use_for_training and record_state(by_record.get(r.id, [])) == "approved"
    ]
    content = "".join(json.dumps(r.model_dump(), ensure_ascii=False) + "\n" for r in approved)
    return [r.id for r in approved], content


def export_dataset(
    records: Iterable[FeedbackRecord],
    decisions: Iterable[ReviewDecision],
    out_dir: str | Path,
    version: int,
) -> DatasetVersion:
    """Write approved records to dataset_v{version}.jsonl. Refuses to overwrite an existing version."""
    ids, content = build_dataset(records, decisions)
    out = Path(out_dir) / f"dataset_v{version}.jsonl"
    if out.exists():
        raise FileExistsError(f"{out} already exists; dataset versions are immutable")
    out.parent.mkdir(parents=True, exist_ok=True)
    with out.open("x", encoding="utf-8") as f:
        f.write(content)
    return DatasetVersion(version=version, record_ids=tuple(ids))
