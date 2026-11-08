"""Provider interface. A real model or API plugs in by subclassing TranslationProvider."""
from __future__ import annotations

from abc import ABC, abstractmethod


class ProviderError(Exception):
    """The provider failed (bad response, upstream error)."""


class ProviderUnavailable(ProviderError):
    """The provider cannot serve this request right now."""


class TranslationProvider(ABC):
    name: str = "unnamed"
    version: str | None = None

    @abstractmethod
    def translate(self, text: str, source_lang: str, target_lang: str) -> str:
        """Return the provider's real translation, or raise ProviderError/ProviderUnavailable."""


class ASRProvider(ABC):
    """Speech recognition: audio bytes in, transcript out. Same rules as TranslationProvider."""
    name: str = "unnamed"
    version: str | None = None

    @abstractmethod
    def transcribe(self, audio: bytes, language: str) -> str:
        """Return the real transcript, or raise ProviderError/ProviderUnavailable."""


class TTSProvider(ABC):
    """Speech synthesis: text in, audio bytes out. Same rules as TranslationProvider."""
    name: str = "unnamed"
    version: str | None = None

    @abstractmethod
    def synthesize(self, text: str, language: str) -> bytes:
        """Return the real audio, or raise ProviderError/ProviderUnavailable."""
