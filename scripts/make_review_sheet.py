#!/usr/bin/env python3
"""Usage: python scripts/make_review_sheet.py DRAFTS.tsv AUDIO_DIR [OUT.csv]

Builds a reviewer sheet with one row per draft clip that has audio in AUDIO_DIR.
Draft text is NOT verified until a reviewer checks it against the audio."""
import sys
from pathlib import Path

from lightlingo.review_sheet import build_sheet, read_drafts

AUDIO_EXTS = {".wav", ".mp4", ".m4a", ".mp3", ".ogg", ".opus"}


def main(argv: list[str]) -> int:
    if len(argv) not in (2, 3):
        print(__doc__)
        return 2
    drafts = read_drafts(Path(argv[0]))
    audio_dir = Path(argv[1])
    out = Path(argv[2]) if len(argv) == 3 else Path("data/private/review_sheet.csv")
    audio_ids = {p.stem for p in audio_dir.iterdir() if p.is_file() and p.suffix.lower() in AUDIO_EXTS}
    out.parent.mkdir(parents=True, exist_ok=True)
    count, missing = build_sheet(drafts, audio_ids, out)
    print(f"wrote {out} ({count} rows)")
    if missing:
        print(f"no audio for {len(missing)} draft clip(s): {', '.join(missing)}")
    print("NOTE: draft_text is unverified. Reviewers must check each clip against the audio.")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
