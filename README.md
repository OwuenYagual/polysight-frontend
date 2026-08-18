# PolySight App

Interfaz web para el proyecto PolySight (CCPG1044 — Inteligencia Artificial, Grupo 11):
un cliente web (`frontend/`) y un gateway HTTP (`backend/`) que combinan los dos
modelos entrenados por el equipo — el clasificador de hallazgos gastrointestinales
(EfficientNet-B0, repositorio [`polysight`](../polysight)) y el segmentador de pólipos
(U-Net/ResNet-34, repositorio [`polysight-seg`](../polysight-seg)) — en un único
resultado consultable por un usuario final. Es el entregable "interfaz desarrollada,
no la consola" que exige el `.zip` de entrega del curso.

Este repositorio **no entrena ni evalúa modelos**. Los pipelines de entrenamiento y
evaluación viven en `polysight` y `polysight-seg`, cada uno con su propia
documentación, `AGENTS.md` y `CHANGELOG.md`. `polysight-app` solo consume los
checkpoints ya entrenados (archivos `.pt`) y los expone a través de una interfaz.

## Autoría

- **Cliente web** (`frontend/`) — diseño e implementación de Owuen Alex Yagual
  Panimboza. Copiado íntegro a este monorepo sin modificaciones de diseño (ver
  commit `6226de7`); todo lo que se ve en pantalla es su trabajo original.
- **Gateway HTTP** (`backend/`) — implementación de Erick Danilo Armijos Romero,
  con asistencia de Claude (Anthropic) documentada en `CHANGELOG.md` y en el Anexo
  de sesiones con herramientas de IA del reporte final.
- **Modelos consumidos** (no incluidos en este repositorio): clasificación por
  Christian Manuel Bueno Parrales (`polysight`); segmentación, ver
  `polysight-seg`.

## Arquitectura

```
Usuario → frontend/ (React + TypeScript + Vite)
             │  POST /api/v1/analyses
             │  GET  /api/v1/health, /api/v1/models
             ▼
          backend/ (FastAPI, Python)
             │
             ├── modo mock    → datos representativos, sin PyTorch ni checkpoints
             └── modo remote  → inferencia real (PyTorch), en paralelo:
                    ├── clasificación (mismo comportamiento que polysight-predict)
                    └── segmentación (misma arquitectura que polysight-seg)
```

El contrato HTTP entre ambos lo genera el cliente (`frontend/src/api/schema.d.ts`,
vía `openapi-typescript`) y es la fuente de verdad que el gateway debe cumplir — no
al revés. El detalle completo está en la Sección 10 ("Interfaz de usuario") del
reporte final y en `backend/README.md`.

## Estado de verificación

Verificado de punta a punta contra los checkpoints reales del equipo (no solo con
checkpoints sintéticos):

- **Clasificación — prueba de paridad formal, aprobada.** El SHA-256 del checkpoint
  coincide exactamente con el documentado. 16 imágenes reales de HyperKvasir (una por
  clase de `main16`) procesadas por `polysight-predict` (CLI original) y por este
  gateway en modo `remote` **coinciden de forma exacta las 16** (clase y probabilidad
  idénticas hasta 6 decimales).
- **Segmentación — verificación de plausibilidad visual, aprobada con una limitación
  documentada.** Metadatos internos del checkpoint (época, run de MLflow, Dice de
  validation) coinciden con lo documentado. Delimita correctamente pólipos reales,
  produce cobertura 0% en imágenes sin pólipo (control negativo correcto), y produce
  un falso positivo verificado sobre una imagen fuera de su dominio de entrenamiento
  (un hallazgo de tracto superior sin pólipo) — limitación real del alcance del
  modelo, no un error de la interfaz. No se logró una prueba de paridad numérica
  (Dice/IoU) por falta de una imagen de Kvasir-SEG con máscara oficial en el entorno
  de desarrollo.
- **13/13 pruebas automatizadas** (`pytest`, modo mock con checkpoints sintéticos) y
  `ruff check` sin hallazgos.

Detalle completo: `CHANGELOG.md`, `PHASE_CURRENT.md` y la Sección 10.4 del reporte
final (`polysight_reporte_final_v5.pdf`).

## Cómo probarlo (para el profesor o cualquier revisor)

**Requiere los checkpoints entrenados** (`best.pt` de clasificación y de
segmentación), que por su tamaño (~48 MB y ~294 MB) y por la regla del curso de no
versionar pesos, **no están incluidos en este repositorio**. Sin ellos, el gateway
puede levantarse igual en **modo `mock`** (datos representativos, sin inferencia
real) para inspeccionar la interfaz sin necesidad de los pesos.

Con los checkpoints disponibles, en Windows/PowerShell:

```powershell
cd polysight-app
# 1. Backend — instala dependencias y arranca el gateway en http://127.0.0.1:8000
.\iniciar-backend.ps1

# 2. Frontend (en otra terminal) — instala dependencias y arranca el cliente web
.\iniciar-frontend.ps1
```

`iniciar-backend.ps1` lee las rutas de los checkpoints desde `backend/.env` (no
versionado, ver `backend/.env.example` para el formato) — no hace falta pegar
variables de entorno a mano. La guía paso a paso completa, con capturas de los
mensajes esperados y solución de problemas comunes, está en
`GUIA_PROBAR_INTERFAZ.md` (en la carpeta superior del proyecto entregado).

En Linux/macOS, el equivalente manual:

```bash
cd backend && uv sync --extra remote && uv run uvicorn polysight_api.app:app --port 8000
cd frontend && pnpm install && pnpm dev
```

## Estructura del repositorio

| Ruta | Contenido |
|---|---|
| `frontend/` | Cliente web (React/TypeScript/Vite), autoría de Owuen Yagual. |
| `backend/` | Gateway HTTP (FastAPI), modos `mock` y `remote`. |
| `iniciar-backend.ps1`, `iniciar-frontend.ps1` | Scripts de arranque automatizado (Windows). |
| `AGENTS.md`, `NOTES.md` | Contexto y convenciones del proyecto para retomar el trabajo. |
| `BACKLOG.md` | Mapa de fases del proyecto (0 a 6). |
| `PHASE_CURRENT.md` | Estado real más reciente, con la evidencia de verificación. |
| `CHANGELOG.md` | Historial completo de decisiones, en orden cronológico. |

## Historial de git

Este repositorio se fusionó en un solo historial de Git por decisión explícita del
equipo, para simplificar la entrega como un `.zip` único del curso (frontend y
backend en un mismo monorepo, en vez de dos repositorios separados con submódulos).
Los checkpoints `.pt` y el archivo `backend/.env` nunca se versionan (ver
`.gitignore` en cada carpeta).
