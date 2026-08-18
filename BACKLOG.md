# BACKLOG.md — Mapa de fases del monorepo `polysight-app`

> `[ ]` pendiente · `[~]` en progreso · `[x]` completada · `[blocked]` bloqueada (con razón)

## Fase 0 — Bootstrap del repositorio
`[x]` Completada.
Estructura del monorepo (`frontend/` + `backend/`), archivos de orquestación
(`AGENTS.md`, `NOTES.md`, `BACKLOG.md`, `PHASE_CURRENT.md`, `CHANGELOG.md`),
`backend/docs/api-contract.md` como contrato versionado.

## Fase 1 — Contrato + modo mock
`[x]` Completada y probada.
`backend/src/polysight_api/{schemas,app,routes,mock_data,mock_service}.py` implementan
`GET /api/v1/health`, `GET /api/v1/models`, `POST /api/v1/analyses` con datos
simulados y soporte del parámetro `scenario` (`none/classification/segmentation/both`),
igual a lo que esperan los tests e2e de Playwright del frontend
(`frontend/e2e/analysis.spec.ts`). Validado con `backend/tests/test_contract.py` y
`backend/tests/test_analyses_scenarios.py` (8 tests, todos en verde).

## Fase 2 — Servicio de inferencia real: clasificación
`[x]` Código completo e implementado. **Sin verificar contra checkpoint real** —
ver "Qué queda pendiente" más abajo.
`backend/src/polysight_api/inference/classification.py` es un mirror fiel de
`polysight/src/polysight/predict.py`, `model.py` y `data/dataset.py`: carga única del
checkpoint al arranque (`lifespan` de `app.py`), verificación de SHA-256 opcional,
softmax + top-3 vía `torch.topk` (matemáticamente no puede repetir clase), mapeo a
`rank`/`class_id`/`label`/`probability`.
Probado con un checkpoint **sintético** (arquitectura y claves idénticas a las reales,
pesos aleatorios sin entrenar) — confirma que el código carga, ejecuta el forward pass
y produce una respuesta con la forma correcta, no que las predicciones sean correctas.

## Fase 3 — Servicio de inferencia real: segmentación
`[x]` Código completo e implementado. **Sin verificar contra checkpoint real ni
contra ningún resultado de referencia** — ver "Qué queda pendiente".
`backend/src/polysight_api/inference/segmentation.py` se escribió desde cero (no existe
un `predict.py` equivalente en `polysight-seg`), a partir de
`polysight-seg/src/polysight_seg/models/factory.py` (arquitectura U-Net/ResNet-34),
`configs/models/unet-resnet34.yaml` y `configs/data/kvasir-seg.yaml` (entrada 256×256,
normalización ImageNet, umbral 0.5), y del formato de checkpoint estricto de
`polysight-seg/src/polysight_seg/training/checkpointing.py` (sidecar `.sha256`,
`schema_version`, `kind`). Probado igual que clasificación, con checkpoint sintético.

## Fase 4 — Orquestación combinada `/analyses` en modo `remote`
`[x]` Completada y probada de punta a punta.
`backend/src/polysight_api/remote_service.py` ejecuta clasificación y segmentación en
paralelo (`asyncio.gather` + `asyncio.to_thread`), captura errores por servicio sin que
uno tumbe al otro (mismo contrato `status` que el modo mock). `routes.py` conmuta entre
mock y remote según `settings.mode`. Verificado con `backend/tests/test_remote_inference.py`
(TestClient) y además con un servidor `uvicorn` real levantado manualmente contra
checkpoints sintéticos — `POST /api/v1/analyses` devolvió una respuesta completa y
válida (3 predicciones sin clases repetidas, ordenadas por probabilidad descendente,
máscara PNG base64 de 256×256, `coverage_ratio` en rango).

## Fase 5 — Configuración, conmutador mock/remote y documentación de arranque
`[x]` Completada.
`backend/src/polysight_api/settings.py` tipado con `pydantic-settings`
(`POLYSIGHT_API_MODE`, rutas y hashes de ambos checkpoints,
`POLYSIGHT_API_SEGMENTATION_THRESHOLD`, `POLYSIGHT_API_MAX_IMAGE_MB`). `app.py` usa
`lifespan` para fallar rápido al arrancar en modo `remote` si falta cualquier
checkpoint o si el SHA-256 no coincide, en vez de degradar silenciosamente a datos
simulados. `backend/README.md` actualizado con instrucciones de arranque en ambos
modos.

### Qué queda pendiente en Fases 2-5 (lo único bloqueado por checkpoints)
- Recibir `best.pt` de clasificación (`main16-baseline-seed42`,
  SHA-256 `74aae659c028fc58a368f5a3f61a4c7875d1608a2cade0ade6da1ca5ebdb609c`) de
  Christian y colocarlo en la ruta configurada.
- Recibir el checkpoint de segmentación final (época 22, run MLflow
  `5fdf1b9929ec443da426c6442d9e20f1`) junto a su sidecar `.sha256`.
- Correr la prueba de paridad obligatoria de clasificación contra `polysight-predict`
  (mismo input, mismo output) antes de confiar en el resultado.
- Validar manualmente al menos una predicción de segmentación contra una máscara
  conocida de Kvasir-SEG — no hay script de referencia, así que esta validación manual
  es el único control de calidad posible antes de la entrega final.
- Ninguna línea de código debería necesitar cambiar para esto — es, exactamente,
  "colocar el archivo y correr".

## Fase 6 — Notebook y empaquetado final del `.zip` de entrega
`[ ]` Pendiente, deliberadamente no iniciada.
El PDF de requisitos exige un notebook Jupyter/Colab como parte del `.zip` de entrega.
Qué debe contener ese notebook para el gateway (¿demo de los endpoints?, ¿solo
referencia a los notebooks de entrenamiento de `polysight`/`polysight-seg`?) se define
en una sesión aparte, una vez el equipo tenga los checkpoints reales y haya corrido las
pruebas de paridad de Fase 2-3.
