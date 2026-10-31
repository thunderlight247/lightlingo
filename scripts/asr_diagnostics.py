#!/usr/bin/env python3
"""Usage: python scripts/asr_diagnostics.py REFERENCES.tsv HYPOTHESES.tsv
Prints statistics only, never transcript text."""
import sys
from pathlib import Path

from lightlingo.asr_eval import diagnose, load_tsv


def main(argv: list[str]) -> int:
    if len(argv) != 2:
        print(__doc__)
        return 2
    d = diagnose(load_tsv(Path(argv[0])), load_tsv(Path(argv[1])))
    print(f"clips compared: {d['clips']}")
    print(f"empty hypotheses: {d['empty_hypotheses']}")
    if d["mean_length_ratio"] is not None:
        print(f"mean (hypothesis words / reference words): {d['mean_length_ratio']:.2f}")
    print(f"per-clip WER buckets: {d['wer_buckets']}")
    print(f"most repeated identical hypothesis (count of clips): {d['max_identical_hypotheses']}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
