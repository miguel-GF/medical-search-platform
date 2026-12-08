# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Lectura obligatoria

Primera tarea: lee [docs/AGENT_HANDOFF.md](docs/AGENT_HANDOFF.md) (estado, arranque,
despliegue, secretos y camino de los datos).

Las reglas permanentes del proyecto están en [AGENTS.md](AGENTS.md): léelas y
síguelas; este archivo no las repite. Antes de cada tarea lee
[docs/CURRENT_STATE.md](docs/CURRENT_STATE.md) y elige la referencia en
[docs/README.md](docs/README.md) («Qué leer según la tarea»). Los documentos
fechados (`*_2026MMDD.md`) son cortes históricos, no el estado actual.

Puntos de AGENTS.md que más afectan el trabajo diario:

- Cambios críticos (producto, arquitectura, costos, publicación externa,
  operaciones remotas o irreversibles) requieren propuesta y aprobación explícita
  según [DECISIONS.md](docs/DECISIONS.md#cambios-críticos-y-aprobación). Preparar
  un diff aislado está permitido; activarlo no.
- Fuzzy/IA sólo proponen; nunca aprueban equivalencias clínicas. Conservar
  muestra, modalidad, anatomía, lateralidad, contraste y composición.
- Esquema: siempre una migración nueva; nunca reescribir una aplicada.
- Actualizar la documentación afectada (y `CURRENT_STATE.md` al cerrar trabajo
  material) junto con el cambio. Sin commit/push salvo que se pida.

## Comandos

Windows/PowerShell 5.1: usar `npm.cmd`, sin `&&`. Instalar con `npm.cmd ci`
dentro de cada app. Versiones de referencia en
[.github/workflows/ci.yml](.github/workflows/ci.yml) (Node 22 api/admin, Node 24
landing, Python 3.11, Flutter 3.44.8, Supabase CLI 2.116.0); no actualizarlas
como efecto secundario. Node local: el de Laragon (24.x), no el global 14.

| Directorio | Verificación | Un test concreto |
| --- | --- | --- |
| `apps/api` (Worker TS, Vitest) | `npm.cmd run typecheck`; `npm.cmd test` | `npx.cmd vitest run tests/batch.test.ts -t "nombre"` |
| `apps/admin` (Vue 3 + Vite, Vitest) | `npm.cmd run typecheck`; `npm.cmd test`; `npm.cmd run build` | `npx.cmd vitest run tests/<archivo>` |
| `apps/landing` (Nuxt) | `npm.cmd test` (node --test); `npm.cmd run typecheck`; `npm.cmd run generate` | `node --test tests/<archivo>.test.mjs` |
| `apps/patient` (Flutter) | `flutter analyze`; `flutter test`; `node --test test_web/*.test.mjs` | `flutter test test/<archivo>_test.dart` |
| raíz (Python) | `python -m pytest -q` (database, collectors, scanner, OCR según `pytest.ini`) | `python -m pytest database/tests/<archivo>.py -k nombre` |
| `collectors`, `apps/ocr-service`, `apps/document-scanner` | `python -m pytest -q` en cada directorio | — |
| raíz | `git diff --check` | — |

El build de Admin exige variables `VITE_*` de producción válidas (CI usa
placeholders `api.example`; nunca publicar ese bundle). Builds release de
Patient requieren `--dart-define=API_BASE_URL=...` y `API_ALLOWED_HOSTS=...`, y
después `dart run tool/render_web_headers.dart` (ver `apps/patient/README.md`).

Flutter: `apps/patient` no tiene `.fvmrc`; CI fija 3.44.8 y
`scripts/run_pruevia_patient_local.py` usa el `flutter.bat` instalado. Aplica
la guía FVM de `C:\laragon\www\CLAUDE.md` y pregunta al propietario antes de
fijar una versión.

### Arranque local

| Servicio | Comando | URL |
| --- | --- | --- |
| API (desde `apps/api`) | `npm.cmd run dev -- --ip 127.0.0.1` | `http://localhost:8787/health` |
| Admin (desde `apps/admin`) | `npm.cmd run dev -- --host 127.0.0.1 --port 5173 --strictPort` | `http://localhost:5173` |
| Patient (desde la raíz) | `python scripts/run_pruevia_patient_local.py` | `http://localhost:8080` |
| Landing (desde `apps/landing`) | `npm.cmd run dev` | `http://localhost:3000` |

`python scripts/start_pruevia_local.py` arranca sólo los componentes ausentes.
API/Admin locales pueden apuntar a Supabase **remoto**: confirmar el proyecto
antes de cualquier mutación aunque la URL sea localhost. No reiniciar servicios
a ciegas: identificar PID/puerto primero.

### Base de datos (desde `database/`, opera sobre la base enlazada)

```powershell
supabase migration list --linked
supabase db push --dry-run
python scripts/check_migration_order.py
python scripts/check_runtime_schema.py
python scripts/run_sql_contracts.py --cli npx.cmd --package supabase@2.116.0 --test clinical_resolver_test.sql
```

Sin `--test` ejecuta todos los contratos de `database/supabase/tests`. Éxito =
`PASS <archivo>: N/N`. No acreditar contratos con `supabase db query --file`
(sólo devuelve el último result set). Smoke sin Supabase de la migración de
reproceso: `scripts/run_exact_crawler_pg12_smoke.ps1` (PostgreSQL 12 de Laragon).
La cola local de revisiones (`database/scripts/run_local_review_queue.py`) y
demás operaciones están en [OPERATIONS_GUIDE.md](docs/OPERATIONS_GUIDE.md).

## Arquitectura

Pruevia convierte texto u órdenes médicas fotografiadas en estudios canónicos
y opciones por proveedor/sucursal (piloto: Puebla). Detalle en
[PROJECT_GUIDE.md](docs/PROJECT_GUIDE.md).

```text
fuente → corrida → RAW/observaciones → normalización/revisión → publicación
                                                                  ↓
texto u OCR revisado → estudios/candidatos → ofertas → opciones por sucursal
```

- **Supabase/PostgreSQL** (`database/supabase/migrations`, ~118 migraciones) es
  donde vive la lógica: catálogo canónico, aliases, resolver clínico, ofertas,
  herencia de precios (sucursal > mercado > marca), auditoría y RLS. Funciones
  históricas coexisten en migraciones anteriores: revisa la definición final y
  sus wrappers antes de diagnosticar o cambiar una función.
- **API** (`apps/api`, Cloudflare Worker) valida la frontera, permisos y límites
  y llama RPC de Supabase por REST (`src/supabase.ts`; ver ADR-001). Rutas en
  `src/app.ts`, contrato de respuesta en `src/types.ts`, combinación de
  sucursales para recetas en `src/batch.ts`, OCR en `src/ocr.ts`. `src/index.ts`
  envuelve el handler (direcciones de sucursal, conteo agregado) y despacha
  crons (DENUE mensual; reproceso de normalización tras el flag
  `NORMALIZATION_REPROCESS_ENABLED`, que debe seguir en `false`).
  `wrangler.toml` usa `APP_ENV=production` aunque el Worker se llame `-dev`.
- **Frontends** no resuelven ni deciden permisos: `apps/patient` (Flutter
  Web/PWA/Android; flags `--dart-define` como `PROVIDER_PORTAL_ENABLED` y
  `PATIENT_BOOKING_ENABLED` fallan cerrados), `apps/admin` (Vue, Auth + MFA/AAL2),
  `apps/landing` (Nuxt SEO independiente, sin datos médicos).
- **Contrato público**: `package_status` ∈ `ready | needs_clarification |
  partial | no_match`; `coverage_status` ∈ `complete | partial | none`. Un
  cambio transversal debe actualizar API, tipos, consumidores y pruebas.
- **Collectors** (`collectors/src/pruevia_collectors`, un `cli_*.py` por fuente
  y adaptadores en `providers/`) nunca escriben en catálogo: producen
  `artifacts/<fuente>/<run-id>/{run_manifest.json, raw_records.jsonl,
  observations.jsonl}`; una caída de volumen se marca `quarantined`. Ejecutar con
  `$env:PYTHONPATH = "src"` y `python -m pruevia_collectors.cli_<fuente>`.
- **database/scripts** contiene preparadores/renderers de revisiones clínicas,
  identidades DENUE/CLUES y memoria de normalización; las fixtures revisadas
  viven en `database/data` y sólo se aplican mediante la cola con hash + ledger.
- `apps/ocr-service` y `apps/document-scanner` son servicios Python con su
  propio `pyproject.toml`/`constraints.txt` y Dockerfile.

`collectors/artifacts/` y `database/artifacts/` contienen evidencia local
(a menudo ignorada por Git): no borrarla ni sobrescribir observaciones previas.
