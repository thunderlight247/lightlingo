#!/usr/bin/env python3
"""Usage: python scripts/export_reference_tsv.py SHEET.csv [OUT.tsv]
Writes DRAFT reference transcripts. A literate reviewer must check them against the audio."""
import sys
from pathlib import Path

from lightlingo.elicitation import read_sheet, rows_to_reference_lines


def main(argv: list[str]) -> int:
    if not argv:
        print(__doc__)
        return 2
    out = Path(argv[1]) if len(argv) > 1 else Path("data/private/references_draft.tsv")
    lines = rows_to_reference_lines(read_sheet(Path(argv[0])))
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("\n".join(lines) + ("\n" if lines else ""), encoding="utf-8")
    print(f"wrote {out} ({len(lines)} draft references)")
    print("NOTE: drafts only. Not verified until a reviewer checks them against the audio.")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
