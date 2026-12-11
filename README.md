<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="assets/brand/svg/10-ONI-lockup-horizontal-oscuro.svg">
    <source media="(prefers-color-scheme: light)" srcset="assets/brand/svg/11-ONI-lockup-horizontal-claro.svg">
    <img alt="Oni" src="assets/brand/svg/10-ONI-lockup-horizontal-oscuro.svg" width="520">
  </picture>
</p>

<p align="center">
  <strong>Your machine works. Your phone supervises.</strong><br>
  A local-first agentic development environment: isolated worktrees, verified attempts, and a human at the merge gate.
</p>

<p align="center">
  <a href="https://github.com/Davoassassin27/oni/actions/workflows/ci.yml"><img alt="CI" src="https://github.com/Davoassassin27/oni/actions/workflows/ci.yml/badge.svg"></a>
  <a href="LICENSE"><img alt="License: MIT" src="https://img.shields.io/badge/license-MIT-c9a227.svg"></a>
  <img alt="Rust 1.88+" src="https://img.shields.io/badge/rust-1.88%2B-c9a227.svg">
  <img alt="PWA" src="https://img.shields.io/badge/PWA-mobile--first-f3efe6.svg">
  <img alt="Status" src="https://img.shields.io/badge/status-v0.1.0%20early-8b857a.svg">
</p>

<p align="center">
  <a href="https://davoassassin27.github.io/oni/">Landing</a> ·
  <a href="https://davoassassin27.github.io/oni/docs.html">Docs</a> ·
  <a href="ROADMAP.md">Roadmap</a> ·
  <a href="juniperus/">Juniperus</a> ·
  <a href="https://huggingface.co/Davoassassin27/juniperus-router">Hugging Face</a>
</p>

---

Oni is a supervision layer around CLI coding agents. The daemon runs on your
machine, creates one isolated worktree per task, streams the agent, runs your
verification command, retries with the failure output, and stops at a review
screen. You inspect the real patch and merge, retry, accept or discard.

No accounts. No seats. No cloud control plane. Just your machine, your agent and
a local cockpit.

```mermaid
flowchart LR
    PWA["PWA / phone"] --> API["oni-daemon\nREST + SSE"]
    TUI["TUI / CLI"] --> API
    API --> Runner["task runner\nstate machine + retry"]
    Runner --> Git["git worktree\noni/slug"]
    Runner --> Agent["OpenCode / Claude / custom"]
    API --> Store["JSON store\n~/.oni"]
    API --> Router["Juniperus preview\nsidecar + fallback"]
```

## Why Oni

Running an agent directly in your checkout is fast until it edits the wrong
files, weakens a test, or leaves half a refactor behind. Oni adds the missing
loop:

- **One worktree per task.** Agents never write to the base branch. Every task
  gets an `oni/<slug>` branch and a disposable worktree.
- **Verification is a gate, not a suggestion.** Your command must pass before
  review. Failures are fed back into the next attempt, within a bounded
  iteration and time budget.
- **The verifier is protected.** File-based verifiers are restored from the base
  branch, and changes to tests, CI, lockfiles or config require an explicit
  human acceptance before merge.
- **Merge is human.** Oni merges with `--no-ff` only when you ask. There is no
  auto-merge.
- **Three interfaces, one daemon.** A Ratatui TUI, a desktop/mobile PWA, and a
  scripting CLI over the same local API.
- **No SaaS.** No sign-up, seats, usage metering, hosted control plane or
  analytics. The daemon talks to localhost.

Oni is not an editor, a cloud agent platform, a multi-agent DAG orchestrator or
a filesystem sandbox. If you want a single interactive agent inside your editor,
use OpenCode, Claude Code or Codex directly. Oni is the layer that supervises
their work.

## Install

You need **Rust 1.88+**, **Node 22+**, **git** and at least one agent CLI in your
`PATH`: OpenCode (tested), Claude Code (preset, untested) or a custom command
that reads the prompt from stdin.

```bash
git clone https://github.com/Davoassassin27/oni
cd oni

# Build the PWA that gets embedded in the daemon, then start it.
npm install
npm run build
cargo run --manifest-path oni-daemon/Cargo.toml
```

In a second terminal:

```bash
cargo install --path oni-daemon --bin oni --locked
oni
```

`oni` opens the terminal UI. The PWA is served at
<http://127.0.0.1:7766>. Data lives in `~/.oni` (`C:\Users\<you>\.oni` on
Windows). The TUI opens with a pixel hannya splash; skip it with
`oni tui --no-intro` or `ONI_TUI_INTRO=0`.

Windows PowerShell:

```powershell
npm install
npm run build
cargo run --manifest-path oni-daemon\Cargo.toml
```

## Interfaces

### TUI

`oni` opens a Ratatui dashboard with a task list, detail, live log, unified
patch, actions and a Juniperus command palette. The footer is contextual, and
`?` opens the full key map.

<p align="center">
  <img src="docs/assets/tui.svg" alt="Oni terminal UI showing a selected review task, verification warning, diff stats and live log" width="900">
</p>

See [`docs/TUI.md`](docs/TUI.md) for keys, layout and color semantics.

### PWA

The PWA is mobile-first and installable. Review a patch with one thumb, then
merge, retry, stop or discard. It is served by the daemon itself; `ONI_PWA_DIR`
overrides the embedded build during development.

<p align="center">
  <img src="docs/assets/pwa-desktop.png" alt="Oni PWA showing a review queue and task list" width="900">
</p>

### CLI

```bash
oni health
oni projects
oni tasks --state review
oni task <id-prefix>
oni log <id> --tail 40
oni new --project <project> --watch "add an FAQ section"
oni patch <id> --stat
oni accept <id>
oni merge <id>
oni stop <id>
oni discard <id>
oni route "merge the pricing task"
```

`--url` / `ONI_URL`, `--token` / `ONI_TOKEN`, and `--json` are available for
scripting. Task IDs can be abbreviated to eight characters.

## How it works

```mermaid
stateDiagram-v2
    [*] --> queued
    queued --> acting
    acting --> verifying
    verifying --> review: pass
    verifying --> retrying: fail
    retrying --> acting: next attempt
    acting --> stopped: stop
    acting --> failed: error/timeout
    verifying --> failed: max attempts
    review --> merged: human merge
    review --> discarded
    review --> retrying: retry
```

The daemon creates the worktree, runs the agent headless in it, streams the log
to disk and SSE, runs the acceptance command, and commits the dirty tree only
after verification passes. A human then reviews the diff and decides.

The verifier is restored from the base branch before every verification.
Sensitive test/CI/config changes are surfaced and block the merge until a human
accepts them explicitly.

## Juniperus

Juniperus is an optional local router. It turns a natural-language command into
a structured decision and returns it as a **preview**; the daemon validates and
sanitizes it, then shows it to you. It never creates tasks, merges, or kills
processes. `main_direct` is always downgraded to an isolated branch.

```bash
cd juniperus
uv sync --extra dev
uv run juniperus serve --backend mock --port 7767

# another terminal
export ONI_JUNIPERUS_URL=http://127.0.0.1:7767   # PowerShell: $env:...
oni route "merge the pricing task"
```

The deterministic Rust fallback answers when the sidecar is missing or fails
(`source: fallback`). The contract, dataset, LoRA/GGUF pipeline, sidecar and
bench live in [`juniperus/`](juniperus/). The v1 LoRA adapter and Q4_K_M GGUF
are published on Hugging Face.

Published artifacts:

- Model card, adapter and GGUF: [Davoassassin27/juniperus-router](https://huggingface.co/Davoassassin27/juniperus-router)
- Dataset (1,905 examples): [Davoassassin27/juniperus-router-dataset](https://huggingface.co/datasets/Davoassassin27/juniperus-router-dataset)
- Collection: [Juniperus Router](https://huggingface.co/collections/Davoassassin27/juniperus-router-6b061e505554c506ffb52e2c)

## Safety and data handling

- The daemon binds to `127.0.0.1` by default. LAN mode requires
  `ONI_HOST=0.0.0.0` and `ONI_TOKEN`.
- No CORS. The API is intended for the same-origin PWA.
- The token stays in the daemon environment and browser `localStorage`; it is
  never written to the repository.
- **Worktree isolation is Git-level, not a filesystem jail.** An agent runs
  with your permissions and can write outside its worktree using absolute paths
  or `..`; Oni will not see that in the diff. Use a container, WSL or VM with
  restricted permissions for untrusted agents. See
  [`docs/SANDBOX.md`](docs/SANDBOX.md).
- Verification restores the file-based verifier from the base branch and flags
  test/CI/config changes, but review remains mandatory.

> [!WARNING]
> The daemon executes commands by design. Never expose it to the internet. Use
> Tailscale or a VPN for remote access, and set `ONI_TOKEN`.

## Status

`v0.1.0` is an early release, not a finished product. The walking skeleton is
real: project → worktree → agent → verify → retry → review → merge/discard, with
a CLI, a TUI and a desktop/mobile PWA.

| Area | State |
|---|---|
| Daemon, worktrees, verify/retry, review/merge | working, dogfooded |
| OpenCode preset | exercised end-to-end |
| Claude Code preset | implemented, not yet exercised |
| PWA / TUI / CLI | working |
| Juniperus contract, fallback, pipeline | working; v1 adapter + GGUF published |
| Sandbox | design documented; host execution only |
| CI | Linux checks + fake-agent smoke; no Windows/macOS matrix yet |

Known gaps:

- OpenCode is exercised end-to-end; the Claude Code preset is implemented but
  not yet tested.
- Worktrees are Git isolation, not a filesystem sandbox. See
  [`docs/SANDBOX.md`](docs/SANDBOX.md).
- Juniperus v1 is a small CPU-trained model; its synthetic benchmark is not a
  claim of production quality. The deterministic fallback remains the default
  when the sidecar is unavailable.
- PWA installation over LAN requires HTTPS (Tailscale Serve or a TLS proxy).
- No push notifications, PTY or SQLite yet.

## Docs

The public landing and docs hub live at
<https://davoassassin27.github.io/oni/>. Most long-form docs are in Spanish;
issues and pull requests in English or Spanish are welcome.

| Document | What it answers |
|---|---|
| [`docs/README.md`](docs/README.md) | Documentation index. |
| [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md) | Daemon, runner, clients and boundaries. |
| [`docs/API.md`](docs/API.md) | REST endpoints, SSE events and payloads. |
| [`docs/TUI.md`](docs/TUI.md) | Keys, layout, splash and color semantics. |
| [`docs/MVP.md`](docs/MVP.md) | Scope, state machine, guardrails and milestones. |
| [`docs/SANDBOX.md`](docs/SANDBOX.md) | What worktree isolation does and does not protect. |
| [`docs/BRAND.md`](docs/BRAND.md) | Palette, type, wordmark rules and licensing caveat. |
| [`docs/DOGFOOD.md`](docs/DOGFOOD.md) | Real runs, retries, stop/discard and the path probe. |
| [`docs/FAQ.md`](docs/FAQ.md) | Short answers to the questions people ask first. |
| [`ROADMAP.md`](ROADMAP.md) | What is next, and what is deliberately out of scope. |
| [`juniperus/docs/CONTRACT.md`](juniperus/docs/CONTRACT.md) | Router contract v1. |
| [`juniperus/docs/MODEL_CARD.md`](juniperus/docs/MODEL_CARD.md) | v1 artifacts, training, eval and limitations. |
| [`juniperus/docs/PIPELINE.md`](juniperus/docs/PIPELINE.md) | Dataset, LoRA, GGUF and bench. |

## Repository map

```text
oni/
├── oni-daemon/          Rust daemon, REST + SSE, runner, git, router fallback
├── oni-tui/             Ratatui terminal UI
├── clients/pwa/         React + Vite + Tailwind PWA
├── juniperus/           optional SLM router, dataset, training, sidecar
├── site/                static landing + docs hub
├── docs/                architecture, API, TUI, MVP, brand, sandbox
├── assets/brand/        source-of-truth logo, hannya, brand book
├── scripts/             smoke test and repo scripts
└── .github/             CI, Pages, issue/PR templates, Dependabot
```

## Development

```bash
cargo test --manifest-path oni-daemon/Cargo.toml
cargo test --manifest-path oni-tui/Cargo.toml
npm run build
npm run site          # static landing at http://127.0.0.1:8080

cd juniperus
uv sync --extra dev
uv run pytest
uv run ruff check .
```

CI runs Rust format/tests, the PWA build, the fake-agent smoke test, and the
Juniperus pytest/ruff/oracle bench on Linux. The landing deploys to GitHub Pages
from `site/`.

## Contributing

Issues and focused pull requests are welcome. Run the tests listed above and
sign off commits with the DCO (`git commit -s`). See
[`CONTRIBUTING.md`](CONTRIBUTING.md). For vulnerabilities, use
[`SECURITY.md`](SECURITY.md), not a public issue.

If you are changing the daemon or the runner, read [`AGENTS.md`](AGENTS.md) and
[`docs/MVP.md`](docs/MVP.md) first — the guardrails are not negotiable.

## License and brand

Code and documentation are **MIT** ([`LICENSE`](LICENSE)). The Oni name,
wordmark, hannya mark, brand book and visual assets are **not** covered by the
MIT license; see [`TRADEMARKS.md`](TRADEMARKS.md). The hannya symbol derives
from a Noun Project reference and needs licensing or a redraw before commercial
or trademark use; see [`THIRD_PARTY_NOTICES.md`](THIRD_PARTY_NOTICES.md).

<p align="center">
  <sub>SUMI · HUESO · KINTSUGI · VERMILION</sub>
</p>
