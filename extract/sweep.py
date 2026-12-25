"""Pick the LoRA learning rate on validation loss instead of guessing it.

The best LoRA learning rate depends on the model, the rank parametrisation and the data, and small
models are sensitive to it. This runs a short training for each candidate (same data, seed and
steps), reads the validation loss mlx-lm reports, and writes reports/sweep.md.

    python -m extract.sweep                       # 1e-5, 2e-5, 5e-5, 1e-4 for 300 steps each
    python -m extract.sweep --rates 2e-5 5e-5 --iters 200
"""
from __future__ import annotations

import argparse
import re
import subprocess
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
CONFIG = ROOT / "configs" / "lora.yaml"
REPORTS = ROOT / "reports"
_ANSI = re.compile(r"\x1b\[[0-9;]*m")  # mlx-lm colours its output even when it is captured
# mlx-lm up to 0.2x prints "Iter 300: Val loss 1.234, ..."; newer versions print "   300    val 1.234    2.10s".
_VAL = re.compile(r"(?:Iter (\d+): Val loss ([0-9.]+))|(?:^\s*(\d+)\s+val\s+([0-9.]+))", re.MULTILINE)


def val_losses(log: str) -> list[tuple[int, float]]:
    """(step, validation loss) pairs from mlx_lm.lora output."""
    return [(int(a or c), float(b or d)) for a, b, c, d in _VAL.findall(_ANSI.sub("", log))]


def sweep_config(base: dict, rate: float, iters: int, folder: Path) -> dict:
    config = dict(base)
    config.update(
        learning_rate=rate,
        iters=iters,
        steps_per_eval=max(iters // 3, 1),
        save_every=iters,
        adapter_path=str(folder / f"lr_{rate:g}"),
    )
    return config


def run(rates: list[float], iters: int, base_config: Path = CONFIG) -> list[tuple[float, float | None]]:
    base = yaml.safe_load(base_config.read_text())
    folder = ROOT / "adapters" / "sweep"
    folder.mkdir(parents=True, exist_ok=True)
    results = []
    for rate in rates:
        config_path = folder / f"lr_{rate:g}.yaml"
        config_path.write_text(yaml.safe_dump(sweep_config(base, rate, iters, folder), sort_keys=False))
        print(f"learning rate {rate:g}: training {iters} steps", file=sys.stderr)
        proc = subprocess.run([sys.executable, "-m", "mlx_lm", "lora", "--config", str(config_path)], capture_output=True, text=True, cwd=ROOT)
        (folder / f"lr_{rate:g}.log").write_text(proc.stdout + proc.stderr)  # keep the full training log
        losses = val_losses(proc.stdout + proc.stderr)
        results.append((rate, losses[-1][1] if losses else None))
        if proc.returncode != 0:
            print(proc.stderr[-1500:], file=sys.stderr)
    return results


def report(results: list[tuple[float, float | None]], iters: int) -> str:
    finished = [(r, loss) for r, loss in results if loss is not None]
    best = min(finished, key=lambda pair: pair[1])[0] if finished else None
    lines = [f"# Learning-rate sweep ({iters} steps each)", "", "| Learning rate | Final validation loss |", "|---|---|"]
    lines += [f"| {r:g}{' (best)' if r == best else ''} | {'failed' if loss is None else f'{loss:.3f}'} |" for r, loss in results]
    if best is not None:
        lines += ["", f"Set `learning_rate: {best:g}` in configs/lora.yaml for the full run."]
    return "\n".join(lines) + "\n"


def main() -> int:
    parser = argparse.ArgumentParser(description="LoRA learning-rate sweep with mlx-lm")
    parser.add_argument("--rates", type=float, nargs="+", default=[1e-5, 2e-5, 5e-5, 1e-4])
    parser.add_argument("--iters", type=int, default=300)
    parser.add_argument("--from-logs", action="store_true", help="rebuild reports/sweep.md from adapters/sweep/lr_*.log")
    args = parser.parse_args()
    data = ROOT / str(yaml.safe_load(CONFIG.read_text()).get("data", "data/processed"))
    if not (data / "train.jsonl").exists():
        print(f"No training data in {data}. Run `python -m extract.pipeline data rules` first.", file=sys.stderr)
        return 2
    if args.from_logs:  # rebuild the report from the logs of an earlier sweep, without training
        folder = ROOT / "adapters" / "sweep"
        results = []
        for rate in args.rates:
            log = folder / f"lr_{rate:g}.log"
            losses = val_losses(log.read_text()) if log.exists() else []
            results.append((rate, losses[-1][1] if losses else None))
    else:
        results = run(args.rates, args.iters)
    text = report(results, args.iters)
    REPORTS.mkdir(exist_ok=True)
    (REPORTS / "sweep.md").write_text(text)
    print(text)
    return 0 if any(loss is not None for _, loss in results) else 1


if __name__ == "__main__":
    raise SystemExit(main())
