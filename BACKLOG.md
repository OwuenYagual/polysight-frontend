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
`[x]` **Completada y verificada contra el checkpoint real** (2026-08-18).
`backend/src/polysight_api/inference/classification.py` es un mirror fiel de
`polysight/src/polysight/predict.py`, `model.py` y `data/dataset.py`: carga única del
checkpoint al arranque (`lifespan` de `app.py`), verificación de SHA-256 opcional,
softmax + top-3 vía `torch.topk` (matemáticamente no puede repetir clase), mapeo a
`rank`/`class_id`/`label`/`probability`.
**Prueba de paridad ejecutada:** se recibió `best.pt` (`main16-baseline-seed42`) de
Christian; su SHA-256 coincide exactamente con el documentado
(`74aae659c028fc58a368f5a3f61a4c7875d1608a2cade0ade6da1ca5ebdb609c`). Se corrieron 16
imágenes reales de HyperKvasir (una por clase de `main16`) tanto por el CLI original
`polysight-predict` como por el gateway en modo `remote`: **las 16 coinciden de forma
exacta** (clase y probabilidad idénticas hasta 6 decimales) entre ambos caminos. 15/16
además coinciden con la etiqueta real de la imagen (la única discrepancia,
`ulcerative-colitis-grade-1` predicha como `bbps-0-1`, es consistente con las
limitaciones de desempeño por clase ya documentadas en la Sección 6 del reporte, no un
error de la interfaz).

## Fase 3 — Servicio de inferencia real: segmentación
`[x]` **Completada; verificada visualmente contra el checkpoint real** (2026-08-18),
sin ground truth de Kvasir-SEG disponible para una prueba de paridad numérica formal —
ver limitación documentada abajo.
`backend/src/polysight_api/inference/segmentation.py` se escribió desde cero (no existe
un `predict.py` equivalente en `polysight-seg`), a partir de
`polysight-seg/src/polysight_seg/models/factory.py` (arquitectura U-Net/ResNet-34),
`configs/models/unet-resnet34.yaml` y `configs/data/kvasir-seg.yaml` (entrada 256×256,
normalización ImageNet, umbral 0.5), y del formato de checkpoint estricto de
`polysight-seg/src/polysight_seg/training/checkpointing.py` (sidecar `.sha256`,
`schema_version`, `kind`).
**Verificación realizada:** se recibió el checkpoint de segmentación (época 22, run
MLflow `5fdf1b9929ec443da426c6442d9e20f1`, Dice de validation 0.8977634135250631,
confirmado leyendo los metadatos internos del propio archivo `.pt`, que coinciden
exactamente con lo documentado en `NOTES.md`). No traía su sidecar `.sha256`; se generó
localmente a partir del hash real del archivo recibido (no hay un hash oficial
publicado contra el cual contrastarlo, a diferencia de clasificación). Se corrió sobre
imágenes reales de HyperKvasir: sobre una imagen de la clase `polyps`, la máscara
delimitó correctamente una lesión visible en la imagen (cobertura 1.58%, ubicación
visualmente correcta); sobre `cecum` (sin pólipo visible), la cobertura fue 0.0% (buen
control negativo). **Limitación detectada y documentada:** sobre `z-line` (imagen de
tracto superior sin pólipo, fuera del dominio de Kvasir-SEG), el modelo generó un falso
positivo con 17.8% de cobertura — el segmentador solo fue entrenado con imágenes que
contienen pólipos de colon, por lo que no debe aplicarse a criterio propio sobre
hallazgos de otro tipo sin advertir este riesgo al usuario.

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

### Qué quedaba pendiente en Fases 2-5 (ya resuelto el 2026-08-18)
- ~~Recibir `best.pt` de clasificación~~ — recibido, SHA-256 verificado, coincide
  exactamente con el documentado.
- ~~Recibir el checkpoint de segmentación~~ — recibido; no traía sidecar `.sha256`, se
  generó localmente a partir del hash real del archivo (ver nota de Fase 3: sin hash
  oficial publicado contra el cual contrastarlo, a diferencia de clasificación).
- ~~Correr la prueba de paridad de clasificación~~ — ejecutada con 16 imágenes reales
  de HyperKvasir, coincidencia exacta 16/16 entre `polysight-predict` y el gateway.
- ~~Validar manualmente al menos una segmentación~~ — ejecutada; resultado visualmente
  correcto sobre una imagen con pólipo real y buen control negativo sobre una imagen
  sin pólipo, pero **sin una máscara de Kvasir-SEG real contra la cual contrastar en
  píxeles** (no se dispone de esa máscara en este entorno) — por lo tanto esta
  validación es de plausibilidad visual, no una prueba de paridad numérica formal como
  la de clasificación. Se detectó y documentó además un falso positivo fuera de
  dominio (ver Fase 3).
- No fue necesario cambiar ninguna línea de código de inferencia para esto — se
  colocaron los archivos y funcionó, tal como estaba previsto.

### Pendiente real ahora
- Los checkpoints reales (~48 MB y ~294 MB) **no deben commitearse al repositorio**
  (ver `.gitignore` y la regla de oro de `AGENTS.md`); cada quien que quiera correr el
  modo `remote` localmente debe colocarlos aparte y apuntar las variables de entorno
  hacia ellos.
- Conseguir, si se quiere una validación más rigurosa de segmentación, una imagen de
  Kvasir-SEG con su máscara oficial para una comparación píxel a píxel (Dice/IoU)
  directa — actualmente solo se validó con imágenes de HyperKvasir (clasificación),
  que no tienen máscara de referencia.

## Fase 6 — Notebook y empaquetado final del `.zip` de entrega
`[ ]` Pendiente, deliberadamente no iniciada.
El PDF de requisitos exige un notebook Jupyter/Colab como parte del `.zip` de entrega.
Qué debe contener ese notebook para el gateway (¿demo de los endpoints?, ¿solo
referencia a los notebooks de entrenamiento de `polysight`/`polysight-seg`?) se define
en una sesión aparte, una vez el equipo tenga los checkpoints reales y haya corrido las
pruebas de paridad de Fase 2-3.

## Fase 7 — API de clasificación desacoplada
`[x]` Completada y probada.
El gateway puede consumir `polysight` mediante su contrato HTTP en lugar de cargar el
checkpoint directamente. El modo `remote` conserva resultados parciales y arranca en
estado degradado cuando segmentación todavía no está configurada.
