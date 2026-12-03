import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFile } from 'node:fs/promises';
import { publicationConfig, publicApiUrl, publicUrl } from '../shared/site.mjs';

test('preview needs no destinations and cannot claim indexing', () => {
  assert.deepEqual(publicationConfig({}), {
    siteUrl: '', patientAppEnabled: false, patientUrl: '', providerAccessEnabled: false, providerUrl: '', apiUrl: '', indexable: false,
    testerIntakeEnabled: false, privacyController: '', privacyAddress: '', privacyEmail: '',
    privacyReady: false,
    supportEmail: '',
    testerNoticeVersion: 'android-testers-2026-09-v1',
  });
  assert.throws(() => publicationConfig({ PRUEVIA_INDEXABLE: 'true' }));
});
test('tester intake fails closed without reviewed privacy and API settings', () => {
  assert.equal(publicApiUrl('http://127.0.0.1:8787'), 'http://127.0.0.1:8787');
  assert.throws(() => publicApiUrl('http://api.example.com'));
  assert.throws(() => publicationConfig({ PRUEVIA_TESTER_INTAKE_ENABLED: 'true' }));
  const config = publicationConfig({
    PRUEVIA_TESTER_INTAKE_ENABLED: 'true',
    PRUEVIA_API_URL: 'https://api.example.com',
    PRUEVIA_PRIVACY_CONTROLLER: 'Pruevia Responsable',
    PRUEVIA_PRIVACY_ADDRESS: 'Domicilio revisado, Puebla',
    PRUEVIA_PRIVACY_EMAIL: 'privacidad@example.com',
  });
  assert.equal(config.testerIntakeEnabled, true);
  assert.equal(config.apiUrl, 'https://api.example.com');
});
test('destinations reject unsafe protocols, credentials and tracking', () => {
  for (const url of ['javascript:alert(1)', 'http://example.com', 'https://user:pass@example.com', 'https://example.com?token=x', 'https://example.com#token=x', 'https://example.com:444']) assert.throws(() => publicUrl(url));
});
test('local app destinations are allowed only on loopback during development', () => {
  const config = publicationConfig({
    PRUEVIA_PATIENT_APP_ENABLED: 'true',
    PRUEVIA_PATIENT_URL: 'http://127.0.0.1:8080',
    PRUEVIA_PRIVACY_CONTROLLER: 'Pruevia Responsable',
    PRUEVIA_PRIVACY_ADDRESS: 'Domicilio revisado, Puebla',
    PRUEVIA_PRIVACY_EMAIL: 'privacidad@example.com',
    PRUEVIA_PROVIDER_ACCESS_ENABLED: 'true',
    PRUEVIA_PROVIDER_URL: 'http://localhost:8080',
    PRUEVIA_SUPPORT_EMAIL: 'soporte@example.com',
  });
  assert.equal(config.patientUrl, 'http://127.0.0.1:8080');
  assert.equal(config.providerUrl, 'http://localhost:8080');
  assert.equal(config.supportEmail, 'soporte@example.com');
  assert.throws(() => publicationConfig({ PRUEVIA_PATIENT_APP_ENABLED: 'true', PRUEVIA_PATIENT_URL: 'http://example.com' }));
  assert.throws(() => publicationConfig({ PRUEVIA_SUPPORT_EMAIL: 'not-an-email' }));
});
test('provider access stays closed unless its explicit release gate is enabled', () => {
  const closed = publicationConfig({ PRUEVIA_PROVIDER_URL: 'https://app.example.com' });
  assert.equal(closed.providerAccessEnabled, false);
  assert.equal(closed.providerUrl, '');
  assert.throws(() => publicationConfig({ PRUEVIA_PROVIDER_ACCESS_ENABLED: 'true' }));
});
test('indexable landing requires its site origin and patient release requires privacy contact', () => {
  assert.throws(() => publicationConfig({ PRUEVIA_SITE_URL: 'https://example.com/path' }));
  assert.throws(() => publicationConfig({ PRUEVIA_INDEXABLE: 'true' }));
  assert.equal(publicationConfig({ PRUEVIA_SITE_URL: 'https://example.com/', PRUEVIA_INDEXABLE: 'true' }).siteUrl, 'https://example.com');
  assert.throws(() => publicationConfig({ PRUEVIA_PATIENT_APP_ENABLED: 'true', PRUEVIA_PATIENT_URL: 'https://app.example.com' }));
  assert.equal(publicationConfig({
    PRUEVIA_PATIENT_APP_ENABLED: 'true',
    PRUEVIA_PATIENT_URL: 'https://app.example.com',
    PRUEVIA_PRIVACY_CONTROLLER: 'Responsable Pruevia',
    PRUEVIA_PRIVACY_ADDRESS: 'Domicilio revisado, Puebla',
    PRUEVIA_PRIVACY_EMAIL: 'privacidad@example.com',
  }).patientUrl, 'https://app.example.com');
});

test('SEO routes read the validated nested publication config', async () => {
  const robots = await readFile(new URL('../server/routes/robots.txt.ts', import.meta.url), 'utf8');
  const sitemap = await readFile(new URL('../server/routes/sitemap.xml.ts', import.meta.url), 'utf8');
  assert.match(robots, /config\.public\.publication/);
  assert.match(sitemap, /config\.public\.publication/);
  assert.doesNotMatch(robots, /config\.public\.indexable/);
  assert.doesNotMatch(sitemap, /config\.public\.indexable/);
});

test('integral privacy notice covers pilot data, purposes, Play transfer and ARCO', async () => {
  const notice = await readFile(new URL('../app/pages/privacidad.vue', import.meta.url), 'utf8');
  for (const required of [
    'Responsable y contacto',
    'Búsquedas y órdenes en la aplicación',
    'Fotografías y lectura de órdenes',
    'Convocatoria Android y proveedores',
    'Servicios externos y datos técnicos',
    'Cómo ejercer tus derechos',
    'Cambios al aviso',
  ]) assert.match(notice, new RegExp(required));
  assert.match(notice, /puede revelar información de salud/);
  assert.match(notice, /Google aplicará sus propios términos/);
  assert.match(notice, /No envíes recetas, diagnósticos, resultados ni imágenes médicas por formularios de testers/);
});

test('closed pilot still renders a disabled recruitment form', async () => {
  const page = await readFile(new URL('../app/pages/prueba-android.vue', import.meta.url), 'utf8');
  assert.match(page, /Convocatoria cerrada:/);
  assert.match(page, /:disabled="!available \|\| submitting"/);
  assert.match(page, /Registro aún no disponible/);
});

test('pilot progress waits for a complete active cohort before day one', async () => {
  const page = await readFile(new URL('../app/pages/prueba-android.vue', import.meta.url), 'utf8');
  assert.match(page, /const targetCount = ref\(20\)/);
  assert.match(page, /const testDurationDays = ref\(21\)/);
  assert.match(page, /Día \{\{ testDay \}\} de \{\{ testDurationDays \}\}/);
  assert.match(page, /los \{\{ testDurationDays \}\} días comenzarán cuando las \{\{ targetCount \}\} hayan activado el acceso/);
  assert.doesNotMatch(page, /play\.google\.com/);
});

test('terms of use state source, staleness, non-affiliation and correction path', async () => {
  const terms = await readFile(new URL('../app/pages/terminos.vue', import.meta.url), 'utf8');
  for (const required of [
    'De dónde viene la información',
    'puede no estar actualizada',
    'nunca se considera gratuito',
    'no está afiliada',
    'Corrección y retiro de información',
    'aviso de privacidad',
  ]) assert.match(terms, new RegExp(required));
  const footer = await readFile(new URL('../app/pages/index.vue', import.meta.url), 'utf8');
  assert.match(footer, /to="\/terminos"/);
});
