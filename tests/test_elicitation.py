from lightlingo.benchmark import load_records
from lightlingo.elicitation import rows_to_records
from lightlingo.languages import load_registry
import json


def row(**over):
    base = {"phrase_id": "P001", "category": "greetings", "english_text": "Good morning.",
            "dagbanli_translation": "[dag test]", "dagbanli_dialect": "test-dialect",
            "register": "casual", "speaker_ref": "S01", "consent_recorded(y/n)": "y", "notes": ""}
    base.update(over)
    return base


def test_consented_row_with_text_is_imported():
    recs, stats = rows_to_records([row()])
    assert stats["imported"] == 1 and recs[0]["id"] == "en-dag-P001-S01"


def test_row_without_consent_is_skipped():
    recs, stats = rows_to_records([row(**{"consent_recorded(y/n)": ""})])
    assert recs == [] and stats["skipped_no_consent"] == 1


def test_row_without_text_is_skipped():
    recs, stats = rows_to_records([row(dagbanli_translation="  ")])
    assert recs == [] and stats["skipped_no_text"] == 1


def test_row_without_speaker_ref_is_skipped():
    recs, stats = rows_to_records([row(speaker_ref="")])
    assert recs == [] and stats["skipped_incomplete"] == 1


def test_output_validates_as_unverified_candidates(tmp_path):
    rows = [row(), row(speaker_ref="S02", dagbanli_translation="[other test ŋɔɛ]")]
    recs, _ = rows_to_records(rows)
    p = tmp_path / "c.jsonl"
    p.write_text("\n".join(json.dumps(r, ensure_ascii=False) for r in recs), encoding="utf-8")
    valid, errors = load_records(p, load_registry())
    assert errors == [] and len(valid) == 2
    assert all(r.review_status.value == "candidate" and r.reference_translation is None for r in valid)
    assert "ŋɔɛ" in valid[1].candidate_translation


def test_reference_lines_only_for_consented_rows_with_text():
    from lightlingo.elicitation import rows_to_reference_lines

    rows = [row(), row(phrase_id="P002", **{"consent_recorded(y/n)": ""}), row(phrase_id="P003", dagbanli_translation="")]
    assert rows_to_reference_lines(rows) == ["S01_P001\t[dag test]"]


def test_reference_lines_collapse_inner_whitespace_and_tabs():
    from lightlingo.elicitation import rows_to_reference_lines

    lines = rows_to_reference_lines([row(dagbanli_translation="[a \t  b]")])
    assert lines == ["S01_P001\t[a b]"]
