from lightlingo.feedback import ConsentSnapshot, FeedbackIn, FeedbackStore


def test_file_store_all_returns_added_records(tmp_path):
    store = FeedbackStore(tmp_path / "fb.jsonl")
    assert store.all() == []
    item = FeedbackIn(source_lang="en", target_lang="dag", feedback_type="other", consent=ConsentSnapshot())
    added = store.add(item)
    assert [r.id for r in store.all()] == [added.id]
