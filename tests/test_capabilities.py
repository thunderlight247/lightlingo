import pytest

from lightlingo.capabilities import Capability, CapabilityRegistry, Stage, StageStatus
from lightlingo.languages import LanguageRegistry, load_registry
from lightlingo.providers.base import ASRProvider, TTSProvider


class FakeASR(ASRProvider):
    """TEST DOUBLE ONLY: returns a fixed string; it is not a transcript."""
    name = "fake-asr"
    version = "0"

    def transcribe(self, audio, language):
        return f"[fake-asr:{language}] {len(audio)} bytes"


class FakeTTS(TTSProvider):
    """TEST DOUBLE ONLY: returns placeholder bytes; it is not speech."""
    name = "fake-tts"
    version = "0"

    def synthesize(self, text, language):
        return f"[fake-tts:{language}] {text}".encode()


def test_fake_providers_implement_interfaces():
    assert FakeASR().transcribe(b"abc", "dag").startswith("[fake-asr:dag]")
    assert FakeTTS().synthesize("hi", "dag").startswith(b"[fake-tts:dag]")


def test_interfaces_are_abstract():
    with pytest.raises(TypeError):
        ASRProvider()  # type: ignore[abstract]
    with pytest.raises(TypeError):
        TTSProvider()  # type: ignore[abstract]


def test_missing_capability_is_unavailable_not_filled_in():
    reg = CapabilityRegistry()
    assert reg.get("dag", Stage.asr) is None
    assert reg.status("dag", Stage.asr) is StageStatus.unavailable


def test_registered_capability_is_available_only_for_its_stage():
    reg = CapabilityRegistry(
        capabilities=[Capability(language="dag", stage=Stage.asr, provider="fake-asr", model_version="0")]
    )
    assert reg.status("dag", Stage.asr) is StageStatus.available
    assert reg.status("dag", Stage.tts) is StageStatus.unavailable
    assert reg.status("tw", Stage.asr) is StageStatus.unavailable


def test_duplicate_language_stage_rejected():
    with pytest.raises(ValueError, match="duplicate"):
        CapabilityRegistry(
            capabilities=[
                Capability(language="dag", stage=Stage.tts, provider="a"),
                Capability(language="dag", stage=Stage.tts, provider="b"),
            ]
        )


def test_unknown_language_rejected_against_language_registry():
    langs: LanguageRegistry = load_registry()
    reg = CapabilityRegistry(capabilities=[Capability(language="xx", stage=Stage.mt, provider="p")])
    with pytest.raises(ValueError, match="unknown languages: xx"):
        reg.validate_against(langs)


def test_known_languages_pass_validation():
    langs = load_registry()
    reg = CapabilityRegistry(capabilities=[Capability(language="dag", stage=Stage.asr, provider="p")])
    reg.validate_against(langs)


def test_blank_provider_rejected():
    with pytest.raises(ValueError):
        Capability(language="dag", stage=Stage.asr, provider="")
