import base64
from datetime import datetime, timezone

import pytest
from fastapi.testclient import TestClient

from lightlingo.capabilities import Capability, CapabilityRegistry, Stage, load_capabilities
from lightlingo.main import create_app
from lightlingo.providers.base import ASRProvider, ProviderError, ProviderUnavailable, TranslationProvider, TTSProvider
from lightlingo.quota import CircuitBreaker, CircuitOpen, QuotaExceeded, QuotaGuard


class FakeASR(ASRProvider):
    """TEST DOUBLE ONLY: not a transcript."""
    name = "fake-asr"
    version = "0"

    def transcribe(self, audio, language):
        return f"heard-{len(audio)}"


class FakeMT(TranslationProvider):
    """TEST DOUBLE ONLY: not a translation."""
    name = "fake-mt"
    version = "0"

    def translate(self, text, source_lang, target_lang):
        return f"[mt:{source_lang}->{target_lang}] {text}"


class FakeTTS(TTSProvider):
    """TEST DOUBLE ONLY: not speech."""
    name = "fake-tts"
    version = "0"

    def synthesize(self, text, language):
        return f"audio:{text}".encode()


class DownASR(FakeASR):
    def transcribe(self, audio, language):
        raise ProviderUnavailable("down")


class BrokenTTS(FakeTTS):
    def synthesize(self, text, language):
        raise ProviderError("boom")


CAPS = CapabilityRegistry(
    capabilities=[
        Capability(language="en", stage=Stage.asr, provider="fake-asr", model_version="0"),
        Capability(language="en", stage=Stage.mt, provider="fake-mt", model_version="0"),
        Capability(language="dag", stage=Stage.tts, provider="fake-tts", model_version="0"),
    ]
)


def client(asr=FakeASR(), mt=FakeMT(), tts=FakeTTS(), caps=CAPS, quota=None):
    return TestClient(create_app(provider=mt, asr=asr, tts=tts, capabilities=caps, quota=quota))


def post(c, src="en", tgt="dag", audio=b"0123"):
    return c.post(
        "/v1/speech-translate",
        data={"source_lang": src, "target_lang": tgt},
        files={"audio": ("clip.wav", audio, "audio/wav")},
    )


def test_full_pipeline_returns_each_stage_and_speech():
    data = post(client()).json()
    assert data["transcript"] == "heard-4"
    assert data["translation"] == "[mt:en->dag] heard-4"
    assert base64.b64decode(data["speech_base64"]) == b"audio:[mt:en->dag] heard-4"
    assert data["stages"]["asr"]["status"] == "ok"
    assert data["stages"]["asr"]["provider"] == "fake-asr"
    assert data["stages"]["mt"]["status"] == "ok"
    assert data["stages"]["tts"]["status"] == "ok"


def test_no_asr_provider_is_unavailable_and_later_stages_skipped():
    data = post(client(asr=None)).json()
    assert data["transcript"] is None and data["translation"] is None
    assert data["speech_base64"] is None
    assert data["stages"]["asr"]["status"] == "unavailable"
    assert data["stages"]["mt"]["status"] == "skipped"
    assert data["stages"]["tts"]["status"] == "skipped"


def test_missing_capability_marks_stage_unavailable_even_with_provider():
    caps = CapabilityRegistry(capabilities=[])
    data = post(client(caps=caps)).json()
    assert data["stages"]["asr"]["status"] == "unavailable"
    assert data["transcript"] is None


def test_asr_unavailable_reported_honestly():
    data = post(client(asr=DownASR())).json()
    assert data["stages"]["asr"]["status"] == "unavailable"
    assert data["stages"]["asr"]["message"] == "Provider is unavailable."


def test_tts_error_keeps_translation_and_reports_error():
    data = post(client(tts=BrokenTTS())).json()
    assert data["translation"] is not None
    assert data["speech_base64"] is None
    assert data["stages"]["tts"]["status"] == "error"


def test_no_tts_provider_still_returns_text():
    data = post(client(tts=None)).json()
    assert data["translation"] is not None and data["speech_base64"] is None
    assert data["stages"]["tts"]["status"] == "unavailable"


def test_asr_endpoint_returns_transcript_and_status():
    data = client().post("/v1/asr", data={"source_lang": "en"}, files={"audio": ("c.wav", b"0123", "audio/wav")}).json()
    assert data["transcript"] == "heard-4"
    assert data["status"] == "ok" and data["provider"] == "fake-asr"


def test_asr_endpoint_unavailable_without_provider_or_capability():
    c = client(asr=None)
    data = c.post("/v1/asr", data={"source_lang": "en"}, files={"audio": ("c.wav", b"0", "audio/wav")}).json()
    assert data["status"] == "unavailable" and data["transcript"] is None
    data = client(caps=CapabilityRegistry(capabilities=[])).post(
        "/v1/asr", data={"source_lang": "en"}, files={"audio": ("c.wav", b"0", "audio/wav")}
    ).json()
    assert data["status"] == "unavailable" and data["transcript"] is None


def test_asr_endpoint_provider_down_reported_not_faked():
    data = client(asr=DownASR()).post(
        "/v1/asr", data={"source_lang": "en"}, files={"audio": ("c.wav", b"0", "audio/wav")}
    ).json()
    assert data["status"] == "unavailable" and data["transcript"] is None


def test_breaker_allows_trial_after_cooldown_and_resets_on_success():
    now = [0.0]
    b = CircuitBreaker(threshold=2, cooldown=10, clock=lambda: now[0])
    b.record_failure("p")
    b.record_failure("p")
    with pytest.raises(CircuitOpen):
        b.check("p")
    now[0] = 11
    b.check("p")  # trial allowed after cooldown
    b.record_failure("p")
    with pytest.raises(CircuitOpen):
        b.check("p")  # one failure in trial re-opens it
    now[0] = 30
    b.check("p")
    b.record_success("p")
    b.check("p")  # success clears the state


def test_circuit_opens_after_repeated_failures_and_stops_calling_provider():
    calls = []

    class CountingDownASR(FakeASR):
        def transcribe(self, audio, language):
            calls.append(1)
            raise ProviderUnavailable("down")

    c = client(asr=CountingDownASR())
    for _ in range(5):
        post(c).json()
    assert len(calls) == 5
    data = post(c).json()
    assert data["stages"]["asr"]["status"] == "unavailable"
    assert len(calls) == 5  # open circuit: provider not called again


FEEDBACK_BODY = {
    "source_lang": "en",
    "target_lang": "dag",
    "feedback_type": "wrong_translation",
    "original_text": "hello",
    "correction": "fix",
    "consent": {"keep_audio": False, "use_for_review": True, "use_for_training": False},
}


def test_feedback_stored_as_candidate_with_consent_snapshot(tmp_path):
    path = tmp_path / "feedback.jsonl"
    c = TestClient(create_app(provider=FakeMT(), capabilities=CAPS, feedback_path=None))
    assert c.post("/v1/feedback", json=FEEDBACK_BODY).status_code == 503
    c = TestClient(create_app(provider=FakeMT(), capabilities=CAPS, feedback_path=path))
    r = c.post("/v1/feedback", json=FEEDBACK_BODY)
    assert r.status_code == 201
    rec = r.json()
    assert rec["status"] == "candidate" and rec["consent"]["use_for_training"] is False
    lines = path.read_text().splitlines()
    assert len(lines) == 1 and '"status":"candidate"' in lines[0]


def test_feedback_rejects_unknown_language(tmp_path):
    c = TestClient(create_app(provider=FakeMT(), capabilities=CAPS, feedback_path=tmp_path / "f.jsonl"))
    r = c.post("/v1/feedback", json={**FEEDBACK_BODY, "target_lang": "xx"})
    assert r.json()["error"]["code"] == "unknown_language"


def test_stages_report_latency_on_success_and_failure():
    data = client().post("/v1/tts", data={"text": "hi", "target_lang": "dag"}).json()
    assert isinstance(data["latency_ms"], int) and data["latency_ms"] >= 0
    data = client(tts=BrokenTTS()).post("/v1/tts", data={"text": "hi", "target_lang": "dag"}).json()
    assert isinstance(data["latency_ms"], int) and data["latency_ms"] >= 0


def test_tts_endpoint_returns_audio_and_status():
    data = client().post("/v1/tts", data={"text": "hi", "target_lang": "dag"}).json()
    assert base64.b64decode(data["speech_base64"]) == b"audio:hi"
    assert data["status"] == "ok" and data["provider"] == "fake-tts"


def test_tts_endpoint_error_and_unavailable_paths():
    data = client(tts=BrokenTTS()).post("/v1/tts", data={"text": "hi", "target_lang": "dag"}).json()
    assert data["status"] == "error" and data["speech_base64"] is None
    data = client(tts=None).post("/v1/tts", data={"text": "hi", "target_lang": "dag"}).json()
    assert data["status"] == "unavailable" and data["speech_base64"] is None
    # 'en' has no TTS capability in CAPS, so the stage is unavailable even with a provider.
    data = client().post("/v1/tts", data={"text": "hi", "target_lang": "en"}).json()
    assert data["status"] == "unavailable" and data["speech_base64"] is None


def test_identical_and_unknown_languages_rejected():
    assert post(client(), src="en", tgt="en").json()["error"]["code"] == "identical_languages"
    assert post(client(), src="xx").json()["error"]["code"] == "unknown_language"


def test_quota_exhausted_marks_stage_unavailable():
    now = datetime(2026, 11, 8, tzinfo=timezone.utc)
    guard = QuotaGuard(daily_cap=1, monthly_cap=10, now=lambda: now)
    c = client(quota=guard)
    first = post(c).json()
    second = post(c).json()
    assert first["stages"]["asr"]["status"] == "ok"
    assert second["stages"]["asr"]["status"] == "unavailable"
    assert second["stages"]["asr"]["message"] == "Provider quota reached."


def test_quota_daily_and_monthly_caps():
    day = {"t": datetime(2026, 11, 8, tzinfo=timezone.utc)}
    guard = QuotaGuard(daily_cap=2, monthly_cap=3, now=lambda: day["t"])
    guard.consume("p")
    guard.consume("p")
    try:
        guard.consume("p")
        raised = False
    except QuotaExceeded:
        raised = True
    assert raised
    day["t"] = datetime(2026, 11, 9, tzinfo=timezone.utc)
    guard.consume("p")  # new day, daily reset, monthly count now 3
    try:
        guard.consume("p")
        raised = False
    except QuotaExceeded as e:
        raised = "monthly" in str(e)
    assert raised


def test_quota_counters_survive_restart(tmp_path):
    path = tmp_path / "quota.json"
    now = datetime(2026, 11, 8, tzinfo=timezone.utc)
    guard = QuotaGuard(daily_cap=2, monthly_cap=10, now=lambda: now, path=path)
    guard.consume("p")
    guard.consume("p")
    # New process: same file, same day -> the daily cap is still in force.
    restarted = QuotaGuard(daily_cap=2, monthly_cap=10, now=lambda: now, path=path)
    try:
        restarted.consume("p")
        raised = False
    except QuotaExceeded:
        raised = True
    assert raised
    # Next day: daily counter is dropped from the file, so a call is allowed again.
    later = QuotaGuard(daily_cap=2, monthly_cap=10, now=lambda: datetime(2026, 11, 9, tzinfo=timezone.utc), path=path)
    later.consume("p")


def test_quota_is_per_provider():
    guard = QuotaGuard(daily_cap=1, monthly_cap=1)
    guard.consume("a")
    guard.consume("b")  # different provider, not blocked


def test_capability_matrix_routes_asr_mt_from_source_and_tts_from_target():
    rows = client().get("/v1/capability-matrix").json()
    row = next(r for r in rows if r["source_lang"] == "en" and r["target_lang"] == "dag")
    # en has ASR and MT in CAPS; dag has TTS in CAPS.
    assert row == {"source_lang": "en", "target_lang": "dag", "asr": "available", "mt": "available", "tts": "available"}
    # Pairs with no capabilities report unavailable rather than being left out.
    other = next(r for r in rows if r["source_lang"] == "dag" and r["target_lang"] == "en")
    assert other["asr"] == "unavailable" and other["mt"] == "unavailable" and other["tts"] == "unavailable"


def test_default_capability_config_loads_and_validates():
    from lightlingo.languages import load_registry

    caps = load_capabilities()
    caps.validate_against(load_registry())
    assert caps.capabilities == []
