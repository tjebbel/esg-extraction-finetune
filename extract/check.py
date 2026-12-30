"""A second look at an extracted record, without a model: which values should a person check?

A small model sometimes fills a field that the text never mentions, copies the gas figure into the heat
field, or skips a value. The answer still looks fine: valid JSON, plausible numbers. Four questions catch
most of that:

* Is each value a number from the text, after the unit conversions the field allows, or a sum of two?
* Does the text contain a word for the field at all?
* Is the same figure used for two fields while the text gives it only once?
* Do the regular expressions of the baseline read something else? They miss a lot, but what they do read
  is nearly always right, and they make other mistakes than the model does.

It points at values, it corrects nothing: a flagged value can be right, and some wrong ones pass.

    python -m extract.check reports/predictions_run3_synthetic.jsonl   # how well it finds real errors
"""
from __future__ import annotations

import argparse
import itertools
import json
import re
from collections import Counter
from pathlib import Path

from .baseline import _KEYWORDS, extract
from .schema import EXACT_KEYS, KEYS, has_schema, matches, parse_output, values_equal

_NUMBER = re.compile(r"(?<![\w.,])\d{1,3}(?:[ .,]\d{3})+(?:[.,]\d+)?(?![\d])|\d+(?:[.,]\d+)?")
_LARGE = re.compile(r"\b(million|miljoen|mln)\b", re.IGNORECASE)

# What a number in the text may be multiplied by to become the field's unit.
FACTORS: dict[str, tuple[float, ...]] = {
    "electricity_kwh": (1, 1000), "renewable_electricity_kwh": (1, 1000),  # MWh
    "district_heat_gj": (1, 3.6),  # MWh
    "waste_tonnes": (1, 0.001), "water_m3": (1, 0.001),  # kilograms, litres
}
_WORDS: dict[str, str] = {
    "electricity_kwh": r"kwh|mwh|kilowatt|megawatt|electric|elektr|stroom|power|energie|energy",
    "renewable_electricity_kwh": _KEYWORDS["renewable"] + r"|panel|\bzon\b|pv\b|groen|green|duurza",
    "natural_gas_m3": _KEYWORDS["gas"],
    "diesel_litres": r"diesel",
    "petrol_litres": _KEYWORDS["petrol"],
    "district_heat_gj": r"heat|warmte|\bgj\b|gigajoule",
    "waste_tonnes": _KEYWORDS["waste"] + r"|recycl|container|restafval",
    "water_m3": r"water",
}


def _readings(token: str) -> set[float]:
    """A written number in Dutch and in English notation: 1.250 is 1250 or 1.25."""
    text = token.replace(" ", "")
    found = set()
    for thousands, decimal in ((".", ","), (",", ".")):
        try:
            found.add(float(text.replace(thousands, "").replace(decimal, ".")))
        except ValueError:
            continue
    return found


def numbers_in(text: str) -> list[set[float]]:
    readings = [_readings(match.group(0)) for match in _NUMBER.finditer(text)]
    if _LARGE.search(text):
        readings = [r | {v * 1_000_000 for v in r} for r in readings]
    return readings


def _traceable(key: str, value: float, readings: list[set[float]]) -> bool:
    factors = FACTORS.get(key, (1,))
    options = [{v * f for v in r for f in factors} for r in readings]
    if any(matches(key, option, value) for group in options for option in group):
        return True
    if key in EXACT_KEYS:
        return False
    pairs = itertools.combinations([g for g in options if min(g) <= value * 1.005], 2)  # two meters, two kinds of waste
    return any(values_equal(a + b, value) for first, second in pairs for a in first for b in second)


def suspicious(record: dict, text: str) -> dict[str, str]:
    """Field -> why a person should look at it. An empty dict means nothing stands out."""
    readings = numbers_in(text)
    flags: dict[str, str] = {}
    values: dict[str, float] = {}
    for key in KEYS:
        if isinstance(record.get(key), (int, float)) and not isinstance(record.get(key), bool):
            try:
                values[key] = float(record[key])
            except OverflowError:
                flags[key] = "this number is not in the text"
    for key, value in values.items():
        if value and not _traceable(key, value, readings):
            flags[key] = "this number is not in the text"
        elif key in _WORDS and not re.search(_WORDS[key], text, re.IGNORECASE):
            flags[key] = "the text has no word for this"
    for a, b in itertools.combinations(values, 2):
        if values[a] and values[a] == values[b] and "reporting_year" not in (a, b):
            times = sum(any(values_equal(v * f, values[a]) for v in r for f in (*FACTORS.get(a, (1,)), *FACTORS.get(b, (1,)))) for r in readings)
            if times < 2:
                flags.setdefault(a, f"same figure as {b}")
                flags.setdefault(b, f"same figure as {a}")
    for key, by_rules in extract(text).items():
        if by_rules is not None and not matches(key, record.get(key), by_rules):
            flags.setdefault(key, f"the rules read {by_rules}")
    return flags


def measure(rows: list[dict]) -> dict:
    """How many wrong fields get a flag, how many right ones do too, and what that means per text."""
    counts: Counter = Counter()
    for row in rows:
        parsed = parse_output(row["output"])
        counts["texts"] += 1
        if not has_schema(parsed):  # broken output is noticed anyway
            counts["texts_wrong"] += 1
            counts["texts_flagged"] += 1
            continue
        flags = suspicious(parsed, row["text"])
        wrong = {key for key in KEYS if not matches(key, parsed.get(key), row["answer"].get(key))}
        counts["wrong"] += len(wrong)
        counts["wrong_flagged"] += len(wrong & flags.keys())
        counts["right_flagged"] += len(flags.keys() - wrong)
        counts["texts_wrong"] += bool(wrong)
        counts["texts_flagged"] += bool(flags)
        counts["texts_wrong_unnoticed"] += bool(wrong) and not flags
    return dict(counts)


def main() -> int:
    parser = argparse.ArgumentParser(description="Measure the traceability check on saved predictions")
    parser.add_argument("predictions", type=Path, nargs="+")
    args = parser.parse_args()
    print("| Predictions | Wrong fields | of which flagged | Right but flagged | Texts with a mistake | Texts to look at | Mistakes nobody is pointed to |")
    print("|---|---|---|---|---|---|---|")
    for path in args.predictions:
        c = Counter(measure([json.loads(line) for line in path.read_text().splitlines() if line.strip()]))
        print(f"| {path.stem.removeprefix('predictions_')} | {c['wrong']} | {c['wrong_flagged']} | {c['right_flagged']} | "
              f"{c['texts_wrong']} of {c['texts']} | {c['texts_flagged']} | {c['texts_wrong_unnoticed']} |")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
