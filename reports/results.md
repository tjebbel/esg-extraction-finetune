# Evaluation results

| Run | Model | Test set | Valid JSON | Field accuracy | Exact match | 95% interval | Invented | Missed | s/example |
|---|---|---|---|---|---|---|---|---|---|
| base | Qwen/Qwen2.5-0.5B-Instruct | synthetic (300) | 96% | 74.1% | 12% | 9% to 16% | 5.8% | 49.8% | 2.41 |
| base | Qwen/Qwen2.5-0.5B-Instruct | handwritten (24) | 100% | 76.1% | 8% | 2% to 26% | 3.5% | 61.3% | 2.27 |
| prompted_3b_0shot | ollama:qwen2.5:3b | synthetic (300) | 89% | 82.0% | 46% | 41% to 52% | 6.3% | 19.1% | 13.76 |
| prompted_3b_0shot | ollama:qwen2.5:3b | handwritten (24) | 71% | 69.3% | 54% | 35% to 72% | 1.2% | 28.0% | 12.40 |
| prompted_3b_4shot | ollama:qwen2.5:3b, 4 examples | synthetic (300) | 100% | 93.4% | 54% | 49% to 60% | 2.4% | 13.1% | 8.97 |
| prompted_3b_4shot | ollama:qwen2.5:3b, 4 examples | handwritten (24) | 100% | 94.7% | 58% | 39% to 76% | 0.6% | 14.0% | 8.36 |
| prompted_7b_0shot | ollama:qwen2.5:7b | synthetic (300) | 92% | 90.2% | 76% | 71% to 80% | 0.3% | 8.5% | 32.45 |
| prompted_7b_0shot | ollama:qwen2.5:7b | handwritten (24) | 79% | 78.0% | 67% | 47% to 82% | 0.6% | 19.4% | 28.19 |
| prompted_7b_4shot | ollama:qwen2.5:7b, 4 examples | synthetic (300) | 98% | 95.7% | 78% | 73% to 82% | 0.6% | 6.5% | 28.93 |
| prompted_7b_4shot | ollama:qwen2.5:7b, 4 examples | handwritten (24) | 96% | 95.1% | 88% | 69% to 96% | 0.0% | 2.2% | 26.66 |
| rules | rules (regex, no model) | synthetic (300) | 100% | 96.0% | 68% | 63% to 73% | 0.2% | 9.8% | 0.00 |
| rules | rules (regex, no model) | handwritten (24) | 100% | 90.9% | 50% | 31% to 69% | 0.6% | 24.7% | 0.00 |
| run1 | Qwen/Qwen2.5-0.5B-Instruct + qwen2.5-0.5b-esg | synthetic (300) | 100% | 97.1% | 77% | 72% to 81% | 1.0% | 5.3% | 3.35 |
| run1 | Qwen/Qwen2.5-0.5B-Instruct + qwen2.5-0.5b-esg | handwritten (24) | 100% | 98.1% | 79% | 60% to 91% | 0.6% | 4.3% | 2.57 |
| run2 | Qwen/Qwen2.5-0.5B-Instruct + qwen2.5-0.5b-esg | synthetic (300) | 100% | 97.2% | 77% | 72% to 81% | 1.5% | 4.9% | 2.85 |
| run2 | Qwen/Qwen2.5-0.5B-Instruct + qwen2.5-0.5b-esg | handwritten (24) | 100% | 97.3% | 79% | 60% to 91% | 0.6% | 6.5% | 2.52 |
| run3 | Qwen/Qwen2.5-0.5B-Instruct + qwen2.5-0.5b-esg | synthetic (300) | 100% | 98.4% | 83% | 79% to 87% | 0.2% | 3.6% | 2.62 |
| run3 | Qwen/Qwen2.5-0.5B-Instruct + qwen2.5-0.5b-esg | handwritten (24) | 100% | 98.1% | 79% | 60% to 91% | 0.0% | 5.4% | 2.51 |
| step1000 | Qwen/Qwen2.5-0.5B-Instruct + step1000 | synthetic (300) | 100% | 97.5% | 78% | 73% to 82% | 0.0% | 5.9% | 2.60 |
| step1000 | Qwen/Qwen2.5-0.5B-Instruct + step1000 | handwritten (24) | 100% | 98.1% | 83% | 64% to 93% | 0.0% | 5.4% | 2.79 |
