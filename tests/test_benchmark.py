import json

from lightlingo.benchmark import load_records
from lightlingo.languages import load_registry


def rec(**over):
    base = {
        "id": "t1", "source_lang": "en", "target_lang": "dag",
        "source_text": "Good morning", "scenario": "greetings",
        "provenance": "test-only synthetic", "candidate_translation": "[test placeholder]",
    }
    base.update(over)
    return base


def run(tmp_path, rows):
    p = tmp_path / "b.jsonl"
    p.write_text("\n".join(r if isinstance(r, str) else json.dumps(r) for r in rows), encoding="utf-8")
    return load_records(p, load_registry())


def has(errors, text):
    return any(text in e for e in errors)


def test_valid_candidate_passes(tmp_path):
    recs, errs = run(tmp_path, [rec()])
    assert errs == [] and len(recs) == 1


def test_candidate_with_reference_rejected(tmp_path):
    _, errs = run(tmp_path, [rec(reference_translation="[ref]")])
    assert has(errs, "reference_translation only allowed")


def test_approved_requires_reference_and_reviewer(tmp_path):
    _, errs = run(tmp_path, [rec(review_status="approved", usage_rights="test-only")])
    assert has(errs, "reference_translation required")


def test_approved_with_unknown_rights_rejected(tmp_path):
    _, errs = run(tmp_path, [rec(review_status="approved", reference_translation="[ref]", reviewer_ref="rev-1")])
    assert has(errs, "known usage_rights")


def test_valid_approved_eval_record(tmp_path):
    row = rec(review_status="approved", reference_translation="[ref]", reviewer_ref="rev-1",
              usage_rights="test-only", split="test", eval_eligible=True)
    recs, errs = run(tmp_path, [row])
    assert errs == [] and recs[0].eval_eligible


def test_eval_eligible_requires_approved(tmp_path):
    _, errs = run(tmp_path, [rec(eval_eligible=True, split="test")])
    assert has(errs, "eval_eligible requires review_status approved")


def test_identical_languages_rejected(tmp_path):
    _, errs = run(tmp_path, [rec(target_lang="en")])
    assert has(errs, "must differ")


def test_unknown_language_rejected(tmp_path):
    _, errs = run(tmp_path, [rec(source_lang="xx")])
    assert has(errs, "unknown language id")


def test_malformed_json_reported(tmp_path):
    _, errs = run(tmp_path, ["{not json"])
    assert has(errs, "invalid JSON")


def test_duplicate_id_reported(tmp_path):
    _, errs = run(tmp_path, [rec(), rec(source_text="Good evening")])
    assert has(errs, "duplicate id")


def test_split_leakage_detected(tmp_path):
    rows = [rec(id="a", split="train"), rec(id="b", source_text="good morning!", split="test")]
    _, errs = run(tmp_path, rows)
    assert has(errs, "split leakage")
