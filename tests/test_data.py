import json
import random

import pytest

from extract.generate import FACTS, HELD_OUT, YEAR_INTROS, fmt, generate, make_example
from extract.prepare import build, dedupe_key, load_curated, problems
from extract.prompts import SYSTEM
from extract.schema import KEYS, normalize, parse_output, values_equal


def test_number_formats_by_language():
    rng = random.Random(0)
    en = {fmt(1234567.5, "en", rng, 1) for _ in range(60)}
    nl = {fmt(1234567.5, "nl", rng, 1) for _ in range(60)}
    assert en == {"1,234,567.5", "1 234 567.5"}
    assert nl == {"1.234.567,5", "1 234 567,5"}
    assert {fmt(1234.5, "nl", rng, 1) for _ in range(60)} == {"1.234,5", "1234,5"}


def test_generation_is_deterministic_and_answers_complete():
    a, b = generate(50, 7, "train"), generate(50, 7, "train")
    assert [e.text for e in a] == [e.text for e in b]
    assert all(list(e.answer) == KEYS for e in a)
    assert {e.lang for e in a} == {"en", "nl"} and len({e.style for e in a}) == 4


def test_test_split_only_uses_held_out_phrasings():
    train_text = " ".join(e.text for e in generate(400, 1, "train"))
    for key, languages in FACTS.items():
        for lang, phrasings in languages.items():
            for held_out in phrasings[-HELD_OUT:]:
                fixed = held_out.split("{q}")[0].strip()
                if len(fixed) > 12:  # long enough to be unique to the phrasing
                    assert fixed not in train_text, (key, lang, held_out)
    for lang, intros in YEAR_INTROS.items():
        for held_out in intros[-HELD_OUT:]:
            assert held_out.split("{y}")[0].strip() not in train_text


def test_units_are_converted_in_the_answer():
    rng = random.Random(3)
    seen = set()
    for _ in range(400):
        e = make_example(rng)
        if " MWh" in e.text and e.answer["electricity_kwh"]:
            seen.add("mwh")
            assert e.answer["electricity_kwh"] % 100 == 0
        if " kg" in e.text and e.answer["waste_tonnes"]:
            seen.add("kg")
    assert seen == {"mwh", "kg"}


def test_prepared_datasets(tmp_path):
    stats = build(n_train=300, n_valid=40, n_test=60, out=tmp_path)
    train = [json.loads(line) for line in (tmp_path / "train.jsonl").read_text().splitlines()]
    assert [m["role"] for m in train[0]["messages"]] == ["system", "user", "assistant"]
    assert train[0]["messages"][0]["content"] == SYSTEM
    assert list(json.loads(train[0]["messages"][2]["content"])) == KEYS
    train_keys = {dedupe_key(r["messages"][1]["content"]) for r in train}
    for name in ("eval_synthetic.jsonl", "eval_handwritten.jsonl"):
        rows = [json.loads(line) for line in (tmp_path / name).read_text().splitlines()]
        assert not train_keys & {dedupe_key(r["text"]) for r in rows}
    assert stats["test_handwritten"]["examples"] == 24 and stats["train"]["examples"] >= 300


def test_validation_catches_bad_examples():
    row = {"text": "Figures for 2025.", "answer": normalize({"reporting_year": 2024, "employees_headcount": 3, "employees_fte": 5})}
    assert set(problems(row)) == {"year not in text", "fte above headcount"}


def test_curated_sets_are_valid():
    from extract.prepare import CURATED

    for name in ("test_handwritten.jsonl", "train_seed.jsonl"):
        for row in load_curated(CURATED / name):
            assert problems(row) == [], row["text"]


@pytest.mark.parametrize(
    "output, ok",
    [
        ('{"reporting_year": 2025}', True),
        ('Sure! ```json\n{"a": {"b": 1}}\n``` done', True),
        ("no json here", False),
        ("{broken", False),
    ],
)
def test_parse_output(output, ok):
    assert (parse_output(output) is not None) == ok


def test_value_comparison():
    assert values_equal(182400, 182400.0) and values_equal(None, None)
    assert values_equal(14.3, 14.30001) and not values_equal(14.3, 14.4)
    assert not values_equal(None, 0) and not values_equal("abc", 1)
