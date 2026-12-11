# Oni landing and docs hub

Static HTML/CSS/JS. No build step, no framework, no runtime network requests.
Assets are local: fonts, brand SVGs, the pixel hannya and the PWA screenshot.

```bash
npm run site
# http://127.0.0.1:8080
```

Or open `site/index.html` directly for a quick check (some copy buttons and
`localStorage` behave differently on `file://`).

## Pages

| File | Purpose |
|---|---|
| `index.html` | Landing: hero, workflow, interfaces, Juniperus, docs, install, roadmap. |
| `docs.html` | Documentation hub: quick start, architecture, agents, TUI, CLI, API, router, security. |
| `404.html` | Not-found page. |

## Deploy

The repository deploys `site/` to GitHub Pages with
`.github/workflows/pages.yml` on every push to `master` that touches `site/`.
The expected URL is <https://davoassassin27.github.io/oni/>.

`site/.nojekyll` is present so GitHub Pages serves the folder as-is.

## Assets

- `assets/brand/`: copies of the approved brand lockups, hannya, pixel TUI mark
  and the PWA screenshot. Source of truth: `assets/brand/`.
- `assets/fonts/`: self-hosted Inter and JetBrains Mono (SIL OFL 1.1).
- `assets/grid.svg`, `assets/grid-light.svg`: flat hairline grid used instead of
  CSS gradients.
- `assets/og.png`: social preview (1200×630).

The landing deliberately avoids gradients, glows and shadows. Gold is an accent;
vermilion is reserved for semantic alerts.

## Theme and motion

- Dark is the default; the toggle stores `oni.theme` in `localStorage`.
- `prefers-reduced-motion` disables the boot transition, marquee, scanline,
  float, glitch, tilt and scroll reveals.
- The boot overlay auto-hides after 2.6 s even if JavaScript fails.
- `sessionStorage.oni.boot` skips the intro on repeat navigation within a tab.
