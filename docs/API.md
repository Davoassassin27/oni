# API

The daemon listens on `http://127.0.0.1:7766` by default. All routes are under
`/api`. The PWA is served from `/`.

Authentication is optional. If `ONI_TOKEN` is set, send
`Authorization: Bearer <token>` (the SSE endpoint also accepts `?token=`).

There is **no CORS**. The API is intended for the same-origin PWA and local
clients. Do not expose it to the internet.

## Health

```http
GET /api/health
```

```json
{
  "ok": true,
  "version": "0.1.0",
  "uptimeSecs": 120,
  "projects": 2,
  "tasks": 8,
  "dataDir": "C:\\Users\\you\\.oni",
  "authRequired": false
}
```

## Projects

| Method | Path | Body |
|---|---|---|
| `GET` | `/api/projects` | — |
| `POST` | `/api/projects` | `NewProject` |
| `PUT` | `/api/projects/:id` | `UpdateProject` |
| `DELETE` | `/api/projects/:id` | — |

```json
{
  "name": "landing",
  "path": "C:\\code\\landing",
  "baseBranch": "main",
  "verifyCommand": "npm run build",
  "agent": "opencode",
  "customCommand": null
}
```

`agent` is `opencode`, `claude` or `custom`. A custom agent needs
`customCommand`; it receives the prompt on stdin and runs in the worktree.

## Tasks

| Method | Path | Body |
|---|---|---|
| `GET` | `/api/tasks` | — |
| `POST` | `/api/tasks` | `NewTask` |
| `GET` | `/api/tasks/:id` | — |
| `GET` | `/api/tasks/:id/log` | — |
| `GET` | `/api/tasks/:id/diff` | — |
| `GET` | `/api/tasks/:id/patch` | — |
| `POST` | `/api/tasks/:id/stop` | — |
| `POST` | `/api/tasks/:id/retry` | — |
| `POST` | `/api/tasks/:id/merge` | — |
| `POST` | `/api/tasks/:id/accept-verification` | — |
| `POST` | `/api/tasks/:id/discard` | — |

```json
{
  "projectId": "uuid",
  "title": "Add an FAQ section",
  "prompt": "add an FAQ section with four questions",
  "acceptance": "npm run build",
  "agent": "opencode",
  "maxIterations": 3
}
```

`acceptance`, `agent`, `customCommand` and `maxIterations` are optional. The
acceptance command defaults to the project verifier; the agent defaults to the
project preset. `maxIterations` is clamped to 1..6.

The patch endpoint returns a unified patch capped at 512 KB. It is available
while the worktree exists.

## Router preview

| Method | Path | Body |
|---|---|---|
| `POST` | `/api/router/route` | `{ "text": "...", "projectId": null, "taskId": null }` |
| `GET` | `/api/router/status` | — |

```json
{
  "decision": {
    "intent": "spawn_agent",
    "agent_target": "opencode",
    "worktree_strategy": "isolated_branch",
    "branch_name": "oni/add-faq",
    "project_ref": "landing",
    "task_prompt": "add an FAQ section",
    "loop_status": "single_shot",
    "max_iterations": 3,
    "success_criterion": "npm run build",
    "reasoning": "Delegated to an agent."
  },
  "routing": {
    "source": "juniperus",
    "latencyMs": 420,
    "degraded": false,
    "backend": "llama"
  },
  "context": { "projects": 1, "tasks": 3 }
}
```

`source` is `juniperus` or `fallback`. The decision is **preview only** and never
executes anything. See the full contract in
[`juniperus/docs/CONTRACT.md`](../juniperus/docs/CONTRACT.md).

## Events

```http
GET /api/events
GET /api/events?token=<token>
```

Server-Sent Events. Each message is one JSON object:

| `type` | Payload |
|---|---|
| `task` | `{ "task": Task }` |
| `log` | `{ "taskId": "...", "chunk": "..." }` |
| `project` | `{ "project": Project }` |
| `project_deleted` | `{ "projectId": "..." }` |

The log is written to disk before the event is emitted, so a reconnecting client
can recover with `GET /api/tasks/:id/log`.

## Errors

```json
{ "error": "human-readable message" }
```

Status codes: `400` bad request, `401` unauthorized, `404` not found, `409`
conflict (for example, duplicate project or dirty merge), `500` internal.
