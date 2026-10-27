import pytest

from lightlingo.asr_eval import load_tsv, score


def write(tmp_path, name, text):
    p = tmp_path / name
    p.write_text(text, encoding="utf-8")
    return p


def test_load_tsv_parses_id_and_text(tmp_path):
    p = write(tmp_path, "r.tsv", "f1\tone two\n\nf2\tthree\n")
    assert load_tsv(p) == {"f1": "one two", "f2": "three"}


def test_load_tsv_rejects_duplicate_ids(tmp_path):
    p = write(tmp_path, "r.tsv", "f1\ta\nf1\tb\n")
    with pytest.raises(ValueError):
        load_tsv(p)


def test_load_tsv_rejects_line_without_tab(tmp_path):
    p = write(tmp_path, "r.tsv", "f1 no tab here\n")
    with pytest.raises(ValueError):
        load_tsv(p)


def test_corpus_wer_is_micro_averaged():
    refs = {"f1": "a b c d", "f2": "a b"}
    hyps = {"f1": "a b x d", "f2": "a b"}
    r = score(refs, hyps)
    assert r["files_scored"] == 2
    assert r["wer"] == pytest.approx(1 / 6)


def test_missing_and_unmatched_files_are_reported_not_scored():
    r = score({"f1": "a b", "f2": "c d"}, {"f1": "a b", "f9": "z"})
    assert r["files_scored"] == 1
    assert r["missing_hypotheses"] == ["f2"] and r["unmatched_hypotheses"] == ["f9"]
