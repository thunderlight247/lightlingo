"""Add or revoke reviewers. A new token is shown once; only its hash is stored.
With --out FILE the token is written to FILE (owner-only permissions, never overwritten, must be outside
the repository) and is NOT printed.

Usage (needs DATABASE_URL):
  python scripts/reviewers.py add <reviewer_id> [--senior] [--out FILE]
  python scripts/reviewers.py revoke <reviewer_id>
"""

from __future__ import annotations

import argparse
import os
import secrets
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from lightlingo.review import PostgresReviewStore  # noqa: E402


REPO_ROOT = Path(__file__).resolve().parents[1]


def write_token_file(path: Path, reviewer_id: str, token: str) -> None:
    """Create path exclusively with mode 0600. Refuses an existing file or a path inside the repository."""
    resolved = path.expanduser().resolve()
    if resolved == REPO_ROOT or REPO_ROOT in resolved.parents:
        raise ValueError("--out must be outside the repository so a token can never be committed.")
    fd = os.open(resolved, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        f.write(f"reviewer: {reviewer_id}\ntoken: {token}\n")


def add_reviewer(store, reviewer_id: str, senior: bool, out: Path | None) -> str | None:
    """Create a token. Returns it only when it was not written to a file. The file is created first and
    removed again if the database insert fails, so a token is never saved without a matching reviewer."""
    token = secrets.token_urlsafe(32)
    if out is not None:
        write_token_file(out, reviewer_id, token)
        try:
            store.add_reviewer(reviewer_id, token, senior=senior)
        except Exception:
            out.expanduser().unlink(missing_ok=True)
            raise
        return None
    store.add_reviewer(reviewer_id, token, senior=senior)
    return token


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="cmd", required=True)
    add = sub.add_parser("add")
    add.add_argument("reviewer_id")
    add.add_argument("--senior", action="store_true")
    add.add_argument("--out", type=Path, help="write the token to this file instead of printing it")
    rev = sub.add_parser("revoke")
    rev.add_argument("reviewer_id")
    args = parser.parse_args()

    dsn = os.environ.get("DATABASE_URL")
    if not dsn:
        print("DATABASE_URL is not set.", file=sys.stderr)
        return 1
    store = PostgresReviewStore(dsn)

    if args.cmd == "add":
        try:
            token = add_reviewer(store, args.reviewer_id, args.senior, args.out)
        except (ValueError, FileExistsError) as e:
            print(f"Not created: {e}", file=sys.stderr)
            return 1
        print(f"Reviewer {args.reviewer_id} (senior={args.senior}) added.")
        if token is None:
            print(f"Token written to {args.out} (owner-only). It is not shown here.")
        else:
            print(f"Token (shown once, give it to the reviewer): {token}")
        return 0

    changed = store.revoke_reviewer(args.reviewer_id)
    print(f"Revoked {changed} active token(s) for {args.reviewer_id}.")
    return 0 if changed else 1


if __name__ == "__main__":
    raise SystemExit(main())
