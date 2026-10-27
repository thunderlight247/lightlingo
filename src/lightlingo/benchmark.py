"""Benchmark record schema and structural validation (Milestone 3).

Structural checks only: passing validation says nothing about translation correctness.
"""
from __future__ import annotations

import json
import re
import unicodedata
from collections import Counter
from enum import Enum
from pathlib import Path

from pydantic import BaseModel, ConfigDict, Field, ValidationError, field_validator, model_validator

from lightlingo.languages import LanguageRegistry


class ReviewStatus(str, Enum):
    candidate = "candidate"
    needs_review = "needs_review"
    reviewed = "reviewed"
    approved = "approved"
    rejected = "rejected"


class Split(str, Enum):
    train = "train"
    dev = "dev"
    test = "test"
    unassigned = "unassigned"


TRUSTED = {ReviewStatus.reviewed, ReviewStatus.approved}


class BenchmarkRecord(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str = Field(min_length=1)
    source_lang: str
    target_lang: str
    source_text: str
    reference_translation: str | None = None
    candidate_translation: str | None = None
    scenario: str = Field(min_length=1)
    context: str = ""
    dialect: str | None = None
    speech_register: str | None = None
    provenance: str = Field(min_length=1)
    usage_rights: str = "unknown"
    review_status: ReviewStatus = ReviewStatus.candidate
    reviewer_ref: str | None = None
    review_notes: str = ""
    split: Split = Split.unassigned
    eval_eligible: bool = False

    @field_validator("source_text", "reference_translation", "candidate_translation")
    @classmethod
    def _not_blank(cls, v: str | None) -> str | None:
        if v is not None and not v.strip():
            raise ValueError("text must not be blank")
        return v

    @model_validator(mode="after")
    def _check_rules(self) -> "BenchmarkRecord":
        if self.source_lang == self.target_lang:
            raise ValueError("source_lang and target_lang must differ")
        if self.review_status in TRUSTED:
            if not self.reference_translation:
                raise ValueError("reference_translation required when reviewed or approved")
            if not self.reviewer_ref:
                raise ValueError("reviewer_ref required when reviewed or approved")
        elif self.reference_translation is not None:
            raise ValueError("reference_translation only allowed when reviewed or approved")
        if self.review_status == ReviewStatus.approved:
            if self.usage_rights.strip().lower() == "unknown":
                raise ValueError("approved record needs known usage_rights")
            if self.provenance.strip().lower() == "unknown":
                raise ValueError("approved record needs known provenance")
        if self.eval_eligible:
            if self.review_status != ReviewStatus.approved:
                raise ValueError("eval_eligible requires review_status approved")
            if self.split not in (Split.dev, Split.test):
                raise ValueError("eval_eligible requires split dev or test")
        return self


def normalize(text: str) -> str:
    t = unicodedata.normalize("NFKC", text).lower()
    t = re.sub(r"[^\w\s]", "", t)
    return re.sub(r"\s+", " ", t).strip()


def load_records(path: Path, registry: LanguageRegistry) -> tuple[list[BenchmarkRecord], list[str]]:
    records: list[BenchmarkRecord] = []
    errors: list[str] = []
    seen_ids: dict[str, str] = {}
    seen_text: dict[tuple[str, str], tuple[str, str]] = {}
    with open(path, encoding="utf-8") as f:
        for n, line in enumerate(f, 1):
            if not line.strip():
                continue
            where = f"{path.name}:{n}"
            try:
                rec = BenchmarkRecord.model_validate(json.loads(line))
            except json.JSONDecodeError as e:
                errors.append(f"{where}: invalid JSON ({e.msg})")
                continue
            except ValidationError as e:
                for err in e.errors():
                    loc = ".".join(str(x) for x in err["loc"]) or "record"
                    errors.append(f"{where}: {loc}: {err['msg']}")
                continue
            problems = []
            for lang in (rec.source_lang, rec.target_lang):
                if registry.get(lang) is None:
                    problems.append(f"unknown language id '{lang}'")
            if not problems and not registry.has_pair(rec.source_lang, rec.target_lang):
                problems.append(f"language pair {rec.source_lang}->{rec.target_lang} not in registry")
            if rec.id in seen_ids:
                problems.append(f"duplicate id '{rec.id}' (first at {seen_ids[rec.id]})")
            seen_ids.setdefault(rec.id, where)
            if rec.split != Split.unassigned:
                key = (rec.source_lang, normalize(rec.source_text))
                prev = seen_text.get(key)
                if prev and prev[0] != rec.split.value:
                    problems.append(
                        f"possible split leakage: same source text as {prev[1]} in split '{prev[0]}'"
                    )
                seen_text.setdefault(key, (rec.split.value, where))
            if problems:
                errors.extend(f"{where}: {p}" for p in problems)
            else:
                records.append(rec)
    return records, errors


def summarize(records: list[BenchmarkRecord]) -> dict[str, int]:
    counts = Counter(r.review_status.value for r in records)
    return {
        "approved_references": counts["approved"],
        "reviewed_not_approved": counts["reviewed"],
        "unverified_candidates": counts["candidate"] + counts["needs_review"],
        "rejected": counts["rejected"],
        "eval_eligible": sum(1 for r in records if r.eval_eligible),
        "total_valid": len(records),
    }
