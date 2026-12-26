"""Fuse the adapter into the base model, write a model card and upload to the Hugging Face Hub.

    hf auth login                       # once, with a token that can write
    python -m extract.publish --repo <your-username>/esg-extractor-qwen2.5-0.5b

Refuses to publish a run that fails the gate in configs/gate.yaml.
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

from .evaluate import REPORTS, gate
from .prompts import SYSTEM
from .schema import FIELDS

ROOT = Path(__file__).resolve().parents[1]

CARD = """---
license: apache-2.0
base_model: {base}
language: [en, nl]
library_name: mlx
tags: [mlx, lora, information-extraction, esg, vsme, sustainability-reporting]
---

# {repo_name}

{base} fine-tuned with LoRA (MLX, on a Mac) to extract sustainability datapoints for an EU Voluntary Standard (VSME) report from free text in English or Dutch: emails, notes, invoice summaries. It returns one JSON object.

| Key | Unit | Meaning |
|---|---|---|
{fields}

## Results

{results}

*Handwritten*: realistic examples written one by one, not generated from the training templates, and never used in training. *Synthetic*: generated examples in phrasings held out from training.

## Use

```python
from mlx_lm import load, generate

model, tokenizer = load("{repo}")
messages = [{{"role": "system", "content": SYSTEM}}, {{"role": "user", "content": "Over 2025: 412,5 MWh stroom en 18.420 m3 gas."}}]
prompt = tokenizer.apply_chat_template(messages, add_generation_prompt=True, tokenize=False)
print(generate(model, tokenizer, prompt=prompt, max_tokens=220))
```

`SYSTEM` is the prompt used in training:

> {system}

## Training

Synthetic examples with known answers plus curated, individually written ones; cleaned, validated and deduplicated. LoRA settings in the source repository: {source}.

## Limits

Trained on SME-style texts with these eleven fields and common units. Check extracted values before reporting them; the model can misread unusual formats or sum fields wrongly.
"""


def main() -> int:
    parser = argparse.ArgumentParser(description="Fuse and publish the fine-tuned model")
    parser.add_argument("--repo", required=True, help="e.g. your-username/esg-extractor-qwen2.5-0.5b")
    parser.add_argument("--base", default="Qwen/Qwen2.5-0.5B-Instruct")
    parser.add_argument("--adapter", default="adapters/qwen2.5-0.5b-esg")
    parser.add_argument("--result", type=Path, default=REPORTS / "eval_finetuned.json")
    parser.add_argument("--source", default="https://github.com/tjebbel/esg-extraction-finetune")
    parser.add_argument("--private", action="store_true")
    args = parser.parse_args()

    failures = gate(args.result)
    if failures:
        print("Not publishing, the gate fails:\n  " + "\n  ".join(failures))
        return 1
    fused = ROOT / "fused" / args.repo.split("/")[-1]
    subprocess.run(
        [sys.executable, "-m", "mlx_lm", "fuse", "--model", args.base, "--adapter-path", args.adapter, "--save-path", str(fused)],
        check=True,
    )
    results = (REPORTS / "results.md").read_text().split("\n", 2)[-1] if (REPORTS / "results.md").exists() else json.dumps(json.loads(args.result.read_text())["sets"], indent=2)
    fields = "\n".join(f"| `{key}` | {unit} | {meaning} |" for key, unit, meaning in FIELDS)
    card = CARD.format(base=args.base, repo=args.repo, repo_name=args.repo.split("/")[-1], fields=fields, results=results, system=SYSTEM, source=args.source)
    (fused / "README.md").write_text(card)

    from huggingface_hub import HfApi

    api = HfApi()
    api.create_repo(args.repo, repo_type="model", private=args.private, exist_ok=True)
    api.upload_folder(folder_path=str(fused), repo_id=args.repo, repo_type="model", commit_message="Fused LoRA model and model card")
    print(f"Published: https://huggingface.co/{args.repo}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
