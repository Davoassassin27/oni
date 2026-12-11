# Integración con Oni

Juniperus entra en Oni como un **router de preview**. No reemplaza al agente ni
ejecuta acciones: convierte lenguaje natural en una decisión validada que la PWA,
la TUI o el CLI pueden mostrar y, en una fase posterior, ejecutar con
confirmación.

## Arquitectura

```text
PWA / TUI / CLI
   │  POST /api/router/route { text, projectId?, taskId? }
   ▼
oni-daemon ──► ONI_JUNIPERUS_URL? ──► juniperus serve (127.0.0.1:7767)
   │                                      │
   │                                      └─ llama.cpp + juniperus-v1.gguf
   └─ si no hay URL, falla o degraded ──► fallback determinístico en Rust
```

- El daemon arma el contexto desde su store: proyectos, tareas recientes,
  selección actual. No manda paths ni diffs.
- El sidecar devuelve `decision` + `meta`.
- El daemon valida de nuevo: `main_direct` se degrada, ramas se prefijan con
  `oni/`, iteraciones se acotan, acciones sin tarea quedan en `needs_human`.
- Si el sidecar no responde en `ONI_JUNIPERUS_TIMEOUT_MS` (default 1500 ms) o
  devuelve `degraded`, se usa el fallback. El endpoint siempre responde 200 si
  pudo construir una decisión.

## Arranque

```powershell
# 1. sidecar (mock para probar ya; llama para el modelo real)
cd juniperus
uv run juniperus serve --backend mock --port 7767
# uv run --extra llm juniperus serve --backend llama --model-path models/juniperus-v1.gguf

# 2. daemon
$env:ONI_JUNIPERUS_URL="http://127.0.0.1:7767"
# si el sidecar tiene token:
$env:ONI_JUNIPERUS_TOKEN="..."
cargo run --manifest-path oni-daemon/Cargo.toml
```

Variables:

| Variable | Default | Descripción |
|---|---|---|
| `ONI_JUNIPERUS_URL` | vacío | Base URL del sidecar. Vacío = fallback. |
| `ONI_JUNIPERUS_TOKEN` | vacío | Bearer token opcional. |
| `ONI_JUNIPERUS_TIMEOUT_MS` | `1500` | Timeout por request. |
| `JUNIPERUS_MODEL_PATH` | `models/juniperus-v1.gguf` | GGUF del sidecar. |
| `JUNIPERUS_ADAPTER` | `models/juniperus-lora` | Adapter para el backend Transformers. |
| `JUNIPERUS_HOST` / `JUNIPERUS_PORT` | `127.0.0.1` / `7767` | Bind del sidecar. |
| `JUNIPERUS_TOKEN` | vacío | Token del sidecar. |

## API

### `POST /api/router/route`

Request:

```json
{"text":"mergeá la tarea 3f2a1b9c","projectId":null,"taskId":null}
```

`projectId`/`taskId` son opcionales; se usan como selección para el contexto.
Si se envían, deben existir.

Response:

```json
{
  "decision": {
    "intent": "merge_worktree",
    "agent_target": "auto",
    "model_override": null,
    "worktree_strategy": "isolated_branch",
    "branch_name": null,
    "project_ref": "landing",
    "task_ref": "3f2a1b9c",
    "task_prompt": null,
    "loop_status": "completed",
    "max_iterations": 1,
    "success_criterion": null,
    "reasoning": "Se pidió integrar una tarea."
  },
  "routing": {
    "source": "juniperus",
    "latencyMs": 812,
    "degraded": false,
    "error": null,
    "backend": "llama",
    "model": "models/juniperus-v1.gguf"
  },
  "context": {"projects": 2, "tasks": 5}
}
```

- `source`: `juniperus` o `fallback`.
- `degraded`: el sidecar falló o devolvió algo inválido. La decisión es del
  fallback.
- La decisión es **preview**; no se ejecutó nada.

### `GET /api/router/status`

```json
{
  "enabled": true,
  "url": "http://127.0.0.1:7767",
  "reachable": true,
  "sidecar": {"ok": true, "backend": "llama", "model": "…", "contract": "1"}
}
```

Si `ONI_JUNIPERUS_URL` está vacío: `enabled: false`, `reachable: false`.

## CLI y TUI

```powershell
oni route "mergeá la tarea 3f2a1b9c"
oni route --project landing "agregá una sección de precios"
oni route --task 3f2a1b9c --json "estado"
```

En la TUI, `:` o `/` abren el command palette y muestran la decisión completa.
La salida del CLI incluye `preview only; nothing was executed`.

## Fallback determinístico

Vive en `oni-daemon/src/router.rs`. Es conservador:

- Detecta merge/retry/cancel/discard/query/list/help/spawn por palabras clave
  bilingües.
- Resuelve tarea por id corto, id completo, título o selección.
- Resuelve proyecto por nombre o selección (si hay un solo proyecto, lo elige).
- Si no puede, devuelve `unknown` + `needs_human`.
- Si el pedido menciona `main`/`master`/`rama principal`, fuerza worktree
  aislado y `needs_human`.

No pretende superar al SLM; es el piso de disponibilidad. En el test set rinde
~74% de intent accuracy.

## Rollout

1. **Ahora — preview**: `POST /api/router/route`, `oni route` y la TUI. Nada se
   ejecuta.
2. **Sombra**: la PWA muestra la decisión junto al formulario de nueva tarea y
   registra si el humano la corrige. El formulario sigue mandando.
3. **Sugerencia**: la PWA prellena proyecto, título, agente y criterio con la
   decisión; el humano confirma.
4. **Acción con confirmación**: para merge/stop/retry/discard, un botón
   “Aplicar” con confirmación explícita. Nunca auto-merge.

El paso 4 no está implementado a propósito: la decisión del router no es una
autorización.

## Presupuesto de latencia

| Componente | Objetivo |
|---|---|
| Sidecar (Qwen 0.5B Q4, CPU) | 300–1200 ms |
| Sidecar (GPU) | 50–250 ms |
| Timeout del daemon | 1500 ms |
| Fallback | < 1 ms |

Si el sidecar tarda más que el timeout, el usuario ve el fallback y
`degraded: true`; no se bloquea la PWA.

## Privacidad y seguridad

- El sidecar bindea `127.0.0.1` por defecto y no tiene CORS.
- El contexto no incluye paths absolutos, diffs ni logs.
- Si apuntás `ONI_JUNIPERUS_URL` a un host remoto, el texto del usuario y el
  contexto salen de la máquina. Preferí localhost o una red privada.
- El token del sidecar es opcional; en LAN, usalo.
- El daemon no expone el sidecar a internet.
- La decisión se valida dos veces (Python y Rust). `main_direct` no puede
  atravesar ninguna capa.
- El router no crea worktrees, no commitea, no mergea y no mata procesos.

## Troubleshooting

| Síntoma | Causa |
|---|---|
| `source: fallback`, `degraded: true` | Sidecar apagado, timeout o JSON inválido. Mirá `routing.error`. |
| `source: juniperus` pero `intent: unknown` | El modelo no entendió; no es un fallo técnico. |
| `404` en `/api/router/route` | El daemon es viejo; recompilá con este branch. |
| `401` del sidecar | `JUNIPERUS_TOKEN` y `ONI_JUNIPERUS_TOKEN` no coinciden. |
| Latencia alta en CPU | Bajá `n_ctx`, usá Q4_K_M y `--threads` igual a núcleos físicos. |
| El sidecar no carga el GGUF | `llama-cpp-python` no instalado (`uv sync --extra llm`) o path mal. |
