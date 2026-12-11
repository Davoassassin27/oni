# Architecture

Oni is a local controller for CLI coding agents. It does not implement an agent,
an editor or a sandbox: it creates isolated worktrees, runs an agent headless,
verifies the result, and puts a human at the merge gate.

```mermaid
flowchart LR
    subgraph Clients
        PWA["PWA / mobile browser"]
        TUI["oni TUI (Ratatui)"]
        CLI["oni CLI"]
    end

    subgraph Daemon["oni-daemon (Rust + Axum)"]
        API["REST + SSE\n/api/*"]
        Runner["task runner\nstate machine + retry"]
        Git["git worktrees\nbranch + patch"]
        Store["JSON store\n~/.oni/oni.json"]
    end

    subgraph Agents["Agent CLIs"]
        OC["OpenCode"]
        CC["Claude Code"]
        Custom["custom command\n(prompt on stdin)"]
    end

    subgraph Router["Juniperus (optional)"]
        Sidecar["juniperus serve\n/route + /health"]
        Fallback["deterministic\nfallback in Rust"]
    end

    PWA --> API
    TUI --> API
    CLI --> API
    API --> Runner
    API --> Store
    API --> Router
    Router --> Sidecar
    Router --> Fallback
    Runner --> Git
    Runner --> Store
    Runner --> OC
    Runner --> CC
    Runner --> Custom
```

## Components

| Component | Path | Responsibility |
|---|---|---|
| Daemon | `oni-daemon/src/main.rs` | Config, HTTP server, embedded PWA, shutdown. |
| API | `oni-daemon/src/api.rs` | REST routes, SSE, token middleware, router endpoints. |
| Runner | `oni-daemon/src/runner.rs` | Task state machine, agent spawn, log streaming, verify + retry. |
| Git | `oni-daemon/src/git.rs` | Worktree creation, merge, commit, diff, verifier protection. |
| Store | `oni-daemon/src/store.rs` | JSON persistence and interrupted-task recovery. |
| Router | `oni-daemon/src/router.rs` | Juniperus client, deterministic fallback, safety sanitization. |
| PWA | `clients/pwa/` | React + Vite + Tailwind mobile-first supervision app. |
| TUI | `oni-tui/` | Ratatui dashboard: tasks, detail, log, patch, route preview. |
| CLI | `oni-daemon/src/bin/oni.rs` | Scriptable client; opens the TUI by default. |
| Juniperus | `juniperus/` | Optional SLM router, contract, dataset, training, sidecar. |
| Landing | `site/` | Static open-source landing and docs hub. |

## Task lifecycle

```text
queued
  └─> acting ──> verifying ──ok──> review ──> merged
        │            │                 └──> discarded
        │            └──fail──> retrying ──> acting (iteration + 1)
        ├──stop──> stopped
        └──error─> failed
```

Invariants:

1. No agent writes to the base branch. Every task gets an `oni/<slug>` branch and
   a worktree.
2. Verification runs after every attempt. Failures are fed back into the next
   prompt, within `max_iterations` (default 3, hard cap 6) and a time budget.
3. File-based verifiers are restored from the base branch before verification.
   Changes to tests, CI, lockfiles or config mark the task as sensitive and block
   the merge until a human accepts them.
4. Merge is explicit, uses `--no-ff`, and requires a clean repository with the
   base branch checked out.
5. Stop kills the process tree, not just the shell.
6. The log is append-only on disk; the UI can reconnect without losing state.

## Data flow

1. The PWA/TUI/CLI sends `POST /api/tasks` with a project, prompt and acceptance
   command.
2. The daemon creates the worktree and launches the agent in a Tokio task.
3. stdout/stderr are streamed through an append-only log and an SSE broadcast.
4. The acceptance command runs in the worktree. The verifier file is restored
   from the base branch first.
5. On success, the daemon commits the dirty tree, computes the diff and moves to
   `review`.
6. A human merges, retries, accepts verification changes or discards.

## Technical decisions

| Area | Decision | Why |
|---|---|---|
| Daemon | Rust + Axum + Tokio | One binary, low overhead, simple streaming. |
| Git | `git` CLI | The CLI is the ground truth; fewer libgit2 edge cases. |
| Processes | `tokio::process` + process-tree kill | Agents are headless; no PTY required. |
| Persistence | JSON with best-effort atomic writes | Simple for one user; SQLite is a future migration. |
| Frontend | React + Vite + Tailwind | Mobile-first, small bundle, no framework weight. |
| Realtime | REST + SSE | Reconnect without loss; no WebSocket state machine. |
| Auth | Optional bearer token; query token for SSE | Single user, LAN-friendly. |
| CORS | Disabled | The PWA is same-origin; a local daemon executes commands. |
| Router | Optional HTTP sidecar + Rust fallback | The SLM never sits in the critical path. |

## Boundaries

- **Worktree isolation is Git-level, not a filesystem jail.** An agent runs with
  your permissions and can write outside the worktree. See
  [`SANDBOX.md`](SANDBOX.md).
- **The daemon executes commands by design.** Do not expose it to the internet.
  Use localhost, Tailscale or a VPN, and set `ONI_TOKEN` for LAN.
- **Juniperus is read-only.** A route decision is a preview; it never creates,
  merges or stops anything. `main_direct` is rejected or downgraded.

## Extension points

- New agent presets live in `oni-daemon/src/runner.rs` and
  `oni-daemon/src/model.rs`.
- New API routes live in `oni-daemon/src/api.rs`.
- New TUI panels/keys live in `oni-tui/src/ui.rs` and `oni-tui/src/app.rs`.
- New router intents require a contract bump in
  `juniperus/schema/intent_schema.py` and `oni-daemon/src/router.rs`.
