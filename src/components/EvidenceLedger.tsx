import {Info, Warning} from '@phosphor-icons/react';
import type {AnalysisResponse} from '../types';
import {ServiceStatus} from './ServiceStatus';

interface EvidenceLedgerProps {
  result: AnalysisResponse | null;
  loading: boolean;
}

function percent(value: number | undefined): string {
  return value == null ? '0%' : `${Math.round(value * 100)}%`;
}

export function EvidenceLedger({result, loading}: EvidenceLedgerProps) {
  const classification = result?.classification;
  const segmentation = result?.segmentation;
  return (
    <aside className="evidence-ledger" aria-labelledby="evidence-title">
      <div className="ledger-head">
        <h2 id="evidence-title">Evidencia del análisis</h2>
        {result?.mock ? <span className="simulation-mark">Simulación</span> : null}
      </div>

      <div className="service-pair">
        <ServiceStatus
          label="Clasificación"
          state={loading ? 'pending' : classification?.status ?? 'pending'}
          duration={classification?.duration_ms}
        />
        <ServiceStatus
          label="Segmentación"
          state={loading ? 'pending' : segmentation?.status ?? 'pending'}
          duration={segmentation?.duration_ms}
        />
      </div>

      <section className="ranking" aria-labelledby="ranking-title">
        <h3 id="ranking-title">Clasificación top 3</h3>
        {classification?.predictions ? (
          <ol>
            {classification.predictions.map((prediction) => (
              <li key={prediction.class_id}>
                <span className="rank-number">{prediction.rank}</span>
                <div className="rank-label">
                  <strong>{prediction.label}</strong>
                  <span>{prediction.class_id}</span>
                </div>
                <data value={prediction.probability}>{percent(prediction.probability)}</data>
              </li>
            ))}
          </ol>
        ) : classification?.error ? (
          <div className="inline-error" role="alert">
            <Warning size={20} aria-hidden="true" />
            <p>{classification.error.message}</p>
          </div>
        ) : (
          <p className="ledger-empty">El top 3 aparecerá después del análisis.</p>
        )}
      </section>

      <section className="segmentation-summary" aria-labelledby="segmentation-title">
        <h3 id="segmentation-title">Salida de segmentación</h3>
        {segmentation?.mask ? (
          <dl>
            <div><dt>Máscara</dt><dd>PNG registrada</dd></div>
            <div><dt>Umbral</dt><dd>{segmentation.mask.threshold.toFixed(2)}</dd></div>
            <div><dt>Cobertura simulada</dt><dd>{percent(segmentation.coverage_ratio)}</dd></div>
          </dl>
        ) : segmentation?.error ? (
          <div className="inline-error" role="alert">
            <Warning size={20} aria-hidden="true" />
            <p>{segmentation.error.message}</p>
          </div>
        ) : (
          <p className="ledger-empty">La máscara aparecerá sobre la imagen.</p>
        )}
      </section>

      <div className="academic-note">
        <Info size={21} aria-hidden="true" />
        <p>Clasificación y segmentación responden preguntas distintas. Ninguna salida constituye diagnóstico.</p>
      </div>
    </aside>
  );
}
