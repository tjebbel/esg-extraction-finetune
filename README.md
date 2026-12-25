# ESG Extraction Fine-Tune

**Fine-tune a small open-source LLM on a Mac to turn messy English and Dutch SME texts (emails, notes, invoice summaries) into the structured datapoints of an EU Voluntary Standard (VSME) sustainability report.**

![tests](https://github.com/tjebbel/esg-extraction-finetune/actions/workflows/ci.yml/badge.svg)

> *"Hoi! Kort: 2025 → stroom 1.024 MWh, waarvan zon 310 MWh. Gas 77.400 m³. Benzine 2.050 l, diesel 14.320 l. 76 collega's, 69,8 fte. Afval 51.300 kg, water 6.870 m³. De energierekening was € 312.450."*
>
> ```json
> {"reporting_year": 2025, "electricity_kwh": 1024000, "renewable_electricity_kwh": 310000, "natural_gas_m3": 77400,
>  "diesel_litres": 14320, "petrol_litres": 2050, "district_heat_gj": null, "employees_headcount": 76,
>  "employees_fte": 69.8, "waste_tonnes": 51.3, "water_m3": 6870}
> ```

This looks simple until you count what can go wrong: Dutch `1.024` means one thousand and twenty-four, MWh must become kWh and kg must become tonnes, the energy bill and last year's figures are traps, and the answer has to be valid JSON every time.

The question this project answers is a business one: **is fine-tuning a small model worth it here, compared with an afternoon of regular expressions or a prompt to a bigger model?** So every model is compared with a rule-based baseline that is already measured, and the release gate requires beating it.

## Pipeline

```mermaid
flowchart TD
    T["Training data<br/>synthetic + curated examples"] --> P["Data preparation<br/>clean, dedupe, format"]
    P --> B["Base model<br/>Qwen2.5-0.5B-Instruct"]
    P --> M["Training method<br/>LoRA SFT, prompt masked"]
    P --> C["Compute and infra<br/>MLX on Apple silicon"]
    B --> F["Fine-tuning run"]
    M --> F
    C --> F
    F --> E["Evaluate and deploy<br/>gate, then Hugging Face Hub"]
    E -. "retrain if eval fails" .-> P
```

| Step | Where it lives | What it does |
|---|---|---|
| Training data | [`extract/generate.py`](extract/generate.py), [`data/curated/`](data/curated) | Draws true values first, then writes them as an email, a note, a paragraph or a table, in English or Dutch, with varied units, number formats and distractors. Plus 12 hand-written training examples |
| Data preparation | [`extract/prepare.py`](extract/prepare.py) | Validates every example (all keys, year present in the text, FTE not above headcount...), removes duplicates within and across splits, converts to chat format |
| Base model, method, compute | [`configs/lora.yaml`](configs/lora.yaml), [`extract/sweep.py`](extract/sweep.py) | LoRA rank 16 on every weight matrix (attention and MLP) in all 24 blocks of Qwen2.5-0.5B-Instruct, loss on the answer only, trained with `mlx-lm` on the Mac's GPU; the learning rate is picked by a short sweep on validation loss |
| Baselines | [`extract/baseline.py`](extract/baseline.py), [`extract/evaluate.py`](extract/evaluate.py) | Regular expressions with keyword proximity (no model); the base model with the same prompt; any hosted or local model through `--api` |
| Evaluate | [`extract/evaluate.py`](extract/evaluate.py), [`extract/metrics.py`](extract/metrics.py) | Valid JSON, field accuracy, exact match, invented and missed values, per field, and an error report per run (missed, invented, wrong value, off by a factor 1,000) |
| Gate and deploy | [`configs/gate.yaml`](configs/gate.yaml), [`extract/publish.py`](extract/publish.py) | A release must clear minimum scores and beat the rules baseline on the hand-written set; then the adapter is fused into the model and uploaded with a model card |

### Two test sets, to keep the scores honest

* **Synthetic, held-out phrasings (300).** Every list of phrasings in the generator keeps its last two for the test set only, so the model is tested on sentences it never saw in training, not on memorised templates.
* **Hand-written (24).** Realistic texts I wrote myself, never used in training: Dutch and English emails, notes and tables, last year's figures in parentheses, `1,8 miljoen kWh`, waste split into hazardous and non-hazardous that has to be added up, and a meeting invitation with no datapoints at all.

### Design choices

* **Values first, text second.** The generator samples the answer and then writes the text, so every label is right by construction. `prepare.py` still checks each example, because generators have bugs too.
* **The prompt is identical for every model.** Training, evaluation and inference import the same system prompt, so the base model gets a fair chance and the gain is the fine-tuning.
* **Answer-only loss.** `mask_prompt: true` trains on the JSON, not on repeating the instructions.
* **LoRA settings from the research, the learning rate from data.** Thinking Machines' "LoRA Without Regret" found that LoRA matches full fine-tuning when it is applied to all weight matrices, MLP layers included, with a learning rate about ten times higher and modest batch sizes. The config follows that; `python -m extract.sweep` then compares four learning rates on validation loss instead of trusting a default.
* **A baseline that is hard to beat.** The rules handle both number formats, unit conversions, waste totals and other-year sentences. They were written while looking at synthetic examples only; the hand-written set was never used to tune them.
* **Local and free.** MLX trains a 0.5B model on a Mac in minutes; the same data works with TRL and PEFT on an NVIDIA GPU.

## Run it

On a Mac with Apple silicon and Python 3.11 or newer:

```bash
git clone https://github.com/tjebbel/esg-extraction-finetune.git
cd esg-extraction-finetune
python3 -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"

python -m extract.pipeline data rules   # build the datasets and score the rules baseline (any OS)
python -m extract.sweep                  # optional: pick the learning rate (about 4 x 300 steps)
python -m extract.pipeline               # everything: data, baselines, training, evaluation, gate
```

The pipeline downloads the base model (about 1 GB) once, evaluates it, fine-tunes it (1,200 steps) and evaluates the adapter; steps that need MLX are skipped with a message on other machines. Results land in `reports/`: a JSON file per run, every prediction, an error report per run, and `reports/results.md` with the comparison table. The `Makefile` has the same steps (`make all`).

Try the model:

```bash
python -m extract.infer "In 2025 verbruikten we 412,5 MWh stroom en 18.420 m3 gas, met 32 medewerkers."
```

Compare with stronger prompted models on the same prompt. In a 2026 study at Atos, a well-prompted frontier model scored 30.5 of 34 against 30.8 for the best fine-tuned small model, so this comparison is the one that decides whether fine-tuning pays off:

```bash
ollama pull qwen2.5:7b && python -m extract.evaluate --api ollama --name qwen7b-prompted   # free, local
pip install -e ".[api]" && python -m extract.evaluate --api anthropic --name claude          # API key in .env
python -m extract.evaluate --compare
```

Publish to the Hugging Face Hub once the gate passes:

```bash
hf auth login
python -m extract.publish --repo <your-username>/esg-extractor-qwen2.5-0.5b
```

## Results

Measured so far, on both test sets ([`reports/results.md`](reports/results.md)):

| Run | Test set | Valid JSON | Field accuracy | Exact match | Missed | Time per example |
|---|---|---|---|---|---|---|
| Rules (regex, no model) | synthetic (300) | 100% | 96.0% | 68% | 9.8% | < 1 ms |
| Rules (regex, no model) | hand-written (24) | 100% | 91.3% | 50% | 23.7% | < 1 ms |

Rules get most single fields right but half of the hand-written texts wrong somewhere: they mostly miss values written in ways they did not anticipate, such as FTE counts, renewable shares described in words, and headcounts without a keyword nearby ([`reports/errors_rules.md`](reports/errors_rules.md)). That sets the bar: on the hand-written set the fine-tune has to reach at least 60% exact match and 93.3% field accuracy to pass the gate. CI rebuilds the data and checks that these baseline numbers reproduce.

The base-model and fine-tuned rows follow from `python -m extract.pipeline` on Apple silicon, and the prompted-model rows from `--api`.

## The data

| Split | Examples | Made of |
|---|---|---|
| train | 2,440 | 2,392 synthetic + 12 curated examples, each 4 times |
| valid | 200 | synthetic, training phrasings |
| test (synthetic) | 300 | synthetic, held-out phrasings only |
| test (hand-written) | 24 | written by hand, never trained on |

Eleven fields: reporting year, electricity and renewable electricity (kWh), natural gas (m3), diesel and petrol (litres), district heat (GJ), headcount, FTE, total waste (tonnes) and water (m3), the energy, workforce, waste and water datapoints of the Voluntary Standard's Basic Module that small companies most often have to dig out of bills and emails.

## Tests

```bash
pytest
```

29 tests cover number formatting per language, held-out phrasings never leaking into training, unit conversions in the labels, dataset validation and deduplication, the metrics, the rules baseline, the error report, the sweep helpers, the research-based LoRA settings, the pipeline runner, and the evaluate, compare and gate steps with a stand-in model. They run on Linux too; only training and inference need Apple silicon.

## Trade-offs and what I would change

* **Synthetic training data.** It costs nothing, has perfect labels and can be regenerated, but it is cleaner than real email. That is why the release gate also uses 24 hand-written texts, and why that set should grow first.
* **A 0.5B model.** It trains on a Mac without a GPU server and runs almost anywhere. A 1.5B or 3B model would probably score higher; the pipeline makes that a one-line change, and the gate would show whether the extra size pays.
* **A rules baseline as the bar.** Regular expressions already reach 91% field accuracy on the hand-written set, so the fine-tune has to earn its place. The pipeline can score a prompted large model next to it for the same reason.
* **Exact match as the headline metric.** It is strict, since one wrong field fails the whole text, and it matches how the output is used: a report cannot be half right.
* **What I would change first:** collect a few hundred real, anonymised SME texts, because every number here is limited by how realistic the test set is.

## Limits

* Synthetic text is cleaner than real email. The hand-written set is the better guide to real use, and it is small.
* Eleven fields, the most common units, English and Dutch.
* A fine-tuned 0.5B model still makes mistakes: extracted values should be checked before they go into a report. The [VSME Report Copilot](https://github.com/tjebbel/vsme-report-copilot) is where they would be checked.

## Sources

* [Thinking Machines: LoRA Without Regret](https://thinkingmachines.ai/blog/lora/) and the [Hugging Face TRL reproduction](https://huggingface.co/docs/trl/main/en/lora_without_regret)
* [How Small Can You Go? LoRA Fine-Tuning 270M-8B Models for Merchant Information Extraction (Mastercard, 2026)](https://arxiv.org/abs/2606.08051)
* [Red Hat: How Atos approached structured outputs with fine-tuned small models (2026)](https://developers.redhat.com/articles/2026/10/27/smaller-model-sharper-insights-how-atos-approached-structured-outputs)

## License

MIT for the code and data. The base model, Qwen2.5-0.5B-Instruct, is licensed under Apache 2.0.
