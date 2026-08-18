import {ArrowsLeftRight, Eye, EyeSlash} from '@phosphor-icons/react';
import {useState} from 'react';

interface ImageViewerProps {
  previewUrl: string;
  filename: string;
  maskData?: string | null;
  busy: boolean;
  onReplace: () => void;
}

export function ImageViewer({previewUrl, filename, maskData, busy, onReplace}: ImageViewerProps) {
  const [maskVisible, setMaskVisible] = useState(true);
  const [opacity, setOpacity] = useState(58);
  const [compare, setCompare] = useState(100);
  const hasMask = Boolean(maskData);

  return (
    <section className="viewer-section" aria-labelledby="viewer-title">
      <div className="viewer-heading">
        <div>
          <h2 id="viewer-title">Imagen analizada</h2>
          <p>{filename}</p>
        </div>
        <button className="text-action" type="button" onClick={onReplace} disabled={busy}>
          Reemplazar imagen
        </button>
      </div>

      <div className="image-plate" aria-busy={busy}>
        <span className="register register--tl" aria-hidden="true" />
        <span className="register register--tr" aria-hidden="true" />
        <span className="register register--bl" aria-hidden="true" />
        <span className="register register--br" aria-hidden="true" />
        <img src={previewUrl} alt="Imagen endoscópica cargada para análisis" />
        {hasMask && maskVisible ? (
          <div className="mask-clip" style={{clipPath: `inset(0 ${100 - compare}% 0 0)`}}>
            <img
              className="mask-layer"
              src={`data:image/png;base64,${maskData}`}
              alt="Máscara de segmentación simulada superpuesta"
              style={{opacity: opacity / 100}}
            />
          </div>
        ) : null}
        {hasMask && maskVisible && compare < 100 ? (
          <span className="compare-line" style={{left: `${compare}%`}} aria-hidden="true" />
        ) : null}
        {busy ? (
          <div className="developing-state" role="status">
            <span className="developing-line" />
            <span>Consultando ambos servicios</span>
          </div>
        ) : null}
      </div>

      <div className="viewer-controls" aria-label="Controles de visualización">
        <button
          type="button"
          className="control-button"
          disabled={!hasMask}
          aria-pressed={maskVisible}
          onClick={() => setMaskVisible((current) => !current)}
        >
          {maskVisible ? <Eye size={20} aria-hidden="true" /> : <EyeSlash size={20} aria-hidden="true" />}
          {maskVisible ? 'Máscara visible' : 'Máscara oculta'}
        </button>
        <label className="range-control">
          <span>Opacidad</span>
          <input
            type="range"
            min="0"
            max="100"
            value={opacity}
            disabled={!hasMask || !maskVisible}
            onChange={(event) => setOpacity(Number(event.target.value))}
          />
          <output>{opacity}%</output>
        </label>
        <label className="range-control range-control--compare">
          <ArrowsLeftRight size={20} aria-hidden="true" />
          <span>Comparación</span>
          <input
            aria-label="Posición de comparación antes y después"
            type="range"
            min="0"
            max="100"
            value={compare}
            disabled={!hasMask || !maskVisible}
            onChange={(event) => setCompare(Number(event.target.value))}
          />
        </label>
      </div>
    </section>
  );
}
