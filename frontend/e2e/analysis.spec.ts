import AxeBuilder from '@axe-core/playwright';
import {expect, test} from '@playwright/test';
import {readFileSync} from 'node:fs';

const fixture = readFileSync('e2e/fixture.png');

test('analiza una imagen y permite controlar la máscara', async ({page}, testInfo) => {
  await page.goto('/');
  await page.getByLabel('Seleccionar imagen endoscópica').setInputFiles('e2e/fixture.png');
  await page.getByRole('button', {name: 'Analizar imagen'}).click();

  await expect(page.getByText('Pólipo teñido')).toBeVisible();
  await expect(page.getByText('PNG registrada')).toBeVisible();
  const maskButton = page.getByRole('button', {name: 'Máscara visible'});
  await expect(maskButton).toHaveAttribute('aria-pressed', 'true');

  if (testInfo.project.name === 'desktop') {
    await page.setViewportSize({width: 1536, height: 1024});
    await page.screenshot({path: '../.impeccable/review/hero-repro.png', fullPage: true});
    await page.setViewportSize({width: 1440, height: 1000});
  }
  await page.screenshot({
    path: `../.impeccable/review/${testInfo.project.name}.png`,
    fullPage: true,
  });

  await maskButton.click();
  await expect(page.getByRole('button', {name: 'Máscara oculta'})).toBeVisible();
});

test('la navegación principal funciona con teclado', async ({page}) => {
  await page.goto('/');
  await page.keyboard.press('Tab');
  await expect(page.getByRole('button', {name: 'Seleccionar imagen', exact: true})).toBeFocused();
});

test('el resultado no presenta infracciones automáticas de accesibilidad', async ({page}) => {
  await page.goto('/');
  await page.getByLabel('Seleccionar imagen endoscópica').setInputFiles('e2e/fixture.png');
  await page.getByRole('button', {name: 'Analizar imagen'}).click();
  await expect(page.getByText('Pólipo teñido')).toBeVisible();

  const audit = await new AxeBuilder({page}).analyze();
  expect(audit.violations).toEqual([]);
});

test('conserva clasificación cuando segmentación falla', async ({page, request}) => {
  const partial = await request.post('http://127.0.0.1:8000/api/v1/analyses', {
    multipart: {
      image: {name: 'fixture.png', mimeType: 'image/png', buffer: fixture},
      scenario: 'segmentation',
    },
  });
  await page.route('**/api/v1/analyses', (route) => route.fulfill({response: partial}));

  await page.goto('/');
  await page.getByLabel('Seleccionar imagen endoscópica').setInputFiles('e2e/fixture.png');
  await page.getByRole('button', {name: 'Analizar imagen'}).click();

  await expect(page.getByText('Pólipo teñido')).toBeVisible();
  await expect(page.getByText('El servicio de segmentación simulado no está disponible.')).toBeVisible();
});

test('conserva segmentación cuando clasificación falla', async ({page, request}) => {
  const partial = await request.post('http://127.0.0.1:8000/api/v1/analyses', {
    multipart: {
      image: {name: 'fixture.png', mimeType: 'image/png', buffer: fixture},
      scenario: 'classification',
    },
  });
  await page.route('**/api/v1/analyses', (route) => route.fulfill({response: partial}));

  await page.goto('/');
  await page.getByLabel('Seleccionar imagen endoscópica').setInputFiles('e2e/fixture.png');
  await page.getByRole('button', {name: 'Analizar imagen'}).click();

  await expect(page.getByText('PNG registrada')).toBeVisible();
  await expect(page.getByText('El servicio de clasificación simulado no está disponible.')).toBeVisible();
});

test('reemplazar la imagen limpia el resultado anterior', async ({page}) => {
  await page.goto('/');
  const input = page.getByLabel('Seleccionar imagen endoscópica');
  await input.setInputFiles('e2e/fixture.png');
  await page.getByRole('button', {name: 'Analizar imagen'}).click();
  await expect(page.getByText('Pólipo teñido')).toBeVisible();

  await page.getByRole('button', {name: 'Reemplazar imagen'}).click();
  await input.setInputFiles({name: 'reemplazo.png', mimeType: 'image/png', buffer: fixture});

  await expect(page.getByText('reemplazo.png')).toBeVisible();
  await expect(page.getByText('Pólipo teñido')).not.toBeVisible();
});
