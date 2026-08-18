# CHANGELOG.md

> Log append-only. Entradas nuevas al tope. Nunca se edita una entrada pasada.

## 2026-08-18 08:42 -0500 — Clasificación desacoplada mediante API HTTP

- Añadido un cliente validado para `POST /v1/classifications`, con timeout, token
  opcional, detección JPEG/PNG y rechazo de respuestas top-3 incompatibles.
- El gateway selecciona la API externa mediante
  `POLYSIGHT_API_CLASSIFICATION_API_URL`; conserva como alternativa el checkpoint
  local existente.
- El modo `remote` permite disponibilidad parcial: clasificación puede operar aunque
  segmentación aún no esté configurada, sin sustituir resultados por datos mock.
- La carga local de clasificación usa `weights_only=True` para reducir la superficie
  de deserialización del checkpoint.
- Añadidas pruebas del adaptador HTTP, del estado degradado y de la respuesta parcial;
  la suite y Ruff pasan antes de publicar.

## 2026-08-18 — Automatización del arranque local (sin pegar variables de entorno)

- Se agregaron `iniciar-backend.ps1` e `iniciar-frontend.ps1` en la raíz del
  monorepo: cada uno instala/actualiza dependencias (`uv sync --extra remote` /
  `pnpm install`) y arranca el servidor correspondiente con un solo comando.
- Se generó `backend/.env` (excluido de git por `.gitignore`, igual que los
  checkpoints) con `POLYSIGHT_API_MODE=remote` y las rutas reales de los
  checkpoints del usuario ya cargadas, para que `pydantic-settings` las lea
  automáticamente al arrancar. Antes había que pegar 4 líneas de
  `$env:POLYSIGHT_API_...` en PowerShell cada sesión; ahora no es necesario.
- Se reescribió `GUIA_PROBAR_INTERFAZ.md` para reflejar el nuevo flujo de 2
  comandos, y se agregó una sección de preguntas frecuentes aclarando (a) que el
  frontend nunca fue modificado respecto al diseño original entregado por Owuen
  (verificado: un solo commit copió `frontend/` íntegro y ningún commit posterior
  tocó `frontend/src/`), y (b) por qué `cecum.jpg` no muestra máscara de
  segmentación (0% de cobertura es el resultado correcto — imagen sin pólipo — no
  un error; el rectángulo verde visible en esa imagen es un overlay del propio
  video del endoscopio, ya incrustado en el `.jpg` original de HyperKvasir, no
  algo generado por PolySight).
- Lo único que sigue sin poder automatizarse es la existencia física de los
  archivos `.pt`: no se pueden empaquetar en git por tamaño (~48 MB y ~294 MB) ni
  por la regla de oro de `AGENTS.md`, así que el usuario debe tenerlos una vez en
  su carpeta de Descargas antes de la primera ejecución.

## 2026-08-18 — Fases 2-3: verificación con checkpoints reales (parity test)

- Christian entregó los checkpoints reales: `best.pt` de clasificación (SHA-256
  verificado contra el documentado en `polysight/docs/fastapi-api-handoff.md`) y
  `best.pt` de segmentación (época 22, run MLflow `5fdf1b9929ec443da426c6442d9e20f1`,
  confirmado leyendo los metadatos internos del propio checkpoint).
- El checkpoint de segmentación no traía su sidecar `.sha256` obligatorio (exigido por
  `polysight-seg/checkpointing.py`); se generó localmente a partir del hash real del
  archivo recibido. A diferencia de clasificación, no existe un hash oficial publicado
  contra el cual contrastar este archivo — se confía en que es el checkpoint correcto
  por coincidir exactamente en época, run de MLflow y métricas con lo documentado.
- Se extrajeron 16 imágenes reales de HyperKvasir (una por clase de `main16`) desde
  `hyper-kvasir-labeled-images.zip` (ya en poder del equipo, con licencia CC BY 4.0) y
  se corrieron por dos caminos independientes: el CLI original `polysight-predict` y
  el gateway en modo `remote`. **Las 16 coincidieron de forma exacta** (clase y
  probabilidad idénticas hasta 6 decimales) — es la prueba de paridad que quedaba
  pendiente desde la Fase 2. 15/16 coincidieron además con la clase real de la imagen.
- Se corrió segmentación real sobre varias de esas imágenes: resultado correcto y
  visualmente plausible sobre una imagen con pólipo (`polyps.jpg`, cobertura 1.58% en
  la región correcta) y control negativo correcto sobre una sin pólipo (`cecum.jpg`,
  cobertura 0.0%). Se detectó un falso positivo al aplicar el segmentador fuera de su
  dominio (`z-line.jpg`, hallazgo de tracto superior sin pólipo, 17.8% de cobertura
  espuria) — se documenta como limitación real del alcance del modelo, no como un
  error de la interfaz.
- No se dispuso de una máscara oficial de Kvasir-SEG con ground truth en este entorno,
  así que la verificación de segmentación es de plausibilidad visual, no una prueba de
  paridad numérica (Dice/IoU) formal como sí se logró para clasificación.
- Los dos checkpoints reales permanecen fuera del control de versiones (no se
  commitean), tal como exige la regla de oro de `AGENTS.md`.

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
