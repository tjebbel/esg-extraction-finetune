"""Scoring extraction output against the answers."""
from __future__ import annotations

from .schema import KEYS, has_schema, parse_output, values_equal


def score(outputs: list[str], answers: list[dict]) -> dict:
    """
    json_valid      share of outputs that are a JSON object with every key
    field_accuracy  share of all fields that are right (a broken output gets every field wrong)
    exact_match     share of examples with every field right
    invented        share of fields that should be null but got a value
    missed          share of fields that have a value but came back null or wrong
    per_field       accuracy per key
    """
    assert len(outputs) == len(answers)
    valid = exact = right = invented = should_be_null = missed = has_value = 0
    per_field = {key: 0 for key in KEYS}
    for output, answer in zip(outputs, answers, strict=True):
        parsed = parse_output(output)
        ok = has_schema(parsed)
        valid += ok
        parsed = parsed if ok else {}
        all_right = True
        for key in KEYS:
            gold, predicted = answer.get(key), parsed.get(key)
            correct = ok and values_equal(predicted, gold)
            right += correct
            per_field[key] += correct
            all_right &= correct
            if gold is None:
                should_be_null += 1
                invented += ok and predicted is not None
            else:
                has_value += 1
                missed += not correct
        exact += all_right
    n = len(answers) or 1
    return {
        "n": len(answers),
        "json_valid": valid / n,
        "field_accuracy": right / (n * len(KEYS)),
        "exact_match": exact / n,
        "invented": invented / (should_be_null or 1),
        "missed": missed / (has_value or 1),
        "per_field": {key: count / n for key, count in per_field.items()},
    }
