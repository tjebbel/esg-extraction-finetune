"""Evaluate a model on the test sets, compare runs, and gate a release.

    python -m extract.evaluate --model Qwen/Qwen2.5-0.5B-Instruct --name base
    python -m extract.evaluate --model Qwen/Qwen2.5-0.5B-Instruct --adapter adapters/qwen2.5-0.5b-esg --name finetuned
    python -m extract.evaluate --api anthropic --name claude          # optional: a large model, prompted
    python -m extract.evaluate --compare                              # reports/results.md
    python -m extract.evaluate --gate reports/eval_finetuned.json     # exit 1 if below the thresholds
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path
from typing import Protocol

from .metrics import interval, score
from .prompts import SYSTEM, chat
from .schema import to_json

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "processed"
REPORTS = ROOT / "reports"
SETS = {"synthetic": DATA / "eval_synthetic.jsonl", "handwritten": DATA / "eval_handwritten.jsonl",
        "fresh": ROOT / "data" / "curated" / "test_fresh.jsonl"}  # fresh: only for the release check, see configs/release.yaml
GATE_CONFIG = ROOT / "configs" / "gate.yaml"


class Predictor(Protocol):
    name: str

    def predict(self, text: str) -> str: ...


class MLXPredictor:
    """A local model on Apple silicon through mlx-lm, optionally with a LoRA adapter. Greedy decoding."""

    def __init__(self, model: str, adapter: str | None = None, max_tokens: int = 220):
        from mlx_lm import generate, load

        self._generate = generate
        self.model, self.tokenizer = load(model, adapter_path=adapter)
        self.max_tokens = max_tokens
        self.name = f"{model}" + (f" + {Path(adapter).name}" if adapter else "")

    def predict(self, text: str) -> str:
        prompt = self.tokenizer.apply_chat_template(chat(text), add_generation_prompt=True, tokenize=False)
        return self._generate(self.model, self.tokenizer, prompt=prompt, max_tokens=self.max_tokens, verbose=False)


class APIPredictor:
    """A hosted model through the provider-neutral client (anthropic, openai or ollama)."""

    def __init__(self, provider: str, model: str | None = None, shots: int = 0):
        from .llm import Message, get_llm

        self._message = Message
        self.llm = get_llm(provider, model)
        self.name = f"{provider}:{self.llm.model}" + (f", {shots} examples" if shots else "")
        # Worked examples come from the curated training texts, never from a test set.
        self.examples = []
        for row in load_set(ROOT / "data" / "curated" / "train_seed.jsonl")[:shots]:
            self.examples += [Message("user", row["text"]), Message("assistant", to_json(row["answer"]))]

    def predict(self, text: str) -> str:
        return self.llm.chat(SYSTEM, [*self.examples, self._message("user", text)], max_tokens=400).text


def load_set(path: Path, limit: int | None = None) -> list[dict]:
    rows = [json.loads(line) for line in path.read_text().splitlines() if line.strip()]
    return rows[:limit] if limit else rows


def run(predictor: Predictor, name: str, sets: list[str], limit: int | None = None, reports: Path = REPORTS) -> dict:
    reports.mkdir(parents=True, exist_ok=True)
    result = {"name": name, "model": predictor.name, "sets": {}}
    for set_name in sets:
        rows = load_set(SETS[set_name], limit)
        started = time.time()
        outputs = []
        for i, row in enumerate(rows, 1):
            outputs.append(predictor.predict(row["text"]))
            if i % 25 == 0:
                print(f"  {set_name}: {i}/{len(rows)}", file=sys.stderr)
        seconds = time.time() - started
        metrics = score(outputs, [row["answer"] for row in rows])
        metrics["seconds_per_example"] = round(seconds / max(len(rows), 1), 3)
        result["sets"][set_name] = metrics
        with open(reports / f"predictions_{name}_{set_name}.jsonl", "w") as fh:
            for row, output in zip(rows, outputs, strict=True):
                fh.write(json.dumps({"text": row["text"], "answer": row["answer"], "output": output}, ensure_ascii=False) + "\n")
    (reports / f"eval_{name}.json").write_text(json.dumps(result, indent=2))
    return result


def compare(reports: Path = REPORTS) -> str:
    """A Markdown table of every eval_*.json in reports/."""
    runs = [json.loads(p.read_text()) for p in sorted(reports.glob("eval_*.json"))]
    lines = ["| Run | Model | Test set | Valid JSON | Field accuracy | Exact match | 95% interval | Invented | Missed | s/example |", "|---|---|---|---|---|---|---|---|---|---|"]
    for r in runs:
        for set_name, m in r["sets"].items():
            low, high = interval(m["exact_match"], m["n"])
            lines.append(
                f"| {r['name']} | {r['model']} | {set_name} ({m['n']}) | {m['json_valid']:.0%} | {m['field_accuracy']:.1%} | "
                f"{m['exact_match']:.0%} | {low:.0%} to {high:.0%} | {m['invented']:.1%} | {m['missed']:.1%} | {m.get('seconds_per_example', 0):.2f} |"
            )
    table = "\n".join(lines)
    (reports / "results.md").write_text("# Evaluation results\n\n" + table + "\n")
    return table


def error_analysis(name: str, reports: Path = REPORTS, examples: int = 2) -> str:
    """Where a run goes wrong, per field: missed, invented, wrong value, or off by a factor 1,000 (a unit slip)."""
    from collections import Counter, defaultdict

    from .schema import KEYS, has_schema, matches, parse_output

    counts: dict[str, Counter] = defaultdict(Counter)
    samples: dict[tuple[str, str], list[str]] = defaultdict(list)
    for path in sorted(reports.glob(f"predictions_{name}_*.jsonl")):
        for line in path.read_text().splitlines():
            row = json.loads(line)
            parsed = parse_output(row["output"])
            if not has_schema(parsed):
                counts["(output)"]["invalid JSON"] += 1
                continue
            for key in KEYS:
                gold, got = row["answer"].get(key), parsed.get(key)
                if matches(key, got, gold):
                    continue
                if got is None:
                    kind = "missed"
                elif gold is None:
                    kind = "invented"
                elif gold and abs(float(got) / float(gold) - 1) > 0.5 and any(abs(float(got) / float(gold) - f) < 0.01 for f in (1000, 0.001)):
                    kind = "unit (x1000)"
                else:
                    kind = "wrong value"
                counts[key][kind] += 1
                if len(samples[(key, kind)]) < examples:
                    samples[(key, kind)].append(f"{row['text'][:160]!r} -> {got} (expected {gold})")
    lines = [f"# Errors of run {name!r}", "", "| Field | Missed | Invented | Wrong value | Unit (x1000) |", "|---|---|---|---|---|"]
    for key, c in sorted(counts.items(), key=lambda kv: -sum(kv[1].values())):
        lines.append(f"| {key} | {c['missed']} | {c['invented']} | {c['wrong value']} | {c['unit (x1000)']} |" if key != "(output)" else f"| invalid JSON | {c['invalid JSON']} | | | |")
    lines += ["", "## Examples", ""]
    for (key, kind), texts in samples.items():
        lines += [f"**{key}, {kind}**", *[f"- {t}" for t in texts], ""]
    report = "\n".join(lines)
    (reports / f"errors_{name}.md").write_text(report + "\n")
    return report


def gate(result_path: Path, config_path: Path = GATE_CONFIG) -> list[str]:
    """Return the thresholds a run fails; empty means it may be released."""
    import yaml

    thresholds = yaml.safe_load(config_path.read_text())
    result = json.loads(result_path.read_text())
    failures = []
    baseline = thresholds.pop("beat_baseline", None)
    if baseline:
        baseline_path = result_path.parent / f"eval_{baseline['run']}.json"
        if not baseline_path.exists():
            failures.append(f"baseline {baseline['run']!r} not evaluated: run python -m extract.evaluate --rules")
        else:
            reference = json.loads(baseline_path.read_text())
            for set_name, theirs in reference["sets"].items():
                # A run with --limit scores a handful of texts; it may not pass for the whole set.
                ours = result["sets"].get(set_name)
                if ours is not None and set_name in thresholds | baseline and ours.get("n") != theirs.get("n"):
                    failures.append(f"{set_name}: evaluated on {ours.get('n')} texts, the {baseline['run']} baseline on {theirs.get('n')}; evaluate the whole set (no --limit)")
            for set_name, margins in baseline.items():
                if set_name == "run":
                    continue
                for metric, margin in margins.items():
                    ours, theirs = result["sets"].get(set_name, {}).get(metric), reference["sets"].get(set_name, {}).get(metric)
                    if theirs is None:
                        failures.append(f"{set_name} {metric}: the {baseline['run']} baseline has no score for it")
                    elif ours is None or ours < theirs + margin:
                        got = "nothing" if ours is None else f"{ours:.3f}"
                        failures.append(f"{set_name} {metric} must beat the {baseline['run']} baseline ({theirs:.3f}) by {margin}, got {got}")
    for set_name, minimums in thresholds.items():
        metrics = result["sets"].get(set_name)
        if metrics is None:
            failures.append(f"{set_name}: not evaluated")
            continue
        for metric, minimum in minimums.items():
            if metrics.get(metric) is None:
                failures.append(f"{set_name} {metric}: not in the result")
            elif metrics[metric] < minimum:
                failures.append(f"{set_name} {metric} {metrics[metric]:.3f} < {minimum}")
    return failures


def main() -> int:
    parser = argparse.ArgumentParser(description="Evaluate extraction models")
    parser.add_argument("--model", help="Hugging Face id or local path of an MLX model")
    parser.add_argument("--adapter", help="LoRA adapter folder")
    parser.add_argument("--api", choices=["anthropic", "openai", "ollama"], help="Evaluate a hosted model instead")
    parser.add_argument("--api-model", help="Model name for --api")
    parser.add_argument("--shots", type=int, default=0, help="With --api: show the model this many worked examples (from the training texts)")
    parser.add_argument("--name", help="Run name for the report files")
    parser.add_argument("--sets", default="synthetic,handwritten")
    parser.add_argument("--limit", type=int, help="Only the first N examples per set")
    parser.add_argument("--compare", action="store_true", help="Write reports/results.md")
    parser.add_argument("--gate", type=Path, help="Check a result file against configs/gate.yaml")
    parser.add_argument("--gate-config", type=Path, default=GATE_CONFIG, help="Thresholds for --gate (default: configs/gate.yaml)")
    parser.add_argument("--rules", action="store_true", help="Evaluate the rule-based baseline (no model)")
    parser.add_argument("--errors", metavar="RUN", help="Write reports/errors_RUN.md from that run's predictions")
    args = parser.parse_args()

    if args.errors:
        print(error_analysis(args.errors))
        return 0

    if args.gate:
        failures = gate(args.gate, args.gate_config)
        if failures:
            print("Gate failed:\n  " + "\n  ".join(failures))
            print("Retrain: add or fix data for the weak fields (see reports/predictions_*), or train longer.")
            return 1
        print("Gate passed.")
        return 0
    if args.compare:
        print(compare())
        return 0
    if args.rules:
        from .baseline import RulePredictor

        predictor: Predictor = RulePredictor()
    elif args.api:
        from dotenv import load_dotenv

        load_dotenv()
        predictor = APIPredictor(args.api, args.api_model, args.shots)
    elif args.model:
        predictor = MLXPredictor(args.model, args.adapter)
    else:
        parser.error("give --rules, --model, --api, --compare, --errors or --gate")
    name = args.name or ("rules" if args.rules else "finetuned" if args.adapter else "base")
    result = run(predictor, name, args.sets.split(","), args.limit)
    for set_name, m in result["sets"].items():
        print(f"{name} on {set_name} ({m['n']}): valid JSON {m['json_valid']:.0%}, field accuracy {m['field_accuracy']:.1%}, exact match {m['exact_match']:.0%}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
