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
