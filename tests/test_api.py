from fastapi.testclient import TestClient

from lightlingo.main import create_app
from lightlingo.providers.base import ProviderError, ProviderUnavailable, TranslationProvider


class TagProvider(TranslationProvider):
    """TEST DOUBLE ONLY: tags the input; it is not a translation."""
    name = "test-double"
    version = "0"

    def translate(self, text, source_lang, target_lang):
        return f"[test:{source_lang}->{target_lang}] {text}"


class UnavailableProvider(TagProvider):
    def translate(self, text, source_lang, target_lang):
        raise ProviderUnavailable("down")


class FailingProvider(TagProvider):
    def translate(self, text, source_lang, target_lang):
        raise ProviderError("boom")


class EmptyProvider(TagProvider):
    def translate(self, text, source_lang, target_lang):
        return "   "


def client(provider=None):
    return TestClient(create_app(provider=provider))


BODY = {"source_lang": "en", "target_lang": "dag", "text": "Good morning"}


def test_health_without_provider():
    r = client().get("/health")
    assert r.status_code == 200
    assert r.json() == {"status": "ok", "provider_configured": False}


def test_health_with_provider():
    assert client(TagProvider()).get("/health").json()["provider_configured"] is True


def test_languages_lists_configured_languages():
    data = client().get("/v1/languages").json()
    ids = {lang["id"] for lang in data["languages"]}
    assert {"en", "dag"} <= ids


def test_translate_without_provider_is_unavailable_and_not_fabricated():
    r = client().post("/v1/translate", json=BODY)
    assert r.status_code == 503
    data = r.json()
    assert data["status"] == "unavailable"
    assert data["translation"] is None and data["provider"] is None


def test_translate_with_unavailable_provider():
    r = client(UnavailableProvider()).post("/v1/translate", json=BODY)
    assert r.status_code == 503 and r.json()["status"] == "unavailable"


def test_translate_with_failing_provider():
    r = client(FailingProvider()).post("/v1/translate", json=BODY)
    assert r.status_code == 502 and r.json()["error"]["code"] == "provider_error"


def test_translate_with_empty_provider_output():
    r = client(EmptyProvider()).post("/v1/translate", json=BODY)
    assert r.status_code == 502


def test_translate_success_reports_provider_metadata():
    r = client(TagProvider()).post("/v1/translate", json=BODY)
    assert r.status_code == 200
    data = r.json()
    assert data["status"] == "ok" and data["provider"] == "test-double"
    assert data["model_version"] == "0" and data["translation"].startswith("[test:en->dag]")


def test_blank_text_rejected():
    r = client(TagProvider()).post("/v1/translate", json={**BODY, "text": "   "})
    assert r.status_code == 422 and r.json()["error"]["code"] == "invalid_request"


def test_too_long_text_rejected_without_echoing_it():
    r = client(TagProvider()).post("/v1/translate", json={**BODY, "text": "x" * 1001})
    assert r.status_code == 422 and "xxxx" not in r.text


def test_missing_field_rejected():
    r = client().post("/v1/translate", json={"source_lang": "en"})
    assert r.status_code == 422 and r.json()["error"]["code"] == "invalid_request"


def test_identical_languages_rejected():
    r = client().post("/v1/translate", json={**BODY, "target_lang": "en"})
    assert r.status_code == 400 and r.json()["error"]["code"] == "identical_languages"


def test_unknown_language_rejected():
    r = client().post("/v1/translate", json={**BODY, "source_lang": "xx"})
    assert r.status_code == 400 and r.json()["error"]["code"] == "unknown_language"


def test_unsupported_pair_rejected():
    from lightlingo.languages import LanguageRegistry

    reg = LanguageRegistry(
        languages=[{"id": "en", "display_name": "English"}, {"id": "dag", "display_name": "Dagbanli"}],
        pairs=[{"source": "en", "target": "dag"}],
    )
    c = TestClient(create_app(registry=reg, provider=TagProvider()))
    r = c.post("/v1/translate", json={"source_lang": "dag", "target_lang": "en", "text": "x"})
    assert r.status_code == 400 and r.json()["error"]["code"] == "unsupported_pair"
