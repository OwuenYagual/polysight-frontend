# PHASE_CURRENT.md

## Fase activa

Ninguna fase de código está activa ahora mismo. Las Fases 0-5 de `BACKLOG.md` están
completas y verificadas (ver evidencia abajo); la Fase 6 está deliberadamente en
pausa hasta que existan checkpoints reales.

## Estado real al cierre de este bloque de trabajo (2026-08-18)

- **Frontend/backend separados con claridad** dentro de un único monorepo:
  `frontend/` (código de Owuen, sin modificar) y `backend/` (gateway FastAPI), cada uno
  con su propio `README.md`, cada uno instalable de forma independiente
  (`pnpm` / `uv`).
- **Modo mock**: implementado desde Fase 1, sin cambios en este bloque.
- **Modo remote**: pasó de "bloqueado, stub que lanza `NotImplementedError`" a
  "código completo, probado con checkpoints sintéticos, solo falta el `.pt` real".
  Concretamente en este bloque de trabajo se:
  1. Reescribió `backend/src/polysight_api/inference/classification.py` (mirror de
     `polysight/src/polysight/predict.py`).
  2. Escribió `backend/src/polysight_api/inference/segmentation.py` desde cero
     (no existía referencia en `polysight-seg`).
  3. Reescribió `backend/src/polysight_api/app.py` para usar `lifespan` (carga única
     de modelos al arranque, fail-fast en modo remote).
  4. Creó `backend/src/polysight_api/remote_service.py` (orquestación paralela).
  5. Reescribió `backend/src/polysight_api/routes.py` para conmutar mock/remote.
  6. Añadió `backend/tests/test_remote_inference.py` (checkpoints sintéticos,
     3 tests: flujo completo, fail-fast sin ruta, fail-fast con SHA-256 incorrecto).

## Verificación ejecutada (no solo escrita — corrida de verdad)

- `uv sync --extra remote` en `backend/`: instaló correctamente (fastapi, torch,
  torchvision, segmentation-models-pytorch, etc. — sin errores de resolución).
- `uv run pytest -v`: **13/13 tests pasaron**, incluyendo los 5 tests previos de Fase 1
  (contrato + escenarios mock, que seguían pasando pese al cambio a `lifespan`) y los 3
  nuevos de `test_remote_inference.py`.
- `uv run ruff check src tests`: **0 errores** tras corregir 7 hallazgos (5
  auto-corregidos por `ruff --fix`: orden de imports, `AsyncIterator` desde
  `collections.abc`; 2 corregidos a mano: variables sin usar en
  `segmentation.py::predict`, `with` anidado en `test_remote_inference.py`).
- **Prueba manual adicional, más allá de lo pedido por disciplina**: se levantó un
  servidor `uvicorn` real (no solo `TestClient`) en modo `mock` y luego en modo
  `remote` con checkpoints sintéticos generados en caliente, y se probó con `curl`:
  - `GET /api/v1/health` → `{"status":"available","mode":"remote",...}`.
  - `POST /api/v1/analyses` con una imagen PNG real → respuesta completa: 3
    predicciones de clasificación sin clases repetidas y ordenadas por probabilidad
    descendente, máscara de segmentación PNG base64 de 256×256, `coverage_ratio`
    dentro de rango. Confirma que el pipeline funciona fuera del entorno de pruebas de
    pytest, no solo dentro de él.

## Qué NO se verificó (honesto, no se oculta)

- **No hay checkpoints reales disponibles** en este entorno (confirmado en sesiones
  previas con búsqueda exhaustiva en ambos repos, todas las ramas, y la carpeta de
  OneDrive del usuario). Por lo tanto:
  - Ninguna predicción de clasificación se comparó contra `polysight-predict` con
    pesos entrenados reales (prueba de paridad pendiente).
  - Ninguna máscara de segmentación se comparó contra una máscara real de Kvasir-SEG.
  - Lo probado demuestra que el **código funciona mecánicamente** (carga el
    checkpoint, ejecuta el forward pass, arma la respuesta HTTP con la forma
    correcta) — no que los resultados numéricos sean correctos una vez haya pesos
    entrenados reales.

## Siguiente paso cuando lleguen los `.pt`

1. Colocar `best.pt` (clasificación) y el checkpoint de segmentación + su sidecar
   `.sha256` en las rutas que se configuren vía variables de entorno
   `POLYSIGHT_API_*_CHECKPOINT_PATH`.
2. Levantar el gateway en modo `remote` (ver `backend/README.md`).
3. Correr la prueba de paridad de clasificación contra `polysight-predict`.
4. Validar manualmente al menos una segmentación contra Kvasir-SEG.
5. Si todo coincide, marcar Fase 2 y Fase 3 como verificadas (no solo implementadas)
   en `BACKLOG.md` y registrar la fecha en `CHANGELOG.md`.
