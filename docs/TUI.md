# ONI TUI

Interfaz de terminal para supervisar tareas sin abrir la PWA. Está hecha con
**Ratatui** y habla con el daemon por la misma API REST.

```bash
cargo build --manifest-path oni-daemon/Cargo.toml
.\oni-daemon\target\debug\oni.exe
```

Para instalarlo como comando global:

```bash
cargo install --path oni-daemon --bin oni --locked
oni
```

`oni` sin subcomando abre la TUI; `oni tui` hace lo mismo explícitamente. El
binario suelto `oni-tui` sigue disponible. Acepta `--url`/`ONI_URL`,
`--token`/`ONI_TOKEN`, `--interval` (segundos de refresh) y `--no-intro`.

## Splash

La TUI abre con la **hannya pixelada** del brand book, dibujada en oro sobre
sumi, seguida del wordmark de terminal y el descriptor
`AGENTIC DEVELOPMENT ENVIRONMENT`. La animación dura menos de un segundo y se
puede saltear con cualquier tecla.

- `--no-intro` o `ONI_TUI_INTRO=0` la desactivan.
- No requiere `tte`, Python ni binarios externos.
- Si el terminal es chico, usa la hannya de 16 columnas o entra directo.
- `prefers-reduced-motion` no aplica a terminales; el control es la variable de
  entorno.

## Layout

```text
 ◤ ONI  v0.1.0   ● daemon   ⠋ 0 active   1 review   updated 2s ago
 project all projects   filter REVIEW   12 tasks · 1 project
────────────────────────────────────────────────────────────────────────
 TASKS  ALL 4  ACT 8  REV 1  DONE 3  FAIL 0
────────────────────────────────────────────
▌ 3f2a1b9c ◆ REVIEW  1/3 !                 │ Verification guard demo
  Add Path Guard section  landing           │ ◆ REVIEW  landing · OpenCode · attempt 1/3
                                            │
                                            │  branch     oni/path-guard-3f2a1b9c
                                            │  base       main
                                            │  acceptance node verify.mjs
                                            │  updated    2026-11-24T00:01:00Z
                                            │
                                            │ │ ! verification files changed  verify.mjs
                                            │ │ merge blocked · press a to accept explicitly
                                            │
                                            │  changes 1 files  +1 -0   v patch
                                            │  log  1-6/6 ───────────────────────────────
                                            │  == oni ==
                                            │  verifier verify.mjs restored from main
                                            │  verify: feature.txt ok
                                            │  == warn ==
                                            │  verification-sensitive files changed
                                            │
                                            │  next   m merge  v patch  a accept  d discard
────────────────────────────────────────────────────────────────────────
 j/k move  Tab filter  f search  p project  : route  v patch  ? help  q quit
```

La lista y el detalle están alineados. El detalle muestra branch, base,
acceptance, diff, aviso de verificación y el log en vivo. El footer es
contextual: cambia según la tarea seleccionada.

## Teclas

| Tecla | Acción |
|---|---|
| `j` / `k`, `↑` / `↓` | Mover selección. |
| `g` / `G`, Home/End | Primera / última tarea. |
| `Tab`, `1`–`5` | Filtrar: ALL, ACTIVE, REVIEW, DONE, FAILED. |
| `p` | Selector de proyecto. |
| `f` | Buscar por título, proyecto o branch. |
| `:` o `/` | Command palette de Juniperus; muestra la decisión en preview. |
| `r` | Refrescar ahora. |
| `v` | Ver el patch unificado. |
| `J` / `K`, PgUp/PgDn | Scrollear el log. |
| `m` | Merge (con confirmación; bloqueado si hay cambios sensibles sin aceptar). |
| `d` | Discard (con confirmación). |
| `s` | Stop del agente (con confirmación). |
| `t` | Retry (con confirmación). |
| `a` | Aceptar cambios de verificación. |
| `?` | Ayuda con la hannya y el mapa de teclas. |
| `q` | Cerrar overlay o salir. |
| `Ctrl+C` | Salir inmediatamente. |

## Juniperus

`:` o `/` abren el command palette. Escribí un pedido en lenguaje natural y
presioná Enter:

```text
:merge the pricing task
```

La TUI consulta `POST /api/router/route` y muestra la decisión completa:
`source`, backend, modelo, intent, proyecto, agente, worktree strategy, branch,
loop, criterio, prompt y razonamiento. Es **preview only**: no crea tareas, no
mergea y no ejecuta nada.

## Estados y colores

- Fondo sumi, texto hueso, acento kintsugi.
- `acting` / `verifying` / `retrying`: oro.
- `review`: hueso.
- `failed` / `stopped`: vermilion.
- `merged` / `discarded`: ceniza.
- `!` marca verificación sensible sin aceptar; el merge queda bloqueado.
- Los logs resaltan `== verify` en oro, `-` en vermilion y `+` en oro.

## Remote

La TUI es un cliente de terminal: funciona por SSH o Tailscale sin cambios.

```bash
ssh you@homelab
oni
```

La PWA necesita HTTPS para instalarse en el teléfono; usá Tailscale Serve o un
proxy TLS. El daemon puede quedar en `127.0.0.1` y el proxy manejar el acceso.

## Límites

- La TUI **supervisa**; para dispatch de tareas nuevas usá la PWA o `oni new`.
- El patch se corta a 512 KB, igual que la API.
- La verificación sensible se detecta por heurística; el review humano sigue
  siendo obligatorio.
- La lista refresca cada `--interval` segundos; el log se actualiza con el
  mismo ciclo.
