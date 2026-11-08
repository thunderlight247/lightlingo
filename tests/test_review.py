import json

import pytest

from lightlingo.feedback import ConsentSnapshot, FeedbackRecord
from lightlingo.review import ReviewDecision, export_dataset, record_state


def rec(rid, use_for_training=True):
    return FeedbackRecord(
        id=rid,
        created_at="2026-11-08T00:00:00+00:00",
        source_lang="dag",
        target_lang="en",
        feedback_type="wrong_translation",
        correction="corrected text",
        consent=ConsentSnapshot(use_for_training=use_for_training),
    )


def d(rid, reviewer, verdict, senior=False):
    return ReviewDecision(record_id=rid, reviewer_id=reviewer, verdict=verdict, senior=senior)


def test_no_decisions_is_pending():
    assert record_state([]) == "pending"


def test_one_ordinary_approval_is_not_enough():
    assert record_state([d("a", "r1", "approve")]) == "pending"


def test_two_independent_approvals_approve():
    assert record_state([d("a", "r1", "approve"), d("a", "r2", "approve")]) == "approved"


def test_same_reviewer_twice_does_not_count_as_independent():
    assert record_state([d("a", "r1", "approve"), d("a", "r1", "approve")]) == "pending"


def test_one_senior_approval_approves():
    assert record_state([d("a", "r1", "approve", senior=True)]) == "approved"


def test_any_rejection_rejects_even_with_approvals():
    decisions = [d("a", "r1", "approve"), d("a", "r2", "approve"), d("a", "r3", "reject")]
    assert record_state(decisions) == "rejected"


def test_disagreement_is_disputed_not_approved():
    decisions = [d("a", "r1", "approve"), d("a", "r2", "approve"), d("a", "r3", "clarify")]
    assert record_state(decisions) == "disputed"


def test_export_contains_only_approved_records(tmp_path):
    records = [rec("approved"), rec("pending"), rec("rejected"), rec("disputed")]
    decisions = [
        d("approved", "r1", "approve"),
        d("approved", "r2", "approve"),
        d("rejected", "r1", "reject"),
        d("disputed", "r1", "approve"),
        d("disputed", "r2", "clarify"),
    ]
    version = export_dataset(records, decisions, tmp_path, version=1)
    assert version.record_ids == ("approved",)
    lines = (tmp_path / "dataset_v1.jsonl").read_text(encoding="utf-8").splitlines()
    assert [json.loads(line)["id"] for line in lines] == ["approved"]


def test_approved_without_training_consent_is_excluded(tmp_path):
    records = [rec("no_training", use_for_training=False)]
    decisions = [d("no_training", "r1", "approve", senior=True)]
    version = export_dataset(records, decisions, tmp_path, version=1)
    assert version.record_ids == ()


def test_dataset_versions_are_immutable(tmp_path):
    export_dataset([], [], tmp_path, version=1)
    with pytest.raises(FileExistsError):
        export_dataset([], [], tmp_path, version=1)
