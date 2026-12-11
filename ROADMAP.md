# Roadmap

Oni is intentionally small. The roadmap is about making the existing loop
trustworthy, not adding an orchestration platform.

## v0.1 — walking skeleton (current)

- [x] Rust daemon with REST + SSE.
- [x] One worktree and `oni/<slug>` branch per task.
- [x] OpenCode preset exercised end-to-end.
- [x] Claude Code preset implemented (not yet exercised).
- [x] Custom commands with prompt on stdin.
- [x] Verify → retry loop with bounded iterations and timeouts.
- [x] Real process-tree stop.
- [x] Diff, unified patch and verification-sensitive file guard.
- [x] Human merge, retry, accept and discard.
- [x] Mobile-first PWA embedded in the binary.
- [x] CLI and Ratatui TUI.
- [x] Juniperus contract, preview endpoint and deterministic fallback.
- [x] Open-source landing and docs.

## v0.2 — trust and daily use

- [ ] Windows/macOS/Linux CI matrix and release artifacts.
- [ ] First-run onboarding that does not assume a terminal.
- [ ] Task creation from the TUI (project picker + prompt).
- [ ] Multiple verification commands per project (test, lint, typecheck).
- [ ] Attempt history with diffs between iterations.
- [ ] Web Push for “needs human” and “ready for review”.
- [ ] Sandbox runner (container/WSL) for untrusted agents.
- [ ] Better project settings and health diagnostics.

## v0.3 — router and scale

- [ ] Train and publish the first Juniperus GGUF with a measured bench.
- [ ] Shadow mode in the PWA: compare router suggestions to human choices.
- [ ] Optional SQLite store for history and queries.
- [ ] Export a task as a PR/patch bundle.
- [ ] Richer TUI command palette and task creation.
- [ ] Optional multi-agent fan-out behind an explicit experiment flag.

## Out of scope (for now)

- Cloud accounts, hosted control plane, seat billing.
- Auto-merge.
- Multi-agent DAG orchestration as the default workflow.
- An interactive PTY as the primary interface.
- A built-in editor or a replacement for OpenCode/Claude Code.
- A filesystem sandbox implemented only with prompt sanitation.

See [`docs/MVP.md`](docs/MVP.md) for the original scope and guardrails.
