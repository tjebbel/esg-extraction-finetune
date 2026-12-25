# Evaluation results

| Run | Model | Test set | Valid JSON | Field accuracy | Exact match | Invented | Missed | s/example |
|---|---|---|---|---|---|---|---|---|
| base | Qwen/Qwen2.5-0.5B-Instruct | synthetic (300) | 96% | 74.1% | 12% | 5.8% | 49.8% | 2.41 |
| base | Qwen/Qwen2.5-0.5B-Instruct | handwritten (24) | 100% | 76.1% | 8% | 3.5% | 61.3% | 2.27 |
| finetuned | Qwen/Qwen2.5-0.5B-Instruct + qwen2.5-0.5b-esg | synthetic (300) | 100% | 97.1% | 77% | 1.0% | 5.3% | 3.35 |
| finetuned | Qwen/Qwen2.5-0.5B-Instruct + qwen2.5-0.5b-esg | handwritten (24) | 100% | 98.1% | 79% | 0.6% | 4.3% | 2.57 |
| rules | rules (regex, no model) | synthetic (300) | 100% | 96.0% | 68% | 0.2% | 9.8% | 0.00 |
| rules | rules (regex, no model) | handwritten (24) | 100% | 91.3% | 50% | 0.6% | 23.7% | 0.00 |
