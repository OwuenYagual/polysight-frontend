# PolySight API — gateway de clasificación + segmentación

Gateway HTTP que combina los modelos de `polysight` (clasificación) y `polysight-seg`
(segmentación) del proyecto PolySight (CCPG1044, ESPOL, Grupo 11), sirviendo a
`../frontend` (el cliente React/Vite de Owuen Yagual, dentro de este mismo monorepo)
bajo el contrato definido en `frontend/src/api/schema.d.ts` (copiado y explicado en
`docs/api-contract.md`).

Uso académico. Los resultados no constituyen diagnóstico ni recomendación clínica.

> Este README documenta solo `backend/`. Para el contexto completo del monorepo
> (`frontend/` + `backend/`), empezar por `../AGENTS.md`, `../NOTES.md`,
> `../BACKLOG.md` y `../PHASE_CURRENT.md`.

## Estado actual

- **Modo mock: implementado y probado** (Fase 1 de `../BACKLOG.md`). No requiere
  checkpoints ni GPU.
- **Modo remote (inferencia real): código completo e implementado** (Fases 2-5 y 7). El
  código de clasificación (`src/polysight_api/inference/classification.py`) y de
  segmentación (`src/polysight_api/inference/segmentation.py`) fue probado de punta a
  punta —vía `TestClient` y vía un servidor `uvicorn` real— usando checkpoints
  **sintéticos** (misma arquitectura, mismas claves, pesos aleatorios sin entrenar).
  El clasificador puede ejecutarse desde su checkpoint local o consumirse como servicio
  independiente mediante `POLYSIGHT_API_CLASSIFICATION_API_URL`. La segmentación
  conserva su checkpoint local mientras se publica su API separada.
  Ver `../NOTES.md` para el detalle de qué se verificó y qué no (la ruta de
  segmentación nunca corrió contra pesos entrenados reales, porque `polysight-seg` no
  tiene un script de referencia con el cual comparar).

## Requisitos

- Python 3.11+
- [`uv`](https://docs.astral.sh/uv/) (mismo gestor que `polysight` y `polysight-seg`)

## Desarrollo (modo mock, sin checkpoints)

```bash
uv sync
uv run uvicorn polysight_api.app:app --host 127.0.0.1 --port 8000 --reload
```

El gateway queda disponible en `http://127.0.0.1:8000`. `frontend/` ya redirige `/api`
a este puerto en desarrollo (`vite.config.ts`), así que basta con:

```bash
# en frontend/
pnpm install
pnpm dev
```

para tener el frontend funcionando end-to-end contra este gateway, sin ningún
checkpoint real.

## Modo remote con API de clasificación separada

```bash
uv sync --extra remote

export POLYSIGHT_API_MODE=remote
export POLYSIGHT_API_CLASSIFICATION_API_URL=http://127.0.0.1:8101
export POLYSIGHT_API_SEGMENTATION_CHECKPOINT_PATH=/ruta/al/checkpoint-segmentacion.pt

uv run uvicorn polysight_api.app:app --host 127.0.0.1 --port 8000
```

Si segmentación todavía no está configurada, el gateway arranca degradado y conserva
la clasificación real. La respuesta de `/analyses` reporta cada servicio por separado.

## Modo remote con checkpoints locales

```bash
uv sync --extra remote

export POLYSIGHT_API_MODE=remote
export POLYSIGHT_API_CLASSIFICATION_CHECKPOINT_PATH=/ruta/a/best.pt
export POLYSIGHT_API_CLASSIFICATION_CHECKPOINT_SHA256=74aae659c028fc58a368f5a3f61a4c7875d1608a2cade0ade6da1ca5ebdb609c
export POLYSIGHT_API_SEGMENTATION_CHECKPOINT_PATH=/ruta/al/checkpoint-segmentacion.pt
export POLYSIGHT_API_SEGMENTATION_CHECKPOINT_SHA256=<sha256-del-checkpoint-de-segmentacion>

uv run uvicorn polysight_api.app:app --host 127.0.0.1 --port 8000
```

El checkpoint de segmentación requiere además un archivo sidecar
`<checkpoint>.pt.sha256` junto a él (formato `"<hash>  <nombre-del-archivo>\n"`), tal
como exige `polysight-seg/src/polysight_seg/training/checkpointing.py`.

Un checkpoint configurado con SHA-256 incorrecto impide el arranque. Un servicio no
configurado queda `unavailable`; nunca se reemplaza silenciosamente por datos mock.

## Pruebas

```bash
uv sync --extra remote  # necesario para las pruebas de inferencia real
uv run pytest
uv run ruff check src tests
```

Cubre:
- El contrato de `/health` y `/models` (`tests/test_contract.py`).
- Los 4 escenarios de `/analyses` en modo mock (`tests/test_analyses_scenarios.py`).
- Los errores de validación de imagen (`413/415/422`).
- El flujo completo en modo `remote` con checkpoints sintéticos, el estado degradado
  sin servicio y el fallo rápido por SHA-256 incorrecto
  (`tests/test_remote_inference.py`).
- El adaptador HTTP de la API de clasificación y la conservación del resultado parcial
  sin segmentación (`tests/test_classification_api.py`).

Los tests e2e de Playwright del frontend (`frontend/e2e/analysis.spec.ts`) corren
contra este gateway en modo mock — ver `frontend/README.md`.

## Estructura

```text
src/polysight_api/
├── app.py                  # FastAPI + lifespan (carga de modelos) + manejo de errores
├── routes.py                # /api/v1/health, /models, /analyses
├── remote_service.py         # orquesta clasificación + segmentación en paralelo (modo remote)
├── schemas.py                # Pydantic == schema.d.ts del frontend
├── settings.py                # configuración tipada (POLYSIGHT_API_*)
├── mock_data.py                # clases main16, generación de máscara sintética
├── mock_service.py              # arma AnalysisResponse según `scenario` (modo mock)
├── models_info.py                # metadatos oficiales de ambos modelos
└── inference/
    ├── classification.py          # mirror fiel de polysight/src/polysight/predict.py
    ├── classification_api.py      # cliente de la API independiente de clasificación
    └── segmentation.py             # escrito desde cero a partir de polysight-seg/*
docs/api-contract.md              # contrato HTTP, fuente de verdad = schema.d.ts del frontend
```

## Metodología de trabajo

Este repo forma parte del monorepo `polysight-app` y sigue la misma disciplina de
`polysight` y `polysight-seg`: ver `../AGENTS.md`, `../NOTES.md`, `../BACKLOG.md`,
`../PHASE_CURRENT.md` y `../CHANGELOG.md` en la raíz del monorepo.
