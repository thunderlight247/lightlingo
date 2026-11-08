import json

from fastapi.testclient import TestClient

from lightlingo import main as main_mod
from lightlingo.feedback import ConsentSnapshot, FeedbackRecord
from lightlingo.review import ReviewDecision


class MemoryFeedback:
    def __init__(self, records):
        self._records = records

    def all(self):
        return list(self._records)


class MemoryReview:
    def __init__(self):
        self.items = []

    def add(self, decision):
        self.items.append(decision)

    def all(self):
        return list(self.items)


def rec(rid, training=True):
    return FeedbackRecord(
        id=rid,
        created_at="2026-11-08T00:00:00+00:00",
        source_lang="dag",
        target_lang="en",
        feedback_type="wrong_translation",
        correction="fixed",
        consent=ConsentSnapshot(use_for_training=training),
    )


def make_client(monkeypatch, tmp_path, records, token="secret"):
    monkeypatch.setenv("LIGHTLINGO_ADMIN_TOKEN", token)
    monkeypatch.setenv("LIGHTLINGO_DATASET_DIR", str(tmp_path))
    monkeypatch.setenv("DATABASE_URL", "postgresql://unused")
    monkeypatch.setattr(main_mod, "PostgresFeedbackStore", lambda dsn: MemoryFeedback(records))
    monkeypatch.setattr(main_mod, "PostgresReviewStore", lambda dsn: MemoryReview())
    return TestClient(main_mod.create_app())


HEADERS = {"x-admin-token": "secret"}


def test_review_endpoints_refuse_without_token(monkeypatch, tmp_path):
    c = make_client(monkeypatch, tmp_path, [rec("a")])
    assert c.get("/v1/review/queue").status_code == 401
    assert c.get("/v1/review/queue", headers={"x-admin-token": "wrong"}).status_code == 401


def test_review_endpoints_disabled_without_database(monkeypatch, tmp_path):
    monkeypatch.setenv("LIGHTLINGO_ADMIN_TOKEN", "secret")
    monkeypatch.delenv("DATABASE_URL", raising=False)
    monkeypatch.delenv("LIGHTLINGO_FEEDBACK_FILE", raising=False)
    c = TestClient(main_mod.create_app())
    assert c.get("/v1/review/queue", headers=HEADERS).status_code == 503


def test_decision_then_queue_shows_state(monkeypatch, tmp_path):
    c = make_client(monkeypatch, tmp_path, [rec("a")])
    body = {"record_id": "a", "reviewer_id": "r1", "verdict": "approve"}
    assert c.post("/v1/review/decisions", json=body, headers=HEADERS).status_code == 201
    items = c.get("/v1/review/queue", headers=HEADERS).json()["items"]
    assert items == [{"id": "a", "feedback_type": "wrong_translation", "state": "pending", "decisions": 1}]


def test_export_contains_only_approved_with_training_consent(monkeypatch, tmp_path):
    records = [rec("ok"), rec("nottrain", training=False), rec("unreviewed")]
    c = make_client(monkeypatch, tmp_path, records)
    for rid in ("ok", "nottrain"):
        for reviewer in ("r1", "r2"):
            c.post("/v1/review/decisions", json={"record_id": rid, "reviewer_id": reviewer, "verdict": "approve"}, headers=HEADERS)
    res = c.post("/v1/review/export", data={"version": "1"}, headers=HEADERS)
    assert res.status_code == 200
    assert res.json()["record_ids"] == ["ok"]
    lines = (tmp_path / "dataset_v1.jsonl").read_text(encoding="utf-8").splitlines()
    assert [json.loads(line)["id"] for line in lines] == ["ok"]


def test_export_same_version_twice_is_refused(monkeypatch, tmp_path):
    c = make_client(monkeypatch, tmp_path, [])
    assert c.post("/v1/review/export", data={"version": "1"}, headers=HEADERS).status_code == 200
    assert c.post("/v1/review/export", data={"version": "1"}, headers=HEADERS).status_code == 409
