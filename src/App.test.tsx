import {cleanup, render, screen, waitFor} from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import {afterEach, beforeEach, describe, expect, it, vi} from 'vitest';
import {App} from './App';

const health = {
  status: 'available',
  mode: 'mock',
  services: {classification: 'available', segmentation: 'available'},
};

const analysis = {
  request_id: 'request-1',
  mock: true,
  image: {filename: 'example.png', content_type: 'image/png', width: 80, height: 60, size_bytes: 100},
  classification: {
    status: 'available',
    model: {id: 'main16', version: '0.1.0', task: 'classification', display_name: 'PolySight main16', metrics: {}, limitations: []},
    predictions: [
      {rank: 1, class_id: 'dyed-lifted-polyps', label: 'Pólipo teñido', probability: 0.78},
      {rank: 2, class_id: 'cecum', label: 'Ciego', probability: 0.14},
      {rank: 3, class_id: 'pylorus', label: 'Píloro', probability: 0.05},
    ],
    duration_ms: 120,
    warning: 'Uso académico.',
  },
  segmentation: {
    status: 'available',
    model: {id: 'seg', version: 'contract', task: 'segmentation', display_name: 'PolySight Seg', metrics: {}, limitations: []},
    mask: {encoding: 'png_base64', data: 'iVBORw0KGgo=', width: 80, height: 60, threshold: 0.5},
    coverage_ratio: 0.12,
    duration_ms: 180,
    warning: 'Simulación.',
  },
};

describe('PolySight App', () => {
  beforeEach(() => {
    vi.stubGlobal('fetch', vi.fn()
      .mockResolvedValueOnce({ok: true, json: async () => health})
      .mockResolvedValueOnce({ok: true, json: async () => analysis}));
  });

  afterEach(() => {
    cleanup();
    vi.unstubAllGlobals();
  });

  it('carga una imagen y presenta ambos resultados', async () => {
    const user = userEvent.setup({applyAccept: false});
    render(<App />);
    const file = new File(['image'], 'example.png', {type: 'image/png'});

    await user.upload(screen.getByLabelText('Seleccionar imagen endoscópica'), file);
    await user.click(screen.getByRole('button', {name: 'Analizar imagen'}));

    expect(await screen.findByText('Pólipo teñido')).toBeInTheDocument();
    expect(screen.getByText('PNG registrada')).toBeInTheDocument();
    expect(screen.getAllByText('Simulación').length).toBeGreaterThan(0);
    await waitFor(() => expect(fetch).toHaveBeenCalledTimes(2));
  });

  it('explica formatos no admitidos antes de enviar', async () => {
    const user = userEvent.setup({applyAccept: false});
    render(<App />);
    const file = new File(['gif'], 'example.gif', {type: 'image/gif'});
    await user.upload(screen.getByLabelText('Seleccionar imagen endoscópica'), file);
    expect(screen.getByRole('alert')).toHaveTextContent('Use una imagen JPEG o PNG.');
    expect(fetch).toHaveBeenCalledTimes(1);
  });
});
