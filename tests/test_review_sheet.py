import csv

import pytest

from lightlingo.review_sheet import HEADER, build_sheet, finished_references, read_drafts


def write(path, text):
    path.write_text(text, encoding="utf-8")
    return path


def test_read_drafts_parses_tab_separated_lines(tmp_path):
    p = write(tmp_path / "d.tsv", "S01_P001\tI am here\nS01_P002\tWhere is it\n")
    assert read_drafts(p) == [("S01_P001", "I am here"), ("S01_P002", "Where is it")]


def test_read_drafts_rejects_bad_lines(tmp_path):
    p = write(tmp_path / "d.tsv", "no-tab-here\n")
    with pytest.raises(ValueError):
        read_drafts(p)


def test_build_sheet_only_rows_with_audio_and_reports_missing(tmp_path):
    drafts = [("a", "one"), ("b", "two"), ("c", "three")]
    out = tmp_path / "sheet.csv"
    count, missing = build_sheet(drafts, {"a", "c"}, out)
    assert count == 2
    assert missing == ["b"]
    rows = list(csv.reader(out.open(encoding="utf-8")))
    assert rows[0] == HEADER
    assert [r[0] for r in rows[1:]] == ["a", "c"]
    assert rows[1][1] == "one"
    assert rows[1][2:] == ["", "", "", ""]  # reviewer fills these in


def _sheet(tmp_path, rows):
    p = tmp_path / "done.csv"
    with p.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(HEADER)
        w.writerows(rows)
    return p


def test_approve_uses_draft_text(tmp_path):
    p = _sheet(tmp_path, [["a", "draft a", "rev-1", "approve", "", ""]])
    assert finished_references(p) == ([("a", "draft a")], [])


def test_correct_uses_reviewed_text(tmp_path):
    p = _sheet(tmp_path, [["a", "draft a", "rev-1", "correct", "fixed a", ""]])
    assert finished_references(p) == ([("a", "fixed a")], [])


def test_reject_is_skipped_without_problem(tmp_path):
    p = _sheet(tmp_path, [["a", "draft a", "rev-1", "reject", "", ""]])
    assert finished_references(p) == ([], [])


def test_undecided_rows_are_skipped(tmp_path):
    p = _sheet(tmp_path, [["a", "draft a", "", "", "", ""]])
    assert finished_references(p) == ([], [])


def test_missing_reviewer_ref_is_reported_not_written(tmp_path):
    p = _sheet(tmp_path, [["a", "draft a", "", "approve", "", ""]])
    refs, problems = finished_references(p)
    assert refs == []
    assert problems == ["a: reviewer_ref is required"]


def test_unknown_decision_and_empty_correction_reported(tmp_path):
    p = _sheet(
        tmp_path,
        [
            ["a", "draft a", "rev-1", "maybe", "", ""],
            ["b", "draft b", "rev-1", "correct", "", ""],
        ],
    )
    refs, problems = finished_references(p)
    assert refs == []
    assert problems == ["a: unknown decision 'maybe'", "b: no transcript text"]
