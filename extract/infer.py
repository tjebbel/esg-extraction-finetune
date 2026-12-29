"""Extract datapoints from a text with the fine-tuned model.

    python -m extract.infer "In 2025 we used 412,5 MWh stroom en 18.420 m3 gas."
    pbpaste | python -m extract.infer -
"""
from __future__ import annotations

import argparse
import json
import sys

from .check import suspicious
from .evaluate import MLXPredictor
from .schema import clean_text, normalize, parse_output

DEFAULT_MODEL = "Qwen/Qwen2.5-0.5B-Instruct"
DEFAULT_ADAPTER = "adapters/qwen2.5-0.5b-esg"


def main() -> int:
    parser = argparse.ArgumentParser(description="Extract VSME datapoints from text")
    parser.add_argument("text", help="The text, or - to read standard input")
    parser.add_argument("--model", default=DEFAULT_MODEL)
    parser.add_argument("--adapter", default=DEFAULT_ADAPTER, help="LoRA adapter folder; use '' for the base model")
    args = parser.parse_args()
    text = sys.stdin.read() if args.text == "-" else args.text
    text = clean_text(text)  # the same clean-up as the training texts
    if not text:
        parser.error("the text is empty")
    predictor = MLXPredictor(args.model, args.adapter or None)
    output = predictor.predict(text)
    parsed = parse_output(output)
    if parsed is None:
        print(output)
        print("The model did not return valid JSON.", file=sys.stderr)
        return 1
    record = normalize(parsed)
    print(json.dumps(record, indent=2, ensure_ascii=False))
    for key, reason in suspicious(record, text).items():
        print(f"look at {key} = {record[key]}: {reason}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
