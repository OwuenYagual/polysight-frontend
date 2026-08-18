# Contrato HTTP — fuente de verdad

Este contrato está copiado y explicado desde
`polysight-frontend/src/api/schema.d.ts` (generado por `openapi-typescript` a partir del
gateway). **Ese archivo, en el repo del frontend, es la fuente de verdad original.** Si
alguna vez este documento y `schema.d.ts` difieren, gana `schema.d.ts` y hay que
actualizar este archivo y el código de `polysight-api` — nunca al revés.

## Endpoints

| Método | Ruta | Propósito |
|---|---|---|
| `GET` | `/api/v1/health` | Estado consolidado del gateway y de cada servicio |
| `GET` | `/api/v1/models` | Metadatos de los modelos de clasificación y segmentación |
| `POST` | `/api/v1/analyses` | Analiza una imagen con ambos modelos y devuelve un resultado combinado |

## `GET /api/v1/health` → `GatewayHealth`

```json
{
  "status": "available",
  "mode": "mock",
  "services": {
    "classification": "available",
    "segmentation": "available"
  }
}
```

`status` es `"available" | "degraded"`. `mode` es `"mock" | "remote"`. Cada servicio en
`services` es un `ServiceState`: `"available" | "unavailable" | "timeout" | "invalid_response"`.

## `GET /api/v1/models` → `ModelsResponse`

```json
{
  "mode": "mock",
  "mock": true,
  "classification": {
    "id": "main16-baseline-seed42",
    "version": "1",
    "task": "classification",
    "display_name": "PolySight Clasificación (main16)",
    "metrics": {"macro_f1_test": 0.8521002634453307, "accuracy_test": 0.9191597708465945},
    "limitations": ["Uso académico — no constituye diagnóstico."]
  },
  "segmentation": {
    "id": "unet-resnet34-baseline",
    "version": "1",
    "task": "segmentation",
    "display_name": "PolySight Segmentación (U-Net/ResNet-34)",
    "metrics": {"dice_validation": 0.8977634135250631},
    "limitations": [
      "Uso académico — no constituye diagnóstico.",
      "El conjunto de test de segmentación aún no ha sido evaluado."
    ]
  }
}
```

## `POST /api/v1/analyses` → `AnalysisResponse`

Request: `multipart/form-data` con campo `image` (binario) y campo opcional `scenario`
(`"none" | "classification" | "segmentation" | "both"`, por defecto `"none"`). `scenario`
**solo tiene efecto en modo mock** — sirve para que el frontend pruebe fallos parciales
sin depender de que el modelo real falle de verdad.

Response `200`:

```json
{
  "request_id": "a26f...",
  "mock": true,
  "image": {
    "filename": "imagen.png",
    "content_type": "image/png",
    "width": 1536,
    "height": 1024,
    "size_bytes": 812345
  },
  "classification": {
    "status": "available",
    "model": { "...": "ModelInfo" },
    "predictions": [
      {"rank": 1, "class_id": "dyed-lifted-polyps", "label": "Pólipo teñido", "probability": 0.92},
      {"rank": 2, "class_id": "cecum", "label": "Ciego", "probability": 0.05},
      {"rank": 3, "class_id": "pylorus", "label": "Píloro", "probability": 0.01}
    ],
    "duration_ms": 84.3,
    "warning": "Resultado experimental; no está validado para uso clínico."
  },
  "segmentation": {
    "status": "available",
    "model": { "...": "ModelInfo" },
    "mask": {"encoding": "png_base64", "data": "iVBORw0...", "width": 256, "height": 256, "threshold": 0.5},
    "coverage_ratio": 0.184,
    "duration_ms": 132.7,
    "warning": "Resultado experimental; no está validado para uso clínico."
  }
}
```

Reglas importantes:

- `predictions` viene ordenada de mayor a menor probabilidad, **nunca con clases
  repetidas** (es una propiedad estructural del top-k sobre un vector de probabilidades
  por clase — ver `polysight/src/polysight/predict.py`).
- `classification` y `segmentation` son independientes: si uno falla (`status` distinto
  de `"available"`, con `error` poblado), el otro debe seguir devolviendo su resultado
  normalmente. Esto es lo que validan los tests
  `polysight-frontend/e2e/analysis.spec.ts` ("conserva clasificación cuando segmentación
  falla" y viceversa).
- La máscara siempre se codifica como PNG sin pérdida en base64 (`encoding: "png_base64"`),
  nunca JPEG.

Errores (`ErrorEnvelope`, códigos HTTP `413`, `415`, `422`):

```json
{"error": {"code": "IMAGE_TOO_LARGE", "message": "...", "retryable": false}}
```

Códigos válidos: `UNSUPPORTED_MEDIA_TYPE`, `IMAGE_TOO_LARGE`, `INVALID_IMAGE`,
`ANALYSIS_FAILED`.
