import json

from extract import evaluate
from extract.baseline import RulePredictor
from extract.metrics import score
from extract.prepare import build
from extract.schema import KEYS, to_json

GOLD = {key: None for key in KEYS} | {"reporting_year": 2025, "electricity_kwh": 182400}


def test_score_counts_fields_exact_matches_and_errors():
    right = to_json(GOLD)
    wrong_unit = to_json(GOLD | {"electricity_kwh": 182.4})
    invented = to_json(GOLD | {"water_m3": 50})
    outputs = [right, wrong_unit, invented, "not json"]
    m = score(outputs, [GOLD] * 4)
    assert m["json_valid"] == 0.75 and m["exact_match"] == 0.25
    assert m["field_accuracy"] == (11 + 10 + 10 + 0) / 44
    assert m["invented"] == 1 / 36  # 9 null fields x 4 examples
    assert m["missed"] == 3 / 8  # wrong unit, and both fields of the broken output
    assert m["per_field"]["electricity_kwh"] == 0.5


class Oracle:
    """Answers from a lookup table: a perfect model, to test the plumbing."""

    name = "oracle"

    def __init__(self, rows):
        self.answers = {r["text"]: to_json(r["answer"]) for r in rows}

    def predict(self, text):
        return self.answers.get(text, "{}")


def test_run_compare_and_gate(tmp_path, monkeypatch):
    data = tmp_path / "data"
    build(n_train=50, n_valid=10, n_test=30, out=data)
    monkeypatch.setattr(evaluate, "SETS", {"synthetic": data / "eval_synthetic.jsonl", "handwritten": data / "eval_handwritten.jsonl"})
    rows = [json.loads(line) for name in ("eval_synthetic.jsonl", "eval_handwritten.jsonl") for line in (data / name).read_text().splitlines()]
    reports = tmp_path / "reports"

    assert any("baseline 'rules' not evaluated" in f for f in evaluate.gate(_empty_run(reports)))
    evaluate.run(RulePredictor(), "rules", ["synthetic", "handwritten"], reports=reports)
    result = evaluate.run(Oracle(rows), "oracle", ["synthetic", "handwritten"], reports=reports)
    assert result["sets"]["handwritten"]["exact_match"] == 1.0 and result["sets"]["synthetic"]["n"] == 30
    assert (reports / "predictions_oracle_handwritten.jsonl").exists()
    assert "| oracle | oracle | handwritten (24) | 100% | 100.0% | 100% |" in evaluate.compare(reports)
    assert evaluate.gate(reports / "eval_oracle.json") == []  # beats the absolute bar and the rules baseline
    assert any("must beat the rules baseline" in f for f in evaluate.gate(reports / "eval_rules.json"))

    class Lazy(Oracle):
        def predict(self, text):
            return to_json({})

    evaluate.run(Lazy(rows), "lazy", ["synthetic"], reports=reports)
    failures = evaluate.gate(reports / "eval_lazy.json")
    assert any("field_accuracy" in f for f in failures) and any("handwritten: not evaluated" in f for f in failures)


def _empty_run(reports):
    reports.mkdir(parents=True, exist_ok=True)
    path = reports / "eval_empty.json"
    path.write_text(json.dumps({"name": "empty", "model": "none", "sets": {}}))
    return path


def test_release_gate_uses_its_own_set_and_thresholds(tmp_path):
    from pathlib import Path

    config = Path(evaluate.__file__).resolve().parents[1] / "configs" / "release.yaml"
    scores = lambda field, exact: {"sets": {"fresh": {"json_valid": 1.0, "field_accuracy": field, "exact_match": exact}}}  # noqa: E731
    (tmp_path / "eval_rules_fresh.json").write_text(json.dumps(scores(0.90, 0.50)))
    (tmp_path / "eval_good.json").write_text(json.dumps(scores(0.95, 0.75)))
    (tmp_path / "eval_close.json").write_text(json.dumps(scores(0.94, 0.55)))
    assert evaluate.gate(tmp_path / "eval_good.json", config) == []
    assert any("exact_match must beat the rules_fresh baseline" in f for f in evaluate.gate(tmp_path / "eval_close.json", config))
    from extract import pipeline

    assert "release" in pipeline.STEPS and "release" not in pipeline.DEFAULT_STEPS


def test_gate_refuses_a_partial_run_and_reports_missing_scores(tmp_path):
    full = {"json_valid": 1.0, "field_accuracy": 1.0, "exact_match": 1.0}
    write = lambda name, **sets: (tmp_path / f"eval_{name}.json").write_text(json.dumps({"sets": sets}))  # noqa: E731
    write("rules", synthetic={"n": 300, **full, "exact_match": 0.5}, handwritten={"n": 24, **full, "exact_match": 0.5, "field_accuracy": 0.9})
    write("whole", synthetic={"n": 300, **full}, handwritten={"n": 24, **full})
    assert evaluate.gate(tmp_path / "eval_whole.json") == []

    write("limited", synthetic={"n": 3, **full}, handwritten={"n": 3, **full})  # python -m extract.evaluate --limit 3
    failures = evaluate.gate(tmp_path / "eval_limited.json")
    assert len(failures) == 2 and all("evaluate the whole set" in f for f in failures)

    write("partial", synthetic={"n": 300, "json_valid": 1.0}, handwritten={"n": 24, **full})
    assert any("synthetic field_accuracy: not in the result" in f for f in evaluate.gate(tmp_path / "eval_partial.json"))

    write("rules", synthetic={"n": 300, **full})  # the baseline was not run on the handwritten set
    assert any("baseline has no score" in f for f in evaluate.gate(tmp_path / "eval_whole.json"))


def test_worked_examples_come_from_the_training_texts(monkeypatch):
    class Recorder:
        model = "m"

        def chat(self, system, messages, max_tokens=0):
            self.messages = messages
            return type("R", (), {"text": "{}"})()

    llm = Recorder()
    monkeypatch.setattr("extract.llm.get_llm", lambda provider, model: llm)
    predictor = evaluate.APIPredictor("ollama", "m", shots=4)
    predictor.predict("the text")
    assert [m.role for m in llm.messages] == ["user", "assistant"] * 4 + ["user"] and "4 examples" in predictor.name
    curated = evaluate.ROOT / "data" / "curated"
    tests = {row["text"] for row in evaluate.load_set(curated / "test_handwritten.jsonl")}
    assert not tests & {m.content for m in llm.messages}
