import json

from fastapi.testclient import TestClient

from lightlingo import main as main_mod
from lightlingo.feedback import ConsentSnapshot, FeedbackRecord
from lightlingo.review import Reviewer, hash_token


class MemoryFeedback:
    def __init__(self, records):
        self._records = records

    def all(self):
        return list(self._records)


class MemoryReview:
    """Mirrors PostgresReviewStore: tokens are stored as hashes and looked up by hash."""

    def __init__(self):
        self.items = []
        self.datasets = {}
        self.reviewers = {}  # token_hash -> (reviewer_id, senior, revoked)

    def add(self, decision):
        self.items.append(decision)

    def all(self):
        return list(self.items)

    def save_dataset(self, version, record_ids, content):
        if version in self.datasets:
            raise FileExistsError("exists")
        self.datasets[version] = content

    def get_dataset(self, version):
        return self.datasets.get(version)

    def add_reviewer(self, reviewer_id, token, senior):
        self.reviewers[hash_token(token)] = [reviewer_id, senior, False]

    def reviewer_for_token(self, token):
        entry = self.reviewers.get(hash_token(token))
        if entry is None or entry[2]:
            return None
        return Reviewer(reviewer_id=entry[0], senior=entry[1])

    def revoke_reviewer(self, reviewer_id):
        n = 0
        for entry in self.reviewers.values():
            if entry[0] == reviewer_id and not entry[2]:
                entry[2] = True
                n += 1
        return n


def rec(rid, training=True):
    return FeedbackRecord(
        id=rid,
        created_at="2026-11-08T00:00:00+00:00",
        source_lang="dag",
        target_lang="en",
        feedback_type="wrong_translation",
        correction="fixed",
        consent=ConsentSnapshot(use_for_review=True, use_for_training=training),
    )


SENIOR = {"x-reviewer-token": "tok-senior"}
JUNIOR_A = {"x-reviewer-token": "tok-a"}
JUNIOR_B = {"x-reviewer-token": "tok-b"}


def make_client(monkeypatch, tmp_path, records):
    monkeypatch.setenv("LIGHTLINGO_DATASET_DIR", str(tmp_path))
    monkeypatch.setenv("DATABASE_URL", "postgresql://unused")
    review = MemoryReview()
    review.add_reviewer("senior1", "tok-senior", senior=True)
    review.add_reviewer("ra", "tok-a", senior=False)
    review.add_reviewer("rb", "tok-b", senior=False)
    monkeypatch.setattr(main_mod, "PostgresFeedbackStore", lambda dsn: MemoryFeedback(records))
    monkeypatch.setattr(main_mod, "PostgresReviewStore", lambda dsn: review)
    return TestClient(main_mod.create_app()), review


def test_missing_or_unknown_token_is_refused(monkeypatch, tmp_path):
    c, _ = make_client(monkeypatch, tmp_path, [rec("a")])
    assert c.get("/v1/review/queue").status_code == 401
    assert c.get("/v1/review/queue", headers={"x-reviewer-token": "guess"}).status_code == 401


def test_revoked_token_is_refused(monkeypatch, tmp_path):
    c, review = make_client(monkeypatch, tmp_path, [rec("a")])
    assert c.get("/v1/review/queue", headers=JUNIOR_A).status_code == 200
    review.revoke_reviewer("ra")
    assert c.get("/v1/review/queue", headers=JUNIOR_A).status_code == 401


def test_disabled_without_database(monkeypatch, tmp_path):
    monkeypatch.delenv("DATABASE_URL", raising=False)
    monkeypatch.delenv("LIGHTLINGO_FEEDBACK_FILE", raising=False)
    c = TestClient(main_mod.create_app())
    assert c.get("/v1/review/queue", headers=JUNIOR_A).status_code == 503


def test_reviewer_identity_comes_from_token_not_body(monkeypatch, tmp_path):
    c, review = make_client(monkeypatch, tmp_path, [rec("a")])
    forged = {"record_id": "a", "reviewer_id": "someone-else", "verdict": "approve", "senior": True}
    r = c.post("/v1/review/decisions", json=forged, headers=JUNIOR_A)
    assert r.status_code == 201
    assert r.json()["reviewer_id"] == "ra"
    stored = review.all()[0]
    assert stored.reviewer_id == "ra"
    assert stored.senior is False


def test_senior_flag_only_set_for_senior_approval(monkeypatch, tmp_path):
    c, review = make_client(monkeypatch, tmp_path, [rec("a"), rec("b")])
    c.post("/v1/review/decisions", json={"record_id": "a", "verdict": "approve"}, headers=SENIOR)
    c.post("/v1/review/decisions", json={"record_id": "b", "verdict": "reject"}, headers=SENIOR)
    assert review.all()[0].senior is True
    assert review.all()[1].senior is False


def test_queue_shows_state_for_any_verified_reviewer(monkeypatch, tmp_path):
    c, _ = make_client(monkeypatch, tmp_path, [rec("a")])
    c.post("/v1/review/decisions", json={"record_id": "a", "verdict": "approve"}, headers=JUNIOR_A)
    items = c.get("/v1/review/queue", headers=JUNIOR_B).json()["items"]
    assert [(i["id"], i["state"], i["decisions"]) for i in items] == [("a", "pending", 1)]


def test_junior_cannot_export(monkeypatch, tmp_path):
    c, _ = make_client(monkeypatch, tmp_path, [rec("a")])
    r = c.post("/v1/review/export", data={"version": "1"}, headers=JUNIOR_A)
    assert r.status_code == 403
    assert r.json()["error"]["code"] == "senior_required"
    assert c.get("/v1/review/datasets/1", headers=JUNIOR_A).status_code == 403


def test_export_contains_only_approved_with_training_consent(monkeypatch, tmp_path):
    records = [rec("ok"), rec("nottrain", training=False), rec("unreviewed")]
    c, _ = make_client(monkeypatch, tmp_path, records)
    for rid in ("ok", "nottrain"):
        c.post("/v1/review/decisions", json={"record_id": rid, "verdict": "approve"}, headers=JUNIOR_A)
        c.post("/v1/review/decisions", json={"record_id": rid, "verdict": "approve"}, headers=JUNIOR_B)
    res = c.post("/v1/review/export", data={"version": "1"}, headers=SENIOR)
    assert res.status_code == 200
    assert res.json()["record_ids"] == ["ok"]
    got = c.get("/v1/review/datasets/1", headers=SENIOR)
    assert got.status_code == 200
    assert [json.loads(line)["id"] for line in got.text.splitlines()] == ["ok"]
    assert not list(tmp_path.glob("*.jsonl"))  # nothing written to local disk


def test_unknown_dataset_version_is_404(monkeypatch, tmp_path):
    c, _ = make_client(monkeypatch, tmp_path, [])
    assert c.get("/v1/review/datasets/9", headers=SENIOR).status_code == 404


def test_export_same_version_twice_is_refused(monkeypatch, tmp_path):
    c, _ = make_client(monkeypatch, tmp_path, [])
    assert c.post("/v1/review/export", data={"version": "1"}, headers=SENIOR).status_code == 200
    assert c.post("/v1/review/export", data={"version": "1"}, headers=SENIOR).status_code == 409


def test_queue_hides_records_without_review_consent(monkeypatch, tmp_path):
    no_review = rec("hidden")
    no_review.consent = ConsentSnapshot(use_for_review=False, use_for_training=False)
    c, _ = make_client(monkeypatch, tmp_path, [rec("shown"), no_review])
    ids = [i["id"] for i in c.get("/v1/review/queue", headers=JUNIOR_A).json()["items"]]
    assert ids == ["shown"]


def test_queue_includes_text_for_reviewers(monkeypatch, tmp_path):
    c, _ = make_client(monkeypatch, tmp_path, [rec("a")])
    item = c.get("/v1/review/queue", headers=JUNIOR_A).json()["items"][0]
    assert item["correction"] == "fixed"
    assert item["source_lang"] == "dag" and item["target_lang"] == "en"


def test_reviewer_page_is_served(monkeypatch, tmp_path):
    c, _ = make_client(monkeypatch, tmp_path, [])
    r = c.get("/app/review.html")
    assert r.status_code == 200
    assert "x-reviewer-token" in r.text
    assert "/v1/review/queue" in r.text
