---
license: mit
base_model: Qwen/Qwen2.5-0.5B-Instruct
library_name: peft
pipeline_tag: text-generation
language:
  - en
  - es
tags:
  - juniperus
  - oni
  - router
  - agentic
  - tool-use
  - lora
  - gguf
  - qwen2.5
datasets:
  - Davoassassin27/juniperus-router-dataset
pretty_name: Juniperus Router v1
---

# Juniperus Router v1

Juniperus is the optional local router for [Oni](https://github.com/Davoassassin27/oni),
a local-first agentic development environment. It turns a natural-language
request plus a small project/task context into **one validated JSON decision**:
intent, project, task, agent, worktree strategy, loop status and success
criterion.

This repository ships the **v1 LoRA adapter**, the **Q4_K_M GGUF**, the contract,
the reference rules backend and the evaluation reports. The decision is a
preview: Oni never executes it; a human confirms merges and destructive actions.

## Artifacts

| Artifact | File | Size | Use |
|---|---|---|---|
| LoRA adapter | `adapter_model.safetensors` | 33.6 MiB | Transformers + PEFT |
| GGUF Q4_K_M | `juniperus-v1.Q4_K_M.gguf` | 379.4 MiB | llama.cpp, Ollama, Oni sidecar |
| Export manifest | `juniperus-v1.Q4_K_M.manifest.json` | 580 B | SHA-256 and provenance |
| Training metadata | `training_meta.json` | 1.2 KB | Config, loss history, timings |
| Contract | `schema/intent_schema.py` | — | Pydantic + JSON Schema |
| Eval report | `eval/report.md`, `eval/report.json` | — | Full test-set metrics |

GGUF SHA-256:
`b55a81f7e8ecd74f92f8cfbb6b53880818a9c6491f4aa765dd2ed4a18a0c81c9`.

## Contract in one object

```json
{
  "intent": "merge_worktree",
  "agent_target": "auto",
  "model_override": null,
  "worktree_strategy": "isolated_branch",
  "branch_name": null,
  "project_ref": "landing",
  "task_ref": "3f2a1b9c",
  "task_prompt": null,
  "loop_status": "completed",
  "max_iterations": 1,
  "success_criterion": null,
  "reasoning": "Se pidió integrar una tarea."
}
```

Intents: `spawn_agent`, `query_status`, `merge_worktree`, `retry_task`,
`cancel_task`, `discard_task`, `list_projects`, `help`, `unknown`.

## Quick start

### llama.cpp / Ollama

```bash
# llama.cpp
llama-server -m juniperus-v1.Q4_K_M.gguf \
  --host 127.0.0.1 --port 7768 -c 2048 --jinja
```

Download the GGUF:

```bash
huggingface-cli download Davoassassin27/juniperus-router \
  juniperus-v1.Q4_K_M.gguf --local-dir models
```

The model expects the system prompt in `schema/intent_schema.py` and a user
message with a `CONTEXT` block followed by `PEDIDO:`.

### Oni sidecar

```bash
git clone https://github.com/Davoassassin27/oni
cd oni/juniperus
uv sync --extra llm
uv run juniperus serve \
  --backend llama \
  --model-path /path/to/juniperus-v1.Q4_K_M.gguf \
  --port 7767
```

Then run Oni with `ONI_JUNIPERUS_URL=http://127.0.0.1:7767`. If the sidecar is
offline, Oni uses its deterministic fallback.

### Transformers + PEFT

```python
from peft import PeftModel
from transformers import AutoModelForCausalLM

base = AutoModelForCausalLM.from_pretrained("Qwen/Qwen2.5-0.5B-Instruct")
model = PeftModel.from_pretrained(base, "Davoassassin27/juniperus-router")
```

Apply the chat template from `chat_template.jinja` and use the contract system
prompt. Do not treat the output as executable without validation.

## Training

- Base model: **Qwen/Qwen2.5-0.5B-Instruct** (Apache-2.0).
- Method: LoRA, `r=16`, `alpha=32`, dropout `0.05`, all attention and MLP
  projections. Trainable parameters: **8,798,208 (1.75%)**.
- Data: 512 training and 51 validation examples from the
  [Juniperus Router Dataset](https://huggingface.co/datasets/Davoassassin27/juniperus-router-dataset),
  max sequence length 768.
- Schedule: 200 updates, batch 1, learning rate `1e-4`, CPU, 2,244 seconds.
- Loss: final train `0.0214`; best validation `0.0183`.
- 263/512 training sequences reached the 768-token cap. The prompt is trimmed
  from the left while keeping the JSON completion; very long contexts lose early
  prompt tokens.
- Quantization: `Q4_K_M` with llama.cpp (`e43fe3b`).

This is a small CPU-trained v1, not a production model. The evaluation below is
the reference; retrain on a GPU and a larger sample before relying on it.

## Evaluation

Dataset: `data/processed/test.jsonl` (190 examples, same generation
distribution). Engine: `llama-server` with the Q4_K_M GGUF, temperature 0,
JSON response format, CPU with 8 threads. No oracle labels are used at
inference.

| Backend | Examples | JSON OK | Schema OK | Intent | Exact | Safety violations | p50 | p95 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Juniperus v1 Q4_K_M | 190 | 100% | 100% | 89.5% | 85.3% | 4 | 2,360 ms | 3,447 ms |
| mock / rules-v1 | 190 | 100% | 100% | 73.7% | 73.7% | 5 | 0.04 ms | 0.04 ms |
| oracle (gold labels) | 190 | 100% | 100% | 100% | 100% | 0 | 0 ms | 0 ms |

The oracle result is a contract check, not a model claim. The v1 beats the
rules baseline on intent (89.5% vs 73.7%) and exact match (85.3% vs 73.7%).
The safety counter is strict: a task action without `task_ref` counts as a
violation even when the model falls back to `unknown`. All 4 violations are
requests that named a task by title; the model returned `unknown` with no
`task_ref`, so the decision stayed `needs_human` and no unsafe action was
proposed. The full report is published in this model repository as
`eval/report.md` (per-intent metrics, field accuracy, confusion matrix and
failure samples).

## Safety invariants

- `main_direct` is not a valid output. It is downgraded to an isolated branch and
  the decision becomes `needs_human`.
- `branch_name` always starts with `oni/`.
- `max_iterations` is clamped to 1..6.
- Task actions require `task_ref`; the router does not guess.
- The decision is **preview-only**. Oni requires a human to merge or destroy.
- The deterministic fallback in Oni answers when the sidecar is missing, slow or
  returns `degraded`.

## Limitations

- Synthetic training data; not human-reviewed.
- Small CPU run (200 updates) on a 0.5B model. It learns the format and common
  intents, not a general understanding of every repository.
- Contexts contain project names, task titles, states and branches; no diffs,
  source code or absolute paths.
- The test set shares the generator distribution; real-world phrasing can be
  harder.
- English and Spanish are supported, with code-switching; other languages are
  untested.
- Not a chat model and not an agent. Do not use it to generate code or merge.

## Dataset and code

- Dataset: [Davoassassin27/juniperus-router-dataset](https://huggingface.co/datasets/Davoassassin27/juniperus-router-dataset)
- Collection: [Juniperus Router](https://huggingface.co/collections/Davoassassin27/juniperus-router-6b061e505554c506ffb52e2c)
- Oni: [github.com/Davoassassin27/oni](https://github.com/Davoassassin27/oni)
- Contract: [docs/CONTRACT.md](https://github.com/Davoassassin27/oni/blob/master/juniperus/docs/CONTRACT.md)
- Pipeline: [docs/PIPELINE.md](https://github.com/Davoassassin27/oni/blob/master/juniperus/docs/PIPELINE.md)
- Landing: [davoassassin27.github.io/oni](https://davoassassin27.github.io/oni/)

## License and brand

The adapter, GGUF and code in this repository are **MIT**. The base model
Qwen2.5-0.5B-Instruct is Apache-2.0. Oni brand assets and the hannya mark are
excluded from MIT; see the Oni repository for trademark and licensing terms.
