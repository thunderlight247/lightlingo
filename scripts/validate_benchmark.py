#!/usr/bin/env python3
"""Validate benchmark JSONL files. Usage: python scripts/validate_benchmark.py [files...]"""
import sys
from pathlib import Path

from lightlingo.benchmark import load_records, summarize
from lightlingo.languages import load_registry


def main(argv: list[str]) -> int:
    registry = load_registry()
    paths = [Path(a) for a in argv] or sorted(Path("data/benchmark").glob("*.jsonl"))
    if not paths:
        print("No benchmark files found.")
        return 0
    all_records, all_errors = [], []
    for p in paths:
        recs, errs = load_records(p, registry)
        all_records += recs
        all_errors += errs
    for e in all_errors:
        print(f"ERROR {e}")
    for k, v in summarize(all_records).items():
        print(f"{k}: {v}")
    print("NOTE: structural validation only; it does not verify translation correctness.")
    return 1 if all_errors else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
