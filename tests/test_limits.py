from fastapi.testclient import TestClient

from lightlingo.main import RateLimiter, create_app
from lightlingo.providers.base import ASRProvider


class FakeASR(ASRProvider):
    """TEST DOUBLE ONLY: not a transcript."""

    name = "fake-asr"
    version = "0"

    def transcribe(self, audio, language):
        return f"heard-{len(audio)}"


def make(monkeypatch, max_bytes=None, per_minute=None):
    if max_bytes is not None:
        monkeypatch.setenv("LIGHTLINGO_MAX_AUDIO_BYTES", str(max_bytes))
    if per_minute is not None:
        monkeypatch.setenv("LIGHTLINGO_RATE_PER_MINUTE", str(per_minute))
    return TestClient(create_app(asr=FakeASR()))


def test_asr_rejects_oversize_audio(monkeypatch):
    c = make(monkeypatch, max_bytes=8)
    r = c.post("/v1/asr", data={"source_lang": "en"}, files={"audio": ("a.wav", b"0" * 9, "audio/wav")})
    assert r.status_code == 413
    assert r.json()["error"]["code"] == "audio_too_large"


def test_asr_accepts_audio_at_limit(monkeypatch):
    c = make(monkeypatch, max_bytes=8)
    r = c.post("/v1/asr", data={"source_lang": "en"}, files={"audio": ("a.wav", b"0" * 8, "audio/wav")})
    # Size check passed: the request was not refused as too large. ASR capability for "en" is not
    # configured in this test, so the stage reports unavailable rather than a transcript.
    assert r.status_code == 200
    assert r.json()["status"] == "unavailable"


def test_speech_translate_rejects_oversize_audio(monkeypatch):
    c = make(monkeypatch, max_bytes=8)
    r = c.post(
        "/v1/speech-translate",
        data={"source_lang": "en", "target_lang": "dag"},
        files={"audio": ("a.wav", b"0" * 9, "audio/wav")},
    )
    assert r.status_code == 413


def test_rate_limit_returns_429_after_quota(monkeypatch):
    c = make(monkeypatch, per_minute=2)
    assert c.get("/v1/languages").status_code == 200
    assert c.get("/v1/languages").status_code == 200
    r = c.get("/v1/languages")
    assert r.status_code == 429
    assert r.json()["error"]["code"] == "rate_limited"


def test_rate_limit_does_not_touch_app_routes(monkeypatch):
    c = make(monkeypatch, per_minute=1)
    assert c.get("/health").status_code == 200
    assert c.get("/health").status_code == 200


def test_rate_limiter_window_resets_each_minute():
    lim = RateLimiter(per_minute=1)
    assert lim.allow("ip", now=0)
    assert not lim.allow("ip", now=30)
    assert lim.allow("ip", now=61)
    assert lim.allow("other", now=30)
