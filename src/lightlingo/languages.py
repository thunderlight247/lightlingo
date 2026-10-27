"""Language registry: configuration is data, not code."""
from __future__ import annotations

import json
from pathlib import Path

from pydantic import BaseModel, Field, model_validator

DEFAULT_PATH = Path(__file__).resolve().parents[2] / "config" / "languages.json"


class Language(BaseModel):
    id: str = Field(min_length=2, max_length=8)
    display_name: str
    alternate_names: list[str] = Field(default_factory=list)
    iso_639_3: str | None = None
    codes_verified: bool = False
    status: str = "planned"
    orthography_notes: str = ""
    known_limitations: list[str] = Field(default_factory=list)


class LanguagePair(BaseModel):
    source: str
    target: str
    status: str = "unevaluated"


class LanguageRegistry(BaseModel):
    languages: list[Language]
    pairs: list[LanguagePair] = Field(default_factory=list)

    @model_validator(mode="after")
    def _check_consistency(self) -> "LanguageRegistry":
        ids = [lang.id for lang in self.languages]
        if len(ids) != len(set(ids)):
            raise ValueError("duplicate language ids")
        known = set(ids)
        seen: set[tuple[str, str]] = set()
        for p in self.pairs:
            if p.source == p.target:
                raise ValueError(f"pair has identical source and target: {p.source}")
            if p.source not in known or p.target not in known:
                raise ValueError(f"pair references unknown language: {p.source}->{p.target}")
            if (p.source, p.target) in seen:
                raise ValueError(f"duplicate pair: {p.source}->{p.target}")
            seen.add((p.source, p.target))
        return self

    def get(self, language_id: str) -> Language | None:
        return next((l for l in self.languages if l.id == language_id), None)

    def has_pair(self, source: str, target: str) -> bool:
        return any(p.source == source and p.target == target for p in self.pairs)


def load_registry(path: Path = DEFAULT_PATH) -> LanguageRegistry:
    with open(path, encoding="utf-8") as f:
        return LanguageRegistry.model_validate(json.load(f))
