# ESG Extraction Fine-Tune

**Fine-tune a small open-source LLM on a Mac to turn messy English and Dutch SME texts (emails, notes, invoice summaries) into the structured datapoints of an EU Voluntary Standard (VSME) sustainability report.**

![tests](https://github.com/tjebbel/esg-extraction-finetune/actions/workflows/ci.yml/badge.svg)

**[See what the rules, the base model and the fine-tuned model returned for the 24 individually written test emails](https://huggingface.co/spaces/Tjebbe/esg-extraction-finetune)** (recordings from the evaluation run; the page does not run a model).

> *"Hoi! Kort: 2025 → stroom 1.024 MWh, waarvan zon 310 MWh. Gas 77.400 m³. Benzine 2.050 l, diesel 14.320 l. 76 collega's, 69,8 fte. Afval 51.300 kg, water 6.870 m³. De energierekening was € 312.450."*
>
> ```json
> {"reporting_year": 2025, "electricity_kwh": 1024000, "renewable_electricity_kwh": 310000, "natural_gas_m3": 77400,
>  "diesel_litres": 14320, "petrol_litres": 2050, "district_heat_gj": null, "employees_headcount": 76,
>  "employees_fte": 69.8, "waste_tonnes": 51.3, "water_m3": 6870}
> ```

This looks simple until you count what can go wrong: Dutch `1.024` means one thousand and twenty-four, MWh must become kWh and kg must become tonnes, the energy bill and last year's figures are traps, and the answer has to be valid JSON every time.

The question this project answers is a business one: **is fine-tuning a small model worth it here, compared with an afternoon of regular expressions or a prompt to a bigger model?** So every model is compared with a rule-based baseline that is already measured, and the release gate requires beating it.

## In short

| Question | Answer so far |
|---|---|
| Is the fine-tune better than rules? | Yes: 83% of 300 synthetic texts fully right against 68%, and 19 of 24 individually written texts against 12 |
| Better than a prompt to a bigger model? | On the synthetic texts yes. On the 24 individually written ones a 7B model with four examples got 21 right, so [not shown](#is-a-bigger-model-with-only-instructions-just-as-good) |
| What does it buy, then? | Valid JSON every time, fewer wrong fields, and a model fourteen times smaller |
| Is it released? | No. It passed the gate, and still has to pass a release test on texts it has never seen |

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
| Training data | [`extract/generate.py`](extract/generate.py), [`data/curated/`](data/curated) | Draws true values first, then writes them as an email, a note, a paragraph or a table, in English or Dutch, with varied units, number formats and distractors. Plus 12 individually written training examples |
| Data preparation | [`extract/prepare.py`](extract/prepare.py) | Validates every example (all keys, year present in the text, FTE not above headcount...), removes duplicates within and across splits, converts to chat format |
| Base model, method, compute | [`configs/lora.yaml`](configs/lora.yaml), [`extract/sweep.py`](extract/sweep.py) | LoRA rank 16 on every weight matrix (attention and MLP) in all 24 blocks of Qwen2.5-0.5B-Instruct, loss on the answer only, trained with `mlx-lm` on the Mac's GPU; a short sweep compares learning rates on validation loss |
| Baselines | [`extract/baseline.py`](extract/baseline.py), [`extract/evaluate.py`](extract/evaluate.py) | Regular expressions with keyword proximity (no model); the base model with the same prompt; any hosted or local model through `--api` |
| Evaluate | [`extract/evaluate.py`](extract/evaluate.py), [`extract/metrics.py`](extract/metrics.py) | Valid JSON, field accuracy, exact match with a 95% interval, invented and missed values, per field, and an error report per run (missed, invented, wrong value, off by a factor 1,000) |
| Check in use | [`extract/check.py`](extract/check.py) | Points a person at extracted values that cannot be traced to the text, or that the rules read differently |
| Gate and deploy | [`configs/gate.yaml`](configs/gate.yaml), [`configs/release.yaml`](configs/release.yaml), [`extract/publish.py`](extract/publish.py) | A release must clear minimum scores and beat the rules baseline, on the development sets and once more on fresh texts; then the adapter is fused into the model and uploaded with a model card, to a private repository unless `--public` is given |

### Two test sets, to keep the scores honest

* **Synthetic, held-out phrasings (300).** Every list of phrasings in the generator keeps its last two for the test set only, so the model is tested on sentences it never saw in training, not on memorised templates.
* **Individually written (24).** Realistic texts written one by one, not generated from the training templates, and never used in training (files and reports call this set `handwritten`): Dutch and English emails, notes and tables, last year's figures in parentheses, `1,8 miljoen kWh`, waste split into hazardous and non-hazardous that has to be added up, and a meeting invitation with no datapoints at all.

### Design choices

* **Values first, text second.** The generator samples the answer and then writes the text, so every label is right by construction. `prepare.py` still checks each example, because generators have bugs too.
* **The prompt is identical for every model.** Training, evaluation and inference import the same system prompt, so the base model gets a fair chance and the gain is the fine-tuning.
* **Answer-only loss.** `mask_prompt: true` trains on the JSON, not on repeating the instructions.
* **LoRA settings from the research, the learning rate from data.** Thinking Machines' "LoRA Without Regret" found that LoRA matches full fine-tuning when it is applied to all weight matrices, MLP layers included, with a learning rate about ten times higher and modest batch sizes. The config follows that; `python -m extract.sweep` then compares four learning rates on validation loss instead of trusting a default.
* **A baseline that is hard to beat.** The rules handle both number formats, unit conversions, waste totals and other-year sentences. They were written while looking at synthetic examples only; the individually written set was never used to tune them.
* **Local and free.** MLX trains a 0.5B model on a Mac in about an hour; the same data works with TRL and PEFT on an NVIDIA GPU.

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

Publish to the Hugging Face Hub once both the gate and the release test pass. The script checks both and refuses otherwise:

```bash
hf auth login
python -m extract.publish --repo <your-username>/esg-extractor-qwen2.5-0.5b            # private; add --public to show it to everyone
```

## Results

### Is a bigger model with only instructions just as good?

Measured on 29 December 2026: the open models Qwen2.5 3B and 7B, six and fourteen times the size of the fine-tuned one, got the same prompt through Ollama, with no training. Once with the instructions alone and once with four worked examples from the training texts in front ([workflow](.github/workflows/local-model.yml), free, on GitHub's machines):

| Model | Synthetic (300): field accuracy | Exact match | Individually written (24): field accuracy | Exact match |
|---|---|---|---|---|
| Rules, no model | 96.0% | 68% | 90.9% | 50% |
| 3B, instructions only | 82.0% | 46% | 69.3% | 54% |
| 3B, four examples | 93.4% | 54% | 94.7% | 58% |
| 7B, instructions only | 90.2% | 76% | 78.0% | 67% |
| 7B, four examples | 95.7% | 78% | 95.1% | 88% |
| **Fine-tuned 0.5B (run 3)** | **98.4%** | **83%** | **98.1%** | 79% |

* **On the 300 synthetic texts the fine-tuned model is ahead of everything**, in exact match (83% against 78%, intervals 79 to 87 and 73 to 82) and more clearly in field accuracy.
* **On the 24 individually written texts the 7B model with examples got 21 right and the fine-tuned model 19.** The intervals (69% to 96% and 60% to 91%) overlap almost entirely, so this decides nothing, but it does not show the fine-tune winning on the texts that look most like real use. Its field accuracy is still higher there, 98.1% against 95.1%: when the fine-tuned model is wrong, it is wrong in fewer fields.
* **Four examples matter more than model size.** They lift the 3B model from 82% to 93% field accuracy, and they fix most of the invalid JSON: without examples the 7B model returned unusable output for 8% of the synthetic and 21% of the individually written texts. The fine-tuned model returned valid JSON every time.
* **The small model is far cheaper to run.** The 7B model took about 29 seconds per text on a GitHub CPU machine; the fine-tuned model takes 2.6 seconds on the iMac. The machines differ, so the ratio is rough, but a model fourteen times smaller stays much faster on any hardware.
* **So the honest conclusion is narrower than "fine-tuning wins":** for this task, a 7B model with a handful of examples comes close without any training, and fine-tuning buys reliability of the output format, fewer wrong fields and speed. A frontier model has not been measured.

### First run: better than the rules, not yet good enough

Measured on an Apple-silicon iMac, on both test sets. The fine-tuned rows are the first run, of 25 December 2026 ([`reports/eval_run1.json`](reports/eval_run1.json)); a [second run](#second-run-new-data-and-a-lower-learning-rate) scored about the same and a [third](#third-run-the-gate-passes) reached 83% exact match on the synthetic set:

| Run | Test set | Valid JSON | Field accuracy | Exact match | Invented | Missed | Seconds per example |
|---|---|---|---|---|---|---|---|
| Rules (regex, no model) | synthetic (300) | 100% | 96.0% | 68% | 0.2% | 9.8% | < 0.001 |
| Base model, same prompt | synthetic (300) | 96% | 74.1% | 12% | 5.8% | 49.8% | 2.4 |
| **Fine-tuned, first run** | synthetic (300) | 99.7% | **97.1%** | **77%** | 1.0% | 5.3% | 3.4 |
| Rules (regex, no model) | individually written (24) | 100% | 90.9% | 50% | 0.6% | 24.7% | < 0.001 |
| Base model, same prompt | individually written (24) | 100% | 76.1% | 8% | 3.5% | 61.3% | 2.3 |
| **Fine-tuned, first run** | individually written (24) | 100% | **98.1%** | **79%** | 0.6% | 4.3% | 2.6 |

What the numbers say:

* **Fine-tuning turned an unusable model into the best of the three.** The base model gets one text in ten fully right; after 1,200 LoRA steps it gets four in five, and it misses 4 to 5% of the values where it used to miss half.
* **It beats the rules where it matters, on text nobody wrote rules for.** On the individually written set exact match goes from 50% to 79% and field accuracy from 90.9% to 98.1%. With 24 texts that is 12 against 19 fully correct: a clear direction, not a precise estimate.
* **On synthetic text the gain over rules is small.** 97.1% against 96.0% field accuracy, at about 3 seconds per text instead of under a millisecond. If the input always looked like the synthetic data, the rules would be the better choice.
* **The release gate failed on this first run, and the adapter is not published.** The gate asks for 80% exact match on the synthetic set; this run reached 77%. Every other threshold passed, including beating the rules by the required margin. The threshold stayed where it was.
* **Where it still goes wrong:** waste totals (90% on synthetic) and district heat (93%), and a few fuel values assigned to the wrong fuel or with a digit doubled ([`reports/errors_run1.md`](reports/errors_run1.md)). It invents a value in 1.0% of the fields that should stay empty, against 0.2% for the rules.

Training took a little over an hour (about 3.3 seconds per step, 8.8 million trainable parameters, 1.8% of the model). Validation loss fell from 0.468 to 0.063 in the first 100 steps and to 0.001 by step 900, then rose to 0.005 at step 1,200. The table above is the last adapter, not the one with the lowest validation loss.

One more checkpoint was evaluated, step 1,000, chosen on validation loss and not on test results ([`reports/eval_step1000.json`](reports/eval_step1000.json)):

| Adapter | Test set | Field accuracy | Exact match | Invented | Missed |
|---|---|---|---|---|---|
| Step 1,200 (last) | synthetic (300) | 97.1% | 77% | 1.0% | 5.3% |
| Step 1,000 | synthetic (300) | 97.5% | 78% | < 0.1% | 5.9% |
| Step 1,200 (last) | individually written (24) | 98.1% | 79% | 0.6% | 4.3% |
| Step 1,000 | individually written (24) | 98.1% | 83% | 0.0% | 5.4% |

Slightly better, and the gate still fails: 78% exact match on the synthetic set against the 80% required. The differences between the two checkpoints are a handful of texts and within noise. The search ended there: trying checkpoints until one passes would be tuning on the test set. Closing the gap needs better data for the weak fields (waste totals, district heat) or a larger model.

The learning rate of that run was the config's starting value, 2e-5. A sweep of four rates, 300 steps each, ran afterwards ([`reports/sweep.md`](reports/sweep.md)):

| Learning rate | Validation loss after 300 steps |
|---|---|
| 1e-5 | 0.002 |
| 2e-5 (used) | 0.012 |
| 5e-5 | 0.015 |
| 1e-4 | 0.038 |

The lowest rate learns fastest here, the opposite of what the LoRA literature suggests; the adapter scale of 20 already makes each update large. The full run at 2e-5 did reach 0.001, but only by step 900, so 1e-5 would probably get there sooner and may end lower. The results above are for 2e-5; the second run below uses 1e-5. Two earlier sweep attempts produced no numbers because the script could not read mlx-lm's output; it now keeps every run's log and can rebuild the report from them (`python -m extract.sweep --from-logs`).

### Second run: new data and a lower learning rate

The first run was weakest on waste totals and district heat, so the generator got more phrasings for both, and the learning rate went from 2e-5 to 1e-5. The test sets did not change. Run on 26 December 2026 ([`reports/results.md`](reports/results.md), [`reports/errors_run2.md`](reports/errors_run2.md)):

| Run | Test set | Field accuracy | Exact match | Invented | Missed |
|---|---|---|---|---|---|
| First | synthetic (300) | 97.1% | 77% (231) | 1.0% | 5.3% |
| Second | synthetic (300) | 97.2% | 77% (230) | 1.5% | 4.9% |
| First | individually written (24) | 98.1% | 79% (19) | 0.6% | 4.3% |
| Second | individually written (24) | 97.3% | 79% (19) | 0.6% | 6.5% |

**No improvement, and the gate failed again:** 77% exact match on the synthetic set against the 80% required. The adapter is not published. The errors moved instead of shrinking. Accuracy per field on the synthetic set:

| Field | First | Second |
|---|---|---|
| Waste | 90.0% | 95.3% |
| District heat | 93.3% | 91.3% |
| Renewable electricity | 98.3% | 94.3% |
| Full-time equivalents | 98.7% | 94.3% |
| Natural gas | 95.3% | 99.0% |

* The new data was meant to help waste and district heat. Waste improved; district heat did not. All 26 district-heat errors on the synthetic set are now values invented where no heat was mentioned, 19 of them the natural-gas figure from the same text and seven the renewable-electricity figure. The first run already mostly invented heat (18 times across both sets, now 27), and the new data doubled how often training texts mention it, from 15% to 30%. That was probably the wrong direction: the model needs more texts about gas heating and solar power without district heat, not more district heat.
* Data and learning rate changed together, so the run cannot say which of the two caused what.
* Validation loss fell faster (0.010 at step 100, against 0.063 in the first run) and ended at 0.001. It barely separates good adapters from mediocre ones, because the validation texts share the training phrasings and the test texts do not.

### Third run: the gate passes

For the third run, district heat went back to 15% of the training texts, on-site renewable power went from 35% to 50% of the texts with electricity, and gas heating and solar power got new phrasings. The waste data, the learning rate and both test sets stayed the same. Run on 26 December 2026 ([`reports/eval_run3.json`](reports/eval_run3.json), [`reports/errors_run3.md`](reports/errors_run3.md)):

| Run | Test set | Field accuracy | Exact match | Invented | Missed |
|---|---|---|---|---|---|
| First | synthetic (300) | 97.1% | 77% (231) | 1.0% | 5.3% |
| Second | synthetic (300) | 97.2% | 77% (230) | 1.5% | 4.9% |
| **Third** | synthetic (300) | **98.4%** | **83% (250)** | 0.2% | 3.6% |
| First | individually written (24) | 98.1% | 79% (19) | 0.6% | 4.3% |
| Second | individually written (24) | 97.3% | 79% (19) | 0.6% | 6.5% |
| **Third** | individually written (24) | 98.1% | 79% (19) | 0.0% | 5.4% |

* **The diagnosis held up.** Invented district heat on the synthetic set fell from 26 cases to one. District heat went from 91.3% to 99.3% correct and renewable electricity from 94.3% to 100%.
* **All thresholds are met, but not by much.** With 300 texts, the 95% interval around 83% runs from about 79% to 87%, so the true score could still lie just under 80%.
* **No gain on the individually written texts.** They stay at 19 of 24. The improvement is shown on synthetic text only.
* **The changes came from reading errors on the test sets**, so those sets now also steer development and the score is probably somewhat flattering. The held-out phrasings themselves never appear in training. The adapter is therefore not published yet: that needs a fresh set of real or individually written texts that played no part in these choices. The minimums for that test are already fixed in [`configs/release.yaml`](configs/release.yaml), before anyone has seen a score on it; `python -m extract.pipeline release` runs it once the texts are in place.
* **What is still weak:** full-time equivalents and waste (both 94.7%), petrol (97.0%) and natural gas (97.3%).

### Which answers should a person check?

"83% of the texts fully right" is of little use if nobody knows which 17% are wrong. [`extract/check.py`](extract/check.py) looks at every answer once more, without a model: is each value a number from the text after unit conversion, does the text have a word for the field, is one figure used for two fields, and do the rules read something else? Measured on the saved answers of the third run ([`reports/`](reports), `python -m extract.check reports/predictions_run3_*.jsonl`):

| Test set | Wrong fields | of which flagged | Right but flagged | Texts with a mistake | Texts to look at | Mistakes nobody is pointed to |
|---|---|---|---|---|---|---|
| synthetic (300) | 52 | 35 | 16 | 50 | 42 | 16 |
| individually written (24) | 5 | 5 | 8 | 5 | 12 | 0 |

* **Checking 42 of 300 texts covers 34 of the 50 with a mistake.** Of the 258 texts without a flag, 242 are fully right: 94%, against 83% without the check.
* **What it cannot see:** most of the other mistakes are values the model skipped and the rules missed too.
* **The same caveat applies:** both sets were used during development, and one word was added to the check after a false alarm on them. `python -m extract.infer` prints the flags with every answer.

### Reading the scores

* Every exact-match score in [`reports/results.md`](reports/results.md) now has a 95% Wilson interval. On 24 texts it is wide: 79% means somewhere between 60% and 91%.
* Until 29 December, a year or headcount within 0.5% counted as right, so 2024 passed for 2025. Both now have to match exactly. Rescoring the saved answers changed one number: the rules baseline on the individually written set went from 91.3% to 90.9% field accuracy. The answers of the first two fine-tuning runs were not kept, so those rows could not be rescored.

The rules were written while looking at synthetic examples only ([`reports/errors_rules.md`](reports/errors_rules.md) shows what they miss). CI rebuilds the data and checks that the baseline numbers reproduce. The prompted-model rows come from `--api ollama`, with `--shots 4` for the rows with examples.

## The data

| Split | Examples | Made of |
|---|---|---|
| train | 2,440 | 2,392 synthetic + 12 curated examples, each 4 times |
| valid | 200 | synthetic, training phrasings |
| test (synthetic) | 300 | synthetic, held-out phrasings only |
| test (individually written) | 24 | not generated from the templates, never trained on |

Eleven fields: reporting year, electricity and renewable electricity (kWh), natural gas (m3), diesel and petrol (litres), district heat (GJ), headcount, FTE, total waste (tonnes) and water (m3), the energy, workforce, waste and water datapoints of the Voluntary Standard's Basic Module that small companies most often have to dig out of bills and emails.

## Tests

```bash
pytest
```

52 tests cover number formatting per language, held-out phrasings never leaking into training, unit conversions in the labels, dataset validation and deduplication, the metrics, the rules baseline, the error report, the sweep helpers, the research-based LoRA settings, the pipeline runner, the check on extracted values, and the evaluate, compare, gate and publish steps with a stand-in model. One test rescores the saved answers of the third run and compares the result with the published numbers. They run on Linux too; only training and inference need Apple silicon.

## Trade-offs and what to change next

* **Synthetic training data.** It costs nothing, has perfect labels and can be regenerated, but it is cleaner than real email. That is why the release gate also uses 24 individually written texts, and why that set should grow first.
* **A 0.5B model.** It trains on a Mac without a GPU server and runs almost anywhere. A larger model would probably score higher, but perhaps not by much: in a comparable study on merchant data, a 0.8B model reached 94.75% F1 against 96.75% for an 8B model with the same recipe ([Huang et al. 2026](https://arxiv.org/abs/2606.08051), preprint). The pipeline makes the size a one-line change, and the gate would show whether it pays.
* **LoRA instead of full fine-tuning.** Across 310 fine-tunes, LoRA models beat their base models by 34 points on average ([Zhao et al. 2024](https://arxiv.org/abs/2405.00732), abstract). On programming and mathematics, though, LoRA at standard ranks clearly trailed full fine-tuning ([Biderman et al. 2024](https://arxiv.org/abs/2405.09673), abstract). So a higher rank is worth testing before a larger model.
* **A rules baseline as the bar.** Regular expressions already reach 91% field accuracy on the individually written set, so the fine-tune has to earn its place. Prompted 3B and 7B models are scored next to it for the same reason.
* **Exact match as the headline metric.** It is strict, since one wrong field fails the whole text, and it matches how the output is used: a report cannot be half right.
* **First in line:** collect a few hundred real, anonymised SME texts, because every number here is limited by how realistic the test set is.

## Limits

* Synthetic text is cleaner than real email. The individually written set is the better guide to real use, and it is small.
* Eleven fields, the most common units, English and Dutch.
* A fine-tuned 0.5B model still makes mistakes, and the check does not find all of them: extracted values should be looked at before they go into a report. The [VSME Report Copilot](https://github.com/tjebbel/vsme-report-copilot) is where they would be checked.

## Sources

* [Thinking Machines: LoRA Without Regret](https://thinkingmachines.ai/blog/lora/) and the [Hugging Face TRL reproduction](https://huggingface.co/docs/trl/main/en/lora_without_regret)
* [How Small Can You Go? LoRA Fine-Tuning 270M-8B Models for Merchant Information Extraction (Mastercard, 2026)](https://arxiv.org/abs/2606.08051)
* [Red Hat: How Atos approached structured outputs with fine-tuned small models (2026)](https://developers.redhat.com/articles/2026/10/27/smaller-model-sharper-insights-how-atos-approached-structured-outputs)

## License

MIT for the code and data. The base model, Qwen2.5-0.5B-Instruct, is licensed under Apache 2.0.
