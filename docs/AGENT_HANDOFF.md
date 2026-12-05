# Guía de arranque para agentes

Punto de entrada rápido: dónde está el proyecto, cómo se levanta, dónde viven
los secretos y qué caminos seguir. Las reglas permanentes siguen en
[AGENTS.md](../AGENTS.md) y el historial en [CURRENT_STATE.md](CURRENT_STATE.md).
Vigente al **4-dic-2026**; actualízala cuando cambie algo de lo que describe.

## Dónde estamos (4-dic-2026)

- **Producción activa**, piloto en Puebla. Dominios (Cloudflare Workers):

  | Worker | Dominio | Configuración |
  | --- | --- | --- |
  | `pruevia-api` | api.pruevia.com.mx | `apps/api/wrangler.production.toml` (crons `17 * * * *`, `17 14 1 * *`) |
  | `pruevia-patient` | app.pruevia.com.mx | `apps/patient/wrangler.production.toml` |
  | `pruevia-admin` | admin.pruevia.com.mx (detrás de Cloudflare Access) | `apps/admin/wrangler.production.toml` |
  | `pruevia-providers` | proveedores.pruevia.com.mx | `apps/patient/wrangler.providers.production.toml` |
  | `pruevia-landing` | pruevia.com.mx | `apps/landing/wrangler.production.toml` |

  `apps/api/wrangler.toml` (`pruevia-api-dev`) **no** es el de producción.
- **Base**: Supabase, proyecto `ymtcmfgwuzdqtsbuvzqf` (el único autorizado; 120 migraciones).
- **Catálogo**: 1,262 conceptos activos; **1,404 ofertas activas** con precio de
  Ruiz, Chopo, Salud Digna (sucursal Municipio Libre) y Dr. Simi, más las 234 previas.
- **Cola de revisión clínica**: 6,601 títulos nuevos del 4-dic sin coincidencia
  exacta (Ruiz 4,366, Chopo 1,367, Dr. Simi 855, Salud Digna 13). Se revisan en
  Admin → Normalización o con los lotes revisados de `database/data`. **Es el
  siguiente trabajo de datos.**
- **Captura semanal** (D-034/D-035): 15 fuentes aprobadas. Este PC la ejecuta los
  lunes; en GitHub sigue apagada hasta configurar la variable y el secreto (ver abajo).
  SEMIN está excluido por su `robots.txt`.
- **Interruptor de proveedor**: Admin → Proveedores → «Visible». Oculta al
  proveedor de búsqueda, resolución y paquetes, y la captura lo salta.
- **Aviso a laboratorios**: [borrador del correo](outreach/AVISO_LABORATORIOS_20261204.md).
  Si un laboratorio pide salir, se apaga con el interruptor.

## Dónde están los secretos (nunca imprimirlos ni copiarlos)

| Secreto | Dónde vive | Quién lo usa |
| --- | --- | --- |
| Token personal de Supabase (Management API) | Administrador de credenciales de Windows, entrada `Supabase CLI:supabase` (lo guarda `supabase login`); en CI, el secreto `SUPABASE_ACCESS_TOKEN` | `management_token()` en `database/scripts/publish_denue_bulk_linked.py`, que usan todos los scripts de datos y la captura semanal |
| Llaves Supabase del API (publishable/secret), `ADMIN_USER_IDS`, OCR | Local: `apps/api/.dev.vars`; producción: secretos del Worker (`wrangler secret put`) | API |
| Variables `VITE_*` del Admin | `apps/admin/.env.local` (dev) y `apps/admin/.env.production.local` (build de producción) | Admin |
| Variables del landing | `apps/landing/.env` | Landing |
| Collectors (DENUE, LOINC) | `collectors/.env` | Collectors |
| Cloudflare | sesión de `wrangler login` en este PC; en CI, `CLOUDFLARE_API_TOKEN`/`CLOUDFLARE_ACCOUNT_ID` | Despliegues |
| GitHub | sesión de `gh auth login` | Variables y secretos de Actions |

Todos estos archivos están ignorados por Git. La lista de variables y su
significado está en [ENVIRONMENT.md](ENVIRONMENT.md). Tampoco se versionan
`error.log` ni `CLAUDE.md` sin permiso del propietario.

## Cómo levantar el proyecto

Requisitos en este PC: Node 24 de Laragon (`C:\laragon\bin\nodejs\node-v24.19.0-win-x64`,
no el Node 14 global), Python 3.11+ con `collectors/.venv`, Flutter 3.44.8,
Wrangler (vía `npx`) y Supabase CLI 2.116.0.

- **Todo local de una vez**: `python scripts/start_pruevia_local.py` (arranca sólo
  lo que falta: API 8787, Admin 5173, Paciente 8080 y la cola local).
- **Por separado**: ver la tabla de [Entorno y arranque](OPERATIONS_GUIDE.md#entorno-y-arranque).
  El API y el Admin locales usan el Supabase **remoto**: cualquier escritura es real.

## Cómo desplegar (sólo con autorización del propietario)

Desde la carpeta de cada app, con el árbol limpio:

| App | Comprobación | Despliegue |
| --- | --- | --- |
| API | `npm.cmd run typecheck`; `npm.cmd test` | `npx.cmd wrangler deploy -c wrangler.production.toml` |
| Admin | `npm.cmd run typecheck`; `npm.cmd test`; `npm.cmd run build` (lee `.env.production.local`; nunca publicar un bundle con `api.example`) | `npx.cmd wrangler deploy -c wrangler.production.toml` |
| Paciente | `flutter analyze`; `flutter test`; build web con `--dart-define` reales y `tool/render_web_headers.dart` ([README](../apps/patient/README.md)) | `npx.cmd wrangler deploy -c wrangler.production.toml` |
| Landing | `npm.cmd test`; `npm.cmd run generate` | `npx.cmd wrangler deploy -c wrangler.production.toml` |

Después del despliegue, anota la versión nueva y la anterior en `CURRENT_STATE.md`
(para un `wrangler rollback`) y verifica los crons del API.

**Migraciones**: siempre una nueva en `database/supabase/migrations` (nunca editar
una aplicada). Se ensaya con rollback y después se aplica y registra en
`supabase_migrations.schema_migrations`. Es un cambio crítico que requiere aprobación.

## Camino de los datos: de la captura a la app

```text
collector → artefacto local → evidencia publicada (raw_records/observations)
         → ofertas exactas (D-036) → cola de revisión para lo demás → app
```

1. **Capturar**: `python -m pruevia_collectors.cli_<fuente> --artifact-root <dir>`
   (con `PYTHONPATH=src` desde `collectors/`) o la captura semanal
   `python -m pruevia_collectors.weekly_small_labs --artifact-root <dir> [--only <fuente>]`,
   que además publica la evidencia. Una corrida `quarantined` o `failed` no se publica.
2. **Ofertas exactas**: con los artefactos ya publicados,

   ```powershell
   collectors\.venv\Scripts\python database/scripts/publish_exact_provider_offers.py `
     --artifact ruiz_puebla=<dir-de-la-corrida> --artifact chopo_puebla=<...> `
     --output-dir collectors/artifacts/exact-offers-<fecha>            # ensayo
   # revisar report.json y una muestra de fixture.json; luego repetir con
     --apply --queue-pending
   ```

   Sólo publica una oferta cuando el título coincide **exactamente** con un nombre
   o alias aprobado, o con una decisión revisada previa del mismo proveedor, y
   hay un solo concepto posible y un solo precio. Las fuentes soportadas están en
   `PROVIDERS` de `database/scripts/render_clinical_mappings.py`. Para un
   proveedor nuevo, agrégalo ahí.
3. **Revisión clínica** de lo que no coincidió: Admin → Normalización, o lotes
   revisados (`database/data/*.json` + [cola local](OPERATIONS_GUIDE.md#cola-local-de-revisiones-investigadas)).
   Fuzzy o IA sólo proponen candidatos; una persona aprueba.
4. **Verificar en vivo**: `POST https://api.pruevia.com.mx/api/v1/resolve` con
   `{"text":"leptina"}` debe listar a los proveedores con precio.

## Reglas que más se olvidan

- Fuzzy o IA nunca aprueban una equivalencia clínica. Conserva siempre muestra,
  modalidad, anatomía, lateralidad, contraste y composición.
- Respeta `robots.txt`. Si una fuente lo prohíbe, queda fuera (como SEMIN).
- No relajes RLS ni los permisos de `anon` para que algo funcione.
- No borres datos de un proveedor porque una captura bajó o falló.
- No borres archivos del usuario para liberar espacio.
- Los artefactos de `collectors/artifacts/` son evidencia: no los sobrescribas.
- Responde al propietario en español, breve; commit y push sólo cuando lo pida.

## Pendientes conocidos

- **Revisión de los títulos pendientes** (delegada por el propietario: el agente investiga
  y resuelve). Contratos listos en `collectors/artifacts/literal-large-labs-20261205/`;
  pasos en [CURRENT_STATE](CURRENT_STATE.md) (5-dic) y [la propuesta](proposals/20261205-large-labs-literal/).
- **Dr. Simi**: 6 estudios con precio distinto por sucursal y 3 con dos registros
  de precio diferente quedaron sin oferta. Requieren ofertas por sucursal, y Dr. Simi
  sólo tiene 3 sucursales registradas.
- **Activar la captura en GitHub** (la hace el propietario):
  `gh auth login`; `gh variable set PRUEVIA_SMALL_LABS_WEEKLY_ENABLED --body true`;
  `gh secret set SUPABASE_ACCESS_TOKEN`.
- Fallan sin relación con estos cambios 3 pruebas del API (ortografía y analítica)
  y 4 del Paciente.
