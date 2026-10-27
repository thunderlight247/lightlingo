import pytest

from lightlingo.metrics import cer, normalize_text, wer


def test_identical_text_scores_zero():
    assert wer("one two three", "one two three") == 0.0


def test_one_substitution_in_four_words():
    assert wer("a b c d", "a b x d") == 0.25


def test_insertion_and_deletion_each_count_one_error():
    assert wer("a b c d", "a b c d e") == 0.25
    assert wer("a b c d", "a b c") == 0.25


def test_case_and_punctuation_ignored():
    assert wer("Hello, world!", "hello world") == 0.0


def test_unicode_composed_and_decomposed_forms_match():
    assert normalize_text("caf\u00e9") == normalize_text("cafe\u0301")


def test_cer_single_character_error():
    assert cer("abcd", "abxd") == 0.25


def test_empty_reference_raises():
    with pytest.raises(ValueError):
        wer("  ,  ", "anything")
