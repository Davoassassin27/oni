# Oni documentation

Start with the [README](../README.md) for the pitch and the 60-second install.
This folder holds the long-form material.

## Start here

| Document | What it answers |
|---|---|
| [README](../README.md) | What Oni is, why it exists, quick start, CLI/TUI. |
| [Architecture](ARCHITECTURE.md) | How the daemon, runner, clients and Juniperus fit together. |
| [MVP](MVP.md) | Scope, state machine, guardrails and milestones. |
| [API](API.md) | REST endpoints, SSE events and payloads. |
| [TUI](TUI.md) | Keys, layout and the terminal workflow. |
| [Sandbox](SANDBOX.md) | What worktree isolation does and does not protect. |
| [Dogfood](DOGFOOD.md) | Real runs, retries, stop/discard and the path probe. |

## Product and design

| Document | What it covers |
|---|---|
| [Brand](BRAND.md) | Palette, type, wordmark rules and licensing caveat. |
| [FAQ](FAQ.md) | Short answers to the questions people ask first. |
| [Roadmap](../ROADMAP.md) | What is next, and what is deliberately out of scope. |
| [Contributing](../CONTRIBUTING.md) | Setup, checks, DCO and review expectations. |
| [Security](../SECURITY.md) | Threat model and responsible disclosure. |
| [Trademarks](../TRADEMARKS.md) | Code license vs. name, mark and brand assets. |
| [Design blueprint](design/agent-blueprint.md) | Historical design notes; superseded by the implementation. |

## Juniperus

Juniperus is the optional local router. It has its own documentation:

| Document | What it covers |
|---|---|
| [Juniperus README](../juniperus/README.md) | What it is, status and quick start. |
| [Model card](../juniperus/docs/MODEL_CARD.md) | v1 artifacts, training, evaluation and limitations. |
| [Dataset card](../juniperus/docs/DATASET_CARD.md) | Splits, intents, record shape and generation. |
| [Contract v1](../juniperus/docs/CONTRACT.md) | JSON contract, safety rules and examples. |
| [Pipeline](../juniperus/docs/PIPELINE.md) | Dataset, LoRA, GGUF, bench and troubleshooting. |
| [Oni integration](../juniperus/docs/ONI_INTEGRATION.md) | Sidecar, fallback and rollout. |

## Site

The open-source landing and the documentation hub live in [`site/`](../site/).
They are static HTML/CSS/JS and deploy to GitHub Pages via
[`.github/workflows/pages.yml`](../.github/workflows/pages.yml).

The docs in this folder are mostly Spanish; the landing and the README are in
English for the public repository. Improvements to either language are welcome.
