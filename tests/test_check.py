"""The model-free check on extracted values, intervals, and what may be published."""
import json

import pytest

from extract import publish
from extract.check import measure, numbers_in, suspicious
from extract.evaluate import REPORTS
from extract.metrics import interval, score
from extract.schema import KEYS, empty, normalize, to_json

TEXT = "Over 2025: 412,5 MWh stroom, waarvan 96.000 kWh van de zonnepanelen, en 18.420 m3 gas. Afval: 1.200 kg gevaarlijk en 31 ton gewoon afval."
RIGHT = {"reporting_year": 2025, "electricity_kwh": 412500, "renewable_electricity_kwh": 96000, "natural_gas_m3": 18420, "waste_tonnes": 32.2}


def test_a_right_answer_raises_nothing():
    assert suspicious(empty() | RIGHT, TEXT) == {}


@pytest.mark.parametrize(
    ("change", "field", "reason"),
    [
        ({"natural_gas_m3": 18240}, "natural_gas_m3", "not in the text"),  # two digits swapped
        ({"electricity_kwh": 412.5}, "electricity_kwh", "the rules read"),  # unit forgotten
        ({"water_m3": 31}, "water_m3", "no word"),  # another number from the text
        ({"district_heat_gj": 18420}, "district_heat_gj", "no word"),  # the gas figure used twice
        ({"natural_gas_m3": None}, "natural_gas_m3", "the rules read 18420"),  # skipped
        ({"reporting_year": 2024}, "reporting_year", "not in the text"),
    ],
)
def test_typical_mistakes_are_pointed_at(change, field, reason):
    assert reason in suspicious(empty() | RIGHT | change, TEXT)[field]


def test_same_figure_for_two_fields():
    flags = suspicious(empty() | {"natural_gas_m3": 310, "petrol_litres": 310}, "Gasoline: 310 litres.")
    assert set(flags) == {"natural_gas_m3", "petrol_litres"}


def test_numbers_are_read_in_both_notations():
    assert numbers_in("1.250 en 1,5 miljoen")[0] >= {1250.0, 1.25} and 1_500_000 in numbers_in("1,5 miljoen")[0]


def test_measure_counts_fields_and_texts():
    rows = [
        {"text": TEXT, "answer": empty() | RIGHT, "output": to_json(RIGHT)},
        {"text": TEXT, "answer": empty() | RIGHT, "output": to_json(RIGHT | {"water_m3": 31})},
        {"text": TEXT, "answer": empty() | RIGHT, "output": "no json"},
    ]
    counts = measure(rows)
    assert counts["wrong"] == counts["wrong_flagged"] == 1 and counts["right_flagged"] == 0
    assert (counts["texts"], counts["texts_wrong"], counts["texts_flagged"], counts["texts_wrong_unnoticed"]) == (3, 2, 2, 0)


def test_interval_matches_known_values():
    assert [round(x, 3) for x in interval(250 / 300, 300)] == [0.787, 0.871]
    assert interval(1.0, 24)[0] < 0.9 and interval(0.5, 0) == (0.0, 1.0)


def test_odd_values_from_the_model_become_null():
    record = normalize({"water_m3": float("inf"), "natural_gas_m3": [1], "diesel_litres": "8,920", "employees_fte": True})
    assert (record["water_m3"], record["natural_gas_m3"], record["diesel_litres"], record["employees_fte"]) == (None, None, 8920, None)


def scores(**sets) -> dict:
    full = {"n": 75, "json_valid": 1.0, "field_accuracy": 0.99, "exact_match": 0.9}
    return {"name": "x", "model": "x", "sets": {name: full | change for name, change in sets.items()}}


def test_publishing_needs_both_the_gate_and_the_release_test(tmp_path, monkeypatch, capsys):
    result, fresh = tmp_path / "eval_finetuned.json", tmp_path / "eval_finetuned_fresh.json"
    (tmp_path / "eval_rules.json").write_text(json.dumps(scores(synthetic={}, handwritten={"exact_match": 0.5, "field_accuracy": 0.91})))
    (tmp_path / "eval_rules_fresh.json").write_text(json.dumps(scores(fresh={"exact_match": 0.5, "field_accuracy": 0.91})))
    result.write_text(json.dumps(scores(synthetic={}, handwritten={})))
    assert any("eval_finetuned_fresh.json is missing" in b for b in publish.blockers(result, fresh))
    fresh.write_text(json.dumps(scores(fresh={"field_accuracy": 0.90})))
    assert any("release.yaml" in b and "field_accuracy" in b for b in publish.blockers(result, fresh))

    monkeypatch.setattr("sys.argv", ["publish", "--repo", "me/model", "--result", str(result), "--fresh", str(fresh)])
    monkeypatch.setattr(publish.subprocess, "run", lambda *a, **k: pytest.fail("nothing may run when a check fails"))
    assert publish.main() == 1 and "Not publishing" in capsys.readouterr().out

    fresh.write_text(json.dumps(scores(fresh={})))
    assert publish.blockers(result, fresh) == []


def test_the_fields_are_the_eleven_of_the_readme():
    assert len(KEYS) == 11


@pytest.mark.parametrize("name", ["synthetic", "handwritten"])
def test_published_scores_match_the_saved_answers(name):
    rows = [json.loads(line) for line in (REPORTS / f"predictions_run3_{name}.jsonl").read_text().splitlines()]
    published = json.loads((REPORTS / "eval_run3.json").read_text())["sets"][name]
    rescored = score([r["output"] for r in rows], [r["answer"] for r in rows])
    assert {k: rescored[k] for k in rescored} == {k: published[k] for k in rescored}


def test_a_number_of_hundreds_of_digits_is_a_wrong_answer_not_a_crash():
    """A small model can get stuck repeating a digit; one such reply must not stop an evaluation."""
    from extract.metrics import score
    from extract.schema import KEYS, normalize, parse_output

    record = {key: None for key in KEYS} | {"water_m3": int("1" + "0" * 400)}
    result = score([json.dumps(record)], [{"water_m3": 5}])
    assert result["json_valid"] == 1 and result["missed"] == 1 and result["exact_match"] == 0
    assert normalize(record)["water_m3"] is None and "water_m3" in suspicious(record, "Water: 5 m3")
    assert parse_output('{"water_m3": ' + "9" * 5000 + "}") is None  # more digits than Python reads
