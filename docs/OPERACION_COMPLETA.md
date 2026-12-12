# Operación completa de Pruevia (medical-search-platform)

Un solo documento para levantar todo, saber qué hace cada variable de entorno, cómo se conecta cada servicio y dónde
viven los accesos. Vigente al **11-dic-2026**. Profundiza en: [AGENT_HANDOFF.md](AGENT_HANDOFF.md) (arranque rápido y
camino de los datos), [ENVIRONMENT.md](ENVIRONMENT.md) (reglas de variables), [OPERATIONS_GUIDE.md](OPERATIONS_GUIDE.md)
(comprobaciones), [CURRENT_STATE.md](CURRENT_STATE.md) (estado) y [AGENTS.md](../AGENTS.md) (reglas permanentes).

> **Aquí no hay secretos.** Cada uno dice *dónde vive*. Nunca imprimas ni copies valores reales.

---

## 1. Mapa del sistema

```
Pacientes  ──▶ app.pruevia.com.mx          (pruevia-patient · Flutter web/PWA)  ┐
Público    ──▶ pruevia.com.mx              (pruevia-landing · Nuxt generado)     │
Proveedores──▶ proveedores.pruevia.com.mx  (pruevia-providers · Flutter)         ├─▶ api.pruevia.com.mx (pruevia-api · Worker TS)
Equipo     ──▶ admin.pruevia.com.mx        (pruevia-admin · Vue, tras Cloudflare Access) ┘        │   crons 17 * * * * y 17 14 1 * *
                                                                                                  │   rate limits (5) + Workers AI (OCR)
                                                                                                  ▼
                                                                          Supabase (Postgres + Auth + RLS) · proyecto ymtcmfgwuzdqtsbuvzqf
                                                                                                  ▲
Collectors (Python, este PC los lunes) ── capturan laboratorios ── publican evidencia ── ofertas exactas ── cola de revisión clínica
```

Todo corre en **Cloudflare Workers** (5 workers) y **Supabase** (un solo proyecto autorizado). No hay servidores propios.
`apps/ocr-service` y `apps/document-scanner` tienen `Dockerfile` para correr aparte (OCR local y job privado de correo).

---

## 2. Requisitos en tu PC

| Herramienta | Versión | Nota |
|---|---|---|
| Node | 24 de Laragon (`C:\laragon\bin\nodejs\node-v24.19.0-win-x64`) | No el 14 global. CI usa 22 (api/admin) y 24 (landing). |
| npm | `npm.cmd` en PowerShell | PowerShell 5.1: sin `&&`. |
| Python | 3.11+ con `collectors/.venv` | Collectors, scripts de base, OCR. |
| Flutter | 3.44.8 | `apps/patient` no tiene `.fvmrc`: preguntar antes de fijar versión. |
| Wrangler | vía `npx.cmd wrangler` | Sesión con `wrangler login`. |
| Supabase CLI | 2.116.0 | Sesión con `supabase login` (token en el Administrador de credenciales de Windows). |
| GitHub CLI | `gh` | Sesión con `gh auth login` (variables y secretos de Actions). |

---

## 3. Levantar todo en local

**De una vez:** `python scripts/start_pruevia_local.py` — arranca solo lo que falta: API 8787, Admin 5173, Paciente 8080
y la cola local. Con `--install-startup` se agrega a Inicio de Windows.

**Por separado** (una terminal cada uno):

| Pieza | Directorio | Comando | Comprobación |
|---|---|---|---|
| API | `apps/api` | `npm.cmd run dev -- --ip 127.0.0.1` | `http://localhost:8787/health` |
| Admin | `apps/admin` | `npm.cmd run dev -- --host 127.0.0.1 --port 5173 --strictPort` | `http://localhost:5173` (Auth + MFA) |
| Paciente | raíz | `python scripts/run_pruevia_patient_local.py` | `http://localhost:8080` |
| Landing | `apps/landing` | `npm.cmd run dev` | `http://localhost:3000` |
| OCR | `apps/ocr-service` | ver su README / `Dockerfile` | opcional |

> **Cuidado:** el API y el Admin locales usan el Supabase **remoto**. Cualquier escritura es real.

Pruebas por pieza: tabla de comandos en [`CLAUDE.md`](../CLAUDE.md) (Vitest, `node --test`, `flutter test`, `pytest`).

---

## 4. Variables de entorno (todas)

### 4.1 API — `apps/api/.dev.vars` (local) · `wrangler secret put` y `[vars]` de `wrangler.production.toml` (producción)

| Variable | Tipo | Para qué |
|---|---|---|
| `SUPABASE_URL` | config | URL del proyecto Supabase |
| `SUPABASE_PUBLISHABLE_KEY` | pública (con RLS) | Lecturas públicas |
| `SUPABASE_SECRET_KEY` | **secreto** | Operaciones de servidor (nunca al frontend) |
| `SUPABASE_ANON_KEY` / `SUPABASE_SERVICE_ROLE_KEY` | compatibilidad | Nombres viejos; preferir los dos anteriores |
| `SUPABASE_TIMEOUT_MS` | config | Límite por consulta (prod: 5000) |
| `APP_ENV` | config | `development`/`test` solo local; cualquier otro valor = modo seguro |
| `API_VERSION` | config | `v1` |
| `ALLOWED_ORIGIN` / `ALLOWED_ORIGINS` | config | CORS: orígenes exactos (HTTPS en prod); la lista tiene precedencia |
| `ADMIN_USER_IDS` | **secreto** | Usuarios de Supabase con rol de administrador |
| `AGGREGATE_USAGE_ENABLED` | gate | Contador de solicitudes por día/acción (prod: `true`) |
| `PUBLIC_ANALYTICS_ENABLED` | gate | Analítica pública (prod: `false`) |
| `PROVIDER_DOCUMENTS_ENABLED` | gate | Documentos del portal de proveedores (prod: `false`) |
| `NORMALIZATION_REPROCESS_ENABLED`, `NORMALIZATION_REPROCESS_ADMIN_USER_ID`, `NORMALIZATION_REPROCESS_LIMIT` | gate | Reproceso de normalización (prod: apagado) |
| `DENUE_COLLECTION_ENABLED` | gate | Captura DENUE desde el Worker (prod: `false`) |
| `PUBLIC_SEARCH_REVIEW_CAPTURE_ENABLED` | gate | Captura de búsquedas para revisión (prod: `false`) |
| `RADIOGRAPHY_PROTOCOL_GUARD_ENABLED` | gate | Guarda de protocolos de radiografía (prod: `true`) |
| `OCR_AI_MODEL` | config | Modelo de Workers AI para OCR (binding `AI`) |

Bindings (en `wrangler*.toml`, no variables): `PUBLIC_RATE_LIMITER`, `REVIEW_CAPTURE_RATE_LIMITER`, `OCR_RATE_LIMITER`,
`ADMIN_RATE_LIMITER`, `PROVIDER_RATE_LIMITER` y `AI`. Verificar los cinco antes de publicar.

### 4.2 Admin — `apps/admin/.env.local` (dev) · `.env.production.local` (build de producción)

`VITE_API_URL`, `VITE_API_ALLOWED_HOSTS` (obligatoria en prod), `VITE_SUPABASE_URL`, `VITE_SUPABASE_ALLOWED_HOSTS`
(obligatoria en prod), `VITE_SUPABASE_PUBLISHABLE_KEY`. **Nunca publicar un bundle hecho con los placeholders
`api.example` de CI.**

### 4.3 Paciente — `--dart-define` (Flutter no lee `.env`)

`API_BASE_URL`, `API_ALLOWED_HOSTS` (host exacto del Worker), `ANALYTICS_ENABLED`, `PROVIDER_PORTAL_ENABLED`,
`PRIVACY_POLICY_URL`, `SUPPORT_EMAIL`; opcionales `PRODUCT_FEEDBACK_ENABLED`, `PRUEVIA_CHANNEL=closed_android`.
Después del build web: `dart run tool/render_web_headers.dart` (genera `_headers` con la CSP).
iOS release: `PRUEVIA_IOS_TEAM_ID`, `PRUEVIA_IOS_PROVISIONING_PROFILE` (ajustes protegidos del pipeline).

### 4.4 Landing — `apps/landing/.env`

`PRUEVIA_SITE_URL`, `PRUEVIA_API_URL`, `PRUEVIA_SUPPORT_EMAIL`, `PRUEVIA_INDEXABLE`,
`PRUEVIA_PATIENT_APP_ENABLED` + `PRUEVIA_PATIENT_URL`, `PRUEVIA_PROVIDER_ACCESS_ENABLED` + `PRUEVIA_PROVIDER_URL`,
`PRUEVIA_TESTER_INTAKE_ENABLED`, `PRUEVIA_PRIVACY_CONTROLLER`, `PRUEVIA_PRIVACY_ADDRESS`, `PRUEVIA_PRIVACY_EMAIL`,
`PRUEVIA_TESTER_NOTICE_VERSION`. Sin prefijo `NUXT_PUBLIC_` a propósito. No inventar datos legales.

### 4.5 OCR — `apps/ocr-service/.env`

`OCR_SERVICE_TOKEN` (**secreto**), `OCR_ENGINE`, `OCR_MIN_LINE_CONFIDENCE`, `OCR_MAX_IMAGE_BYTES`,
`OCR_MAX_IMAGE_PIXELS`, `OCR_HOST`, `OCR_PORT`.

### 4.6 Collectors — `collectors/.env`

`DENUE_API_TOKEN` (**secreto**, INEGI). El token de Supabase de los scripts de datos sale del Administrador de
credenciales de Windows (`Supabase CLI:supabase`), no de un `.env`.

### 4.7 Correo de proveedores — `apps/document-scanner/.env.mail.example` (gestor de secretos del job privado)

`SUPABASE_URL`, `SUPABASE_SECRET_KEY`, `SMTP_HOST`, `SMTP_PORT` (465), `SMTP_USER`, `SMTP_PASSWORD`, `SMTP_FROM`,
`PROVIDER_PORTAL_ORIGIN`. No usar un buzón personal.

### 4.8 GitHub Actions (secretos y variables del repo)

Secretos: `SUPABASE_ACCESS_TOKEN`, `SUPABASE_PROJECT_REF`, `SUPABASE_URL`, `SUPABASE_PUBLISHABLE_KEY`,
`SUPABASE_SECRET_KEY`, `CLOUDFLARE_API_TOKEN`, `CLOUDFLARE_ACCOUNT_ID`.
Variable: `PRUEVIA_SMALL_LABS_WEEKLY_ENABLED` (activa la captura semanal en GitHub; hoy apagada).

Workflows: `ci.yml` (pruebas), `deploy-api-dev.yml` (API de desarrollo), `collector-small-labs-weekly.yml`
(captura semanal), `collector-semin.yml` (SEMIN, excluido por `robots.txt`), `supabase-keepalive.yml` (evita la pausa
del plan gratis).

---

## 5. Servicios externos y cómo se conectan

| Servicio | Para qué | Conexión | Acceso |
|---|---|---|---|
| **Cloudflare Workers** | Los 5 sitios + crons + rate limits + Workers AI | `wrangler deploy -c wrangler.production.toml` por app | Sesión `wrangler login` en este PC; en CI `CLOUDFLARE_API_TOKEN` |
| **Cloudflare Access** | Protege `admin.pruevia.com.mx` | Política en el panel de Cloudflare | Tu cuenta de Cloudflare |
| **Cloudflare DNS** | Dominio `pruevia.com.mx` y subdominios | Rutas de cada worker | Tu cuenta de Cloudflare |
| **Supabase** | Base, Auth (con MFA para Admin), RLS | Proyecto `ymtcmfgwuzdqtsbuvzqf`; 121 migraciones en `database/supabase/migrations` | `supabase login`; llaves en `.dev.vars` y secretos del Worker |
| **GitHub** | Código, CI, captura semanal | Repo `miguel-GF/medical-search-platform` | `gh auth login` |
| **INEGI DENUE** | Identidades de establecimientos | `DENUE_API_TOKEN` | Token de INEGI |
| **SMTP** | Correos a proveedores (job privado) | Variables de 4.7 | Proveedor de correo |
| **Google Play** | Prueba cerrada Android | [ANDROID_CLOSED_TEST_RUNBOOK.md](ANDROID_CLOSED_TEST_RUNBOOK.md) | Cuenta de Play Console |

---

## 6. Inventario de accesos y secretos (sin valores)

| Qué | Dónde vive | Si se pierde |
|---|---|---|
| Token personal de Supabase | Administrador de credenciales de Windows (`Supabase CLI:supabase`) y secreto de CI | `supabase login` de nuevo; actualizar el secreto de CI |
| Llaves Supabase publishable/secret | `apps/api/.dev.vars`, secretos del Worker, `.env.production.local` (solo publishable) | Rotarlas en Supabase y actualizar los tres lugares |
| `ADMIN_USER_IDS` | `.dev.vars` y secreto del Worker | Se ven en Supabase → Auth |
| Sesión de Cloudflare / `CLOUDFLARE_API_TOKEN` | `wrangler login`; secreto de CI | Reautenticar / crear token nuevo |
| `DENUE_API_TOKEN` | `collectors/.env` | Pedirlo de nuevo a INEGI |
| `OCR_SERVICE_TOKEN` | `apps/ocr-service/.env` y donde corra el OCR | Generar otro y actualizar ambos lados |
| SMTP | Gestor de secretos del job | Restablecer en el proveedor |
| Sesión de GitHub | `gh auth login` | Reautenticar |

Ningún archivo real (`.env`, `.env.local`, `.dev.vars`) se versiona; antes de cada commit revisar `git status`.

---

## 7. Desplegar (solo con autorización del propietario)

| App | Comprobación | Despliegue |
|---|---|---|
| API | `npm.cmd run typecheck`; `npm.cmd test` | `npx.cmd wrangler deploy -c wrangler.production.toml` |
| Admin | typecheck, test, `npm.cmd run build` (con `.env.production.local`) | `npx.cmd wrangler deploy -c wrangler.production.toml` |
| Paciente / Proveedores | `flutter analyze`; `flutter test`; build web con `--dart-define` reales + `render_web_headers.dart` | `wrangler deploy -c wrangler.production.toml` / `wrangler.providers.production.toml` |
| Landing | `npm.cmd test`; `npm.cmd run generate` | `npx.cmd wrangler deploy -c wrangler.production.toml` |

Después: anotar versión nueva y anterior en `CURRENT_STATE.md` (para `wrangler rollback`) y verificar los crons del API.
**Migraciones:** siempre una nueva; ensayo con rollback; cambio crítico que requiere aprobación.

---

## 8. Operación del día a día

| Quiero… | Cómo |
|---|---|
| Ver si la API vive | `https://api.pruevia.com.mx/health` |
| Probar la búsqueda | `POST https://api.pruevia.com.mx/api/v1/resolve` con `{"text":"leptina"}` |
| Capturar laboratorios | `python -m pruevia_collectors.weekly_small_labs --artifact-root <dir> [--only <fuente>]` (lunes, este PC) |
| Publicar ofertas exactas | `database/scripts/publish_exact_provider_offers.py` (ensayo y luego `--apply --queue-pending`) |
| Revisar títulos pendientes | Admin → Normalización, o lotes de `database/data` + cola local |
| Ocultar un proveedor | Admin → Proveedores → «Visible» |
| Evitar la pausa de Supabase | Workflow `supabase-keepalive.yml` ([Actividad mínima](OPERATIONS_GUIDE.md#actividad-mínima-de-supabase)) |
| Revertir un despliegue | `npx.cmd wrangler rollback` con la versión anotada en `CURRENT_STATE.md` |

Pendientes del propietario: activar la captura semanal en GitHub
(`gh variable set PRUEVIA_SMALL_LABS_WEEKLY_ENABLED --body true`; `gh secret set SUPABASE_ACCESS_TOKEN`).
