# NOTES

## Contexto del proyecto

PolySight es el proyecto final del curso CCPG1044 (Inteligencia Artificial, ESPOL,
Grupo 11). Consta de cuatro repositorios en total; este monorepo (`polysight-app`) reúne
los dos que forman la interfaz:

- `polysight` — clasificación de hallazgos gastrointestinales (EfficientNet-B0,
  HyperKvasir). Modelo final: `main16-baseline-seed42`
  (SHA-256 `74aae659c028fc58a368f5a3f61a4c7875d1608a2cade0ade6da1ca5ebdb609c`).
- `polysight-seg` — segmentación de pólipos (U-Net/ResNet-34, Kvasir-SEG). Checkpoint
  ganador: época 22, run MLflow `5fdf1b9929ec443da426c6442d9e20f1`, Dice de validation
  0,8977634135250631. **El equipo aún no ha evaluado este checkpoint sobre test.**
- `polysight-frontend` (aquí, `frontend/`) — cliente React/Vite de Owuen Yagual. Define
  el contrato HTTP completo que `backend/` debe cumplir.
- `polysight-api` (aquí, `backend/`) — gateway FastAPI que combina ambos modelos para
  el frontend.

## Historial de esta fusión

Este repo se creó fusionando `polysight-frontend` (clonado tal cual, sin modificar su
código) y `polysight-api` (ya construido con el modo mock completo, Fase 1) en un único
monorepo con un solo historial de git, por decisión explícita del usuario: más simple de
entregar como un solo `.zip` para el curso, aunque se pierde el historial de commits
separado de cada repo original (ese historial sigue existiendo en los repos de GitHub
originales de cada uno, por si hace falta consultarlo).

## Arquitectura de inferencia real (Fases 2-5)

**Clasificación** (`backend/src/polysight_api/inference/classification.py`): mirror
fiel de `polysight/src/polysight/predict.py`, `polysight/src/polysight/model.py` y
`polysight/src/polysight/data/dataset.py` — softmax + top-3 con `torch.topk`,
EfficientNet-B0 con cabeza `Dropout(0.2)+Linear`, transform
`Resize(256) -> CenterCrop(224) -> ToTensor -> Normalize(ImageNet)`. El checkpoint tiene
el formato simple de `predict.py`: dict con claves `classes`, `config`, `model_state`.

**Segmentación** (`backend/src/polysight_api/inference/segmentation.py`): no existe un
`predict.py` equivalente en `polysight-seg`, así que este código se escribió desde cero
a partir de `polysight-seg/src/polysight_seg/models/factory.py`
(`segmentation_models_pytorch.Unet`, encoder `resnet34`, `in_channels=3`, `classes=1`,
sin activación — logits crudos), `configs/models/unet-resnet34.yaml`
(postprocesamiento `sigmoid_then_threshold`, umbral inicial 0.5) y
`configs/data/kvasir-seg.yaml` + `src/polysight_seg/data/transforms.py`
(entrada 256×256, normalización ImageNet, sin augmentación en test). El formato del
checkpoint sigue el esquema más estricto de
`polysight-seg/src/polysight_seg/training/checkpointing.py`: requiere un archivo
sidecar `<checkpoint>.sha256`, `schema_version: 1`, `kind: "polysight-training-checkpoint"`
y clave `model_state`. **Esta ruta de código nunca se ha probado contra un checkpoint
real** — no hay forma de hacer una prueba de paridad porque no existe ningún script de
referencia en `polysight-seg` con el cual comparar. Se probó únicamente con un
checkpoint sintético de arquitectura idéntica pero pesos aleatorios (ver
`backend/tests/test_remote_inference.py`), que confirma que el código carga, ejecuta un
forward pass y postprocesa sin errores — no que los resultados sean correctos.

## Dónde están (o no) los checkpoints

Ninguno de los dos está disponible en este entorno de trabajo a la fecha. Ver
`BACKLOG.md` para el estado de las fases bloqueadas por esta razón.

## Convenciones de nombres

- Paquete backend: `polysight_api` (`backend/src/polysight_api/`).
- Variables de entorno con prefijo `POLYSIGHT_API_`.
- Gestor de paquetes backend: `uv`. Frontend: `pnpm` (ver `frontend/README.md`).

## Decisiones registradas

- 2026-08-18: fusión de `polysight-frontend` + `polysight-api` en monorepo único,
  decisión explícita del usuario (frente a la alternativa de mantener dos repos con
  git submodules o carpetas separadas con historiales propios).
- 2026-08-18: se implementa el código de inferencia real completo (Fases 2-5) aunque no
  existan checkpoints, para que la única pieza faltante al recibir los `.pt` sea
  colocarlos en la ruta configurada — nunca se simula un resultado real sin un
  checkpoint verificado.
