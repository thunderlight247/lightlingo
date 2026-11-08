"""Capability registry: which provider serves which stage for which language.

A missing entry means the stage is unavailable. Nothing is ever filled in by default.
"""
from __future__ import annotations

import json
from enum import Enum
from pathlib import Path

from pydantic import BaseModel, Field, model_validator

from lightlingo.languages import LanguageRegistry

DEFAULT_CAPABILITIES_PATH = Path(__file__).resolve().parents[2] / "config" / "capabilities.json"


class Stage(str, Enum):
    asr = "asr"
    mt = "mt"
    tts = "tts"


class StageStatus(str, Enum):
    available = "available"
    unavailable = "unavailable"


class Capability(BaseModel):
    language: str = Field(min_length=2, max_length=8)
    stage: Stage
    provider: str = Field(min_length=1)
    model_version: str | None = None
    evidence: str = ""


class CapabilityRegistry(BaseModel):
    capabilities: list[Capability] = Field(default_factory=list)

    @model_validator(mode="after")
    def _check_unique(self) -> "CapabilityRegistry":
        keys = [(c.language, c.stage) for c in self.capabilities]
        if len(keys) != len(set(keys)):
            raise ValueError("duplicate capability for the same language and stage")
        return self

    def validate_against(self, languages: LanguageRegistry) -> None:
        """Raise ValueError if any capability names a language not in the registry."""
        known = {lang.id for lang in languages.languages}
        unknown = sorted({c.language for c in self.capabilities} - known)
        if unknown:
            raise ValueError(f"capabilities reference unknown languages: {', '.join(unknown)}")

    def get(self, language: str, stage: Stage) -> Capability | None:
        return next(
            (c for c in self.capabilities if c.language == language and c.stage == stage),
            None,
        )

    def status(self, language: str, stage: Stage) -> StageStatus:
        return StageStatus.available if self.get(language, stage) else StageStatus.unavailable


def capability_matrix(languages: LanguageRegistry, caps: CapabilityRegistry) -> list[dict]:
    """One row per configured pair. ASR and MT are read from the source language, TTS from the target,
    matching how /v1/speech-translate routes stages."""
    rows = []
    for pair in languages.pairs:
        rows.append(
            {
                "source_lang": pair.source,
                "target_lang": pair.target,
                "asr": caps.status(pair.source, Stage.asr).value,
                "mt": caps.status(pair.source, Stage.mt).value,
                "tts": caps.status(pair.target, Stage.tts).value,
            }
        )
    return rows


def load_capabilities(path: Path = DEFAULT_CAPABILITIES_PATH) -> CapabilityRegistry:
    with open(path, encoding="utf-8") as f:
        return CapabilityRegistry.model_validate(json.load(f))
