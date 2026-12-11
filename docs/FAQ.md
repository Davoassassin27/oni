# FAQ

### Is Oni a coding agent?

No. Oni is the supervision layer around a coding agent. It creates the isolated
worktree, runs the agent, verifies the result and gives you a review gate. The
agent is OpenCode, Claude Code or any custom command that reads a prompt from
stdin.

### Does Oni replace OpenCode or Claude Code?

No. Keep using the agent you already trust. Oni adds isolation, verification,
retries, diff review and a mobile/terminal cockpit around it.

### Does it auto-merge?

No. Merge is always a human action. Oni merges with `--no-ff` only after you
press the button (or run `oni merge`).

### Does it need an account, a cloud or a model key?

No. The daemon runs on your machine. It does not store model credentials; the
agent CLI owns those. There is no sign-up, seat, usage meter or hosted control
plane.

### Is a worktree a sandbox?

No. A worktree isolates Git branches and commits, not the operating system. An
agent runs with your permissions and can write outside the worktree using
absolute paths or `..`. For untrusted agents use a container, WSL or a VM. See
[`SANDBOX.md`](SANDBOX.md).

### Which platforms are supported?

Windows is the exercised development environment. CI runs Linux. macOS should
work but is not tested yet. The daemon is Rust; the PWA is browser-based; the TUI
uses Crossterm/Ratatui.

### Can I use it from my phone?

Yes. The PWA is mobile-first and installable. Over plain HTTP it works as a web
app; installing it (service worker) requires HTTPS. Use Tailscale Serve or a TLS
proxy. Alternatively, reach the TUI over SSH.

### How do I expose the daemon on LAN?

Set `ONI_HOST=0.0.0.0` and `ONI_TOKEN=<secret>`, then open
`http://<machine>:7766` and paste the token in Settings. Do not expose it to the
internet: the daemon executes commands by design.

### Does Oni send my code anywhere?

The daemon and the PWA are local. The agent you choose may call its own model
provider; that is outside Oni. Juniperus is an optional local sidecar and only
sees the task text plus a small context (project names, task titles, branches).
See [`SECURITY.md`](../SECURITY.md).

### What is Juniperus?

An optional local SLM router. It turns a natural-language command into a
structured intent preview. It never executes actions. The contract, dataset and
training pipeline are in [`juniperus/`](../juniperus/). The v1 LoRA adapter and
Q4_K_M GGUF are published on Hugging Face; the deterministic fallback works
without them.

### Why JSON persistence instead of SQLite?

The current state is small, single-user and write-light. JSON with an atomic
replace is enough for v0.1. SQLite is on the roadmap when attempt history and
queries justify it.

### Why no CORS?

The PWA is served by the daemon, same-origin. Allowing arbitrary web pages to
call a local daemon that executes commands would be a security hole.

### How do I uninstall?

Stop the daemon, delete the binary and `~/.oni` if you do not need the task
history. The repository is self-contained; there is no system service installed
by default.
