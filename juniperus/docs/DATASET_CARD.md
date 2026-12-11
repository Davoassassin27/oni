---
license: mit
language:
  - en
  - es
task_categories:
  - text-generation
tags:
  - juniperus
  - oni
  - router
  - agentic
  - tool-use
pretty_name: Juniperus Router Dataset v1
size_categories:
  - 1K<n<10K
---

# Juniperus Router Dataset v1

Synthetic instruction data for **Juniperus**, the optional local router for
[Oni](https://github.com/Davoassassin27/oni), a local-first agentic development
environment.

The dataset maps a natural-language request plus a small project/task context to
one validated JSON router decision.

## Splits

| Split | Examples |
|---|---:|
| train | 1,525 |
| validation | 190 |
| test | 190 |
| **total** | **1,905** |

Sources: 1,595 offline templates and 310 teacher-paraphrased examples
(`deepseek-v4.1-flash`, OpenAI-compatible endpoint). Labels are computed by the
generator and validated against the v1 contract; the teacher only paraphrases.

## Intents

| Intent | Total |
|---|---:|
| spawn_agent | 590 |
| query_status | 322 |
| retry_task | 186 |
| cancel_task | 180 |
| merge_worktree | 178 |
| discard_task | 164 |
| unknown | 117 |
| help | 84 |
| list_projects | 84 |

## Record shape

Each line is a JSON object:

```json
{
  "id": "ace506361db4",
  "text": "integrate d1e2f3a4 into main",
  "context": { "projects": [], "tasks": [], "selected_project_id": null, "selected_task_id": "d1e2f3a4" },
  "label": { "intent": "merge_worktree", "agent_target": "auto", "worktree_strategy": "isolated_branch" },
  "messages": [{ "role": "system", "content": "..." }, { "role": "user", "content": "..." }, { "role": "assistant", "content": "..." }],
  "meta": { "contract": "1", "source": "offline", "lang": "mixed", "seed": 42 }
}
```

`label` is the structured target; `messages` is the chat-format rendering used
for LoRA training.

## Trained model

[Juniperus Router v1](https://huggingface.co/Davoassassin27/juniperus-router)
is a LoRA adapter on Qwen2.5-0.5B-Instruct, trained on 512 examples from the
train split and shipped as a 379 MiB Q4_K_M GGUF. On the 190-example test split:

| Metric | v1 Q4_K_M | rules baseline |
|---|---:|---:|
| Intent accuracy | 89.5% | 73.7% |
| Exact match | 85.3% | 73.7% |
| Schema valid | 100% | 100% |
| p95 latency | 3,447 ms | 0.04 ms |

This is a small CPU-trained v1, not a production model. The model card has the
full evaluation, per-intent metrics and failure samples.

## Generation

From the [Oni repository](https://github.com/Davoassassin27/oni):

```bash
cd juniperus
uv sync --extra dev
uv run python scripts/01_generate_dataset.py --mode offline --count 1600 --seed 42
uv run python scripts/01_generate_dataset.py --mode teacher --count 320 --seed 42
```

Set `TEACHER_API_KEY`, `TEACHER_BASE_URL`, and `TEACHER_MODEL` for the teacher
step. The offline generator needs no API key.

## Limitations

- Synthetic data; not human-reviewed.
- The teacher model's outputs may be subject to the provider's terms.
- Contexts are small fictional projects/tasks and do not cover every real
  repository shape.
- `oracle` evaluation on this set is a contract check, not a model quality
  claim.

## Links

- Model card, adapter and GGUF: [Davoassassin27/juniperus-router](https://huggingface.co/Davoassassin27/juniperus-router)
- Collection: [Juniperus Router](https://huggingface.co/collections/Davoassassin27/juniperus-router-6b061e505554c506ffb52e2c)
- Oni: [github.com/Davoassassin27/oni](https://github.com/Davoassassin27/oni)
- Contract: [docs/CONTRACT.md](https://github.com/Davoassassin27/oni/blob/master/juniperus/docs/CONTRACT.md)

Code is MIT. See the Oni repository for brand/trademark terms.
