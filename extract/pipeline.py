"""The whole pipeline in one command, without make: data -> baseline -> train -> evaluate -> gate.

    python -m extract.pipeline            # everything (training needs Apple silicon and mlx-lm)
    python -m extract.pipeline data rules # only some steps
    python -m extract.pipeline --list

Steps that need MLX are skipped with a message on other machines, so the data, the rule-based
baseline and the reports still run anywhere.
"""
from __future__ import annotations

import argparse
import platform
import subprocess
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
CONFIG = yaml.safe_load((ROOT / "configs" / "lora.yaml").read_text())
MODEL, ADAPTER = CONFIG["model"], CONFIG["adapter_path"]
PY = sys.executable

STEPS: dict[str, tuple[str, list[list[str]], bool]] = {
    # name: (what it does, commands, needs MLX)
    "data": ("generate, clean, dedupe and split the datasets", [[PY, "-m", "extract.prepare"]], False),
    "rules": ("evaluate the rule-based baseline", [[PY, "-m", "extract.evaluate", "--rules"], [PY, "-m", "extract.evaluate", "--errors", "rules"]], False),
    "base": ("evaluate the base model with the same prompt", [[PY, "-m", "extract.evaluate", "--model", MODEL, "--name", "base"]], True),
    "train": ("LoRA fine-tuning", [[PY, "-m", "mlx_lm", "lora", "--config", "configs/lora.yaml"]], True),
    "finetuned": ("evaluate the fine-tuned model", [[PY, "-m", "extract.evaluate", "--model", MODEL, "--adapter", ADAPTER, "--name", "finetuned"],
                                                    [PY, "-m", "extract.evaluate", "--errors", "finetuned"]], True),
    "compare": ("write reports/results.md", [[PY, "-m", "extract.evaluate", "--compare"]], False),
    "gate": ("check the release thresholds", [[PY, "-m", "extract.evaluate", "--gate", "reports/eval_finetuned.json"]], False),
    "release": ("test rules and adapter on the fresh texts and check configs/release.yaml", [
        [PY, "-m", "extract.evaluate", "--rules", "--sets", "fresh", "--name", "rules_fresh"],
        [PY, "-m", "extract.evaluate", "--model", MODEL, "--adapter", ADAPTER, "--sets", "fresh", "--name", "finetuned_fresh"],
        [PY, "-m", "extract.evaluate", "--gate", "reports/eval_finetuned_fresh.json", "--gate-config", "configs/release.yaml"],
    ], True),
}
DEFAULT_STEPS = [name for name in STEPS if name != "release"]  # the release test is a deliberate, separate step


def mlx_available() -> bool:
    if platform.system() != "Darwin" or platform.machine() != "arm64":
        return False
    try:
        import mlx_lm  # noqa: F401
    except ImportError:
        return False
    return True


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("steps", nargs="*", default=DEFAULT_STEPS, help=f"any of: {', '.join(STEPS)}")
    parser.add_argument("--list", action="store_true")
    args = parser.parse_args()
    if args.list:
        for name, (what, _, mlx) in STEPS.items():
            print(f"{name:10s} {what}{' (Apple silicon)' if mlx else ''}")
        return 0
    unknown = [s for s in args.steps if s not in STEPS]
    if unknown:
        parser.error(f"unknown steps: {', '.join(unknown)}")
    has_mlx = mlx_available()
    for name in args.steps:
        what, commands, needs_mlx = STEPS[name]
        if needs_mlx and not has_mlx:
            print(f"skip {name}: needs Apple silicon with mlx-lm installed", file=sys.stderr)
            continue
        if name == "gate" and not (ROOT / "reports" / "eval_finetuned.json").exists():
            print("skip gate: no fine-tuned model evaluated yet", file=sys.stderr)
            continue
        print(f"== {name}: {what}", file=sys.stderr)
        for command in commands:
            if subprocess.run(command, cwd=ROOT).returncode != 0:
                print(f"step {name} failed", file=sys.stderr)
                return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
