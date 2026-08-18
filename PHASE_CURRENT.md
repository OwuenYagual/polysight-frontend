# PHASE_CURRENT.md

## Fase activa

Ninguna fase de código está activa ahora mismo. Las Fases 0-5 y 7 de `BACKLOG.md` están
completas. Solo queda la Fase 6 (notebook y empaquetado del `.zip` de entrega).

La Fase 7 desacopló clasificación del proceso del gateway: PolySight App consume ahora
la API auditada en `http://127.0.0.1:8101`, mantiene segmentación independiente y
devuelve resultados parciales cuando uno de los servicios no está disponible.

## Estado real al cierre de este bloque de trabajo (2026-08-18, segunda parte)

Christian entregó los dos checkpoints reales (`polysight-class.zip` y
`polysight-seg.zip`). Se verificaron y se corrió la inferencia real de punta a punta:

- **Clasificación — prueba de paridad formal, aprobada.** SHA-256 del checkpoint
  coincide exactamente con el documentado. Se corrieron 16 imágenes reales de
  HyperKvasir (una por clase de `main16`) por `polysight-predict` (CLI original) y por
  el gateway en modo `remote`: **coincidencia exacta en las 16** (clase y probabilidad
  idénticas hasta 6 decimales). 15/16 coinciden además con la clase real de la imagen.
- **Segmentación — verificación de plausibilidad visual, aprobada con una limitación
  documentada.** El checkpoint no traía su sidecar `.sha256` obligatorio; se generó
  localmente a partir del hash real del archivo (sin hash oficial publicado contra el
  cual contrastarlo, a diferencia de clasificación). Metadatos internos del `.pt`
  (época 22, run MLflow, Dice de validation) coinciden exactamente con lo documentado.
  Sobre una imagen real con pólipo, la máscara delimitó correctamente la lesión visible
  (cobertura 1.58%). Sobre una imagen sin pólipo (`cecum`), cobertura 0.0% (buen
  control negativo). Sobre una imagen fuera de dominio (`z-line`, tracto superior sin
  pólipo), se detectó un **falso positivo** de 17.8% de cobertura — limitación real del
  alcance del modelo (solo entrenado con pólipos de colon de Kvasir-SEG), ahora
  documentada en el reporte y en `BACKLOG.md`.
- No se dispuso de una máscara oficial de Kvasir-SEG con ground truth en este entorno,
  así que la verificación de segmentación no es una prueba de paridad numérica
  (Dice/IoU) como sí se logró para clasificación — es una inspección visual de
  plausibilidad sobre 3 imágenes reales.
- No fue necesario cambiar ninguna línea de código de inferencia: se colocaron los
  archivos `.pt` en las rutas configuradas por variables de entorno y todo funcionó tal
  como estaba previsto desde que se escribió el código.
- Se extrajeron además 16 imágenes reales de HyperKvasir (una por clase de `main16`)
  como conjunto de ejemplos para el `.zip` de entrega (rubrica, ítem b) — quedan
  disponibles junto a los resultados de esta verificación.

## Qué permanece fuera del repositorio (a propósito)

- Los dos checkpoints reales (~48 MB y ~294 MB) **no se commitean** — quedan en la
  máquina local de quien los tenga, y se referencian por variables de entorno. Ver la
  regla de oro sobre checkpoints en `AGENTS.md`.

## Pendiente real

- Fase 6: notebook y empaquetado final del `.zip` de entrega (código, ejemplos,
  interfaz, póster).
- Si se quiere una validación más rigurosa de segmentación: conseguir una imagen de
  Kvasir-SEG con su máscara oficial para una comparación píxel a píxel (Dice/IoU)
  directa, ya que las imágenes usadas en esta verificación fueron de HyperKvasir
  (dataset de clasificación, sin máscara de referencia).
