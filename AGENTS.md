# AGENTS.md — Agent Instructions

> Este archivo es el punto de entrada de cada sesión.
> Léelo primero, siempre, antes de hacer cualquier otra cosa.

---

## Qué es este proyecto

`polysight-app` es el monorepo que reúne la **interfaz** del proyecto PolySight
(CCPG1044, ESPOL, Grupo 11): el cliente web (`frontend/`, React/Vite, creado por Owuen
Yagual) y el gateway HTTP que lo conecta con los modelos entrenados (`backend/`, FastAPI).
No entrena modelos ni contiene datasets — solo sirve inferencias de checkpoints ya
congelados que viven en los repos `polysight` (clasificación) y `polysight-seg`
(segmentación).

Este repo nació de la fusión de dos repos independientes:
- `frontend/` = copia íntegra de `https://github.com/OwuenYagual/polysight-frontend`
  (código sin modificar; el historial de git de ese repo no se trajo, por decisión
  explícita de trabajar como monorepo con un único historial desde aquí en adelante).
- `backend/` = `polysight-api`, construido en este mismo hilo de trabajo (Fase 1 en
  modo mock, luego ampliado con inferencia real).

---

## Archivos de orquestación del proyecto — qué es cada uno

| Archivo | Propósito | Quién lo edita |
|---|---|---|
| `AGENTS.md` | Instrucciones del agente (este archivo) | Solo el humano |
| `NOTES.md` | Notas de contexto del proyecto | Humano (agente lee) |
| `BACKLOG.md` | Lista de fases del proyecto en orden — el mapa general | Agente agrega, humano aprueba |
| `PHASE_CURRENT.md` | Fase activa con tareas específicas y estado — una fase a la vez | Agente reescribe cada sesión |
| `CHANGELOG.md` | Log permanente de decisiones y acciones tomadas — con el porqué | Agente solo agrega, nunca edita entradas pasadas |
| `backend/docs/api-contract.md` | Contrato HTTP exacto (fuente de verdad = `frontend/src/api/schema.d.ts`) | Agente, siempre validado contra el schema del frontend |

---

## Cómo leer el contexto al inicio de cada sesión

`AGENTS.md` → `NOTES.md` → `BACKLOG.md` → `PHASE_CURRENT.md` → `CHANGELOG.md`.

---

## Regla de oro sobre `frontend/`

El código de `frontend/` es de Owuen. No se modifica su lógica ni sus componentes desde
este repo salvo que él mismo lo pida explícitamente. El contrato que expone
`frontend/src/api/schema.d.ts` es la fuente de verdad para todo lo que se construye en
`backend/` — nunca al revés.

## Regla de oro sobre checkpoints

Ningún archivo `.pt`/`.pth` se versiona en este repo. El código de inferencia real
(`backend/src/polysight_api/inference/`) debe funcionar en cuanto se coloque un
checkpoint válido en la ruta configurada — pero mientras no exista ese checkpoint, el
modo `remote` debe fallar explícitamente, nunca simular un resultado real.

---

## Cómo funciona BACKLOG.md / PHASE_CURRENT.md / CHANGELOG.md

Mismo patrón que `polysight` y `polysight-seg`: `BACKLOG.md` es el mapa de fases
(`[ ]` pendiente, `[~]` en progreso, `[x]` completada, `[blocked]` bloqueada con razón).
`PHASE_CURRENT.md` contiene solo las tareas de la fase activa, se reescribe al cambiar
de fase. `CHANGELOG.md` es un log append-only, entradas nuevas al tope, nunca se edita
el pasado.

## Flujo de trabajo con Git

Rama `dev` de integración, un branch por fase (`chore/<descripcion-corta>`), commits
atómicos, merge `--no-ff` a `dev` al cerrar cada fase, `main` reservada para releases
estables — igual que `polysight` y `polysight-seg`.

## Principios generales

- **Elaboración progresiva.** Las fases bloqueadas se documentan como tal, nunca se
  ocultan ni se simulan como completas.
- **Una fase a la vez.**
- **Preguntar antes de asumir.** Cualquier ambigüedad sobre el contrato se resuelve
  releyendo `frontend/src/api/schema.d.ts`, nunca inventando campos nuevos.
- **Los cambios son trazables** — cada decisión relevante va a `CHANGELOG.md`.
