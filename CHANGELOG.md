# CHANGELOG.md

> Log append-only. Entradas nuevas al tope. Nunca se edita una entrada pasada.

## 2026-08-18 — Fases 2-5: inferencia real completa (código), verificada con checkpoints sintéticos

- Se reestructuró el proyecto en monorepo único (`frontend/` + `backend/`, un solo
  historial de git), fusionando el `polysight-frontend` de Owuen (sin modificar) y el
  `polysight-api` construido en Fase 1, por decisión explícita del usuario.
- Se implementó el código de inferencia real completo para clasificación
  (`backend/src/polysight_api/inference/classification.py`, mirror de
  `polysight/src/polysight/predict.py`) y segmentación
  (`backend/src/polysight_api/inference/segmentation.py`, escrito desde cero a partir
  de `polysight-seg/src/polysight_seg/models/factory.py` y sus configs), la
  orquestación paralela (`backend/src/polysight_api/remote_service.py`), el arranque
  con carga única de modelos y fail-fast (`backend/src/polysight_api/app.py` vía
  `lifespan`), y el conmutador mock/remote en `routes.py`.
- Se creó `backend/tests/test_remote_inference.py` con checkpoints **sintéticos**
  (arquitectura y claves reales, pesos aleatorios) para probar el flujo completo sin
  necesitar los `.pt` reales, que aún no existen en ningún repo ni carpeta accesible.
- **Verificación ejecutada, no solo escrita**: `uv sync --extra remote`,
  `uv run pytest -v` (13/13 pasaron), `uv run ruff check` (0 errores tras corregir 7
  hallazgos), y una prueba manual adicional con un servidor `uvicorn` real (modo mock
  y modo remote) probado con `curl`, confirmando que `POST /api/v1/analyses` responde
  correctamente fuera del entorno de pytest.
- **Por qué esto no cierra Fase 2 ni Fase 3 como "verificadas contra realidad"**: el
  checkpoint sintético prueba que el código no tiene errores mecánicos (carga,
  forward pass, forma de la respuesta) — no prueba que las predicciones vayan a ser
  correctas con pesos entrenados reales. Eso requiere la prueba de paridad contra
  `polysight-predict` (clasificación) y una validación manual contra Kvasir-SEG
  (segmentación), ambas pendientes hasta recibir los checkpoints reales.
- Se creó `BACKLOG.md`, `PHASE_CURRENT.md` y este `CHANGELOG.md` a nivel de monorepo
  (antes solo existían `AGENTS.md` y `NOTES.md`), y se reescribió `backend/README.md`
  para reflejar la nueva estructura de monorepo y el estado real de Fases 2-5.

## 2026-08-18 — Fase 0 y Fase 1: bootstrap y modo mock

- Se creó `polysight-api` (ahora `backend/` de este monorepo) desde cero: estructura
  del proyecto, archivos de orquestación (`AGENTS.md`/`NOTES.md`/`BACKLOG.md`/
  `PHASE_CURRENT.md`/`CHANGELOG.md` de ese repo original, luego reemplazados por los
  de nivel de monorepo al fusionar), `docs/api-contract.md`.
- Se implementaron los esquemas Pydantic espejando `frontend/src/api/schema.d.ts`, los
  tres endpoints (`/health`, `/models`, `/analyses`) en modo simulado, y el parámetro
  `scenario` para pruebas de fallo parcial, replicando exactamente lo que esperan los
  tests e2e de Playwright del frontend (`e2e/analysis.spec.ts`).
- Verificado con `pytest` (8 tests) y manualmente contra un servidor `uvicorn` real.
