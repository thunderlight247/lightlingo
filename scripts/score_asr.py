#!/usr/bin/env python3
"""Usage: python scripts/score_asr.py REFERENCES.tsv HYPOTHESES.tsv"""
import sys
from pathlib import Path

from lightlingo.asr_eval import load_tsv, score


def main(argv: list[str]) -> int:
    if len(argv) != 2:
        print(__doc__)
        return 2
    result = score(load_tsv(Path(argv[0])), load_tsv(Path(argv[1])))
    for key, (w, c) in result["per_file"].items():
        print(f"{key}\tWER {w:.3f}\tCER {c:.3f}")
    print(f"files scored: {result['files_scored']}")
    if result["wer"] is not None:
        print(f"corpus WER: {result['wer']:.3f}   corpus CER: {result['cer']:.3f}")
    print(f"missing hypotheses: {result['missing_hypotheses']}")
    print(f"unmatched hypotheses: {result['unmatched_hypotheses']}")
    print("NOTE: scores depend on reviewer transcripts and orthography; small samples are noisy.")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
