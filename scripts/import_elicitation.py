#!/usr/bin/env python3
"""Usage: python scripts/import_elicitation.py SHEET.csv [OUT.jsonl]
Default output is data/private/ (git-ignored). Output records are unverified candidates."""
import json
import sys
from pathlib import Path

from lightlingo.benchmark import load_records
from lightlingo.elicitation import read_sheet, rows_to_records
from lightlingo.languages import load_registry


def main(argv: list[str]) -> int:
    if not argv:
        print(__doc__)
        return 2
    out = Path(argv[1]) if len(argv) > 1 else Path("data/private/elicitation_candidates.jsonl")
    records, stats = rows_to_records(read_sheet(Path(argv[0])))
    out.parent.mkdir(parents=True, exist_ok=True)
    with open(out, "w", encoding="utf-8") as f:
        for r in records:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    for k, v in stats.items():
        print(f"{k}: {v}")
    valid, errors = load_records(out, load_registry())
    for e in errors:
        print(f"ERROR {e}")
    print(f"wrote {out} ({len(valid)} valid records)")
    print("NOTE: all records are unverified candidates, not reference translations.")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
