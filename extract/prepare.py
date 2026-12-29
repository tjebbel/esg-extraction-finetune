"""Data preparation: generate, add curated examples, clean, validate, dedupe, split, format.

    python -m extract.prepare

Writes to data/processed/:
  train.jsonl, valid.jsonl   chat format for mlx-lm (system, user, assistant)
  test.jsonl                 chat format, for `mlx_lm.lora --test` (loss on held-out phrasings)
  eval_synthetic.jsonl       held-out phrasings with answers, for evaluate.py
  eval_handwritten.jsonl     the individually written test set with answers, for evaluate.py
  stats.json                 counts per split, language, style and field
"""
from __future__ import annotations

import argparse
import json
import re
from collections import Counter
from pathlib import Path

from .generate import generate
from .prompts import chat
from .schema import KEYS, clean_text, normalize, to_json

ROOT = Path(__file__).resolve().parents[1]
CURATED = ROOT / "data" / "curated"
OUT = ROOT / "data" / "processed"
MAX_CHARS = 1500


def load_curated(path: Path) -> list[dict]:
    rows = []
    for line in path.read_text().splitlines():
        if line.strip():
            item = json.loads(line)
            rows.append({"text": clean_text(item["text"]), "answer": normalize(item["answer"]), "lang": "", "style": "curated"})
    return rows


def dedupe_key(text: str) -> str:
    return re.sub(r"\W+", "", text.lower())


def problems(row: dict) -> list[str]:
    """Reasons to drop an example. Catches generator bugs before they become training data."""
    issues = []
    answer = row["answer"]
    if list(answer) != KEYS:
        issues.append("keys")
    if any(isinstance(v, (int, float)) and v < 0 for v in answer.values()):
        issues.append("negative value")
    if answer["reporting_year"] is not None and str(answer["reporting_year"]) not in row["text"]:
        issues.append("year not in text")
    fte, heads = answer["employees_fte"], answer["employees_headcount"]
    if fte is not None and heads is not None and fte > heads:
        issues.append("fte above headcount")
    renewable, electricity = answer["renewable_electricity_kwh"], answer["electricity_kwh"]
    if renewable is not None and (electricity is None or renewable > electricity):
        issues.append("renewable without or above total electricity")
    if len(row["text"]) > MAX_CHARS:
        issues.append("too long")
    return issues


def clean_split(rows: list[dict], seen: set[str]) -> tuple[list[dict], Counter]:
    kept, dropped = [], Counter()
    for row in rows:
        key = dedupe_key(row["text"])
        reasons = problems(row)
        if key in seen:
            dropped["duplicate"] += 1
        elif reasons:
            dropped.update(reasons)
        else:
            seen.add(key)
            kept.append(row)
    return kept, dropped


def to_rows(examples) -> list[dict]:
    return [{"text": e.text, "answer": e.answer, "lang": e.lang, "style": e.style} for e in examples]


def write_jsonl(path: Path, rows: list[dict]) -> None:
    with open(path, "w") as fh:
        for row in rows:
            fh.write(json.dumps(row, ensure_ascii=False) + "\n")


def build(n_train: int = 2400, n_valid: int = 200, n_test: int = 300, seed: int = 42, seed_repeats: int = 4, out: Path = OUT) -> dict:
    out.mkdir(parents=True, exist_ok=True)
    handwritten = load_curated(CURATED / "test_handwritten.jsonl")
    fresh = CURATED / "test_fresh.jsonl"  # the release test, once it is there
    seen = {dedupe_key(r["text"]) for r in handwritten + (load_curated(fresh) if fresh.exists() else [])}  # nothing in training may equal a test text

    train, dropped_train = clean_split(to_rows(generate(n_train, seed, "train")), seen)
    seeds = load_curated(CURATED / "train_seed.jsonl")
    train += [row for row in seeds for _ in range(seed_repeats)]  # curated examples, upsampled
    valid, dropped_valid = clean_split(to_rows(generate(n_valid, seed + 1, "train")), seen)
    test, dropped_test = clean_split(to_rows(generate(n_test, seed + 2, "test")), seen)

    def chat_rows(rows):
        return [{"messages": chat(r["text"], to_json(r["answer"]))} for r in rows]

    write_jsonl(out / "train.jsonl", chat_rows(train))
    write_jsonl(out / "valid.jsonl", chat_rows(valid))
    write_jsonl(out / "test.jsonl", chat_rows(test))
    write_jsonl(out / "eval_synthetic.jsonl", test)
    write_jsonl(out / "eval_handwritten.jsonl", handwritten)

    def describe(rows):
        fields = Counter(k for r in rows for k, v in r["answer"].items() if v is not None)
        return {"examples": len(rows), "languages": dict(Counter(r["lang"] or "curated" for r in rows)),
                "styles": dict(Counter(r["style"] for r in rows)), "fields": dict(fields)}

    stats = {
        "train": describe(train), "valid": describe(valid), "test_synthetic": describe(test), "test_handwritten": describe(handwritten),
        "dropped": {"train": dict(dropped_train), "valid": dict(dropped_valid), "test": dict(dropped_test)},
        "settings": {"n_train": n_train, "n_valid": n_valid, "n_test": n_test, "seed": seed, "curated_seed_repeats": seed_repeats},
    }
    (out / "stats.json").write_text(json.dumps(stats, indent=2))
    return stats


def main() -> None:
    parser = argparse.ArgumentParser(description="Build the fine-tuning datasets")
    parser.add_argument("--train", type=int, default=2400)
    parser.add_argument("--valid", type=int, default=200)
    parser.add_argument("--test", type=int, default=300)
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()
    stats = build(args.train, args.valid, args.test, args.seed)
    for split in ("train", "valid", "test_synthetic", "test_handwritten"):
        print(f"{split:17s} {stats[split]['examples']:5d} examples")
    print("dropped:", stats["dropped"])


if __name__ == "__main__":
    main()
