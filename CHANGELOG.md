# Changelog

All notable changes to Oni are documented here. The format is loosely based on
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/); versions follow
semantic versioning once the project leaves `0.x`.

## Unreleased

### Added

- New open-source landing page with a pixel Hannya hero, animated terminal,
  workflow, interfaces, Juniperus, docs and install sections.
- Static documentation hub at `site/docs.html`.
- Repository housekeeping: `/assets`, `/site`, issue and PR templates,
  Dependabot, editor config, Rust toolchain file and docs index.

### Changed

- TUI visual refresh: pixel Hannya splash, cleaner layout, state badges,
  context-sensitive footer, responsive panels and offline state.
- README restructured around install, architecture, interfaces and docs.
- Juniperus is documented as preview-only with a deterministic fallback.

## 0.1.0 — 2026-11

### Added

- Local Rust daemon (Axum + Tokio) with REST + SSE.
- Isolated git worktree and `oni/<slug>` branch per task.
- OpenCode, Claude Code and custom agent presets.
- Bounded Act → Verify → Retry loop with verifier protection.
- Real process-tree stop.
- PWA with live logs, diff review, merge, retry, accept and discard.
- Embedded PWA in the daemon binary.
- CLI and Ratatui TUI.
- Juniperus contract v1, dataset pipeline, LoRA/GGUF scripts, sidecar and
  deterministic fallback.
- GitHub Actions CI and GitHub Pages landing.
