# Juniperus

Router SLM ultraliviano (<1B) para **Oni ADE**. Convierte un pedido en lenguaje
natural —“mergeá la de pricing”, “how is the login task going?”, “agregá dark
mode a la PWA”— en una decisión JSON validada que el daemon puede previsualizar
y, más adelante, ejecutar con confirmación humana.

Juniperus **no es un agente de código**: es el enrutador. El agente sigue siendo
OpenCode / Claude / un comando custom. El router decide intención, proyecto,
tarea, agente y criterio de verificación; nunca escribe en un worktree.

```text
PWA / TUI / CLI ──► POST /api/router/route ──► oni-daemon
                                                   │
                               ONI_JUNIPERUS_URL?  ├──► juniperus serve (GGUF local)
                                                   └──► fallback determinístico
```

## Estado

| Pieza | Estado |
|---|---|
| Contrato v1 + validación de seguridad | listo y testeado |
| Dataset sintético (offline + profesor) | pipeline listo; 1.9k ejemplos generados localmente (no commiteados) |
| LoRA training (Transformers/PEFT + Unsloth opcional) | listo; `--dry-run` y smoke de 10 pasos verificados en CPU |
| Export GGUF + cuantización | listo; requiere llama.cpp |
| Bench de intención / contrato / latencia | listo |
| Sidecar HTTP `/route` | listo |
| Fallback determinístico en Oni | listo; ~74% intent accuracy en el test set |
| Integración Oni (`/api/router/route`, `oni route`, TUI `:`) | lista |
| Artefacto v1 (LoRA + Q4_K_M) | publicado en [Hugging Face](https://huggingface.co/Davoassassin27/juniperus-router) |

El dataset sintético está publicado en
[Davoassassin27/juniperus-router-dataset](https://huggingface.co/datasets/Davoassassin27/juniperus-router-dataset)
y los pesos v1 (LoRA + GGUF) en
[Davoassassin27/juniperus-router](https://huggingface.co/Davoassassin27/juniperus-router).
Los artefactos locales siguen en `.gitignore`; el pipeline completo se reproduce
con los comandos de abajo.

## Quickstart sin GPU

```bash
cd juniperus
uv sync --extra dev            # contrato, dataset, bench y tests (sin torch)

# smoke sin API key ni modelo: dataset offline + bench oráculo
uv run python scripts/01_generate_dataset.py --mode offline --count 240 --seed 7 --out data/demo
uv run python scripts/04_eval_bench.py --engine oracle --dataset data/demo/test.jsonl --out reports/demo

uv run juniperus route "mergeá la tarea 3f2a1b9c" --backend mock --context examples/context.json
uv run juniperus serve --backend mock --port 7767
```

Para entrenar: `uv sync --extra train`. Para inferencia GGUF:
`uv sync --extra llm`. En Linux/macOS hay atajos equivalentes en el `Makefile`.

## Pipeline completo

```bash
# 1. dataset (usa el profesor si TEACHER_API_KEY está; si no, offline)
uv run python scripts/01_generate_dataset.py --mode auto --count 1600

# 2. LoRA (GPU recomendada; en CPU usar --max-steps para un smoke)
uv run --extra train python scripts/02_train_lora.py --base-model Qwen/Qwen2.5-0.5B-Instruct

# 3. merge + GGUF (requiere llama.cpp; ver docs/PIPELINE.md)
uv run --extra train python scripts/03_export_gguf.py --quant Q4_K_M

# 4. bench
uv run --extra llm python scripts/04_eval_bench.py --engine llama \
  --model-path models/juniperus-v1.gguf
```

El profesor es OpenAI-compatible. Para OpenCode Console/Go:

```env
TEACHER_BASE_URL=https://opencode.ai/inference/openai/v1
TEACHER_MODEL=deepseek-v4.1-flash
```

El profesor **sólo parafrasea**; las etiquetas las calcula `juniperus/dataset.py`
y se validan contra el contrato. Una alucinación del profesor no puede romper el
schema.

## Contrato en 20 segundos

```json
{
  "intent": "spawn_agent",
  "agent_target": "opencode",
  "worktree_strategy": "isolated_branch",
  "branch_name": "oni/agrega-pricing",
  "project_ref": "landing",
  "task_prompt": "agregá una sección de precios",
  "loop_status": "single_shot",
  "max_iterations": 3,
  "success_criterion": "npm run build",
  "reasoning": "Pedido de implementación delegado a un agente."
}
```

Intenciones: `spawn_agent`, `query_status`, `merge_worktree`, `retry_task`,
`cancel_task`, `discard_task`, `list_projects`, `help`, `unknown`.

Reglas duras:

- `main_direct` **no existe** como salida válida. Si el modelo la propone, se
  degrada a worktree aislado y la decisión queda en `needs_human`.
- `branch_name` siempre empieza con `oni/`.
- `max_iterations` está acotado a 1..6.
- Las acciones sobre una tarea exigen `task_ref`; si falta, no se adivina.
- La decisión es **preview**: Oni no ejecuta nada desde el router.

Detalle completo en [docs/CONTRACT.md](docs/CONTRACT.md).

## Integración con Oni

```powershell
# terminal 1: sidecar (mock para probar sin modelo)
uv run juniperus serve --backend mock --port 7767

# terminal 2: daemon con el sidecar
$env:ONI_JUNIPERUS_URL="http://127.0.0.1:7767"
cargo run --manifest-path ..\oni-daemon\Cargo.toml

# terminal 3: preview
oni route "mergeá la tarea 3f2a1b9c"
```

En la TUI, `:` o `/` abren el command palette y muestran la misma decisión. Si
el sidecar no está, el daemon usa su router determinístico. Si el sidecar
devuelve `degraded`, también. El MVP nunca depende del SLM.

Detalle en [docs/ONI_INTEGRATION.md](docs/ONI_INTEGRATION.md).

## Estructura

```text
juniperus/
├── schema/intent_schema.py     # contrato, validación, sanitización
├── juniperus/
│   ├── scenarios.py            # catálogo bilingüe de pedidos
│   ├── dataset.py              # offline + profesor + split + manifest
│   ├── train.py                # LoRA (Transformers/PEFT, Unsloth opcional)
│   ├── export.py               # merge + convert + quantize
│   ├── evaluate.py             # bench y reportes
│   ├── runtime.py              # llama.cpp, transformers, mock, oráculo
│   ├── server.py               # sidecar HTTP
│   └── cli.py                  # `juniperus <cmd>`
├── scripts/01..05              # dataset, train, export, eval, publish
├── tests/                      # contrato, dataset, runtime, server, bench
├── data/                       # generado (gitignored)
├── models/                     # adapters/GGUF (gitignored)
└── examples/context.json       # contexto de prueba
```

## Bench

Sobre el test set sintético (190 ejemplos):

| Backend | Intent accuracy | Exact match | Schema OK | p95 |
|---|---:|---:|---:|---:|
| `oracle` (harness) | 100% | 100% | 100% | 0 ms |
| `mock` (reglas) | 73.7% | 73.7% | 100% | 0.04 ms |
| **Juniperus v1 Q4_K_M** | **89.5%** | **85.3%** | **100%** | **3,447 ms** |

El `oracle` valida el harness, no el modelo. El `mock` es el fallback real de
Oni cuando el SLM no está. El v1 supera al mock en intención (89.5% vs 73.7%) y
exact match (85.3% vs 73.7%). El contador de seguridad es estricto: una acción
de tarea sin `task_ref` cuenta como violación incluso si el modelo cae en
`unknown`. Las 4 violaciones son pedidos que nombran una tarea por título; el
modelo devolvió `unknown` sin `task_ref`, la decisión quedó en `needs_human` y
no se propuso ninguna acción insegura. El reporte completo está en
`reports/llama-v1` localmente y en la model card de Hugging Face.

El bench del SLM se corre con `--engine llama` o `--engine transformers` y deja
`report.md` + `report.json` con matriz de confusión, accuracy por campo y
muestras de fallas. Si `llama-cpp-python` no carga en tu plataforma,
`scripts/04b_eval_server.py` evalúa el GGUF contra `llama-server` por HTTP.

## Publicación

El adapter, el GGUF y la model card se publican en Hugging Face:

```bash
uv sync --extra publish
uv run python scripts/05_publish_hf.py --dry-run
uv run python scripts/05_publish_hf.py
```

Requiere `hf auth login` o `HF_TOKEN` con scope de escritura. `--with-dataset`
también refresca el dataset y su card. Las cards fuente son
[`docs/MODEL_CARD.md`](docs/MODEL_CARD.md) y
[`docs/DATASET_CARD.md`](docs/DATASET_CARD.md).

## Decisiones

- **Sidecar, no FFI (por ahora).** El daemon no compila llama.cpp ni arrastra un
  runtime C++ al binario. Habla HTTP con un proceso local opcional. Si el
  sidecar no está, el daemon sigue funcionando.
- **Qwen2.5-0.5B-Instruct** como base default: licencia Apache-2.0, multilingüe,
  Q4_K_M ~400 MB. Se puede cambiar por Qwen3-0.6B o SmolLM2 sin tocar el
  contrato.
- **JSON estricto + validación + reintento.** El modelo puede fallar; el
  contrato no.
- **El router no ejecuta.** Oni muestra la decisión; el merge/stop/retry sigue
  siendo una acción humana explícita.

## Limitaciones

- El dataset es sintético y bilingüe (es/en), con proyectos y tareas ficticias.
  El modelo puede fallar con jerga muy específica de un repo.
- El v1 es un run chico en CPU (200 updates, 512 ejemplos, max_seq 768); no es
  un modelo de producción. La model card publica las métricas reales.
- `branch_name` es una sugerencia: Oni genera la rama real con el id de tarea.
- La calidad del SLM depende del entrenamiento; el fallback determinístico no
  reemplaza un modelo entrenado.
- El contexto no incluye paths de repos ni diffs (privacidad y latencia).

## Licencia

El código del router sigue la licencia del repo Oni (MIT). El modelo base
Qwen2.5-0.5B-Instruct es Apache-2.0. Los pesos y datasets se publican en
Hugging Face; no se commitean en este repo.
