import logging

from fastapi.testclient import TestClient

from lightlingo import main as main_mod
from lightlingo.main import client_key, create_app


def test_app_starts_when_database_is_unreachable(monkeypatch, caplog):
    monkeypatch.setenv("DATABASE_URL", "postgresql://unused")

    def boom(dsn):
        raise ConnectionError("secret-host-name")

    monkeypatch.setattr(main_mod, "PostgresFeedbackStore", boom)
    with caplog.at_level(logging.ERROR, logger="lightlingo"):
        c = TestClient(create_app())
    assert c.get("/health").status_code == 200
    assert c.get("/v1/languages").status_code == 200
    body = {"source_lang": "en", "target_lang": "dag", "feedback_type": "other", "consent": {}}
    r = c.post("/v1/feedback", json=body)
    assert r.status_code == 503 and r.json()["error"]["code"] == "feedback_disabled"
    assert c.get("/v1/review/queue", headers={"x-reviewer-token": "t"}).status_code == 503
    assert "secret-host-name" not in caplog.text  # connection details are never logged


class Req:
    def __init__(self, xff=None, host="10.0.0.1"):
        self.headers = {"x-forwarded-for": xff} if xff else {}
        self.client = type("C", (), {"host": host})()


def test_client_key_ignores_forwarded_header_without_trusted_proxy():
    assert client_key(Req("1.1.1.1"), 0) == "10.0.0.1"


def test_client_key_uses_rightmost_trusted_entry_not_spoofed_one():
    # Client sent "9.9.9.9"; our proxy appended the real address 2.2.2.2.
    assert client_key(Req("9.9.9.9, 2.2.2.2"), 1) == "2.2.2.2"


def test_client_key_falls_back_to_peer_when_header_missing_or_short():
    assert client_key(Req(), 1) == "10.0.0.1"
    assert client_key(Req("2.2.2.2"), 2) == "10.0.0.1"
