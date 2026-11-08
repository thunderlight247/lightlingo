#!/usr/bin/env python3
"""Usage: python scripts/finish_review.py COMPLETED_SHEET.csv [OUT.tsv]

Writes reviewed references (clip_id<TAB>text) for rows decided 'approve' or 'correct'.
Exits non-zero and writes nothing if any row has a problem."""
import sys
from pathlib import Path

from lightlingo.review_sheet import finished_references


def main(argv: list[str]) -> int:
    if not argv:
        print(__doc__)
        return 2
    refs, problems = finished_references(Path(argv[0]))
    if problems:
        for p in problems:
            print(f"ERROR {p}")
        print("No file written. Fix the rows above and run again.")
        return 1
    out = Path(argv[1]) if len(argv) > 1 else Path("data/private/references_reviewed.tsv")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("".join(f"{clip}\t{text}\n" for clip, text in refs), encoding="utf-8")
    print(f"wrote {out} ({len(refs)} reviewed references)")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
