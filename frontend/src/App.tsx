import {
  ArrowClockwise,
  FileImage,
  Flask,
  UploadSimple,
  WarningCircle,
} from '@phosphor-icons/react';
import {ChangeEvent, DragEvent, useEffect, useRef, useState} from 'react';
import {analyzeImage, AppApiError, getHealth} from './api/client';
import {EvidenceLedger} from './components/EvidenceLedger';
import {ImageViewer} from './components/ImageViewer';
import type {GatewayHealth, RequestState} from './types';

const MAX_BYTES = 10 * 1024 * 1024;
const ACCEPTED_TYPES = new Set(['image/jpeg', 'image/png']);

export function App() {
  const inputRef = useRef<HTMLInputElement>(null);
  const [file, setFile] = useState<File | null>(null);
  const [previewUrl, setPreviewUrl] = useState<string | null>(null);
  const [request, setRequest] = useState<RequestState>({status: 'idle'});
  const [dragActive, setDragActive] = useState(false);
  const [health, setHealth] = useState<GatewayHealth | null>(null);
  const [selectionError, setSelectionError] = useState<string | null>(null);

  useEffect(() => {
    const controller = new AbortController();
    getHealth(controller.signal).then(setHealth).catch(() => setHealth(null));
    return () => controller.abort();
  }, []);

  useEffect(() => {
    return () => {
      if (previewUrl) URL.revokeObjectURL(previewUrl);
    };
  }, [previewUrl]);

  function chooseFile(nextFile: File) {
    setSelectionError(null);
    if (!ACCEPTED_TYPES.has(nextFile.type)) {
      setSelectionError('Use una imagen JPEG o PNG.');
      return;
    }
    if (nextFile.size > MAX_BYTES) {
      setSelectionError('La imagen supera el límite de 10 MiB.');
      return;
    }
    if (previewUrl) URL.revokeObjectURL(previewUrl);
    setFile(nextFile);
    setPreviewUrl(URL.createObjectURL(nextFile));
    setRequest({status: 'idle'});
  }

  function onInputChange(event: ChangeEvent<HTMLInputElement>) {
    const nextFile = event.target.files?.[0];
    if (nextFile) chooseFile(nextFile);
    event.target.value = '';
  }

  function onDrop(event: DragEvent<HTMLDivElement>) {
    event.preventDefault();
    setDragActive(false);
    const nextFile = event.dataTransfer.files?.[0];
    if (nextFile) chooseFile(nextFile);
  }

  async function runAnalysis() {
    if (!file) return;
    setRequest({status: 'loading'});
    try {
      const data = await analyzeImage(file);
      setRequest({status: 'success', data});
    } catch (error) {
      if (error instanceof AppApiError) {
        setRequest({status: 'error', message: error.message, code: error.code, retryable: error.retryable});
      } else {
        setRequest({status: 'error', message: 'No fue posible contactar el gateway.', code: 'ANALYSIS_FAILED', retryable: true});
      }
    }
  }

  const result = request.status === 'success' ? request.data : null;
  const isLoading = request.status === 'loading';
  const classificationState = health?.services.classification ?? 'unavailable';
  const segmentationState = health?.services.segmentation ?? 'unavailable';

  return (
    <main className="app-shell">
      <header className="masthead">
        <div className="brand-lockup">
          <Flask size={24} weight="regular" aria-hidden="true" />
          <strong>PolySight App</strong>
          <span>Análisis endoscópico académico</span>
        </div>
        <div className="masthead-status" aria-label="Estado del gateway">
          <span className={`live-state live-state--${classificationState}`}>Clasificación</span>
          <span className={`live-state live-state--${segmentationState}`}>Segmentación</span>
          {health?.mode === 'mock' ? <span className="simulation-mark">Simulación</span> : null}
        </div>
      </header>

      {!file || !previewUrl ? (
        <section className="intake" aria-labelledby="intake-title">
          <div className="intake-copy">
            <h1 id="intake-title">Examine la evidencia en un mismo campo.</h1>
            <p>
              La imagen se procesa de forma efímera. Cada servicio conserva su estado,
              resultado y limitaciones.
            </p>
            <dl className="intake-facts">
              <div><dt>Formatos</dt><dd>JPEG, PNG</dd></div>
              <div><dt>Límite</dt><dd>10 MiB</dd></div>
              <div><dt>Persistencia</dt><dd>Ninguna</dd></div>
            </dl>
          </div>
          <div
            className={`drop-field ${dragActive ? 'drop-field--active' : ''}`}
            onDragEnter={(event) => {event.preventDefault(); setDragActive(true);}}
            onDragOver={(event) => event.preventDefault()}
            onDragLeave={() => setDragActive(false)}
            onDrop={onDrop}
          >
            <FileImage size={54} weight="thin" aria-hidden="true" />
            <h2>Cargue una imagen endoscópica</h2>
            <p>Arrastre el archivo aquí o selecciónelo desde su equipo.</p>
            <button className="primary-action" type="button" onClick={() => inputRef.current?.click()}>
              <UploadSimple size={20} aria-hidden="true" />
              Seleccionar imagen
            </button>
            {selectionError ? <p className="selection-error" role="alert">{selectionError}</p> : null}
          </div>
        </section>
      ) : (
        <>
          <section className="analysis-heading">
            <div>
              <h1>Una imagen. Dos respuestas independientes.</h1>
            </div>
            <button className="primary-action" type="button" onClick={runAnalysis} disabled={isLoading}>
              {request.status === 'error' ? <ArrowClockwise size={20} aria-hidden="true" /> : <Flask size={20} aria-hidden="true" />}
              {isLoading ? 'Analizando' : request.status === 'error' ? 'Reintentar análisis' : 'Analizar imagen'}
            </button>
          </section>

          {request.status === 'error' ? (
            <div className="analysis-error" role="alert">
              <WarningCircle size={24} aria-hidden="true" />
              <div><strong>{request.code}</strong><p>{request.message}</p></div>
            </div>
          ) : null}

          <div className="analysis-grid">
            <ImageViewer
              previewUrl={previewUrl}
              filename={file.name}
              maskData={result?.segmentation.mask?.data}
              busy={isLoading}
              onReplace={() => inputRef.current?.click()}
            />
            <EvidenceLedger result={result} loading={isLoading} />
          </div>

          <footer className="evidence-footer">
            <div>
              <strong>Procedencia</strong>
              <span>{result?.classification.model?.display_name ?? 'Modelo de clasificación pendiente'}</span>
              <span>{result?.segmentation.model?.display_name ?? 'Modelo de segmentación pendiente'}</span>
            </div>
            <p>Uso académico. Los resultados no constituyen diagnóstico ni recomendación clínica.</p>
          </footer>
        </>
      )}

      <input
        ref={inputRef}
        className="visually-hidden"
        type="file"
        accept="image/jpeg,image/png"
        onChange={onInputChange}
        aria-label="Seleccionar imagen endoscópica"
      />
      <div className="visually-hidden" aria-live="polite">
        {isLoading ? 'Análisis en curso.' : result ? 'Análisis completado.' : selectionError ?? ''}
      </div>
    </main>
  );
}
