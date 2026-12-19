# Fine-tuning pipeline: data -> train -> evaluate -> gate -> publish
MODEL   ?= Qwen/Qwen2.5-0.5B-Instruct
ADAPTER ?= adapters/qwen2.5-0.5b-esg

.PHONY: data train eval-base eval compare gate all smoke test

data:              ## generate, clean, dedupe and split the datasets
	python -m extract.prepare

train:             ## LoRA fine-tuning with MLX (Apple silicon)
	mlx_lm.lora --config configs/lora.yaml

eval-base:         ## the base model, same prompt, no fine-tuning
	python -m extract.evaluate --model $(MODEL) --name base

eval:              ## the fine-tuned model
	python -m extract.evaluate --model $(MODEL) --adapter $(ADAPTER) --name finetuned
	python -m extract.evaluate --compare

gate:              ## fail when the fine-tuned model is below configs/gate.yaml
	python -m extract.evaluate --gate reports/eval_finetuned.json

all: data eval-base train eval gate

smoke:             ## a 20-step training run to check the setup
	mlx_lm.lora --config configs/lora.yaml --iters 20 --steps-per-eval 20 --adapter-path adapters/smoke

test:
	pytest -q
