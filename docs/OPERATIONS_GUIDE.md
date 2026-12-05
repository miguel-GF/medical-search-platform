# Operación y comprobaciones

Tipo: procedimientos vigentes contrastados con scripts/configuración el 14-sep-2026.
No es un registro de ejecución ni una autorización de despliegue.

**8-nov: exportación completa independiente de memoria.**
`python database/scripts/export_pending_catalog.py --project-ref <proyecto-enlazado> --output collectors/artifacts/<observacion-nueva>`
consulta únicamente crawler público, pagina por UUID y guarda cada página. Exige
conteos/IDs completos, baseline lógico sin cambios y hashes de cola/STOP; reserva
el intento y no sobrescribe observaciones. Conserva tamaño físico antes/después
sin exigir igualdad ante mantenimiento de PostgreSQL. No habilita ninguna cola.
`describe_pending_imaging.py --input <pending-contexts.json> --output <nuevo.json>`
prepara menciones literales con offsets, contextos y texto no interpretado. No
crea equivalencias, protocolos completos, códigos externos, fixtures ejecutables
u ofertas. [Resultado y límites del8-nov](CATALOG_FULL_AUDIT_20261108.md).

**29-oct: referencias explícitas de líquidos.** `specimen_references` conserva
cinco matrices fuente distintas, con creación acotada y comprobación de evidencia
en ledger/memoria. Aplicación única de40registros;226consultas observadas.
No sobrescribe tipos previos ni añade interpretación global. La forma LCR de
esta ruta debe conservar P.LUMBAR en la identidad. Cola/STOP intactos.
[Contrato, evidencia y alcance](FLUID_CULTURES_20261029.md).
La extensión posterior admite cuatro secreciones literales mediante el mismo
contrato; títulos completos y referencias separados de las órdenes nominales
vaginal/vulvar. No trasladar referencias de otro concepto del lote a una orden
sin matriz. [48registros,282controles y memoria observada](SECRETION_CULTURES_20261029.md).

**29-oct: contrato reutilizable `reviewed_method`.** Preparador, renderer,
ledger y memoria local conservan métodos investigados explícitos, con título
propio positivo y guard de proveedor. Aplicado a ocho cultivos aerobios de sangre,
con40controles y memoria de8contextos históricos. Cola/STOP intactos.
No activa interpretación global ni convierte las fixtures BAAR antiguas al
contrato nuevo. [Campos, evidencias y límites](REVIEWED_METHOD_IMPORT_20261029.md).
El preparador rechaza método junto a `existing_catalog_item_id`: esa ruta no
escribe ni revalida un método nuevo en una identidad reutilizada. No descartar
el campo para sortear la guarda; investigar el contrato existente por separado.
[Aplicación posterior a dos órdenes nominales y límites](CULTURE_ORDERS_20261029.md).

**29-oct: muestra esputo y método literal.** El importador/ledger local conserva
`sputum` / `Sputum` con título propio positivo y guard de proveedor; la base tiene
el tipo de muestra explícito añadido en la revisión BAAR de dos/tres muestras.
Los métodos de las revisiones BAAR se escribieron con extensiones aisladas:
no reenviar ni añadir sus fixtures originales a la cola genérica: no declaran
el contrato `reviewed_method` que ahora utiliza ese flujo.
Cola y STOP siguen intactos. [Procedimiento observado y límites](BAAR_SPUTUM_20261029.md).

Observación posterior: **16-oct12:25 UTC**, lotes prioritarios54–55 aplicados:
542 conceptos,4,147 registros pendientes,114 marcas /198 ubicaciones,
234 ofertas /112 migraciones. Cola48 entradas explícitas por hash;104 registros
cerrados en13 grupos de ocho, sin modificar resolver ni ofertas. Los66 grupos
de paquetes /367 registros investigados permanecen pendientes de integración
de composición. [Alcance y evidencia](PUEBLA_PRIORITY_GROUPS_20261016.md).
El corte completo posterior terminó12:28:28 UTC con768 grupos /1,305 términos,
54 revisiones /401 aliases /420 reglas /2,881 históricos reutilizables.
Cola48 y42 archivos previos verificados;fuentes/contadores/resolver intactos.
Los4,147 pendientes siguen requiriendo evidencia, sin aprobación nueva por memoria.
Recibos: `collectors/artifacts/normalization-memory-after-priority-54-55-v3/`.

Última observación de datos: **16-oct-2026, 04:04 UTC**:529 conceptos,
4,251 registros pendientes,114 marcas y198 ubicaciones;234 ofertas y112
migraciones. Revisiones51–52 e identidades25–27 aplicadas y observadas; cola46
entradas. [Evidencia y límites](PUEBLA_CATALOG_REVIEW_52_20261016.md).
Las clases públicas DENUE621112 y621116 conservan su código y usan los tipos
existentes `office` y `clinic`; sin migración ni cambio de resolver. Atributos
de fuente de aliases de proveedor se construyen por destino, sin heredar datos
de otro proveedor. No se ejecutaron suites formales.

Cierre completo52 terminado **16-oct04:06:54 UTC**, revalidado a12:00 UTC:
4,251 pendientes en781 grupos y1,279 términos. Memoria v3:52 revisiones,
388 aliases,407 reglas y2,777 históricos reutilizables. Los pendientes siguen
requiriendo evidencia. Cola46 fijada por ledger/hash, sin cambios de fuente,
contadores o resolver. Recibos en `collectors/artifacts/normalization-memory-after-review-52-v3/`;
comprobación posterior en `collectors/artifacts/catalog-resume-20261016/`.
Los seis endpoints públicos/locales consultados respondieron200. El proceso de
colaPID14920 seguía vivo y en vigilancia a12:06 UTC; no es un agente investigando
en segundo plano. Los agentes terminaron por límite de uso; el cierre de datos
produjo informe y recibo final antes de esa interrupción.

Observación histórica: **14-oct-2026, 12:55 UTC**. Supabase productivo
enlazado: 474 conceptos, 234 ofertas, 4,636 pendientes en 845 grupos, 68 marcas,
152 ubicaciones y 112 migraciones. Cola local: 34 entradas explícitas por hash
verificadas; recuperación sólo lectura tras una caída DNS y vigilancia con
ejecución de lotes revisados restaurada a las 13:03 UTC, sin repetir escrituras.
Son un corte
fechado, no una garantía de que un puerto abierto demuestre salud futura.
Revisiones 34–37 e identidad 13 conservan rollback/commit/ledger y RAW;
50 consultas públicas y once internas de proveedor dieron el ID esperado.
Suites formales no ejecutadas en esta operación.
[Evidencia y límites](PUEBLA_LOCAL_OPERATION_20261009.md).

Actualización de cierre **14-oct, 13:15 UTC**: 475 conceptos, 4,635 pendientes
en 844 grupos, 69 marcas y 153 ubicaciones; ofertas 234 y migraciones 112
intactas. Cola 35 entradas con ledger/hash confirmado, worker único en vigilancia
con ejecución de lotes investigados. Memoria shadow v3 reconstruida, v2 intacta:
2,393 históricos reutilizables y ningún pendiente aprobado por esa herramienta.

Cierre completo histórico **15-oct, 04:33 UTC**: 499 conceptos, 4,471 pendientes /
820 grupos, 71 marcas / 155 sedes y 234 ofertas / 112 migraciones. Cola 38
entradas y memoria v3 reconstruida con 44 revisiones y 2,557 históricos
reutilizables. El cierre de sólo lectura conservó contadores y corte previo;
recibos en `collectors/artifacts/normalization-memory-after-review-44-v3/`.
Identidad 17 elevó después el registro a **74 marcas / 158 sedes**, 15-oct
04:35 UTC, conservando los demás contadores. Su importador admite los códigos
oficiales adicionales 622312 (hospital) y 621111 (oficina), con IDs y evidencia
explícitos; no convierte clases ni publica ofertas. Recibos en
`collectors/artifacts/puebla-expansion-20261009/identity-review-17/`.

## Entorno y arranque

Observación posterior **16-oct, 03:44 UTC**: 525 conceptos, 4,296 pendientes,
82 marcas / 166 ubicaciones; 234 ofertas y 112 migraciones. Cola 43 entradas.
Las revisiones 45 ajustada–49 e identidades 18–23 tienen recibos aplicados;
el corte de memoria 47 quedó parcial. El nuevo corte49 terminó a las 03:46:45
UTC con 791 grupos / 1,265 términos, paginación completa y memoria v3 de
49 revisiones / 378 aliases / 397 reglas / 2,732 históricos. Cola43 verificada;
resolver y 24 archivos previos intactos. Los 4,296 pendientes requieren evidencia.
Recibos: `collectors/artifacts/normalization-memory-after-review-49-v3/`.
[Detalle del cierre y pendientes conservados](PUEBLA_CATALOG_CLOSE_20261016.md).

Actualización posterior **16-oct, 03:49 UTC**: revisión50 e identidad24 aplicadas
y observadas independientemente: 525 conceptos, 4,286 pendientes, 85 marcas /
169 ubicaciones; ofertas234 y migraciones112. Cola44 entradas. El inventario
de 791 grupos anterior precede estas diez resoluciones; no es un recuento nuevo.

Recuperación observada **15-oct-2026 04:27 UTC (14-oct local)**: el inicio de
sesión Windows arrancó Paciente y cola, pero API/Admin se detuvieron al heredar
Node 14.17.3. El launcher ahora selecciona Node >=22.12 ya instalado (en esta
máquina 24.19.0 de Laragon) y npm del mismo directorio; antepone ese runtime
sólo al PATH de los procesos hijo. No instala software ni cambia el PATH global.
Después del arranque real, API 8787, Admin 5173 y Paciente 8080 respondieron 200.
Una nueva invocación con PATH de perfil que seleccionaba Node14 eligió Node24,
conservó los tres puertos y el único worker existente. Recibo:
`collectors/artifacts/local-stack/startup-profile-recovery.json`. La selección
del runtime en un recibo no sustituye comprobar los endpoints después del arranque.

Desde la raíz, usar `git status --short` antes de modificar. Los comandos siguientes
asumen herramientas instaladas y dependencias disponibles. Para instalación Node
usar `npm.cmd ci` dentro de cada app con su lockfile. Las versiones de CI están en
[ci.yml](../.github/workflows/ci.yml); no actualizarlas como efecto secundario.

Preparar archivos locales desde [ENVIRONMENT](ENVIRONMENT.md) y ejemplos
versionados. No imprimir su contenido. Flutter recibe `--dart-define` y no carga
`.env` automáticamente. API/Admin local pueden usar Supabase remoto: confirmar el
proyecto antes de mutaciones, aunque la URL de la app sea localhost.

Ejecutar cada servicio en una terminal independiente:

| Directorio | Comando PowerShell | Comprobación |
| --- | --- | --- |
| `apps/api` | `npm.cmd run dev -- --ip 127.0.0.1` | `http://localhost:8787/health`; confirmar puerto real mostrado por Wrangler. |
| `apps/admin` | `npm.cmd run dev -- --host 127.0.0.1 --port 5173 --strictPort` | Abrir `http://localhost:5173`; Auth, MFA y carga de datos. |
| Raíz | `python scripts/run_pruevia_patient_local.py` | Compila Flutter debug y sirve en `http://localhost:8080`; abrir búsqueda. |

El script API local acepta `ALLOWED_ORIGINS` para los tres frontends
(`http://localhost:3000`, `http://localhost:5173` y `http://localhost:8080`).
En producción deben sustituirse por orígenes HTTPS exactos revisados. Para una
prueba aislada también puede usarse un único `ALLOWED_ORIGIN` compatible. Para
probar paciente desde 8080, detener la instancia API identificada y arrancarla
desde `apps/api` con el ejecutable instalado:

```powershell
npm.cmd exec --offline -- wrangler dev --ip 127.0.0.1 --var APP_ENV:development --var ALLOWED_ORIGIN:http://localhost:8080
```

En ese modo sólo Patient en 8080 tiene el origen permitido. Para probar varios
frontends simultáneamente, declarar la lista exacta en el archivo local de
variables; nunca sustituirla por un wildcard.

No reiniciar servicios a ciegas: identificar PID/puerto y proceso de este proyecto.
El servidor paciente local usa una compilación debug en artefactos ignorados,
CanvasKit y fuentes incluidos; no necesita DWDS ni descargar fuentes al abrir.
Conserva la restricción del cliente: HTTP sólo para loopback en debug. Sirve
únicamente archivos compilados, sin listados de directorios ni logs de consultas.
Un cambio de fuentes requiere volver a compilar antes de servirlo.
Cuando sea necesario iniciar un helper en segundo plano con `Start-Process`, usar
`-WindowStyle Hidden`; conservar cómo pararlo y verificar que quedó vivo.

### Arranque local al iniciar sesión en Windows

El [launcher local](../scripts/start_pruevia_local.py) reutiliza npm, Flutter,
Python y las configuraciones privadas existentes. Exige el proyecto enlazado
autorizado `ymtcmfgwuzdqtsbuvzqf`; no cambia flags ni políticas remotas.

```powershell
# Arrancar únicamente componentes ausentes.
python scripts/start_pruevia_local.py

# Instalar también PrueviaLocal.lnk en Inicio del usuario actual.
python scripts/start_pruevia_local.py --install-startup
```

El acceso usa `pythonw.exe`, sin ventanas, al iniciar sesión; no funciona antes
del login ni mientras el equipo está apagado. Se instaló el 11-oct-2026 y se
ejecutó el launcher con los cuatro componentes ya vivos. Otro inicio de sesión y
el arranque de componentes ausentes no se han observado todavía. `started`
significa proceso lanzado: comprobar después HTTP y PID/estado de la cola.
No es un watchdog ni inicia una sesión del agente para investigar términos.

Un puerto ocupado se conserva; identificar su dueño si la app no responde.
La cola no se duplica si su proceso existe y conserva `STOP`. Si falta el proceso
pero quedó `starting`, `scanning` o `stopped_error`, registra
`ledger_inspection_required` y requiere inspeccionar el ledger antes de reanudar.
Los recibos, logs y lock están en `collectors/artifacts/local-stack/`, ignorados.
Se usa Python porque la política local bloquea archivos PowerShell; esa política
no se desactivó. Para desinstalar sólo el arranque automático:

```powershell
$prueviaShortcut = Join-Path ([Environment]::GetFolderPath('Startup')) 'PrueviaLocal.lnk'
Remove-Item -LiteralPath $prueviaShortcut
```

Esto no detiene procesos existentes; usar el marcador de cola siguiente y detener
sólo los PID identificados de las apps cuando corresponda.

### Cola local de revisiones investigadas

El [ejecutor](../database/scripts/run_local_review_queue.py) usa la base enlazada
y las credenciales privadas existentes del CLI. No requiere otra plataforma ni
un despliegue. La autorización de [D-021/D-022](DECISIONS.md) cubre los lotes
terminológicos investigados; la cola no otorga permisos de captura/publicación.

Desde la raíz, la cola local ignorada `collectors/artifacts/local-review-queue/queue.json`
declara `version: 1`, el `project_ref` confirmado, `authorization: "D-021/D-022"`
y `reviews`. Cada entrada fija `fixture`, `review_id` y `sha256` del archivo
UTF-8 completo. El agente encola sólo investigación terminada, con atribución,
fuentes y guards RAW; guardar un borrador en `database/data` no lo ejecuta.
Conservar las entradas anteriores al añadir otra y actualizar la cola de forma
atómica para que el observador no lea un JSON parcial.

Desde el 15-oct, la espera normal comprueba cada segundo si cambió el archivo
de cola o apareció `STOP`; una entrada revisada puede despertar al worker antes
del siguiente barrido de 300 segundos. El intervalo de recuperación de conexión
se conserva. No se descubren ni aprueban fixtures por guardar un archivo:
siguen siendo obligatorios la entrada explícita, hash, destino, RAW y ledger.
La sustitución ordenada del proceso y la aplicación de los lotes 46–47 tras
cambiar la cola constan en `collectors/artifacts/local-stack/queue-refresh-maintenance.json`
y `collectors/artifacts/puebla-expansion-20261009/clinical-research/reviews-46-47-observed-close.json`.

```powershell
# Una lectura del ledger; no aplica lotes pendientes.
python database/scripts/run_local_review_queue.py --queue collectors/artifacts/local-review-queue/queue.json --project-ref ymtcmfgwuzdqtsbuvzqf

# Ejecución local autorizada, en terminal/proceso independiente.
python database/scripts/run_local_review_queue.py --queue collectors/artifacts/local-review-queue/queue.json --project-ref ymtcmfgwuzdqtsbuvzqf --execute-reviewed --watch --interval-seconds 300
```

Antes de escribir compara hash, destino, RAW requerido y ledger remoto. Un lote
completo y vigente se reconoce como `already_applied`; un ledger parcial o distinto
detiene el proceso. Para uno pendiente ejecuta el renderer existente: ensayo con
rollback, comprobación de que no quedó aplicado, commit acotado y lectura final.
El SQL conserva pacientes/OCR, políticas y ofertas fuera del lote. Cada revisión
admite hasta 200 filas y diez conceptos nuevos. El lock de archivo evita dos
ejecutores locales; el SQL conserva además su lock transaccional existente.

Un alias global puede declarar `additional_targets`: marca, conteo y guard RAW
independientes para cada contexto adicional. Se crea un solo alias, se auditan
todos los contextos y el límite de 200 filas incluye su suma. `source_attributes`
conserva `specimen_code` explícito de una entrada sólo con su guard `sample_type`.
También admite `{"specimen_family":"blood"}` cuando el texto exacto guardado
en `raw_study.Preparacion` contiene la palabra `sangre`; no permite convertir esa
familia en suero, plasma o sangre total.
Ese dato queda en la decisión de esa entrada y no completa la muestra de otro
proveedor ni acredita equivalencia de resultados.

Un concepto sin muestra debe declarar `specimen_code: null`,
`identity_scope: "analyte_order"`, `time_aspect: null` y una explicación en
`specimen_uncertainty`. Se reconoce la orden por analito; no se crean filas de
muestra ni `system`, método, propiedad, escala o mapping LOINC. Usar ese modo
sólo si el analito es inequívoco; conservar paneles, fracciones o analitos ambiguos
sin aprobar. Los conceptos con muestra explícita conservan su comportamiento.

El estado y recibos viven en `collectors/artifacts/local-review-queue/`, sin tokens
ni principal autorizante en los archivos. Desde el 28-oct el preparador y el
renderer rechazan campos clínicos adicionales que no saben conservar; no
retirarlos de una propuesta para hacerla ejecutable.
[Alcance y límites de la guarda](CLINICAL_IMPORT_GUARDS_20261028.md).
`status.json` incluye PID, última/próxima
lectura y revisión activa. Corroborar el PID/comando vivo; el archivo o lock solos
no acreditan ejecución. Un fallo escribe `stopped_error` y no reintenta por sí solo;
inspeccionar cola/recibos/ledger antes de reiniciar, especialmente tras perder una
respuesta de commit. No borrar evidencia para forzar un replay.

Para parar, usar Ctrl+C en esa terminal o crear este marcador local:

```powershell
New-Item -ItemType File -Path collectors/artifacts/local-review-queue/STOP -Force
```

El marcador impide la siguiente transacción al detectarse entre lotes/fases;
no cancela una solicitud SQL ya enviada. En reposo se comprueba al terminar el
intervalo de cinco minutos. Tras confirmar la parada y decidir reanudar, retirar
únicamente ese marcador y usar el mismo comando. El helper requiere el equipo
encendido y el proceso vivo; el launcher anterior lo recupera al iniciar sesión,
respetando paradas/errores, y no lo vuelve investigador autónomo.
El agente sigue preparando la evidencia de casos nuevos.
El cron remoto, la pausa pública y los collectors comerciales conservan sus gates.
Ejecuciones reales y alcance: [operación Puebla](PUEBLA_LOCAL_OPERATION_20261009.md).

## Revisión de identidades DENUE

El [renderer](../database/scripts/render_denue_identity_review.py) genera SQL
desde una corrida capturada y un fixture de IDs investigados; no ejecuta SQL.
Seguir el [comando y límites](../collectors/README.md#revisión-de-identidades-denue-ya-capturadas).
`identity_activity_codes` permite declarar por marca las clases diagnósticas
621511/621512 o de hospital general 622111/622112; el valor por defecto admite
sólo diagnóstico. No convierte un hospital en laboratorio: verifica la clase
exacta del RAW y conserva `location_type=hospital`, ubicación `pending` y marca
`verification_pending`. Mantiene hash, corrida licenciada y observación/auditoría.
Comprobar ledger sin vínculos previos, ejecutar primero rollback y volver a leer
ledger, después commit y recibo exacto. Tras una respuesta perdida, inspeccionar
ledger antes de reintentar; los guards abortan ante identidades ya enlazadas.
Las ocho sedes de la revisión 04 se comprobaron así el 11-oct: cero ofertas,
políticas y migraciones conservadas. Recuperar un vínculo candidato aplicado
requiere una revisión compensatoria acotada; no borrar su evidencia o replay.

Para añadir sedes bajo una marca existente, el fixture admite `existing_brand`
con exactamente `id`, `name`, `normalized_name`, `slug`, `website_url`, `status`
y `verification_status`. UUID y campos deben coincidir con la fila investigada;
el estado debe ser `active`. El renderer no actualiza ni duplica esa marca:
bloquea su fila durante la operación y compara al terminar su snapshot completo.
El recibo `brands` cuenta sólo marcas nuevas y, si hay reutilización, añade
`brands_reused`. Un enlace o colisión previos abortan, también en esta ruta.
Zacatlán se aplicó así el 11-oct: rollback sin vínculo y commit con un hospital
`pending`, cero marcas nuevas, una reutilizada íntegra y cero ofertas.
Evidencia: `identity-review-07/` bajo los artefactos de expansión Puebla.

## Comprobaciones por cambio

| Directorio | Comandos | Alcance de la evidencia |
| --- | --- | --- |
| `apps/api` | `npm.cmd run typecheck`; `npm.cmd test` | Tipos y comportamiento del Worker con sus pruebas. |
| `apps/admin` | `npm.cmd run typecheck`; `npm.cmd test`; `npm.cmd run build` | Tipos, pruebas y bundle; build requiere configuración válida de producción. |
| `apps/patient` | `flutter analyze`; `flutter test` | Análisis y comportamiento cubierto por tests. |
| `collectors` | `python -m pytest -q` | Parsers/pipeline/transportes cubiertos por fixtures. |
| raíz | `python -m pytest -q` | Suite Python de database, collectors, scanner y OCR; no ejecuta por sí sola contratos en Supabase. |
| `apps/ocr-service`, `apps/document-scanner` | `python -m pytest -q` en cada directorio | Servicio afectado con sus dependencias instaladas. |
| raíz | `git diff --check` | Errores de espacios del diff, no calidad funcional. |

Para build web y headers de paciente usar [su README](../apps/patient/README.md).
Para Admin usar `npm.cmd run render:headers` con los mismos orígenes revisados del
build. No publicar un bundle compilado con `api.example`; CI usa placeholders
únicamente para comprobar los controles de configuración.

Verificar interfaz manualmente cuando cambie presentación. Para documentación,
verificar enlaces, rutas, ejemplos, UTF-8 y escenarios de uso; no repetir todas las
pruebas funcionales si no se modificó código ni existe un hallazgo que lo justifique.

## Base enlazada y contratos SQL

Desde `database`, con CLI Supabase instalado/autenticado y enlace al proyecto
correcto. Verificar identidad del entorno sin revelar tokens antes de usarlo.

```powershell
supabase migration list --linked
supabase db push --dry-run
python scripts/check_migration_order.py
python scripts/check_runtime_schema.py
python scripts/run_sql_contracts.py --cli npx.cmd --package supabase@2.116.0 --test clinical_resolver_test.sql
```

El resultado esperado del runner es `PASS <archivo>: N/N` y salida exitosa. Sin
`--test` ejecuta todos los contratos. Admite `--cli` para un ejecutable instalado.
Los contratos usan transacciones con rollback, pero ejecutan SQL en la base
enlazada: comprobar entorno y dependencias antes de iniciarlos.

No acreditar una suite usando únicamente `supabase db query --file ...`: la API
puede devolver sólo el último result set. El runner conserva y valida todas las
aserciones, rechaza errores, resultados truncados, skips y planes incompletos.

Un dry-run no aplica migraciones. Un reset local sí destruye/recrea la base local;
no usarlo sobre datos valiosos sin autorización y recuperación definida. No ejecutar
`supabase init` como rutina en este repositorio ya configurado.

## Captura semanal de laboratorios chicos

(Desde el 4-dic-2026 incluye también laboratorios grandes y Dr. Simi.)

Decisiones del propietario: D-034 (3-dic-2026, laboratorios chicos) y D-035 (4-dic-2026,
laboratorios grandes y Dr. Simi). Se recolecta una fuente sólo si tiene
`usage_policy_status='approved'`, endpoint activo y su marca está **activa** (el
interruptor «Visible» de Admin → Proveedores).

- Genéricas (laboratorios chicos): Family Labs, Labopat, Laboratorio Asesores, Labxonaca,
  Lafer, Verkenlab, Riex y Clínica de Diagnóstico.
- Dedicadas (`DEDICATED` en `weekly_small_labs.py`): Salud Digna (catálogo y
  sucursales), Chopo (`--max-pages 80`), Ruiz, Linfolab, Dr. Simi (sucursales) y Dr. Simi
  catálogo con precios por sucursal de Puebla (`cli_dr_simi_catalog`, API pública
  `portal.ssdrsimi.com.mx/API_SSS/api`, sólo endpoints de catálogo). SEMIN queda fuera:
  su `robots.txt` prohíbe la API de catálogo.
- Ejecutor: `python -m pruevia_collectors.weekly_small_labs --artifact-root DIR`
  (`--only CLAVE` para una sola fuente; `--dry-run` no publica). Respeta `robots.txt`,
  vuelve a comprobar la aprobación antes de publicar y sólo escribe evidencia en
  `ingest`; nunca catálogo, ofertas ni precios.
- GitHub Actions: [collector-small-labs-weekly.yml](../.github/workflows/collector-small-labs-weekly.yml),
  domingos 02:17 (Ciudad de México), límite 240 min. Requiere la variable de
  repositorio `PRUEVIA_SMALL_LABS_WEEKLY_ENABLED=true` y el secreto
  `SUPABASE_ACCESS_TOKEN` (token personal de Supabase, no la contraseña de la base).
- Respaldo local: tarea de Windows «Pruevia - laboratorios chicos (semanal)», lunes
  09:00, [scripts/run_small_labs_weekly.ps1](../scripts/run_small_labs_weekly.ps1) con
  `collectors/.venv` y `--skip-recent-days 5` (salta lo ya capturado por GitHub).
  Registros en `collectors/artifacts/weekly-small-labs/run-*.log`.
- Una corrida `quarantined` o `failed` no se publica. Después de publicar la evidencia,
  `database/scripts/publish_exact_provider_offers.py` crea ofertas sólo para títulos con
  coincidencia exacta (D-036) y con `--queue-pending` manda el resto a la cola de revisión
  clínica ([guía](AGENT_HANDOFF.md#camino-de-los-datos-de-la-captura-a-la-app)).
- Para retirar a un proveedor (p. ej. si responde al aviso pidiendo no aparecer):
  Admin → Proveedores → apagar «Visible». Desaparece de búsqueda, resolución y
  paquetes y la captura semanal lo salta; sus datos se conservan y al reactivarlo
  vuelve igual. Cada cambio queda en `audit.events` (`provider_brand.status_changed`).
- Para detener todo: variable en `false` / deshabilitar la tarea.

## Actividad mínima de Supabase

[supabase-keepalive.yml](../.github/workflows/supabase-keepalive.yml) consulta dos
veces al día `GET /api/v1/services/{id}` del API productivo, que ejecuta
`api_service_detail` en Supabase para evitar la pausa por inactividad del plan
Free. No usa secretos ni incrementa los contadores agregados (sólo búsqueda y
resolución cuentan). La llave publicable directa recibe 401 en las RPC públicas
por diseño; no ampliar permisos de `anon` para este fin. El cron del Worker no
toca la base mientras `NORMALIZATION_REPROCESS_ENABLED=false`. GitHub desactiva
workflows programados tras 60 días sin commits: reactivarlo desde Actions.
Si el API se pausa (503), el keep-alive falla y deja de generar actividad.

## Publicación y recuperación

[deploy-api-dev.yml](../.github/workflows/deploy-api-dev.yml) contiene un workflow
para `develop` protegida y entorno `development`. Su presencia no demuestra que
protecciones, secretos o ejecución estén configurados en GitHub.

[wrangler.toml](../apps/api/wrangler.toml) usa `pruevia-api-dev` y
`APP_ENV=production`: el sufijo del nombre no rebaja los controles. Verificar
cuenta, versión, origen y bindings del destino. `wrangler secret put` escribe
configuración remota; no usarlo como diagnóstico.

El Worker de producción tiene un trigger horario para el reproceso exacto de
normalización y llama a la RPC exclusiva
`api_admin_reprocess_exact_crawler_normalizations`. La migración está aplicada y
los contratos SQL completos pasaron. El flag permanece explícitamente en
`NORMALIZATION_REPROCESS_ENABLED=false`; no se ha ejecutado `apply`. Mantenerlo
así hasta revisar políticas de fuente, preview/canaria y monitoreo. La activación
también requiere actor auditable y un límite entre 1 y 200. Ninguna ruta usa
fuzzy/IA para aprobar equivalencias.
Para comprobar sintaxis y comportamiento aislado de esta migración sin tocar
Supabase: desde `database/`, ejecutar
`powershell -NoProfile -ExecutionPolicy Bypass -File scripts/run_exact_crawler_pg12_smoke.ps1`.
Usa PostgreSQL 12 de Laragon en una carpeta temporal y la elimina al terminar;
no sustituye `run_sql_contracts.py` sobre el esquema remoto real.
La primera activación requiere aprobación crítica, una ventana de monitoreo y
revisión de los logs de auditoría. Para recuperar, volver a `false` y publicar
la configuración corregida; no se borran decisiones ya auditadas.

Para cambios críticos usar la [propuesta y aprobación](DECISIONS.md#cambios-críticos-y-aprobación)
antes de ejecutarlos. Preparar recuperación según el recurso: versión previa del
Worker, corrección hacia delante de esquema y respaldo/restauración para datos.
No ejecutar una restauración que descarte escrituras sin identificar su alcance.

### Pausa temporal de producción (25-sep-2026)

La pausa aprobada mantiene el Worker `pruevia-landing` disponible, devuelve `503`
en todas las rutas del API con `crons = []`, y redirige los Workers Patient/Admin
al landing. Configuraciones temporales: `apps/api/wrangler.paused.production.toml`,
`apps/patient/wrangler.paused.production.toml` y
`apps/admin/wrangler.paused.production.toml`. La configuración normal queda
intacta. La PWA ya instalada puede conservar recursos locales; no puede consultar
el API.

No se debe reanudar sin una aprobación nueva. Para una recuperación aprobada,
Wrangler permite volver a versiones concretas mediante `wrangler rollback
<version-id> --name <worker> --yes`. Versiones funcionales anteriores: API
`c07c62a6-0c08-4226-a141-9f909e4445c8`, Patient
`303acaac-c5d0-4f39-a9ae-7e63ea1b5d31`, Admin
`4b16c144-bca9-4518-91c7-514036130181` y Landing
`d5cd3120-e60a-4a54-863e-2e0db4101e21`. Tras recuperar el API, verificar sus dos
triggers originales (`17 * * * *` y `17 14 1 * *`) además del estado HTTP; no
asumir que rollback restauró schedules. El cron mensual DENUE y el horario de
normalización deben seguir sin ejecutar sus acciones mientras sus gates estén
apagados. Evitar un deploy completo desde un árbol local con cambios pendientes.

Referencias de detalle: [seguridad](SECURITY_HARDENING_20260904.md),
[operación histórica](DEV_OPERATIONS.md), [errores](ERROR_HANDLING.md).
