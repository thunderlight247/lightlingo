"""Score ASR output against reviewed reference transcripts.

Inputs are TSV files, one 'file_id<TAB>text' per line, no header.
Corpus WER/CER are micro-averages (total errors / total reference units).
"""
from __future__ import annotations

from pathlib import Path

from lightlingo.metrics import cer_counts, normalize_text, wer_counts


def load_tsv(path: Path) -> dict[str, str]:
    out: dict[str, str] = {}
    with open(path, encoding="utf-8") as f:
        for n, line in enumerate(f, 1):
            if not line.strip():
                continue
            parts = line.rstrip("\n").split("\t", 1)
            if len(parts) != 2:
                raise ValueError(f"{path.name}:{n}: expected 'id<TAB>text'")
            key = parts[0].strip()
            if key in out:
                raise ValueError(f"{path.name}:{n}: duplicate id '{key}'")
            out[key] = parts[1]
    return out


def score(refs: dict[str, str], hyps: dict[str, str]) -> dict:
    w_err = w_len = c_err = c_len = 0
    per_file: dict[str, tuple[float, float]] = {}
    for key in sorted(set(refs) & set(hyps)):
        try:
            we, wl = wer_counts(refs[key], hyps[key])
            ce, cl = cer_counts(refs[key], hyps[key])
        except ValueError as e:
            raise ValueError(f"{key}: {e}") from e
        per_file[key] = (we / wl, ce / cl)
        w_err, w_len, c_err, c_len = w_err + we, w_len + wl, c_err + ce, c_len + cl
    return {
        "files_scored": len(per_file),
        "missing_hypotheses": sorted(set(refs) - set(hyps)),
        "unmatched_hypotheses": sorted(set(hyps) - set(refs)),
        "wer": w_err / w_len if w_len else None,
        "cer": c_err / c_len if c_len else None,
        "per_file": per_file,
    }


def diagnose(refs: dict[str, str], hyps: dict[str, str]) -> dict:
    """Privacy-safe statistics about ASR output. Never returns transcript text."""
    keys = sorted(set(refs) & set(hyps))
    empty = 0
    ratios: list[float] = []
    buckets = {"exact": 0, "0-0.5": 0, "0.5-1.0": 0, ">=1.0": 0}
    repeats: dict[str, int] = {}
    for k in keys:
        h = normalize_text(hyps[k])
        errors, ref_words = wer_counts(refs[k], hyps[k])
        ratios.append(len(h.split()) / ref_words)
        rate = errors / ref_words
        if rate == 0:
            buckets["exact"] += 1
        elif rate <= 0.5:
            buckets["0-0.5"] += 1
        elif rate < 1.0:
            buckets["0.5-1.0"] += 1
        else:
            buckets[">=1.0"] += 1
        if h:
            repeats[h] = repeats.get(h, 0) + 1
        else:
            empty += 1
    return {
        "clips": len(keys),
        "empty_hypotheses": empty,
        "mean_length_ratio": sum(ratios) / len(ratios) if ratios else None,
        "wer_buckets": buckets,
        "max_identical_hypotheses": max(repeats.values(), default=0),
    }
