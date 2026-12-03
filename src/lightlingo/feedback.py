"""Feedback candidates (REMEMBER.md part 13). Stored as candidates only; nothing here is ever used for training.

Storage is an append-only JSON Lines file. The database choice is still open (REMEMBER.md 11.3), so this sits behind
a small class that a database-backed store can replace later.
"""
from __future__ import annotations

import json
import os
import threading
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, Field


class ConsentSnapshot(BaseModel):
    """Consent switches as shown to the user at the time of feedback."""

    keep_audio: bool = False
    use_for_review: bool = False
    use_for_training: bool = False


class FeedbackIn(BaseModel):
    source_lang: str = Field(min_length=1, max_length=16)
    target_lang: str = Field(min_length=1, max_length=16)
    feedback_type: Literal["wrong_translation", "wrong_transcript", "wrong_speech", "other"]
    original_text: str | None = Field(default=None, max_length=1000)
    correction: str | None = Field(default=None, max_length=1000)
    note: str | None = Field(default=None, max_length=500)
    consent: ConsentSnapshot


class FeedbackRecord(FeedbackIn):
    id: str
    status: Literal["candidate"] = "candidate"
    created_at: str


class PostgresFeedbackStore:
    """Feedback candidates in Postgres (Neon). Connection string comes from DATABASE_URL, never from code."""

    def __init__(self, dsn: str) -> None:
        import psycopg

        self._dsn = dsn
        self._lock = threading.Lock()
        with psycopg.connect(self._dsn, autocommit=True) as conn:
            conn.execute(
                """CREATE TABLE IF NOT EXISTS feedback_candidates (
                    id TEXT PRIMARY KEY,
                    created_at TIMESTAMPTZ NOT NULL,
                    status TEXT NOT NULL,
                    record JSONB NOT NULL
                )"""
            )

    def add(self, item: FeedbackIn) -> FeedbackRecord:
        import psycopg
        from psycopg.types.json import Jsonb

        record = FeedbackRecord(
            id=uuid.uuid4().hex,
            created_at=datetime.now(timezone.utc).isoformat(),
            **item.model_dump(),
        )
        with self._lock, psycopg.connect(self._dsn, autocommit=True) as conn:
            conn.execute(
                "INSERT INTO feedback_candidates (id, created_at, status, record) VALUES (%s, %s, %s, %s)",
                (record.id, record.created_at, record.status, Jsonb(record.model_dump())),
            )
        return record

    def all(self) -> list[FeedbackRecord]:
        import psycopg

        with psycopg.connect(self._dsn, autocommit=True) as conn:
            rows = conn.execute("SELECT record FROM feedback_candidates ORDER BY created_at").fetchall()
        return [FeedbackRecord(**r[0]) for r in rows]


class FeedbackStore:
    def __init__(self, path: str | os.PathLike) -> None:
        self._path = Path(path)
        self._lock = threading.Lock()

    def add(self, item: FeedbackIn) -> FeedbackRecord:
        record = FeedbackRecord(
            id=uuid.uuid4().hex,
            created_at=datetime.now(timezone.utc).isoformat(),
            **item.model_dump(),
        )
        with self._lock:
            self._path.parent.mkdir(parents=True, exist_ok=True)
            with self._path.open("a", encoding="utf-8") as f:
                f.write(record.model_dump_json() + "\n")
        return record

    def all(self) -> list[FeedbackRecord]:
        if not self._path.exists():
            return []
        with self._lock, self._path.open(encoding="utf-8") as f:
            return [FeedbackRecord.model_validate_json(line) for line in f if line.strip()]
