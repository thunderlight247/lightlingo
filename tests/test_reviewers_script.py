import importlib.util
import os
import stat
from pathlib import Path

import pytest

spec = importlib.util.spec_from_file_location("reviewers_script", Path(__file__).resolve().parents[1] / "scripts" / "reviewers.py")
rs = importlib.util.module_from_spec(spec)
spec.loader.exec_module(rs)


class Store:
    def __init__(self, fail=False):
        self.fail, self.added = fail, []

    def add_reviewer(self, reviewer_id, token, senior):
        if self.fail:
            raise RuntimeError("db down")
        self.added.append((reviewer_id, token, senior))


def test_token_goes_to_private_file_and_is_not_returned(tmp_path):
    store, out = Store(), tmp_path / "tok.txt"
    assert rs.add_reviewer(store, "r1", True, out) is None
    token = store.added[0][1]
    assert token in out.read_text() and "r1" in out.read_text()
    assert stat.S_IMODE(os.stat(out).st_mode) == 0o600
    assert store.added[0][2] is True


def test_without_out_token_is_returned(tmp_path):
    store = Store()
    assert rs.add_reviewer(store, "r1", False, None) == store.added[0][1]


def test_existing_file_is_never_overwritten(tmp_path):
    out = tmp_path / "tok.txt"
    out.write_text("keep")
    with pytest.raises(FileExistsError):
        rs.add_reviewer(Store(), "r1", False, out)
    assert out.read_text() == "keep"


def test_path_inside_repo_is_refused():
    with pytest.raises(ValueError):
        rs.add_reviewer(Store(), "r1", False, rs.REPO_ROOT / "tok.txt")
    assert not (rs.REPO_ROOT / "tok.txt").exists()


def test_failed_insert_removes_the_token_file(tmp_path):
    out = tmp_path / "tok.txt"
    with pytest.raises(RuntimeError):
        rs.add_reviewer(Store(fail=True), "r1", False, out)
    assert not out.exists()
