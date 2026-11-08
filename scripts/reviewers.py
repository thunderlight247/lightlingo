"""Add or revoke reviewers. A new token is printed once; only its hash is stored.

Usage (needs DATABASE_URL):
  python scripts/reviewers.py add <reviewer_id> [--senior]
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


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="cmd", required=True)
    add = sub.add_parser("add")
    add.add_argument("reviewer_id")
    add.add_argument("--senior", action="store_true")
    rev = sub.add_parser("revoke")
    rev.add_argument("reviewer_id")
    args = parser.parse_args()

    dsn = os.environ.get("DATABASE_URL")
    if not dsn:
        print("DATABASE_URL is not set.", file=sys.stderr)
        return 1
    store = PostgresReviewStore(dsn)

    if args.cmd == "add":
        token = secrets.token_urlsafe(32)
        store.add_reviewer(args.reviewer_id, token, senior=args.senior)
        print(f"Reviewer {args.reviewer_id} (senior={args.senior}) added.")
        print(f"Token (shown once, give it to the reviewer): {token}")
        return 0

    changed = store.revoke_reviewer(args.reviewer_id)
    print(f"Revoked {changed} active token(s) for {args.reviewer_id}.")
    return 0 if changed else 1


if __name__ == "__main__":
    raise SystemExit(main())
