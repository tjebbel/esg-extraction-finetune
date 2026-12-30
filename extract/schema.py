"""The output schema: which datapoints, in which units, and how answers are compared."""
from __future__ import annotations

import json
import math
import re

# key, unit, what it means
FIELDS: list[tuple[str, str, str]] = [
    ("reporting_year", "year", "the year the figures are for"),
    ("electricity_kwh", "kWh", "electricity consumed"),
    ("renewable_electricity_kwh", "kWh", "part of the electricity that is renewable"),
    ("natural_gas_m3", "m3", "natural gas consumed"),
    ("diesel_litres", "litres", "diesel consumed"),
    ("petrol_litres", "litres", "petrol consumed"),
    ("district_heat_gj", "GJ", "district heating consumed"),
    ("employees_headcount", "people", "number of employees"),
    ("employees_fte", "FTE", "full-time equivalents"),
    ("waste_tonnes", "tonnes", "total waste, hazardous plus non-hazardous"),
    ("water_m3", "m3", "water withdrawn"),
]
KEYS = [key for key, _, _ in FIELDS]
EXACT_KEYS = {"reporting_year", "employees_headcount"}  # 2024 is not "within 0.5%" of 2025


def empty() -> dict:
    return {key: None for key in KEYS}


def normalize(record: dict) -> dict:
    """All keys, in order; numbers rounded to 3 decimals; whole numbers as int."""
    out = empty()
    for key in KEYS:
        value = record.get(key)
        if value is None or isinstance(value, bool):
            continue
        if isinstance(value, str):
            try:
                value = float(value.replace(",", ""))
            except ValueError:
                continue
        try:
            value = round(float(value), 3) if isinstance(value, (int, float)) else math.nan  # a list or object is no value
        except OverflowError:  # a model that kept repeating a digit
            continue
        if not math.isfinite(value):
            continue
        out[key] = int(value) if value.is_integer() else value
    return out


def to_json(record: dict) -> str:
    return json.dumps(normalize(record), ensure_ascii=False)


def parse_output(text: str) -> dict | None:
    """The first JSON object in a model's reply, or None when there is no valid one."""
    start = text.find("{")
    while start != -1:
        depth = 0
        for end in range(start, len(text)):
            if text[end] == "{":
                depth += 1
            elif text[end] == "}":
                depth -= 1
                if depth == 0:
                    try:
                        data = json.loads(text[start : end + 1])
                    except ValueError:  # not JSON, or a number of thousands of digits
                        break
                    return data if isinstance(data, dict) else None
        start = text.find("{", start + 1)
    return None


def values_equal(predicted, gold, rel_tol: float = 0.005) -> bool:
    if gold is None or predicted is None:
        return gold is None and predicted is None
    try:
        predicted, gold = float(predicted), float(gold)
    except (TypeError, ValueError, OverflowError):
        return False
    return math.isclose(predicted, gold, rel_tol=rel_tol, abs_tol=1e-6)


def matches(key: str, predicted, gold) -> bool:
    """Is this the right value for this field? Years and people must match exactly, measured amounts within 0.5%."""
    return values_equal(predicted, gold, rel_tol=0.0 if key in EXACT_KEYS else 0.005)


def has_schema(record: dict | None) -> bool:
    return isinstance(record, dict) and all(key in record for key in KEYS)


_SPACES = re.compile(r"\s+")


def clean_text(text: str) -> str:
    """Trim spaces at line ends and collapse runs of blank lines."""
    lines = [_SPACES.sub(" ", line).strip() for line in text.strip().splitlines()]
    out: list[str] = []
    for line in lines:
        if line or (out and out[-1]):
            out.append(line)
    return "\n".join(out).strip()
