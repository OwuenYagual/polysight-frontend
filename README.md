# PolySight Frontend

Interfaz web académica de PolySight para visualizar, en una sola superficie,
resultados de clasificación y segmentación de imágenes endoscópicas.

Este repositorio contiene exclusivamente el cliente React. No incluye modelos,
checkpoints, PyTorch, FastAPI, tokens ni lógica de inferencia.

## Requisitos

- Node.js 20 o posterior
- pnpm 10

## Desarrollo

```powershell
pnpm install
pnpm dev
```

La aplicación estará disponible en `http://127.0.0.1:5173`. Durante el desarrollo,
Vite redirige las solicitudes `/api` a `http://127.0.0.1:8000`; el gateway de
PolySight debe ejecutarse por separado para analizar imágenes.

## Verificación

```powershell
pnpm check
pnpm test
pnpm build
```

Las pruebas Playwright de integración requieren que el gateway compatible esté
disponible localmente:

```powershell
pnpm e2e
```

## Contrato consumido

Los tipos del gateway están versionados en `src/api/schema.d.ts`. El navegador envía
la imagen únicamente a `POST /api/v1/analyses`; las URLs y credenciales de los modelos
pertenecen al servidor y nunca deben añadirse a este repositorio.

## Alcance

- Carga y validación inicial de JPEG/PNG.
- Visor con máscara, opacidad y comparación antes/después.
- Top-3 de clasificación y métricas de segmentación.
- Resultados parciales y estados independientes por servicio.
- Diseño responsive, navegación por teclado y movimiento reducido.

Uso académico. Los resultados no constituyen diagnóstico ni recomendación clínica.
