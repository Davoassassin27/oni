## Summary

<!-- What changes, and why? Link the issue if there is one. -->

## Surface

- [ ] daemon / runner
- [ ] PWA
- [ ] TUI / CLI
- [ ] Juniperus
- [ ] docs / landing
- [ ] repository / CI

## Verification

<!-- Paste the commands you ran and the result. -->

```text
cargo test --manifest-path oni-daemon/Cargo.toml
cargo test --manifest-path oni-tui/Cargo.toml
npm run build
```

## Checklist

- [ ] The change respects the guardrails: no base-branch writes, no auto-merge.
- [ ] Tests were added or updated for behavior changes.
- [ ] I did not commit secrets, `.env` files, model weights or generated data.
- [ ] Commits are signed off with the DCO (`git commit -s`).
- [ ] Docs were updated if the user-facing behavior changed.
