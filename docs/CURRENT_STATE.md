# Estado y prioridades de Pruevia

**Agentes nuevos: empezar por la [guía de arranque](AGENT_HANDOFF.md).**

**11-dic: búsquedas amplias de imagen ya no dan 504.** «tomografía», «ultrasonido», «resonancia» y «rayos x» fallaban en la app («no se pudo conectar» / tardó demasiado): `api_resolve_search_v4` lanzaba una búsqueda difusa completa (`api_search`, ~250 ms) por cada candidato, y con 46–47 candidatos tardaba ~11 s, por encima de `SUPABASE_TIMEOUT_MS=5000` del Worker. Migración `20261211120000_resolve_search_set_based_offers` (aplicada y registrada, 121 migraciones): mismas reglas de oferta, leídas por `service_id` en una sola pasada. Evaluación previa con rollback en 13 búsquedas: candidatos, estados y ofertas idénticos (tomografía 264/264, ultrasonido 516/516); tomografía 11,263 ms → 264 ms. En vivo, `/api/v1/search` responde 200 en ~1.3–3 s. Contrato `offer_link_metadata_test` #9 (chequeo textual del `distinct on`) actualizado a la forma nueva. Fallan igual que antes, sin relación con el cambio: `resolution_confidence_guard` #10, `clinical_resolver` #14, `offer_link_metadata` #20 (960 alcances de mercado/marca de Salud Digna) y `resolver_unification` #3. Recuperación: volver a crear la definición anterior de `api_resolve_search_v4` (la de `20261203120000_radiography_protocol_guard.sql`) en una migración nueva. Pendiente menor: la respuesta del resolutor para «ultrasonido» pesa ~476 KB (todas las ofertas de 47 candidatos); la captura de revisión la rechaza por tamaño (es best effort).

**5-dic: Salud Digna en sus 13 sucursales y revisión de los 6,554 títulos pendientes en curso.** Captura de 13 sucursales (10,577 registros, corrida `1edddfd8`), publicada; ofertas exactas aplicadas: 11,244 precios por sucursal de Salud Digna y 1,559 ofertas activas. La captura semanal ya incluye las 13 sucursales (`SALUD_DIGNA_PUEBLA_SLUGS`). Revisión de pendientes (el propietario la delegó: no aprueba título por título): [propuesta y herramientas](proposals/20261205-large-labs-literal/), contratos en `collectors/artifacts/literal-large-labs-20261205/contracts` (171 lotes: 6,276 conceptos literales nuevos, 85 reutilizados con motivo y 55 cierres «no es estudio»; 17 títulos con grafías múltiples o término ambiguo quedan pendientes). **Falta**: la evaluación previa con rollback (`literal_probe.py`) se interrumpió por falta de memoria del equipo; después aplicar (`--apply`), cerrar los no-match (`no_match_close.py --apply`) y volver a correr `publish_exact_provider_offers.py` para crear las ofertas.

**4-dic (noche): ofertas exactas publicadas (D-036).** 1,399 títulos de Ruiz (236), Chopo (170), Salud Digna (sucursal 332, 810) y Dr. Simi (183) coinciden exactamente con conceptos aprobados: **1,404 ofertas activas** (antes 234), con precio y enlace. Se excluyen los títulos sin precio y los duplicados con precio distinto; se desactivaron 4 ofertas de Salud Digna creadas en un primer intento con precio ambiguo. Verificado en vivo: «leptina» devuelve Chopo, Ruiz, Dr. Simi y Salud Digna. **6,601 títulos sin coincidencia exacta** quedan pendientes en la cola de revisión clínica (Ruiz 4,366, Chopo 1,367, Dr. Simi 855, Salud Digna 13). Script reutilizable: `database/scripts/publish_exact_provider_offers.py`; recibos en `collectors/artifacts/exact-offers-20261204/`.

**4-dic: captura semanal ampliada a laboratorios grandes y Dr. Simi (D-035) e interruptor de proveedor en Admin.** Primera publicación de evidencia: Ruiz 4,616, Chopo 1,537 (se omiten tarjetas sin precio), Dr. Simi catálogo 1,038 estudios con precio en Puebla (nuevo `cli_dr_simi_catalog`), Salud Digna 832 + 16 sucursales, Linfolab 6, Dr. Simi sucursales 1. SEMIN excluido por `robots.txt`. 15 fuentes aprobadas; sin ofertas nuevas. Aviso a laboratorios: [borrador](outreach/AVISO_LABORATORIOS_20261204.md).

**4-dic: captura semanal de laboratorios chicos activa (D-034).** Ver [operación](OPERATIONS_GUIDE.md#captura-semanal-de-laboratorios-chicos); primera corrida: 107 registros de 6 fuentes; Clínica de Diagnóstico falla (dominio) y Riex en cuarentena. Se corrigió `render_ingest_artifact.py`, que sobrescribía la política de la fuente.

**3-dic: composición declarada de 5 perfiles** (32 componentes; sólo donde la fuente lista el contenido; [detalle](proposals/20261203-literal-imaging/README.md#composición-de-perfiles-3-dic-panel_componentspy)).

**3-dic: cero pendientes del crawler.** Imagen literal de Salud Digna (TC, RM,
ultrasonido, densitometría, 83 radiografías sin protocolo, ECG, nutrición: 1,289
registros) y pendientes finales de laboratorio, perfiles, patología e imagen de otros
proveedores (280) aplicados con evaluación previa con rollback; 14 registros que eran
encabezados de categoría o nombres genéricos sin técnica cerrados como `no_match` con
motivo mediante `api_admin_review_normalization`. **1,262 conceptos activos, 234
ofertas, 0 pendientes.** Perfiles quedan como pedidos nominales sin composición.
[Contratos, pruebas y recuperación](proposals/20261203-literal-imaging/README.md).

**3-dic: imagen y propuestas de precio publicadas (D-033).** Migraciones
`20261203120000_radiography_protocol_guard` y `20261121100000_provider_price_proposals`
aplicadas y registradas (119 migraciones). API `pruevia-api` versión
`c28cea73-eca5-428b-b0a5-727961aca340` (anterior `ae11d63f-7d98-4150-804b-9f26334f358c`)
con `RADIOGRAPHY_PROTOCOL_GUARD_ENABLED=true` y las rutas de propuestas de precio;
portal `pruevia-providers` `365b6b11-6efd-4376-a644-590d2510aa59` (anterior
`445a8f32-…`; además corrige la CSP, que bloqueaba API/Supabase en `connect-src`);
Admin `98c4c847-6429-486a-8a90-2ba1d07341e1` (anterior `453ed6a5-…`). Importados
seis contratos de radiografía: 138 conceptos, 138 protocolos, 966 registros, sin
ofertas. Evaluación previa con rollback: 787/787 búsquedas existentes idénticas,
138/138 títulos exactos, 0 confusiones con calificadores añadidos; en vivo, elegir
«rodilla AP» para «rodilla AP y lateral» devuelve 409. **925 conceptos activos,
234 ofertas, 1,583 registros pendientes.** Recuperación: `recovery-ROLLBACK.sql`
de `collectors/artifacts/imaging-integration-20261108/release-v4` (ocultar
identidades y restaurar seis funciones) y `wrangler rollback` a las versiones
anteriores. Pruebas que ya fallaban sin estos cambios: API 3 (ortografía y
analítica), Patient 4 (analítica, bienvenida, agrupación). Siguen pendientes
TC, RM, ultrasonido y 83 radiografías fuera del contrato (necesitan contratos
propios), perfiles de laboratorio y Papanicolaou/VPH.

**3-dic (ronda 2): dieciséis lotes más (`reviewed-aliases-20261203-06…21`)**: 140 órdenes de laboratorio de Salud Digna, SEMIN y otros cinco laboratorios (literales o alias de proveedor a conceptos existentes); 806 registros, sin ofertas. **Pendientes: 496 estudios / 2,549 registros**, de los cuales 394 estudios / 2,235 registros son imagen (rayos X, TC, RM, ultrasonido, densitometría) y esperan la aprobación D-006 del paquete de imagen; quedan 26 perfiles/químicas de laboratorio (composición pendiente) y 2 de Papanicolaou/VPH (categoría no laboratorio).

**3-dic: cinco lotes más (`reviewed-aliases-20261203-01…05`)**: 39 conceptos nuevos de Salud Digna (+ Antitrombina III e inhibidor C1 de SEMIN, prueba de embarazo de Labxonaca); 315 registros. Pendientes: 641 estudios / 3,355 registros. «Eosinófilos en moco nasal» espera el tipo de muestra `nasal_mucus` (no existe en producción); «sangre oculta en heces» ya es alias de hemoglobina humana en heces y requiere revisión. Prueba de la landing del aviso de privacidad alineada con el aviso vigente.

**2-dic: cuatro lotes aplicados y verificados** (D-031 convención clínica, D-032 TGO, diez órdenes Salud Digna): 100 registros; 11 conceptos nuevos. Términos de uso publicados en `/terminos` (3-dic, pendiente revisión del abogado). Sin ofertas ni precios. [Dictamen](DICTAMEN_CLINICO_TRIAGE_20261201.md).

**30-nov: triage corregido.** El triage ya no presenta como sugerencia un
candidato que añade un calificador ausente en la etiqueta (fracción, isotipo,
antígeno, contraste, lateralidad, protocolo, alcance). Lectura productiva sólo
lectura: 707 grupos / 3,770 filas; sugerencias 19 → 2 (anti-HCV total, TGO/AST),
ambas respaldadas por la auditoría. Sin escrituras en Supabase.
[Causa y evidencia](NORMALIZATION_CANDIDATES_AUDIT_20261130.md#implicación-para-el-algoritmo).

**30-nov: auditoría de candidatos del triage.** Se investigaron los 19 grupos
con sugerencias (32 candidatos, 91 filas) del informe local de solo lectura.
CK-MB/CK total, isoenzimas/LDH total, colesterol sin fracción, composición de
química y calificadores de imagen siguen retenidos por diferencias o falta de
atributos. La densitometría Salud Digna columna/fémur corresponde probablemente
al concepto columna/cadera, con antebrazo sólo como excepción de preparación;
la asociación queda sin aplicar. La captura SEMIN respalda el nombre anti-HCV
total para posible alias limitado al proveedor, pendiente del gate de fuente;
TGO/AST conserva bloqueo del registro SEMIN por contradicción de muestra. No se
aprobaron fuentes, aliases ni ofertas y no hubo cambios de base.
[Decisiones y referencias](NORMALIZATION_CANDIDATES_AUDIT_20261130.md).

**29-nov: triage del backlog convertido en cola priorizada.** El algoritmo
read-only agrupa investigación de términos por origen, conserva la revisión
clínica por grupo y ordena por filas afectadas; nunca aprueba ni escribe
decisiones. La cola se ejecutó con lectura completa: 707 tareas clínicas más
ocho investigaciones por dominio; quedaron 19 grupos con 32 candidatos y 76
candidatos rechazados con motivo. El snapshot productivo sigue reportando cero
exactos elegibles y 707 grupos retenidos por política. [Ciclo, reporte y límites](NORMALIZATION_AUTOMATION_LOOP_20261129.md).

**29-nov: corte productivo de cola y schedules.** Lectura de la misma base
`pruevia-dev` usada por producción: 601 conceptos, 234 ofertas, 3,780 pendientes
(3,778 no-match y 2 ambiguas), 946 cierres históricos y 3,770 filas de crawler.
Los 707 grupos están en `review_required`; el preview exacto encontró cero
elegibles y no escribió datos. El workflow SEMIN es diario, condicionado por un
flag, y sus cinco últimas corridas programadas fueron `skipped`; la última
corrida visible en la base era del 9-oct. La configuración versionada de API
declara cron horario/mensual con flags apagados; el cron remoto de Cloudflare no
se pudo verificar. [Conteos, schedules y límites](PRODUCTION_BACKLOG_AUDIT_20261129.md).

**21-nov: operación del portal de proveedores ampliada y publicada.** Se
incorporaron a `proveedores.pruevia.com.mx` la aceptación de invitaciones,
consulta de sucursales autorizadas y solicitudes auditables de correcciones; API
`ae11d63f-7d98-4150-804b-9f26334f358c`, portal
`445a8f32-7790-4a50-9a59-d8ac0c812caa`. Compilación y análisis Dart,
TypeScript y dry-runs pasaron. HTTP portal/API/intake 200, acceso anónimo 401,
origen ajeno 403. Siguen cerrados registro general, documentos y correo saliente;
no existe cuenta/membresía de prueba verificada. La propuesta de precios para
ofertas existentes quedó preparada localmente con revisión Admin y procedencia,
pero no se aplicó ni publicó: falta el token de acceso de Supabase para verificar
orden/aplicar la migración. [Alcance, evidencia y pendientes](PROVIDER_PORTAL_RELEASE_REVIEW_20261120.md).

**21-nov: portal de proveedores publicado en dominio aislado para prueba.**
Worker `pruevia-providers` versión `dcbd5f9d-e04d-464b-8ba3-1ed8fec1a608`; API
`pruevia-api` versión `fa2964ac-6dca-41c8-bbae-7db3c1c5d4ac` permite CORS sólo
desde `https://proveedores.pruevia.com.mx`. Portal, landing, PWA paciente y API
responden 200; origen ajeno 403. Registro público y documentos siguen cerrados.
No se creó cuenta ni membresía de prueba: TCP del pooler responde, pero falta
la contraseña PostgreSQL y el token administrativo de Supabase para escribir en
`identity` (`psql` devuelve `fe_sendauth: no password supplied`). El alias de
privacidad del landing reenvía a un destino verificado; envío saliente de
Cloudflare desactivado, SMTP de Supabase pendiente de verificar. El endpoint de
prueba Android confirma **1/20 registradas**, **0 activas**. [Evidencia y siguiente
paso](PROVIDER_PORTAL_RELEASE_REVIEW_20261120.md).

**13-nov: portal de proveedores aún sin publicar.** El usuario pidió un dominio
separado, sin enlaces desde landing o PWA paciente. En producción el dominio
`proveedores` no resuelve, CORS devuelve403, el registro está apagado y faltan
configuración legal y de correo; no se modificó producción. El Admin sigue siendo
privado e independiente. [Comprobaciones y requisitos](PROVIDER_PORTAL_PRODUCTION_READINESS_20261113.md).

**11-nov,21:01 Puebla: tres serologías combinadas ya buscables.** Anticuerpos
anti-HTLV I/II, Brucella IgG/IgM y Borrelia burgdorferi IgG/IgM: 3 conceptos y
24 filas aplicadas con transacción de reversión y ledger `applied_verified`.
Los títulos completos se resuelven en la API real; pares parciales por un solo
isotipo permanecen ambiguos y `HTLV PCR` no se confunde con anticuerpos. Sin
ofertas o precios creados. **601 conceptos, 3,618 filas resueltas, 3,770
pendientes**, 946 no-match terminales, 234 ofertas, 230 marcas, 316 sedes y 117
migraciones. [HTLV](CATALOG_REVIEW_HTLV_20261112.md),
[Brucella](CATALOG_REVIEW_BRUCELLA_20261112.md),
[Borrelia](CATALOG_REVIEW_BORRELIA_20261112.md).

**11-nov,20:55 Puebla: biotinidasa disponible por nombre en producción.**
Salud Digna: 8 filas nominales aplicadas sin atribuir matriz; búsqueda pública
HTTP 200, una identidad resuelta y cero ofertas. **598 conceptos activos, 3,594
resueltas, 3,794 pendientes**, 946 no-match terminales, 234 ofertas, 230 marcas,
316 sedes y 117 migraciones. La pausa del 21-oct se levantó sólo para esta
revisión aislada por nueva instrucción; no hay worker continuo. [Recibo y límites](CATALOG_REVIEW_BIOTINIDASE_20261112.md).

**11-nov,20:47 Puebla: brecha pública por palabra de muestra verificada.** El
Worker devuelve cero opciones para `orina` y `sangre`, aunque el modelo tiene
53/2 servicios con esas muestras explícitas. `biometria`, `hematica`, ECG y dos
nombres de estudio abreviados sí devuelven opciones; la selección API responde
`user_confirmed`. Se necesita explorar estudios por muestra sin autoelegir uno.
[Respuestas reales y propuesta](CATALOG_SEARCH_PUBLIC_PROBES_20261112.md).

**11-nov,20:43 Puebla: tres órdenes literales más disponibles.** Glucosa
capilar, BAAR en orina (1 muestra) y frotis de sangre periférica: 3 conceptos /24
filas incorporadas; **597 conceptos,3,586 resueltas,3,802 pendientes**. Los tres
títulos completos dieron HTTP200 en el Worker; BAAR/frotis abreviados mostraron
la opción y su selección explícita respondió `user_confirmed`. Sin nuevas ofertas,
precios, fuentes, funciones, permisos o migraciones. [BAAR](CATALOG_REVIEW_BAAR_URINE_20261112.md),
[frotis](CATALOG_REVIEW_PERIPHERAL_BLOOD_SMEAR_20261112.md),
[glucosa](CATALOG_REVIEW_GLUCOSA_CAPILAR_20261112.md).
El paquete D-006 de imagen sigue sin aprobación ni ejecución; su addendum registra
que la línea base y los conteos originales ya quedaron obsoletos.

**11-nov,20:30 Puebla: sangre oculta en heces retenida por diferencia de alcance.** Salud
Digna deja ocho filas con título y dieta, pero no declara blanco ni método;
SEMIN ya posee el mismo alias limitado a hemoglobina humana cualitativa. No se
extendió ni duplicó el concepto. [Motivo y fuentes](CATALOG_HOLD_OCCULT_BLOOD_20261112.md).

**11-nov,20:24 Puebla: glucosa capilar aplicada y verificada.** Una identidad
nominal Salud Digna/8 filas; se conserva “capilar” sin asignar blood/serum/plasma
porque falta un código capilar. Catorce consultas del resolver SQL (7 en rollback,
7 posterior) pasaron; “glucosa” conserva su concepto genérico, calificadores no
seleccionan el nuevo concepto. **595 conceptos,3,570 resueltos,3,818 pendientes,
234 ofertas,117 migraciones,230 marcas,316 sedes.** Sin cambios de funciones,
permisos, fuentes, ofertas o precios; HTTP Worker no observado.
[Detalle y recibo](CATALOG_REVIEW_GLUCOSA_CAPILAR_20261112.md).

**11-nov,20:11 Puebla: nueve órdenes nominales aplicadas y corte fresco.**
Salud Digna: cortisol salival, siete factores de coagulación individuales y
fibrinógeno; 9 conceptos/72 filas verificadas, sin ofertas ni cambios de
funciones/permisos/fuentes/cola. Controles SQL: 161 positivos/negativos y
585 conceptos previos conservados; no se probó HTTP Worker. Exportación actual
de sólo lectura: **594 conceptos activos, 3,826 pendientes/714 grupos**; baseline
lógico y cola estables. [Evidencia y límites](NOMINAL_LAB_REVIEW_20261108.md).
El paquete de imagen de 138 órdenes sigue sin publicar y requiere aprobación
específica D-006.

Tipo: punto de continuidad. Catálogo reanudado el 28-oct-2026; publicaciones
contrastadas en los cortes del 23-oct. El corte histórico de publicación de
septiembre corresponde al árbol local, el
ledger Supabase y los Workers de producción. El proyecto enlazado se llama
`pruevia-dev`, pero también es la base inicial de producción: las migraciones
aplicadas allí afectan el catálogo público. Landing, PWA, API y Admin privado se
habían publicado en sus dominios finales. El 15-oct-2026 a las 12:25 UTC se
reabrieron API y PWA por autorización expresa del usuario, tras actualizar el
aviso de privacidad y su recordatorio de 180 días. Admin privado se volvió a
publicar el23-oct conservando Cloudflare Access y autenticación de servidor.
Proveedores, feedback y analítica con identificador continúan cerrados; los
conteos diarios agregados se activaron el23-oct por petición expresa.
El registro Android se abrió
el 23-oct-2026 con nombre y Gmail, por petición explícita del usuario.
Los datos de septiembre citados abajo son cortes de evidencia, no contadores en vivo.
Advertencia de entorno: el proyecto Supabase enlazado se llama `pruevia-dev`, pero
la [decisión de publicación](ADR-003-PATIENT-FIRST-PUBLICATION.md) lo usa como
base inicial de producción. Una escritura o migración allí afecta datos que
podría consultar el sitio público; el nombre DEV no ofrece aislamiento.

## Cómo leer el estado

**8-nov,16:45UTC: fuente SD ampliada a13sedes y diferencia de precio localizada.**
Tres capturas terminadas:10,551registros válidos/10,538filas de catálogo,
sin publicación. Las13sedes ya existían, no se suman al contador316.
Comparador productivo de234ofertas/691ámbitos:15comparables con estas capturas,
14importes iguales y Mastografía Municipio Libre285→250MXN en fuente;
676sin unión de fuente, sin concluir precio incorrecto. Política comercial y
precios productivos intactos. [Evidencia y límites](SALUD_DIGNA_REFRESH_20261108.md).

**8-nov,16:37–16:40UTC: fronteras locales y fuentes renovadas.**
690elecciones/552recetas diagnósticas comprobadas; tres cambios de evidencia
congelada rechazados por SQL, protocolos inmutables y138identidades suspendidas
con966decisiones conservadas. Reversión de28tablas y servidor detenido; cadena
HTTP/OCR real y recuperación de funciones/Worker aún no observadas. Mismo
candidato sometido a aprobación, sin activación. [Alcance y límites](proposals/20261108-imaging-import/BOUNDARY_OBSERVATION.md).
Captura de ocho sucursales SD:6,932registros válidos,966/966contextos de la
propuesta coincidentes con fuente actual. Municipio Libre: dos títulos nuevos,
dos preparaciones cambiadas y ANCA con C/P explícitos; bloque separado, sin
ingerir. Directorio oficial16entradas/13sedes canónicas existentes; tres
candidatos sin ficha física no incorporados. [Evidencia y siguiente acción](SALUD_DIGNA_REFRESH_20261108.md).

**8-nov,16:24–16:26UTC: 138 órdenes/966 registros observados localmente.**
El importador real creó las966decisiones previstas sobre una copia de28tablas;
filas previas, fuentes y ofertas conservadas y ROLLBACK con28huellas iguales.
414consultas del buscador comprobadas tras importar. Observación separada del
núcleo:276positivas con ID correcto,276negativas sin resolver,585/585nombres
previos conservados y dos controles legacy sin confirmación indebida. Incluye
ocho grupos de muñeca; la fuente contiene Ñ correcta, no datos dañados.
Servidores locales detenidos. La cadena pública y recuperación completa aún
requieren evaluación. Lectura posterior de producción:585conceptos,
3,490favorables/3,898pendientes,230agrupaciones/316sedes y234ofertas; cero cierres
nuevos en producción. Usuario pidió publicar; alcance clínico D-006 concreto
preparado para aprobación en [revisión de publicación](proposals/20261108-imaging-import/RELEASE_REVIEW.md).

**8-nov,15:37UTC: núcleo de imagen observado en PostgreSQL17.6 aislado.**
Catálogo actual de16tablas y siete funciones reales. Las130órdenes propuestas
seleccionan su ID en260/260consultas literales;260consultas con INR/x2 añadidos
quedan sin coincidencia. Una regresión legacy se detectó y corrigió localmente:
585/585nombres anteriores conservados, sin confirmar AP/x2 añadidos al legacy.
Rollback local con16huellas iguales, servidor detenido y contraseña retirada.
No se ejecutaron importador ingest completo, RPC públicos, precios o JWT.
**Cero cierres productivos; último corte3,898pendientes.**
[Evidencia, candidato v5 y límites](proposals/20261108-imaging-import/LOCAL_OBSERVATION.md).

**8-nov: guarda de imagen/selección/receta/OCR preparada, sin activar.**
Captura real de121funciones; candidato de seis sustituciones y núcleo v6 intacto,
contratos fuente inmutables y control de la consulta original en elección manual
y tras corrección OCR. Tres diffs API aislados, TypeScript src termina0; SQL no
ejecutado ni imports aplicados. Impacto identificado: una radiografía legacy con
una oferta activa quedaría en aclaración;82imágenes con modalidad NULL/92ofertas
son una brecha aparte, sin inferir su modalidad. Falta evaluación conjunta,
recuperación y aprobación crítica D-006. **Siguen3,898pendientes.**
[Candidato, hashes y límites](proposals/20261108-imaging-import/INTEGRATION.md).

**8-nov: importador de imagen preparado localmente, sin activación.**
Nuevo generador aislado conserva contexto completo y procedencia, anatomía,
proyecciones/posición/costado/cantidad separados; reutiliza las guardas del
importador de aliases. Seis contratos/130grupos/910registros preparados en SQL
con ROLLBACK, no ejecutados. Otros91grupos/636registros de la categoría SD
RAYOS X conservan sus calificadores pendientes. No habilitar con el piloto
torácico anterior: faltan la guarda multirregión, evaluación y aprobación D-006.
**Siguen3,898pendientes.** [Implementación, hashes, límites y siguiente acción](proposals/20261108-imaging-import/README.md).

**8-nov,14:30–14:32UTC: inventario remoto completo y brecha principal.**
3,898pendientes/723grupos y1,393términos consultados; cero coincidencias exactas
por etiqueta y ámbito. Dos exportaciones completas con baseline estable; memoria
completa interrumpida por HTTP544, sin reutilizar un snapshot vencido. Imagen
concentra2,263registros/422grupos: se prepararon descriptores literales locales,
sin importación o equivalencia aprobada. Esquema actual sin representación de
proyecciones/protocolos; importador actual sólo laboratorio. Exportador directo
por UUID nuevo permite separar evidencia de verificación histórica de memoria.
**Cero cierres nuevos.** [Hallazgos, fuentes y siguiente acción](CATALOG_FULL_AUDIT_20261108.md).

**8-nov-2026,14:24:15UTC: Supabase reactivado y lectura real verificada.**
Solicitud única autorizada por el usuario; proyecto original `ACTIVE_HEALTHY`,
consulta mínima y baseline completados. **230agrupaciones/316sedes/585conceptos/
3,490favorables/3,898pendientes/234ofertas/117migraciones.** Sin migración,
equivalencia u oferta nueva. Recibo `supabase-reactivation-20261108/verified.json`
en artefactos; alcance en D-030. El bloqueo de consulta de14:16UTC quedó resuelto.

**8-nov: inventario local completo recuperado.** Los723grupos/3,898registros
del29-oct tienen contextos históricos del28-oct con conteos completos e ID
representativo conservado en todos los grupos. La categoría de origen RAYOS X
concentra1,546registros/221grupos, LABORATORIO1,495/188. Estos datos priorizan
el trabajo de representación de imagen; no son equivalencias aprobadas ni
contadores remotos actuales. [Cruce, evidencia y límites](CATALOG_FULL_AUDIT_20261108.md).
El usuario autorizó reactivar el mismo proyecto: solicitud aceptada14:18:26UTC,
`COMING_UP` y posteriormente `RESTORING`. Consultar D-030 y los recibos de
`collectors/artifacts/supabase-reactivation-20261108/` para el resultado posterior.

**8-nov-2026,14:16UTC: actualización del inventario interrumpida por entorno.**
La API de administración responde HTTP400 incluso a `select 1`; la lectura del
proyecto devuelve estado `INACTIVE`. No se ejecutaron escrituras ni cierres.
El corte de3,898 pendientes/723grupos del29-oct sigue siendo histórico, no una
consulta actual. Diagnóstico sin credenciales ni cuerpo de error guardado en
`collectors/artifacts/catalog-full-audit-20261108/connection-diagnostic.json`.
Se ordenaron localmente los723grupos por cantidad de registros y familias de
denominación en `name-routing.json` del mismo directorio; esa clasificación sólo
enruta investigación, no determina causa clínica ni aprueba equivalencias.
La actualización completa de memoria/contextos sigue pendiente. Siguiente acción:
investigar la inactividad y continuar el análisis con evidencia local; no repetir
aplicaciones anteriores ni declarar automatización completa.

**Secreciones y órdenes genitales,29-oct13:57:35UTC /07:57 Puebla:** cuarenta y
ocho registros SD identificados: cuatro matrices de secreción explícitas y dos
órdenes vaginal/vulvar nominales sin muestra completada. 282/282 consultas y
579nombres anteriores conservados; reversión, un envío y lectura independiente.
Memoria de48contextos conserva32matrices y16incertidumbres sin herencia.
**585conceptos /3,490favorables /3,898pendientes /230agrupaciones /316sedes /
234ofertas /117migraciones.** Inventario completo13:59:38UTC: **723grupos**.
[Evidencia, referencias y límites](SECRETION_CULTURES_20261029.md).

**Cultivos de líquidos,29-oct13:39:47UTC /07:39 Puebla:** cuarenta registros SD
identificados en cinco matrices distintas, con método explícito y calificador
P.LUMBAR conservado. Cinco referencias de muestra añadidas como datos, sin
léxico, funciones, permisos o esquema nuevos. 226/226 consultas y574nombres
anteriores observados con reversión; un envío y lectura independiente.
Memoria de este lote conserva40contextos exactos con matriz propia.
**579conceptos /3,442favorables /3,946pendientes /230agrupaciones /316sedes /
234ofertas /117migraciones.** Inventario completo13:42:35UTC: **729grupos**.
[Evidencia, contrato de referencias y límites](FLUID_CULTURES_20261029.md).

**Cultivos nominales,29-oct13:20:28UTC /07:20 Puebla:** dieciséis registros SD
identificados como órdenes de cultivo anal/de abscesos, conservando método y
material/atmósfera desconocidos; no se eligió un protocolo más específico.
85/85 consultas y572nombres anteriores observados con reversión; un envío y
lectura independiente. Memoria de este lote conserva16contextos exactos.
**574conceptos /3,402favorables /3,986pendientes /230agrupaciones /316sedes /
234ofertas /117migraciones.** Inventario completo13:23:12UTC: **734grupos**.
[Evidencia y pendientes KOH, profundidad y semen](CULTURE_ORDERS_20261029.md).

**Cultivo aerobio y método reutilizable,29-oct13:08:26UTC /07:08 Puebla:** ocho
registros SD resueltos, muestra sangre y método explícitos. Preparador, renderer,
ledger y memoria local conservan `reviewed_method`; 40/40 consultas y571nombres
anteriores observados con reversión. Un envío y lectura independiente; memoria
de esta revisión conserva método en8/8contextos históricos exactos. **572conceptos /
3,386favorables /4,002pendientes /230agrupaciones /316sedes /234ofertas /117migraciones.**
Sin funciones o léxico global nuevos, despliegue, ofertas o reinicio de cola.
Inventario completo a las13:10:21UTC: **736grupos /4,002pendientes**.
[Evidencia y alcance del soporte reutilizable](REVIEWED_METHOD_IMPORT_20261029.md).

**BAAR esputo, 29-oct 12:55:43UTC / 06:55 Puebla:** dieciséis registros SD
resueltos en dos identidades separadas de dos/tres muestras, con método y esputo
explícitos. Código de referencia `sputum` añadido sin léxico o funciones globales
nuevos. 67/67 controles y 569 nombres anteriores conservados; reversión, un envío
y verificación independiente a las12:56:01UTC. **571 conceptos / 3,378 favorables /
4,010 pendientes / 230 agrupaciones / 316 sedes / 234 ofertas / 117 migraciones.**
Una muestra sigue retenida; preparación original separada de la identidad.
[Evidencia, soporte local y límites](BAAR_SPUTUM_20261029.md).
Inventario completo posterior,12:57:46UTC: **737 grupos / 4,010 pendientes**,
cuatro páginas y agregado estable antes/después. Memoria no reconstruida;
recibos en `collectors/artifacts/catalog-after-sputum-20261029/`.

**Identidad47, 29-oct 12:49:34UTC / 06:49 Puebla:** Hospital Los Pilares
incorporado como agrupación independiente en verificación y sede pendiente.
Dirección DENUE corroborada; diferencia de nombre CLUES y subtítulo de fuente
profesional conservados, sin operador actual ni ofertas inferidos. Reversión,
un envío definitivo y observador independiente. **230 agrupaciones / 316 sedes /
569 conceptos / 3,362 favorables / 4,026 pendientes / 234 ofertas / 117 migraciones.**
[Evidencia y límites](PUEBLA_IDENTITY_47_20261029.md).

**BAAR, 29-oct 12:40:21 UTC / 06:40 Puebla:** ocho registros SD de tres muestras
de orina por microscopía resueltos, con método y discrepancia de preparación
conservados. 42/42 controles y 568 nombres anteriores observados con reversión;
un envío definitivo y verificación independiente completada a las12:42:22UTC.
**569 conceptos / 3,362 favorables / 4,026 pendientes / 229 agrupaciones /
315 sedes / 234 ofertas / 117 migraciones.** Alias exclusivo de proveedor;
sin cambio de motor, léxico global o cola/STOP. Una muestra sigue retenida.
[Evidencia, corrección del verificador y límites](BAAR_METHOD_SUPPORT_20261029.md).
Inventario completo de grupos reconsultado a las12:44:06UTC: **739 grupos /
4,026 pendientes**, paginación completa y estado agregado estable antes/después.
No se reconstruyó memoria ni se reinició la cola. Recibos:
`collectors/artifacts/catalog-next-20261029/`.

**Identidad46, 29-oct 04:25:01 UTC / 28-oct 22:25 Puebla:** once centros y unidades
rurales incorporados como agrupaciones independientes en verificación y sedes
pendientes. Dirección explícita sin número, localidad y nombres investigados
individualmente; diferencias SSA/IMB/IMS conservadas sin asignar operador actual.
Tres sedes office y ocho clinic según DENUE. ROLLBACK recuperado, un commit y
verificación independiente; anteriores identidades, catálogo, ofertas y permisos
intactos. **229 agrupaciones / 315 sedes / 568 conceptos / 4,034 pendientes /
234 ofertas.** [Evidencia y límites](PUEBLA_IDENTITIES_46_20261029.md).

**Métodos, 29-oct 04:21 UTC:** lectura actual confirma sólo electromiografía en
los métodos/léxico aprobados. BAAR requiere conservar microscopía también en
las guardas de resolución; ampliar sólo el importador no demuestra la solución.
No se activaron reglas ni se cerraron los 16 registros retenidos.
[Dependencia y siguiente implementación](BAAR_METHOD_SUPPORT_20261029.md).
La definición aislada de tres muestras se aplicó después, según el corte de
12:40UTC anterior. No inferir técnica para una muestra. Prioridad clínica
siguiente: seleccionar otro grupo pendiente por frecuencia y evidencia propia.
El agente delegado terminó por límite de uso; no hay investigación delegada
ejecutándose en segundo plano. Continúa el agente principal.
Hospital Los Pilares fue incorporado después bajo identidad47; web institucional
sin acreditar y sin ofertas nuevas. [Investigación previa](PUEBLA_PRIVATE_DISCOVERY_20261029.md).

**Catálogo reanudado, 28-oct 13:55:29 UTC:** tres revisiones ordinarias aplicadas
una vez cada una: cultivo de Vibrio cholerae en heces y coproparasitoscópicos
de una, dos y tres muestras, con aliases exclusivos de su proveedor. Once RAW
cerrados; 568 conceptos / 3,354 favorables / 4,034 pendientes y 234 ofertas.
Observación con reversión por lote: 24 o 30 consultas públicas SQL y del núcleo;
recuperación comprobada antes de cada envío. Verificación independiente del
ledger, candidatos exactos nuevos y conservación de RAW, candidatos ajenos,
funciones y permisos. Cantidades SEMIN separadas, sin intervalo de colección inferido.
STOP/cola global conservados; continúa investigación de grupos independientes.
[Corte, evidencia y siguientes casos](CATALOG_RESUME_20261028.md).

**Identidad45, 28-oct 14:02:45 UTC:** once centros de salud incorporados como
agrupaciones independientes en verificación y sedes pendientes. DENUE y CLUES
corroboran localidad y dirección explícita sin número; interiores y asentamientos
conservados, sin asignar operador actual. Tres sedes tipo office y ocho clinic
según DENUE. Observación con reversión, un commit y lectura independiente;
anteriores marcas/sedes, datos clínicos y permisos íntegros. **218 agrupaciones /
304 sedes / 568 conceptos / 4,034 pendientes / 234 ofertas.** Una identidad retenida
por parejas competidoras. [Evidencia y límites](PUEBLA_IDENTITIES_45_20261028.md).

**Preparación local, 28-oct:** preparador y renderer rechazan claves clínicas que
antes podían perderse al generar una fixture; no se habilitaron nuevas muestras
o métodos ni se modificó el motor remoto.
[Guarda y límites](CLINICAL_IMPORT_GUARDS_20261028.md).
La herramienta nueva de indicaciones Chopo conserva SKU/laboratorio y recibos,
pero detiene el AJAX actual por `Disallow: /*?`; se corrigió la comprobación
incompleta de comodines. Cero cierres por esa captura.
[Observación real y restricción](CHOPO_ENRICHED_EVIDENCE_20261028.md).

**Direcciones de sucursal,23-oct22:53local/24-oct04:53UTC:** API y Patient publicados.
Dirección comercial existente añadida por ID a búsquedas y soluciones, mostrada
bajo el nombre de la sede y en detalle móvil; sin dato inventado. Migración117
de lectura, permiso sólo para el servidor; negocios y funciones clínicas intactos.
Prueba pública:13 sucursales/13 direcciones, tres opciones de orden y Chopo Plaza
Circuito visible en navegador móvil390px. [Evidencia y versiones](BRANCH_ADDRESSES_20261023.md).

**Conteos internos,23-oct22:45local/24-oct04:45UTC:** permiso explícito de publicar
totales diarios agregados, sin texto médico ni identificadores. Migración116
aplicada tras ensayo con reversión; tres columnas y acceso sólo del servidor.
API, landing, Patient y Admin privado publicados. Avisov4; reporte administrativo,
incremento real comprobado de3 a4, petición inválida400 y lectura no autorizada401.
Analítica con identificador y captura de consultas siguen apagadas; crons vacíos.
Admin responde con Cloudflare Access; no se acredita el recorrido privado conMFA.
[URLs, versiones, límites y recuperación](AGGREGATE_USAGE_PUBLICATION_20261023.md).

**PWA,23-oct22:32 local/24-oct04:32UTC:** sólo Patient publicado para reforzar
la recepción de actualizaciones: bootstrap ymain con nombre por contenido,
navegación identificada al aceptar. Flutter idéntico al release anterior.
Navegador público: cuatro acciones350px en viewport390; Ajustes sin analítica
desactivada. Analítica sigue apagada, no se activó un contador oculto. Landing
consultado sin aviso; el reporte de otra persona aún no está reproducido.
[Cambio, capturas, limitaciones y recuperación](PWA_REFRESH_20261023.md).

**Reparación publicada,23-oct13:26UTC:** permiso concreto del usuario para llevar
la reconciliación a la base compartida. Evaluación con reversión:101 controles
clínicos satisfechos,27 respuestas públicas por fase y restauración independiente
completa. Migración115 aplicada una vez: cuatro funciones,15 servicios de imagen,
tres relaciones anatómicas y tres restricciones de T3 libre. Permisos intactos;
sin altas de conceptos, ofertas o cierres de los4,045 pendientes. Expansión pausada.
Verificación posterior:564 /564 nombres correctos y30 /30 comprobacionesHTTP,
incluidas tres selecciones de candidatos;207 marcas,293 sedes,234 ofertas.
[Publicación, evidencia y recuperación](CLINICAL_RECONCILIATION_RELEASE_20261023.md).

**Reconciliación local,23-oct13:04UTC:** fuente Ruiz completa actualizada,
4,617 registros válidos;15 títulos de imagen confirmados exactamente por fuente
y aliases vigentes. InstanciaPG17 nueva con16 tablas reales: reparaciones explícitas
de contraste/anatomía/modalidad/lado y restricción positiva de T3 libre ensayadas
con cuatro funciones. **564 /564 nombres completos recuperados**,86 /86 controles
adicionales satisfechos,4,324 invocaciones y apagado confirmado. Cero cierres de
los4,045 pendientes o cambios clínicos productivos; no pruebaRLS/JWT/HTTP.
[Propuesta, fuentes y límites](proposals/20261023-canonical-reconciliation/README.md).

**Android opcional,23-oct12:51–12:55UTC:** por precisión del usuario, se solicita
versión de Android opcional; modelo oculto. Ambas columnas conservadas/nullable.
API/landing/Patient publicados; dos envíos públicos con/sin Android guardados y
verificados; duplicado vacío conserva versión anterior. Casos sintéticos eliminados.
Migración114 aditiva, RPCv2 intacto, RPCv3 compatible; sin cambios del catálogo.
Avisosv3 coordinados. [Evidencia y versiones](ANDROID_INTAKE_PUBLICATION_20261023.md).

**Puebla y captura nueva,23-oct12:25–12:33UTC:** inventario remoto completo
207 marcas /293 sedes /564 conceptos /3,343 favorables /4,045 pendientes /
234 ofertas /113 migraciones;67 revisiones aplicadas y744 grupos abiertos.
Recolector SD recuperado: contexto TLS ahora llega al transporte y se solicita
respuesta sin compresión, conservando certificados/IP pública y límites.
Ocho sucursales capturadas,6,916 registros locales válidos:16 IDs añadidos,
23 ausentes,15 diferencias de precio y32 de contexto respecto a las capturas
anteriores. Bloque separado, sin ingestión, cierres, ofertas o borrados.
[Fuente, fallos y evidencia](PUEBLA_SOURCE_REFRESH_20261023.md).

**Identidad explícita,23-oct:** variante local comparada en4,152 invocaciones,
incluidos564 nombres principales:548 correctos y16 ausentes antes/después.
Elimina las27 observaciones resueltas por word_fuzzy; renina/Plasmodium ya no
se convierten automáticamente en variantes no especificadas. Cero cierres.
Diagnosticados12 conflictos de contraste,3 de anatomía y léxico que bloquea
T3 libre. Sin modificar motor productivo ni retirar guardas globales.
[Cambio aislado y límites](proposals/20261023-explicit-identity/README.md).

**Publicación y Android,23-oct12:14–12:18UTC:** API, Patient y landing publicados;
registro abierto con nombre/Gmail, sin municipio ni datos del teléfono. Formulario
público202 y fila real comprobada; registro sintético eliminado y ausencia verificada.
Migración113 aplicada una vez, sin cambios clínicos. Veinte lugares, reclutamiento
hasta21-ene-2027; no inicia la cohorte ni envía invitaciones. Botones públicos a390px:
Buscar/Tengo una receta/Resolver/Subir con350px de ancho y márgenes20px, antes y
después; diferencia no reproducida, sin atribuirla a caché del teléfono.
[Publicación, evidencia y recuperación](ANDROID_INTAKE_PUBLICATION_20261023.md).

**Algoritmo local completo,23-oct:** catálogo público15tablas/7funciones,
4,045pendientes/744grupos más22controles,3,020invocaciones por comparación.
PG12.22 y17.6 coinciden; variantePG17 conserva electro como propuesta ambigua
y recupera IgEgluten exacta. Cero ganancias de sin coincidencia a resolución;
16selecciones únicas observadas no son cierres. Sin cambios del motor productivo;
candidato29funciones aún no acreditado integralmente.
[Resultado, límites y fallos del arnés](ALGORITHM_LOCAL_EVALUATION_20261023.md).

**Evaluación autorizada,22-oct13:05–13:06UTC:** un envío real del candidato
combinado falló por FK audit_event_idUUID frente a audit.events.idbigint (42804).
Cliente independiente confirmó recuperación completa del estado protegido y cero
sesiones activas; sin46observaciones clínicas. Corregidas localmente dos FK y
ocho instrucciones de timeout; prueba local del fragmento reprodujo el error y
aceptó la corrección. GramáticaPG17 analiza29cuerpos/4bloques; no validación clínica.
Segundo plan23casos preparado sin enviar y con autorizaciónfalse.
[Resultado, límites y corrección concreta](proposals/20261022-clinical-evaluation-results/README.md).

**Identidad44 aplicada,22-oct13:03UTC:** centros de salud de Atzala y Naupan,
dos agrupaciones independientes verification_pending y sedes pending. DENUE
conservado, CLUES corroborado sin asignar operador actual; sin ofertas nuevas.
**207marcas/293sedes/564conceptos/3,343favorables/4,045pendientes/234ofertas /
112migraciones**. Commit único, lectura independiente y registros anteriores
íntegros. El primer preview se detuvo por tamaño físico de DB, se inspeccionó
sólo lectura sin replay y se confirmó recuperación lógica antes de aplicar.
[Evidencia y límites](PUEBLA_IDENTITIES_44_20261022.md).

**Revisión79 retenida,22-oct12:50UTC:** ocho RAW de tinción de Gram investigados;
22consultas públicas SQL/22core observadas en rollback. Se pierde x2/negación y
el core con proveedor confunde KOH con Gram. Estado protegido íntegro y ledger
no aplicado; cero cierres. Candidata archivada fuera de database/data. Identidad44
contrasta234pares históricos con bindings frescos:194pares/186DENUE sin vínculo;
cero candidatos por filtro estricto de nombre idéntico y exterior numerado.
[Evidencia, límites y siguiente acción](proposals/20261022-gram-retained/README.md).

**Revisión78 aplicada,22-oct12:45:29UTC:** una orden de búsqueda de espermatozoides
en orina posterior a eyaculación y alias exclusivo Lafer; dos RAW resueltos.
**205marcas/291sedes/564conceptos/3,343favorables/4,045pendientes/234ofertas /
112migraciones**. Observación provisional16consultas públicas SQL/16core, rollback
comprobado; commit único y ledger aplicado. Verificador inicial omitió candidatos
exactos esperados; inspección posterior de sólo lectura confirmó sus dos filas y
conservación de candidatos ajenos. Funciones/RAW/permisos intactos, cola y STOP
sin reactivar. Cuatro filas Lafer de otras órdenes siguen retenidas.
[Alcance, incidente del verificador y evidencia](CATALOG_REVIEW_78_20261022.md).

**Inventario fresco,22-oct12:36:52UTC:** 205marcas/291sedes/563conceptos /
3,341favorables/4,047pendientes;745grupos y1,349términos. Memoria66revisiones
reconstruida por ledger; planificación739grupos/4,034filas por investigar y
6grupos/13filas con retención temporal documentada. Seis RAW Lafer reconsultados,
tres definiciones aclaradas por fuente oficial, aún sin fixture ni cierres.
[Evidencia, límites y siguiente acción](CATALOG_REFRESH_AND_LAFER_20261022.md).

**Investigación77,22-oct12:31UTC:** dos fichas SEMIN consultadas con HTTP200;
`sinAcro` recuperado no distingue colesterol total/fracción ni actividad/concentración
de renina. Ambos retenidos; cero cierres y cero escrituras en base. Evidencia nueva
evita repetir la hipótesis del campo omitido; contadores globales no reconsultados.
[Fuentes, hashes y siguiente acción](CATALOG_RESEARCH_77_20261022.md).

**Evaluación preparada,22-oct04:53UTC:** ejecutor de intento único y plantilla
con23consultas/46observaciones antes/después, terminaROLLBACK; sin enviar.
Captura real de sólo lectura:127funciones y27grupos protegidos;205marcas/291sedes /
563items/112migraciones. Ejemplo de autorizaciónfalse y ningún intento creado.
Pendiente aprobación específica AGENTS/D-006 para esta evaluación; datos ordinarios
siguen independientes. [Alcance, riesgos y evidencia](proposals/20261022-controlled-evaluation/README.md).

**Integración combinada,22-octUTC:** SQL de requisitos/paneles/imagen preparado,
29funciones y4tablas propuestas; baseline27definiciones tras lectura127funciones.
API aislada conserva selección/typos y TypeScript termina0; borradorSQL sin ejecutar ni
publicación. Cinco paneles históricos tienen una oferta activa que el registro
vacío retendría. Evaluación anterior retirada por terminadores; completar
observaciones/transporte antes de solicitar aprobación D-006 de nueva evaluación.
[Candidato y evidencia](proposals/20261021-combined-clinical/README.md).

**Imagen,21-oct local /22-octUTC:** recuperadas30entradas de fuentes runtime de
Patient por hashes de recibos publicados; manifiesto y JS públicos200coinciden.
Candidato aislado de guía de imagen sobre esa base, sólo2archivos cambiados;
análisis, compilación release y estampaciónPWA terminaron0, fuentes intactas.
sin SQL, despliegue o cierres clínicos. La integración combinada sigue pendiente.
[Evidencia y límites](proposals/20261021-imaging-patient/README.md).

**Identidad43,21-oct local /22-oct04:02UTC:** una clínica ISSSTE Texmelucan añadida
reutilizando marca íntegra. **205 marcas /291 sedes /563 conceptos /3,341 favorables /
4,047 pendientes /234 ofertas /112 migraciones**. Tres candidatos retenidos por
interiores/domicilio. Planificador conserva categoría de origen y su campo:
inventario73 tiene2,263filas en categorías de imagen, sin prometer cierres.
[Evidencia y siguiente acción](PUEBLA_IDENTITY_43_AND_SOURCE_ROUTING_20261021.md).

**Reanudación e identidad42,21-oct local /22-oct03:53UTC:** cinco vínculos DENUE aplicados a sedes
existentes; snapshots completos, RAW, bindings previos y fuentes conservados.
205 marcas /290 sedes /563 conceptos /3,341 favorables /4,047 pendientes /
234 ofertas /112 migraciones. Planificador local conserva bloqueos con evidencia:
ejecución sobre corte73 deja741 grupos por investigar y4 grupos/11 filas esperando
cambio, sin cerrar registros. Agentes no reactivados; watcher y STOP siguen detenidos.
[Evidencia y algoritmo](PUEBLA_IDENTITIES_42_AND_RESEARCH_PLANNER_20261021.md).

**Corte solicitado,21-oct13:09UTC:** 205 marcas /290 sedes /563 conceptos /
3,341 favorables /4,047 pendientes /234 ofertas /112 migraciones, reconsultados.
Cola60 sin cambios y hashes íntegros; último ledger clínico already_applied.
Ejecutor local ausente confirmado, STOP presente y estado histórico corregido;
agentes instruidos a cerrar sin abrir bloques. Automatización parcial guardada,
no algoritmo autónomo completo ni propuestas clínicas activadas.
[Corte y reanudación](CLEAN_CUT_20261021.md).

**Identidad41 y evidencia SEMIN,21-oct12:59–13:03UTC:** dos sedes incorporadas,
una marca nueva y marca ISSSTE reutilizada sin modificarla. **205 marcas /290
sedes /563 conceptos /3,341 favorables /4,047 pendientes /234 ofertas**.
Collector local conserva sinAcro y producto→IDs de sucursal como referencias
no verificadas; tres cuerpos reales derivados sin ingesta, campos previos íntegros.
SEMIN muestra precio sucursal/online, sin evidencia de membresía; selector exige
acceso. [Evidencia y continuidad](PUEBLA_IDENTITIES_41_AND_SEMIN_EVIDENCE_20261021.md).

**Revisión74,21-oct12:43–12:46UTC:** soporte local de moco nasal preparado con
guarda íntegra y76fixtures/152SQL previos idénticos. Observación25consultas por ruta
retiene8eosinófilos: pérdidas de serie/isotipo/negación y genéricos en proveedor.
Registro insertado sólo dentro de rollback:9muestras remotas/8RAW íntegros,
ledger not_applied, sin encolar ni cerrar. [Evidencia y límites](CATALOG_REVIEW_74_20261021.md).

**Identidad40,21-oct12:39UTC:** cinco establecimientos incorporados con nombres/
direcciones/clases conservados,199marcas/283sedes anteriores íntegras. SEMIN ya
vinculado desde agosto excluido. **204marcas/288sedes/563conceptos/3,341favorables /
4,047pendientes/234ofertas/112migraciones**.201hipótesis restantes del discovery234,
no nuevas identidades aprobadas. [Evidencia y límites](PUEBLA_IDENTITIES_40_20261021.md).

**Revisión73 e identidad39,21-oct05:41–05:42UTC:** ocho BenceJonesurinaria incorporados,
23consultas públicas/23deproveedor observadas,24RAW íntegros y16rotavirus/BK retenidos.
Ocho establecimientos añadidos,191marcas/275sedes anteriores íntegras; discrepancia
IMSS/IMSS-Bienestar conservada sin asignar red. **563conceptos/3,341favorables /
4,047pendientes/199marcas/283sedes/234ofertas/112migraciones**. Cola60, mismo worker.
Evaluación acotada del motor preparada y aprobación D-006 solicitada; sin ejecutar
SQL compartido ni publicar. [Evidencia y continuidad](PUEBLA_REVIEW_73_AND_IDENTITIES_39_20261021.md).
Inventario completo05:48UTC:745grupos/4,047pendientes/1,349términos; memoria66revisiones,
424aliases/443reglas/2,981contextos históricos.60ledgers verificados,273archivos previos
conservados; fuentes/contadores/cola/resolvedor base intactos. Ningún pendiente
aprobado por memoria. Relectura12:30UTC (21-oct local): mismos conteos, review73
already_applied; PID17024 vivo y watching. Corte archivado, no job investigador.

**Revisión72 e identidad38,21-oct05:31–05:32UTC:** anticuerpos MuSK Chopo y captación
T3 SEMIN con suero incorporados;37consultas públicas/37deproveedor observadas,
diezRAW y vecinos íntegros. Cinco establecimientos nuevos,186marcas/270sedes previas
intactas; Beneficencia1001/1012 retenida. **562conceptos/3,333favorables/4,055pendientes /
191marcas/275sedes/234ofertas/112migraciones**. Cola59, mismo PID17024 sin reiniciar.
Moco nasal8 requiere muestra explícita. Diagnóstico actual: biometría+INR/x2 pierde
requisito y API local devuelve ready/complete; sin activar corrección compartida.
[Evidencia y continuidad](PUEBLA_REVIEW_72_AND_IDENTITIES_38_20261021.md).

**Identidad37 y revisión71,21-oct05:21–05:23UTC:** cuatro UMF numeradas incorporadas
con nombres y domicilios DENUE conservados; rollback, único commit y observador
independiente:182marcas/266sedes anteriores íntegras, cero ofertas nuevas.
**186marcas/270sedes/560conceptos/3,331favorables/4,057pendientes/234ofertas/112migraciones**.
IgE trigo Chopo1 retenido:30consultas públicas/30deproveedor en rollback muestran
siete variantes incompatibles seleccionadas, incluidos IgG/IgA/x2/sinIgE.
Ledger not_applied, contadores/fuentes intactos; sin encolar ni cambiar resolvedor.
[Evidencia y continuidad](PUEBLA_IDENTITIES_37_AND_REVIEW_71_20261021.md).

**Revisión70,21-oct05:11:58UTC:** tres anticuerpos Chopo incorporados con diana,
isotipo y suero explícitos: SchistosomaIgG, T.cruziIgM y P.falciparumIgG.48consultas
públicas/48deproveedor observadas; variantes examinadas no seleccionan los nuevos
conceptos. Tres RAW y definiciónChagas total previos íntegros, sin ofertas nuevas.
Referencias leídas por webtool; HTTP directo403 conservado sin presentarlo como200.
**560conceptos/3,331favorables/4,057pendientes/182marcas/266sedes/234ofertas/112migraciones**.
Cola58, PID17024 en vigilancia; sin cambios de código o despliegue.
[Evidencia y continuidad](CATALOG_REVIEW_70_20261021.md).

**Revisión69,21-oct05:02:40UTC:** actividadfactorXIIIenplasma Chopo incorporada,
un concepto/una fila; RAW y factorVIII previos intactos. Importador admite guard
de título íntegro exclusivo de proveedor con matriz literal inequívoca;56lotes/
112SQL anteriores idénticos.24consultas públicas/24deproveedor observadas sin
selección incompatible entre vecinos examinados; sin cambiar resolvedor.
Cola57, recarga ordenada1812→17024. **557conceptos/3,328favorables/4,060pendientes /
182marcas/266sedes/234ofertas/112migraciones**. Sin despliegues ni ofertas nuevas.
[Evidencia y continuidad](CATALOG_REVIEW_69_20261021.md).

**Identidad36,21-oct04:54:37UTC:** seis establecimientos privados incorporados,
con nombres distintivos y domicilios numerados concordantes. Sufijos de formas
sociales documentados sin inferir persona jurídica; asentamientos y clases DENUE
conservados. Rollback, único commit y cliente independiente:176marcas/260sedes
previas íntegras; RAW/políticas/contadores clínicos intactos. **182marcas/266sedes /
556conceptos/3,327favorables/4,061pendientes/234ofertas/112migraciones**.
Nuevas identidades pendientes de verificación comercial, cero ofertas añadidas.
[Evidencia y continuidad](PUEBLA_IDENTITIES_36_20261021.md).

**Revisión68 e identidad35,21-oct04:43–04:46UTC (20-oct local):** vitaminaD25-hidroxi
total y actividadproteínaC en plasma incorporadas: dos conceptos/dos registros;
definición genérica previa y RAW intactos. BIO-TECK Tepeaca y Médica Norte Acatzingo
añaden dos marcas/sedes candidatas, sin ofertas. **556 conceptos /3,327 favorables /
4,061 pendientes /946 históricos /176 marcas /260 sedes /234 ofertas /112 migraciones**.
CélulasLE8 retenidas: rollback pierdeIgG/x2 tras nombre canónico; factorXIII1
retenido por guard de muestra. Cola56; PID16372 ausente,55ledgers auditados antes
de restaurar PID1812. API/Admin/Paciente localesHTTP200. Sin despliegue.
Inventario completo04:48:32UTC:752grupos/4,061pendientes/1,335términos; memoria
62revisiones/417aliases/436reglas/2,967históricos.56ledgers y253archivos previos
verificados; contadores/fuentes/cola/resolvedor intactos, ningún pendiente aprobado
por memoria.
[Evidencia, retenciones y continuidad](PUEBLA_REVIEW_68_AND_IDENTITIES_35_20261021.md).

**Pasteur y revisión66,20-oct13:48:55UTC:** sitio concordante incorporado a marca
existente con nota fechada y antecedente íntegro. Rollback y único commit,
observador independiente; sede/RAW/políticas y contadores conservados. Sin nuevas
ofertas: categorías generales no prueban estudios. Revisión66 clasificó22grupos/
176RAW sin nueva equivalencia clara; propuesta FTA aislada conserva55lotes/110SQL,
sin activación ni cierres. Persisten554conceptos/3,325favorables/4,063pendientes,
174marcas/258sedes/234ofertas/112migraciones.
[Evidencia y siguiente acción](PUEBLA_WEBSITE_AND_REVIEW_66_20261020.md).

**Selección y navegación móvil, 20-oct:** implementadas localmente para la
petición de flujo. Confirmar Biometría hemática desde `hematica` devuelve34ofertas;
IDajeno/incorrecto409/400. Móvil390px: proveedor→sucursal→Atrás conserva selección,
consulta yposición; Ruiz también observado sin nuevas llamadas. Escritorio1280px
mantiene panel. Cero errores de página; typecheck/análisisDart ybuilddebug correctos.
Palabras sencillas observadas: biometría seleccionable con34ofertas; orina/sangre
con5/4opciones guiadas; electro/electrocardiograma con2/3modalidades. Corrección
de prefijo con letras intercambiadas permite sugerencias para `eelctro`, sin
elegir automáticamente ni perder calificadores. API aislada nueva empaquetada
en `api-release-typo/`; paquetes anteriores conservados.
Paquetes API/PWA preparados para revisión; **sin publicación**, espera aprobación
concreta D-006. [Resultado, evidencia y publicación](SEARCH_SELECTION_MOBILE_20261020.md).

**Revisión 65, 20-oct 13:10:49 UTC:** ocho anti-Chagas totales SD resueltos,
un concepto y un alias de proveedor; sin expandir total a IgG/IgM o panel.
24 payloads y etiquetas intactos, 16 FTA-ABS aún retenidos por método.
**554 conceptos /3,325 favorables /4,063 pendientes /946 no_match históricos /
174 marcas /258 ubicaciones /234 ofertas /112 migraciones**, cola55.
Inventario completo anterior13:04:55:755grupos/4,071pendientes,60revisiones,
414aliases/433reglas/2,957históricos;54ledgers y235archivos previos conservados.
Pasteur Tecamachalco tiene sitio concordante; website preparado en este corte,
sin evidencia para ofertas individuales. Prioridad nueva: selección de candidatos
y navegación móvil, en preparación local. [Evidencia](CATALOG_REVIEW_65_20261020.md).

**Revisión 64, aplicada 19-oct 13:19 UTC y reobservada 20-oct 12:59:09 UTC:**
calcio ionizado sérico SEMIN y PlGF individual Chopo incorporados: dos conceptos
y dos registros resueltos. **553 conceptos /3,317 favorables /4,071 pendientes
abiertos /946 no_match históricos /174 marcas /258 ubicaciones /234 ofertas /
112 migraciones**. Cola54 con hashes anteriores intactos; proceso PID16372
confirmado vivo en vigilancia, sin reiniciarlo. Dos payloads completos y12contextos
íntegros; fuentes, políticas y estados ajenos conservados. Variantes observadas
de pH/AM/x2 siguen ambiguas; no se activó guard clínico nuevo ni cortisol salival.
Nicotina8 ytalio1 retenidos por composición/representación de muestra.
[Evidencia, límites y siguiente acción](CATALOG_REVIEW_64_20261020.md).

**Vínculo de identidad 34, 19-oct 13:17:13 UTC:** DENUE 12271886 enlazado a
Salud Digna Tehuacán existente. Cero marcas o sedes nuevas; marca y 13 ubicaciones
íntegras, 14 bindings anteriores conservados y uno añadido. Renderer local con
snapshot completo para reutilizar sede; SQL de las 33 fixtures previas idéntico.
Rollback, commit único y cliente independiente correctos. Municipio Libre sigue
retenido por exterior/interior; sin reclasificación, ofertas o verificación
comercial nueva. [Evidencia](PUEBLA_IDENTITY_LINK_34_20261019.md).

**Recuento y memoria, 19-oct 13:04:36 UTC:** 3,315 registros favorables y
4,073 pendientes abiertos; además, 946 decisiones históricas no_match de agosto
fuera de cola, sin considerarlas éxitos. Memoria fresca: 59 revisiones, 412 aliases,
431 reglas y 2,955 contextos revisados. Comparación local de esos 946: 360 contextos
exactos reutilizables, 580 requieren evidencia, cuatro campos no reconocidos y
dos contextos cambiados. Es una proyección de investigación, sin reapertura ni
nuevas resoluciones. Reporte SQL de sólo lectura expone los agregados por separado.
Las dos sucursales Salud Digna retenidas ya existen: no duplicar; Tehuacán admite
preparar vínculo DENUE, Municipio Libre conserva discrepancia exterior/interior.
[Evidencia y siguiente acción](CATALOG_STATUS_20261019.md).

**Identidad 33 y CLUES, 19-oct 12:59:51 UTC:** 35 ubicaciones candidatas
incorporadas con nombres y domicilios concordantes; dos Salud Digna retenidos
para reconciliar la marca existente. Rollback, commit único y lectura independiente
de 35 auditorías/observaciones correctos. **174 instituciones /258 ubicaciones /
551 conceptos /4,073 pendientes /234 ofertas /112 migraciones**. Corte agregado
12:54:44 UTC: **3,315 registros resueltos favorablemente**, distintos de conceptos
únicos. Extractor local CLUES ejecutado sobre archivo real de agosto: 64,450 filas
nacionales únicas, 3,779 Puebla; estados mensuales sin inferir operación actual.
Las 24 claves históricas examinadas figuran fuera de operación por cambio de
institución; no prueba cierre físico ni sucesión. Sin fuente nueva de ingesta,
cambios de políticas u ofertas. [Evidencia y límites](PUEBLA_CLUES_IDENTITIES_33_20261019.md).

**Identidades31–32,19-oct12:40:31UTC:** cinco unidades candidatas añadidas en
Teziutlán, Nicolás Bravo, San Andrés Cholula, Tochimilco yZaragoza. Descriptores
de nombre conservados; cuatro exteriores numerados y uno sin número concordantes,
fuente federal recapturada200/filas únicas, rollback/commit único/cliente
independiente correctos. Alpanocan conservaSN interior; Zaragoza conserva clase
DENUEhospital frente aCS federal; laboratorio vecino deCholula intacto y separado.
**139 instituciones /223 ubicaciones /551 conceptos /4,073 pendientes /
234 ofertas /112 migraciones**. Sin estudios u ofertas atribuidos a las nuevas
sedes.19 pares adicionales retenidos por domicilios incompatibles. Histórico
oficialCLUESHTTP200 enlaza archivoagosto2026 (HEAD200); la observación posterior
terminó y se documenta arriba, sin modificar estas cinco identidades ni atribuir
sucesión. [Evidencia y límites](PUEBLA_IDENTITIES_31_32_20261019.md).

**Revisión63,19-oct12:32UTC:** importador local admite saliva existente con
atributo y marcador literal obligatorios;53 SQL previos idénticos porhash.
Borrador de ocho cortisol salival retenido fuera de cola: rollback de31etiquetas
mostró pérdida deAM/PM, x2/x4 yLCMSMS. Glutatión total sangre completa retenido
porque no existe código de muestra específico; no se sustituyó porblood/NULL.
Lectura independiente:16RAW intactos, ledger`not_applied`, registro de muestras
yresolvedor sin cambios; **551 conceptos /4,073 pendientes /134 instituciones /
218 ubicaciones /234 ofertas /112 migraciones**, cola53. Fuentes originales18-oct
conservadas, lectura fresca19-oct. PWA pública200 conserva el detector publicado.
[Detalle y límites](CATALOG_REVIEW_63_20261019.md).

**Revisión 62 y triage administrativo,18-oct05:11 UTC:** un registroSEMIN
FSH incorporado mediante alias exclusivo de proveedor, reutilizando el concepto
existente; nombres y definición completa intactos, suero literal conservado como
atributo de origen. AST retenida por muestra de orina declarada. Lectura
independiente: **551 conceptos /4,073 pendientes /134 instituciones /
218 ubicaciones /234 ofertas /112 migraciones**, cola53. En el triage local se
rechazan diferencias literales de factor, PM-Scl/Scl-70 y especieDermatophagoides.
Reanálisis completo del corte61:758 grupos, seis grupos/48RAW pierden sugerencias
incompatibles (30→24); cero candidatos nuevos, nuevas unicidades exactas o cambios
de acciones/holds. Inputs conservados. Sin cambios al resolvedor público ni
propuestasINR activadas. [Evidencia y límites](CATALOG_REVIEW_62_20261018.md).

**Revisión 61 e identidad 30,18-oct05:02 UTC:** ocho registros de glutatión
peroxidasa incorporados, un concepto y un alias de proveedor.64 RAW intactos,
56 contextos retenidos; dos HTTP públicos y una consulta con proveedor correctos,
25 etiquetas/variantes sin selección incompatible del nuevo concepto.
Centro de Salud Atenayuca, Juan N. Méndez, añadido como candidato pendiente:
domicilio sin número concordante, fuente federal histórica y DENUE conservados.
Rollback, commit único y lectura independiente correctos. **551 conceptos /
4,074 pendientes /134 instituciones /218 ubicaciones /234 ofertas /112 migraciones**.
Cola52; propuestas INR y borradores02/03 sin activar. Inventario completo05:05:55UTC:
758 grupos,1,324 términos; memoria58 revisiones,411 aliases,430 reglas y2,954
contextos históricos reutilizables.52 ledgers/hashes comprobados,217 archivos
previos intactos;4,074 pendientes aún requieren evidencia. Sin aprobación por memoria.
[Evidencia y límites](CATALOG_REVIEW_61_20261018.md).

**Revisión60 y propuestaINR,18-octUTC:**TPT separado en borrador03 también
omiteINR en una variante de nombre completo. Ambos borradores02/03 retenidos
sin encolar. Definición real dev3 confirma que su guardia cuenta tokens≥4;
diff aislado preparado para exigirINR explícito, no ejecutado. Lectura de cierre:
74RAW intactos, ambos ledgers`not_applied`,v3 sin cambios; **550 conceptos /
4,082 pendientes /133 instituciones /217 ubicaciones /234 ofertas /112 migraciones**.
ColaPID15656 confirmada viva. [Propuesta y límites](proposals/20261018-preserve-inr-requirement.md).

**Investigación59,18-oct04:53UTC:**74RAW de nueve grupos frecuentes leídos
completos. Borrador TP/TPT de16 registros preparado, pero retenido fuera de cola:
rollback mostró que «tiempo de protrombina con INR» resolvería comoTP simple sin
evidencia deINR incluido. Ledger`not_applied` antes/después; cero escrituras
persistentes de esta revisión. Otros58RAW requieren fracción, composición o
muestra. Catálogo leído550 conceptos/772 aliases; colaPID15656 viva. Último corte
completo4,082 pendientes/133 instituciones/217 ubicaciones sigue vigente como
corte anterior, no recuento nuevo. [Hallazgo y siguiente acción](CATALOG_REVIEW_59_20261018.md).

**Actualizaciones PWA,18-oct04:46UTC:** detector de build para sesiones abiertas,
avisoActualizar/reiniciar oMás tarde, sin recarga forzada ni almacenamiento de
recetas. Publicado Patient `2e1e136b-9e23-4969-9f59-ab350fb9510b`; Flutter
compilado idéntico al anterior y49 archivos públicos congelados. Lectura pública:
meta/JSON actuales, headersno-store, worker activo ysin errores de página.
Sesión local conservó texto hasta el clic; el evento de reactivación fue
dirigido por el driver, no una prueba en teléfono físico. Instalaciones viejas
deben cerrar/reabrir una vez para recibir el detector. [Evidencia](PWA_UPDATES_20261018.md).

**Revisión58 e identidades29,18-oct04:31 UTC:**24 registros incorporados,
tres conceptos y tres aliases de proveedor: cotinina urinaria ocasional,
anti-Jo-1 e índiceFTI.80RAW conservados,56 contextos retenidos intactos;
seisHTTP públicos y tres consultas con proveedor correctos;39 etiquetas/variantes
sin selección incompatible de los nuevos conceptos. Siete unidades candidatas
añadidas con rollback previo, commit único y lectura independiente. Corte:
**550 conceptos /4,082 pendientes /133 instituciones /217 ubicaciones /
234 ofertas /112 migraciones**, cola51. No se añaden ofertas ni se atribuyen
estudios a las nuevas sedes. Core, políticas y propuestas críticas sin cambios.
Inventario completo04:34UTC:759 grupos,1,322 términos; memoria shadow57 revisiones,
410 aliases,429 reglas y2,946 contextos reutilizables.51 ledgers/hashes
comprobados,196 archivos previos intactos y cero aprobaciones nuevas por memoria.
[Evidencia, municipios y límites](CATALOG_REVIEW_58_20261018.md).

**Controles móviles corregidos,18-oct04:19 UTC /17-oct local:** radio8px,
acciones de receta al mismo ancho de contenido que Buscar, fuera del margen
adicional de la tarjeta. Botones secundarios de resultados también se expanden
en móvil. Portada con CTAs al ancho de su contenedor. Publicados Patient
`5e55a765-f670-42d6-a2fe-2d6bec17dd28` y landing
`49e394b5-2fb2-41c3-bddd-4e6f3fbf581c`. Chrome público390px: cuatro acciones
principales350px, CTA de portada354px y radio8px; capturas inspeccionadas.
La revisión anterior no acreditaba todos los controles. [Evidencia](MOBILE_CONTROLS_20261018.md).
SELECT04:17 UTC conserva547 conceptos,4,106 pendientes,126 instituciones,
210 ubicaciones,234 ofertas y112 migraciones. Cola observadaPID15656 viva,
sin nueva activación de propuestas críticas. Memoria completa56 revisiones,
407 aliases,426 reglas y2,922 contextos reutilizables;762 grupos pendientes.

**Corrección comercial publicada,17-oct12:48 UTC:** tarifas en línea/sucursal
y tarjeta o membresía separadas, conservando tarjeta azul/dorada y prepago.
Reservas ocultas. Navegación real de Salud Digna,Chopo yRuiz documentada;
booking duplicado deja de ser ficha de estudio y dos URLs no prometen selección
conjunta de estudio/sucursal. Aviso al paciente sobre selección en el proveedor.
Sugerencias ya no cambian T3 libre por T4 libre. API `45ed6a34-fcf6-4205-8d6b-0555926072d4`,
Patient `77d5af9e-d470-43a4-a2e8-921c5174cc07`. Seis GET públicos200 y CORS
app204/ajeno403; observación visual posterior en curso.
Revisión57 limitada a crioglobulinas aplicada12:49 UTC:8 registros más.
Corte **547 conceptos /4,106 pendientes /126 instituciones /210 ubicaciones /
234 ofertas /112 migraciones**, cola50. RF cuantitativo y razón A/G retenidos
por falsas equivalencias observadas en rollback; propuesta de core sin activar.
[Evidencia y límites](CATALOG_AND_COMMERCIAL_REVIEW_20261017.md).

**Reanudación expresa,17-oct12:44 UTC:** cola local reanudada después de la
instrucción del usuario. Revisión56 ajustada aplicada y observada:33 registros,
4 conceptos y5 aliases;81 RAW intactos, incluidos48 contextos retenidos.
Identidades28 aplicadas con rollback previo y cliente independiente:12 unidades
candidatas, sin ofertas nuevas. Corte: **546 conceptos /4,114 pendientes /
126 marcas o instituciones /210 ubicaciones /234 ofertas /112 migraciones**.
Cola49 con hashes fijados. Las capturas nuevas de Samalab y Medic Scanner se
guardan aparte sin revisar; no aumentan cobertura publicada. Continúa revisión
de precios condicionados y enlaces reales por sucursal, y ocultación de reservas
solicitada por el usuario. Los párrafos de pausa siguientes son históricos.
Recibos: `collectors/artifacts/catalog-resume-20261017/`,
`clinical-research/review-56-adjusted/` e `identity-review-28/` bajo el artefacto
de expansión Puebla. [Continuidad del17-oct](CATALOG_AND_COMMERCIAL_REVIEW_20261017.md).

**Corrección de paciente,17-oct UTC:** el encargo nuevo corrige botones,móvil,
tarjeta técnica de analítica y navegación de candidatos ambiguos. API publicada
04:29:27 UTC, versión `777b7a40-1785-4bb5-aa4c-1990cc7d416b`, extraída del
código publicado con cambios de búsqueda solamente. Once consultas públicas200;
los nombres completos conservan13/12/15 ofertas y la errata de ecocardiograma
ya ofrece una sugerencia. No hay perfil hepático verificado; el aviso y las
opciones individuales no lo sustituyen. Patient publicado04:36:43 UTC, versión
`7f63b3eb-45f0-4ae2-9ee8-0a56b546230d`; JS público idéntico al build congelado,
HTTP200 y CSP presentes. CORS conserva204 para app y403 para origen ajeno.
Navegador público390/1280px completó selección de biometría y ecocardiograma
hasta ofertas; errata y aviso hepático visibles, analítica ausente y JS idéntico
al release.320px sin recorte de botones. No se observaron errores de página.
UI y búsqueda guardadas en `007eac3`; checkpoint anterior `1e33c46`.
Compilación local final refrescada:JS servido por8080 coincide con output debug,
API local200; mismo código de los últimos ajustes sin reiniciar la cola.
La cola del catálogo sigue detenida y no hubo SQL de escritura.
[Alcance, evidencia y recuperación](PATIENT_SEARCH_FIX_20261017.md).

**Pausa y nuevo encargo,17-oct UTC /16-oct local:** se detuvo el crecimiento
automático del catálogo por instrucción del usuario. Marcador local `STOP`
conservado y proceso de cola detenido durante espera de lectura por conexión.
Lote56 de33 filas preparado pero no encolado/aplicado. Se guarda checkpoint
del árbol previo antes de corregir botones,móvil,analítica visible y búsquedas
reportadas por el usuario. [Corte y continuidad](HANDOFF_20261017.md).

**Prioridad por grupos, 16-oct12:25 UTC:** lotes54 y55 incorporados:
104 registros adicionales,13 conceptos y13 aliases exclusivos de proveedor.
Conteo remoto posterior: **542 conceptos /4,147 pendientes /114 marcas /
198 ubicaciones /234 ofertas /112 migraciones**. Cola48. Paquetes investigados:
66 grupos /367 registros, orden individual8→1; cero cierres por la propuesta
de composición aún aislada. Tres auxiliares simultáneos es el límite disponible.
Observación independiente12:26:31 UTC:26 HTTP públicos,13 consultas de proveedor,
36 etiquetas/variantes,176 RAW íntegros y72 contextos retenidos intactos.
Nuevo corte completo12:28:28 UTC:4,147 pendientes en768 grupos,1,305 términos;
memoria shadow v3 con54 revisiones,401 aliases,420 reglas y2,881 contextos
históricos reutilizables. Cola48 verificada y42 archivos previos intactos;
fuentes, contadores y resolver conservados. Ninguna aprobación automática nueva.
Recibos: `collectors/artifacts/normalization-memory-after-priority-54-55-v3/`.
[Detalle y siguiente acción](PUEBLA_PRIORITY_GROUPS_20261016.md).

**Preparación posterior de imagen y paquetes,16-oct:** candidato API rebasado
sobre fuentes comprometidas idénticas a las conservadas del despliegue y
compilado. SQL aislado valida originales/índices/ofertas y añade guardas diferidas
de definición auditada. Flutter candidato compilado, pero su base no acredita
identidad con Patient publicado. Paneles tiene diff de consumidores; aplicarlo
con registro vacío retendría los cinco paneles históricos. Las propuestas
comparten funciones y se reconcilian aisladas; ninguna está activada ni sus SQL
ejecutados. Continúa D-006 y falta importador completo de paneles.
[Avance y límites](proposals/20261016-imaging-importer-and-integration.md).

**Corte completo52, 16-oct 04:06:54 UTC; revalidado12:00 UTC:** 529 conceptos,
4,251 pendientes en781 grupos y1,279 términos;114 marcas /198 ubicaciones,
234 ofertas /112 migraciones. Memoria shadow v3:52 revisiones /388 aliases /
407 reglas /2,777 contextos históricos reutilizables. Los4,251 pendientes
requieren evidencia; cero aprobaciones nuevas por memoria. Cola46 comprobada
por ledger/hash; fuentes, contadores, resolver y24 archivos previos intactos.
Recibos: `collectors/artifacts/normalization-memory-after-review-52-v3/`.
La lectura de12:00 confirmó esos contadores y HTTP200 en landing/app/API públicos
y API/Admin/Paciente locales; colaPID14920 observada viva en vigilancia a12:06.
No se reinició el cierre terminado al perderse el handle de observación.

**Preparación de imagen, 16-oct12:02 UTC:** los14 RAW del piloto PA/PA+lateral
siguen elegibles y sus payloads/guardas coinciden. Hay importador aislado que
genera rollback/commit con alcance fijado por hash; no ejecuta SQL. Tablas de
protocolos aún ausentes. Auditoría detectó que el parche anterior parte de
app/types del árbol sucio, diferentes de la versión publicada, y que paquete/OCR
requiere conservar originales por entrada antes de segmentación/correcciones.
Importador compilado, sin suites ni activación. Continúan pendientes integración,
guardas de modificaciones posteriores del protocolo y aprobación D-006.
[Propuesta y siguiente acción](proposals/20261016-imaging-importer-and-integration.md).

**Revisiones51–52 e identidades25–27, 16-oct 04:04 UTC:** 35 registros
adicionales cerrados y29 nuevas instituciones candidatas, incluidos23 centros
públicos pequeños. Totales observados: **529 conceptos / 4,251 registros
pendientes / 114 marcas / 198 ubicaciones / 234 ofertas / 112 migraciones**.
Cuatro conceptos nuevos, dos reutilizados y siete aliases de proveedor; RAW,
guardas y muestras intactos. Dieciséis solicitudes HTTP, siete consultas v6 con
proveedor y26 observaciones de etiquetas/variantes; los nombres canónicos
resuelven, las etiquetas públicas genéricas sin contexto no se aprueban globalmente.
Instituciones con rollback, commit único y cliente independiente; clases públicas
621112→office y621116→clinic conservan el código original y tipos ya existentes.
No hubo migración, cambio del resolver ni ofertas nuevas. Cola46 entradas.
El corte completo52 terminó en carpeta nueva, preservando49 y47 parcial.
[Detalle, fuentes y límites](PUEBLA_CATALOG_REVIEW_52_20261016.md).

**Instituciones24, 16-oct 03:49 UTC:** Ciudad Serdán, Ayotoxco y Guadalupe
Victoria incorporados como tres candidatos hospitalarios distintos. Totales:
**85 marcas / 169 ubicaciones / 525 conceptos / 4,286 registros pendientes**;
ofertas234 y migraciones112 intactas. RAW, clasificación622112, domicilios,
coordenadas y discrepancias conservados; websNULL, sin inferir operación actual
desde el documento histórico. Rollback y commit único observados, seguidos por
cliente independiente. Recibo `identity-review-24/applied-verified.json` bajo
artefactos de expansión Puebla. API/App/landing públicos y tres servicios locales
respondieron HTTP200 durante el cierre. [Resumen](PUEBLA_CATALOG_CLOSE_20261016.md).

**Revisión50 aplicada, 16-oct 03:48 UTC:** 525 conceptos y 4,286 pendientes.
Diez filas y tres aliases reutilizan CA 27.29, CA 72-4 y anticuerpos ZnT8,
sin duplicar ni cambiar las definiciones existentes. RAW y atributos conservados;
seis consultas públicas, tres de proveedor y once variantes cercanas comprobadas.
Cola44; identidades 82 marcas / 166 ubicaciones en este corte, ofertas234 y
migraciones112. El corte completo49 siguiente precede estas diez resoluciones:
sus 791 grupos no se presentan como un recuento posterior a50.

**Catálogo e instituciones, 16-oct 03:44 UTC:** 525 conceptos, 4,296 filas
pendientes, 82 marcas y 166 ubicaciones; ofertas 234 y migraciones 112 intactas.
Revisiones 45 ajustada a 49 aplicadas: 175 filas adicionales, 26 conceptos
nuevos y 29 aliases, reutilizando tres identidades. Identidades 18–23 añaden
ocho establecimientos pendientes de verificación comercial. Las últimas 21
filas tienen comprobación independiente de RAW, guardas, 14 consultas públicas,
siete de proveedor y 22 variantes cercanas sin selección incompatible de los
conceptos nuevos. Las tres definiciones reutilizadas permanecen intactas.
Cola explícita 43 entradas; no hay aprobación por guardar un borrador.
El original 48 con factor reumatoide no se aplicó: se detectó durante rollback
una sustitución indebida de IgM por el genérico propuesto. FTA-ABS del original
45 sigue retenido por soporte de método. No se modificó el resolver.
[Detalle, evidencia y límites](PUEBLA_CATALOG_CLOSE_20261016.md).
**Corte completo 49, 16-oct 03:46:45 UTC:** paginación completa: 4,296 filas en
791 grupos y 1,265 términos. Memoria shadow v3: 49 revisiones / 378 aliases /
397 reglas / 2,732 contextos históricos reutilizables. Los 4,296 pendientes
requieren evidencia; cero aprobaciones nuevas por memoria. Cola 43 comprobada
por ledger/hash, fuentes y contadores estables, resolver y 24 archivos previos
intactos. Recibos en `collectors/artifacts/normalization-memory-after-review-49-v3/`.
El cierre 47 interrumpido se conserva como parcial, sin confundirlo con este corte.

**Privacidad y reapertura pública, 15-oct 12:25 UTC:** landing/aviso/app/API
responden 200; Patient sirve el mismo JS compilado por hash. Aviso
`pruevia-privacidad-2026-10-15-v1`, recordatorio por navegador sin IP y enlace
permanente; «Entendido» no acredita lectura ni sustituye consentimiento médico.
Captura de consultas D-019 false, analítica bloqueada también en servidor,
sin cron, documentos/proveedores/feedback/testers cerrados. La API aislada evita
publicar cambios Admin/scheduler ajenos; conserva la base productiva existente.
TSH devuelve coincidencia y sangre/orina piden aclaración por muestra.
Se entregó informe en lenguaje común y PDF privado con aviso actual/anterior;
la revisión jurídica de consentimiento, retención y antecedente D-019 sigue
pendiente. [Evidencia y recuperación](PRIVACY_PUBLICATION_20261015.md),
[informe para abogado](legal/REVISION_PRIVACIDAD_PARA_ABOGADO_20261015.md).

**Identidad 17, 15-oct 04:35 UTC:** Hospital Universitario de Puebla,
Sanatorio de los Ángeles (27 Poniente) y Unidad Médica de la Cruz incorporados
como tres candidatos separados: 74 marcas / 158 ubicaciones. El importador
admite dos clases oficiales adicionales, conservando 622312 como hospital
y 621111 como oficina; no reclasifica un consultorio por llamarse Sanatorio.
El modelo y su restricción existente ya admiten ambos tipos, sin migración.
Rollback observado, commit único y cliente independiente comprobaron tres
vínculos DENUE/auditorías/observaciones, RAW, coordenadas, notas y sitios.
Dos webs NULL por certificado/DNS; domicilio propio Ángeles comprobado,
discrepancia de CP conservada. Ofertas 234 / migraciones 112 / conceptos 499 /
pendientes 4,471 intactos. Evidencia en
`collectors/artifacts/puebla-expansion-20261009/identity-review-17/`.

**Corte completo histórico, 15-oct 04:33 UTC:** 499 conceptos y 4,471 filas
pendientes en 820 grupos, paginación íntegra y 1,210 términos. Memoria v3:
44 revisiones / 349 aliases / 368 reglas / 2,557 contextos históricos
reutilizables. Los 4,471 pendientes requieren evidencia; ninguna aprobación
automática nueva. Cola de 38 entradas verificada por ledger/hash. Contadores
estables durante el cierre: 71 marcas / 155 sedes / 234 ofertas / 112 migraciones.
Diecisiete artefactos del corte41-v3 intactos por hash. Evidencia y recibos:
`collectors/artifacts/normalization-memory-after-review-44-v3/`. Sólo lecturas,
sin suites formales ni cambios del resolver.

**Revisiones 42–44 aplicadas, 15-oct 04:30 UTC:** 164 filas adicionales,
24 conceptos/aliases; catálogo 499 y pendientes 4,471. Acumulado: 2,557 filas
cerradas mediante 44 revisiones y 349 aliases investigados. La revisión 43
conserva ocho órdenes urinarias (36 filas), distinguiendo confirmación Chopo
de benzodiacepinas SD sin método declarado. Las 40 filas vecinas siguen
abiertas, incluido cortisol salival: código de muestra activo, pero importador
y léxico de consulta aún no dan soporte completo; no se rellenó con NULL.
Observación independiente 43: 8/8 consultas públicas y 8/8 con proveedor
correctas, RAW/guardas/atributos intactos. No se modificó el resolver.
La memoria y paginación posteriores a 44 están cerradas en carpeta nueva;
no usar los grupos del corte 41 como si fueran actuales.

**Recuperación tras inicio de sesión, 15-oct 04:27 UTC:** Paciente y cola
arrancaron automáticamente; la cola aplicó las revisiones 42 y 44. API/Admin
fallaron al heredar Node14 del perfil de Windows. Se corrigió el launcher para
seleccionar Node compatible ya instalado y npm vecino, con PATH sólo del hijo.
API/Admin/Paciente volvieron a HTTP 200; una invocación real con perfil Node 14
eligió Node 24 y conservó los procesos. Recibos en
`collectors/artifacts/local-stack/startup-profile-recovery.json`. Primer nuevo
inicio de sesión observado; no se afirma que los servicios nunca puedan fallar.

**Lotes 42 y 44, cierre independiente 15-oct 04:26 UTC:** 128 UUID/RAW/guardas
conservados, 16 conceptos y 16 aliases; 32 consultas públicas y 16 de proveedor
correctas. Catálogo 491, pendientes 4,507; ofertas 234 y migraciones 112 intactas.
Clases IgA/G/M separadas y siete analitos individuales, sin escoger muestra o
método externos. Biotinidasa/glutatión peroxidasa: 16 filas siguen abiertas;
17-hidroxipregnenolona y Prolactina conservan identidades distintas. Las consultas
positivas no prueban todos los filtros de variantes clínicas. Recibos
`independent-applied-verified.json` en `clinical-research/review-42-antibodies/`
y `review-44-individual-analytes/` dentro de artefactos de expansión Puebla.

**Identidades 15–16 aplicadas:** Sanatorio Santa María — Puebla y Central de
Médicos San Gabriel — Cholula elevan el registro a 71 marcas/155 ubicaciones.
Una marca en verificación y un hospital pendiente por caso. Webs NULL con
incertidumbre y discrepancias de colonia/CP conservadas. San Gabriel usa además
un registro laboral federal de 2022 como evidencia histórica, sin afirmar operación
actual. Rollback/commit único/observación independiente comprobados en
`collectors/artifacts/puebla-expansion-20261009/identity-review-15/` y
`identity-review-16/`. Ninguna oferta ni migración nueva.

**Corte completo anterior, 14-oct 13:15 UTC:** 41 revisiones aplicadas,
325 aliases, 344 reglas/contextos y 2,393 filas históricas cerradas. Paginación
íntegra: 475 conceptos, 4,635 pendientes en 844 grupos y 1,162 términos;
69 marcas, 153 ubicaciones, 234 ofertas y 112 migraciones. Memoria shadow v3
reconstruida con los 35 ledgers/hashes de cola: los 2,393 contextos históricos
son reutilizables; los 4,635 pendientes requieren evidencia, ninguno fue
aprobado por la memoria. Se reconocieron seis metadatos administrativos de los
collectors y se preservó `specialty` como contexto literal, sin inferir modalidad,
muestra ni composición. Los 84 pendientes antes bloqueados por esquema pasan
a investigación; los tres históricos antes bloqueados se reconocen exactamente.
Los ocho artefactos principales v2 permanecen intactos. Evidencia en
`collectors/artifacts/normalization-memory-after-review-41-v3/`; sólo lecturas
y planificación, sin cambios del resolver, ofertas o permisos ni suites formales.

**Última revisión aplicada, 14-oct 13:12 UTC:** ASO SEMIN cerró una fila,
con suero, aglutinación y escala semicuantitativa explícitos. Catálogo 475;
pendientes 4,635. El alias es exclusivo de SEMIN: correcto con scope de
proveedor; su forma sin scope no se presenta como resuelta públicamente.
Canónico público correcto, 16 vecinos SD pendientes y anti-DNasa B íntegros.
La cola conserva 35 revisiones por hash, worker único observado tras verificar
su predecesor idle y terminal. Evidencia en
`collectors/artifacts/puebla-expansion-20261009/clinical-research/review-41-semin-aso/`.

**Corte completo anterior, 14-oct-2026 12:55 UTC:** 40 revisiones clínicas aplicadas,
324 aliases investigados y 2,392 filas históricas cerradas. Paginación completa:
474 conceptos activos y 4,636 pendientes en 845 grupos; 234 ofertas, 68 marcas,
152 ubicaciones y 112 migraciones. Las revisiones 38–40 cerraron 106 filas con
14 conceptos nuevos. El original `reviewed-aliases-20261014-02.json` no se aplicó;
su sustituta `20261014-04` conserva el suero explícito del Western blot VIH-1
de SEMIN. Memoria: 343 reglas/contextos, 2,389 contextos históricos reutilizables
y tres con campos no reconocidos. Ningún pendiente tiene reutilización exacta
aprobada: 4,552 requieren evidencia y 84 tienen campos no reconocidos. Los
recibos están en `collectors/artifacts/normalization-memory-after-review-40/`
y `collectors/artifacts/puebla-expansion-20261009/clinical-research/`
(`review-39-revised/`, `review-40/`).
La recuperación sólo lectura confirmó los 34 ledgers por hash; no repitió
commits durante la caída de DNS. Después de verificar ese cierre y detener el
único observador, la cola volvió a vigilancia con ejecución de lotes revisados
habilitada a las 13:03 UTC: 34 `already_applied`, ninguna escritura repetida.
El resolver clínico permanece sin cambios. Las cifras del 13-oct que
siguen son antecedentes fechados, no el inventario actual.

**Paciente local, 14-oct:** búsquedas generales «sangre» y «orina» muestran
opciones para precisar el estudio, diferenciando examen general, cultivo y
recolecciones de 24 horas. No seleccionan estudios de una orden ni afirman
ofertas. GET reales y capturas de escritorio/móvil están en
`collectors/artifacts/specimen-search-20261014/`; cero errores de página en la
observación. El servidor local compila Flutter debug y sirve sólo loopback con
CanvasKit y Roboto incluidos. Cuando falla la consulta remota, las opciones
previamente verificadas se etiquetan como catálogo revisado el 14-oct, sin
afirmar proveedores disponibles. Los fallos de permisos/configuración no usan
esa alternativa. Sin publicación ni suites formales.

**Identidad 14, 14-oct:** Sanatorio Gutiérrez (DENUE 3441877) incorporado con
una marca `verification_pending` y un hospital `pending`: 69 marcas y 153
ubicaciones. Dirección 12 Norte 1805A y coordenadas DENUE conservadas;
el directorio estatal omite la letra A, sin borrar ese dato. Sitio propio no
acreditado, `website_url=NULL` con incertidumbre explícita. Rollback, commit
único, vínculo DENUE, auditoría, observación y RAW íntegro comprobados en
`collectors/artifacts/puebla-expansion-20261009/identity-review-14/`.
Ofertas 234 y migraciones 112 intactas; no acredita cobertura comercial.

**Casos con estructura adicional preparados, sin activar:** ocho RAW de
clearance SD requieren sangre y orina, con 24 horas sólo para la recolección
urinaria; un cotesting Chopo requiere padre de panel y dos componentes.
SQL rollback v2, ledgers completos, guardas y excepciones explícitas de hijos
sin alias están en `clinical-research/ambiguity-resolution-20261013/model-draft/`
dentro de `collectors/artifacts/puebla-expansion-20261009/`. Son nueve filas
preparadas, no cierres. No se afirma que el resolver o paciente ya represente
todos esos requisitos; contrato clínico y ejecución siguen separados bajo D-006.

**Operación local y datos (13-oct-2026):** con autorización expresa se reanudó
la misma base productiva enlazada, encontrada `INACTIVE`; quedó `ACTIVE_HEALTHY`,
PostgreSQL 17.6, ledger 112. API/Admin/Paciente corren en localhost
8787/5173/8080 y respondieron `200`. Se cargó la descarga oficial DENUE Puebla
del 20-may-2026: 13,747 establecimientos de salud, 217 municipios y 69,426
observaciones, comprobados en la base tras 157 lotes. Es evidencia de identidad,
no cobertura de estudios. Se investigaron y aprobaron 309 aliases exactos y 271
conceptos ausentes, cerrando 2,286 filas del crawler; quedan 4,742 filas en 860 grupos.
Se añadieron treinta marcas/instituciones en verificación y 65 sedes pendientes: Gubia, ROSMA,
Robert Koch, CEDITSA, Cervantes, Biomédicos, Mexica, IB, CEEAD, Páez, GARDITEX,
Betania, Hospital Angeles, MAC, Hospital Puebla, Beneficencia Española,
IMSS-Bienestar, ISSSTE, Samalab, Omega, LAC, Hospital Independencia, Sanatorio Humboldt,
Bio-Velab, Medic Scanner, Tlatlauquitepec, Unidad Hospitalaria La Paz, Hospital
Guadalupe de Puebla, Hospital Vilaseca Esparza y Laboratorio Clínico de Tepeaca.
Ahora hay 68 marcas y 152 ubicaciones registradas. Zacatlán
se enlazó a IMSS-Bienestar existente, conservando íntegra esa marca. No hubo
nuevas ofertas, capturas comerciales, migraciones ni despliegues de Workers.
Un ejecutor local vigila cada cinco minutos la cola de lotes investigados fijados
por hash; aplicó y verificó las revisiones 08–37, incluida la sustituta de 32.
209 conceptos nuevos conservan muestra desconocida; dos conservan secreción
mamaria o exudado uretral literales sin código específico. Sesenta tienen código
de muestra. Veintinueve entradas de SEMIN conservan su suero explícito y 232
entradas de Salud Digna la familia sangre en RAW/decisión.
Cuatro entradas SEMIN conservan sangre total en su guard RAW: sirolimus, mercurio
con su cadena original `Sngre`, Coombs directo y HLA-B27; las dos últimas registran
sólo la familia sangre. Sin código de sangre total ni suero inferido.
Una entrada TGO/AST de SEMIN continúa abierta por contradicción de muestra;
también ocho entradas calcio sin forma y una testosterona sin fracción.
Cuarenta filas de digoxina, valproato, carbamazepina, fenitoína y oxcarbazepina
siguen abiertas por fracción libre/total o analito/metabolito sin precisar.
Se conserva su RAW sin corregirlo por inferencia. T3 libre tiene concepto y
decisiones guardados, pero un guard histórico sigue bloqueando su búsqueda;
la corrección del contrato se prepara por separado sin activarla. Las revisiones
14–16 resolvieron 61/61 consultas locales exactas; antiendomisio IgG devuelve
`ambiguous` con un candidato IgA incompatible, registrado para corregir el
filtro clínico antes de afirmar que todas las variantes están conservadas.
El [diagnóstico y propuesta de inmunoglobulinas](proposals/20261011-antibody-variant-candidates.md)
documenta la causa en v1–v6 y contiene diff exacto y recuperación preparados,
sin ejecutar, para 25 componentes canónicos elegibles. Las revisiones 17–18 resolvieron 43/43 consultas
exactas. Las revisiones 19–20 resolvieron 26/26 exactos; toxoplasma IgA
incluye IgG incompatible bajo estado ambiguo. La revisión 21 cerró 66 filas y
resolvió 17/17 consultas exactas; ciclosporina C2 selecciona el analito genérico
sin representar el momento C2. La variante AFP-L3 selecciona
erróneamente AFP genérica: el
[diff y recuperación](proposals/20261011-afp-l3-candidate-conflict.md) están
preparados, sin activar el cambio crítico. No se activó ningún cambio del resolver.
El ejecutor se detuvo al encontrar un contexto histórico ya cerrado de PSA;
se corrigió el guard del renderer para comprobar sólo crawler sin decisión final,
se confirmó rollback de exactamente 83 filas y después commit/ledger del lote 18.
El 11-oct se recuperaron los procesos detenidos: las tres apps respondieron `200`
y se confirmó el PID/comando vivo de la cola. Se instaló un acceso de inicio de
sesión Windows para el usuario actual; no se ha observado aún otro inicio de sesión.
Las revisiones 22–23 cerraron 161 filas con veinte conceptos/aliases y
resolvieron 40/40 consultas exactas. Treinta y dos filas permanecen abiertas
por factor VIII antigénico, órdenes combinadas y APOE sin tipo de medición.
Cromogranina B incluye A y troponina T incluye I bajo estado ambiguo;
osteocalcina N-MID selecciona el analito genérico sin representar el fragmento.
[Diagnóstico de variantes](proposals/20261011-laboratory-variant-candidates.md),
sin activar cambios del resolver.
Las revisiones 24–26 añadieron 22 conceptos y 24 aliases, cerraron 169 filas
y resolvieron 46/46 consultas exactas locales. Siete conceptos conservan muestra
explícita (tres heces, tres orina y uno suero); quince mantienen matriz exacta
desconocida. CH50 conserva naturaleza funcional; C5 no elige actividad/concentración.
Osmolaridad mantiene la denominación literal de la fuente: propiedad, método y
equivalencia con osmolalidad no aprobados. SEMIN conserva suero/plasma/heces/orina
por contexto; mercurio conserva `Sngre total con EDTA. Refrigerado` literalmente.
Se corrigió y auditó una herencia accidental de atributo entre proveedores, sin
repetir el lote ni modificar su destino. Renderer: atributos independientes por
target y soporte de heces ya existentes. Resolver clínico sin cambios.
Las revisiones 27–29 añadieron catorce conceptos y dieciséis aliases, cerraron
128 filas y resolvieron 30/30 consultas exactas. IA-2 comparte sus dos etiquetas;
Scl-70 conserva IgG explícita; GABA-B conserva suero y AChR conserva unión,
bloqueo o modulación escritos. Trece conceptos mantienen matriz desconocida.
Ocho AChR genéricos y ocho GAD sin isoforma siguen pendientes; MOG y aquaporina
requieren investigación propia. Scl-70 IgM incluye IgG y GABA-A incluye GABA-B
bajo estado ambiguo: diagnóstico guardado, sin activar el filtro clínico.
El renderer respeta el límite existente de nota de alias de 1,000 caracteres:
si el motivo completo excede ese espacio, la nota referencia la auditoría, que
conserva íntegramente la razón investigada. Hashes, SQL, controles y ledger se
revalidaron antes de reiniciar el ejecutor terminal; no se debilitó la restricción.
Las revisiones 30–31 cerraron 109 filas con trece conceptos y quince aliases.
Cinco aliases de proveedor conservan muestra/duración presentes sólo en preparación:
17-KS, 5-HIAA, VMA y cortisol libre. Los nombres completos y aliases globales
resolvieron 23/23 consultas públicas; los cinco contextualizados resolvieron 5/5
en el resolver interno con proveedor. La ruta pública no acepta ese contexto y
conserva `no_match` para esos títulos incompletos; no cambiar el contrato para
forzar cobertura. VMA no elige adulto 24H o niño casual; renina conserva actividad,
LDL/VLDL método desconocido y Coombs directo no se convierte a columna.
Setenta y seis vecinos retienen sus UUID pendientes por variante, fracción o panel.
Bio-Velab añadió tres sedes y Medic Scanner dos con discrepancias gubernamentales
conservadas; Innovalab sigue retenido por domicilio incompatible.
Se recuperaron las tres apps (HTTP 200) y la cola viva PID 13072. El arranque ahora
detecta también `pythonw.exe`, evitando lanzar otro ejecutor sin ventana.
Las revisiones 32 corregida/33 cerraron 138 filas con diecisiete conceptos y
diecinueve aliases. Se preservan citologías, cultivo genérico, toxinas A+B
conjuntas, antígenos frente a anticuerpos y reticulina/ASCA IgA/IgG escritos.
33/33 consultas públicas completas/globales y 3/3 internas con proveedor
resolvieron. Sesenta vecinos conservaron exactamente sus UUID pendientes.
El ensayo inicial 32 se detuvo: el nombre nuevo de Giardia habilitaba un SEMIN
no investigado. Ledger sin aplicar; se leyó ese contexto, se preservó el fixture
original y una revisión sustituta de 74 filas pasó rollback/commit/ledger.
El preparador reutilizable comprueba nombres canónicos nuevos además de aliases,
sin retirar el guard de alcance. Tlatlauquitepec añadió tres sedes y La Paz una:
5C/SN y Acatlán 24 frente a Reforma Sur 92 conservados, todas pending.
Cola recuperada tras causa identificada y proceso anterior ausente: PID 2044,
27 entradas fijadas por hash; sin cambios del resolver. HBe abreviado aún incluye
superficie y anticuerpos bajo ambiguo; Cdiff PCR/B sola conserva candidatos
toxinasA+B bajo no_match. No afirmar protección completa de variantes.
La investigación sigue a cargo del
agente: el ejecutor no decide casos nuevos por una puntuación ni aprueba borradores.
El usuario delegó investigar y decidir equivalencias claras; conservar y escalar
la ambigüedad real. Detalle, fuentes, límites y siguiente trabajo:
[operación Puebla](PUEBLA_LOCAL_OPERATION_20261009.md), [D-021/D-022](DECISIONS.md).

**Memoria y APIs, 13-oct local/UTC:** memoria shadow v2 recompilada contra
37 revisiones: 309 aliases, 328 contextos proveedor/alias y 2,286 filas.
El plan reconoce 2,283 históricos y conserva tres con campos desconocidos.
Pendientes: 4,742 filas en 860 trabajos, 4,658 necesitan evidencia y 84 tienen
campos no contemplados. No mide éxito en términos inéditos. El título literal
de proveedor forma parte de la firma clínica; no se activó investigación
automática inédita ni API comercial. API/Admin/Paciente HTTP 200 y cola PID 2044
con comando vivo comprobados; treinta y una entradas explícitas fijadas por hash.
El catálogo se puede reutilizar entre estados; cada fuente/sede/oferta conserva
su contexto y evidencia comercial propios.
[Implementación, alternativas, recibos y límites](proposals/20261011-normalization-memory-and-apis.md).

**Último cierre, revisiones 34–37 e identidad 13 (13-oct, 13:01 UTC):** 221 filas,
28 conceptos y 31 aliases nuevos; antígeno SARS-CoV-2 y lactato reutilizaron
identidades existentes sin modificar sus metadatos. Cincuenta consultas públicas
y once internas de proveedor resolvieron al ID esperado. Se conservan VIH/VPH
sin definición, CA21.1/S100 sin diana/subtipo y clearance de dos muestras sin
representación suficiente; no se completan con referencias externas. Inhibina A
y SCC conservan suero literal; creatinina matutina no se convierte en 24 horas.
El helper respeta el alcance por proveedor y conserva los ocho RAW Salud Digna
de sangre oculta que carecen de definición, aunque el contexto SEMIN se resolvió.
Guadalupe/Vilaseca conservan website NULL con incertidumbre explícita; Tepeaca
conserva GET 403 y DOM público, sin atribuirle HTTP 200 ni propiedad legal.
Triages completos: 828 brechas, 32 sugerencias, 860 retenciones por política y
26 fuentes oficiales sin verificar. Sin ofertas, migraciones o cambios del resolver.
Commits locales por sección autorizados por el usuario: herramientas y datos
históricos ya guardados; las fixtures conservan bytes LF/CRLF mediante Git.

**Pausa de producción (25-sep-2026):** aprobación explícita del usuario. El
landing `pruevia.com.mx` permanece activo; `app.pruevia.com.mx` redirige al
landing; todas las rutas de `api.pruevia.com.mx` responden `503`; Admin conserva
Cloudflare Access y su Worker redirige después de autenticarse. No se tocaron
Supabase ni sus datos. Las versiones, límites y recuperación están en
[D-020](DECISIONS.md) y en el historial de despliegue de abajo.

`Implementado` indica código presente; `verificado` exige evidencia de la prueba y
su alcance; `desplegado` exige entorno y versión comprobados; `pendiente` necesita
trabajo; `bloqueado` necesita una condición externa identificada. No son sinónimos.

| Capacidad | Estado respaldado y evidencia | Límite / siguiente acción |
| --- | --- | --- |
| Búsqueda, resolución, paquetes y OCR | Implementados: [Worker](../apps/api/src/app.ts), [tipos](../apps/api/src/types.ts), [tests](../apps/api/tests). El resolver conserva sufijos explícitos como `en ayuno` en `preparation_note` sin inferencia clínica. | Revalidar el entorno de la prueba y medir recetas; tener rutas no prueba cobertura suficiente. |
| Paciente Flutter Web/PWA | La versión funcional anterior era `303acaac-c5d0-4f39-a9ae-7e63ea1b5d31`. Desde el 25-sep el Worker `pruevia-patient` está en `928c5957-4457-470f-b765-cd96a86e87ea` y redirige todas las rutas a `https://pruevia.com.mx/`; no sirve Flutter, manifest ni assets. El shell previamente instalado puede persistir en caché del dispositivo, pero la API está pausada. | Al reanudar, restaurar la versión anterior. No se puede borrar remotamente el caché ya instalado; solicitudes nuevas de API siguen sin servicio. |
| Normalización autónoma | Corte 12-oct: 244 aliases investigados, 213 nuevos conceptos y 1,818 decisiones exactas aplicadas bajo revisión delegada; cola 5,210 filas / 929 grupos. Catálogo: 402 conceptos activos. Incluye cuatro aliases limitados al proveedor radiográfico, con contexto RAW comprobado al aplicar. De los conceptos nuevos, 44 conservan muestra explícita y 169 reconocen sólo el analito con muestra desconocida; los atributos explícitos de cada fuente se conservan en RAW/decisión. Sin mappings LOINC ni métodos inferidos. T3 libre sigue bloqueado; 41/43 consultas de las revisiones 12–13, 61/61 de 14–16, 43/43 de 17–18 y 26/26 de 19–20 y 17/17 de 21 y 40/40 de 22–23 y 46/46 de 24–26 y 30/30 de 27–29 resolvieron el ID esperado. Antiendomisio IgG incluye IgA incompatible y toxoplasma IgA incluye IgG; AFP-L3 selecciona erróneamente AFP genérica; ciclosporina C2 devuelve el analito genérico sin representar el momento C2. Cuarenta filas de fármacos siguen abiertas por fracción/metabolito inciertos. Cromogranina B incluye A y troponina T incluye I bajo estado ambiguo; osteocalcina N-MID pierde especificidad de fragmento. Scl-70 IgM incluye IgG y GABA-A incluye GABA-B bajo ambiguo. Propuestas clínicas separadas, sin activar. Ejecutor local activo: cola explícita por hash, ledger remoto, rollback y commit acotado; revisiones 08–29 aplicadas y verificadas. Suite remota previa: 31 contratos / 531 aserciones; no se repitió en este corte. [Revisión, recibos y alcance](PUEBLA_LOCAL_OPERATION_20261009.md). | Investigar y encolar siguientes lotes; conservar diferencias clínicas y fuentes. El ejecutor necesita el equipo/proceso activos y no investiga términos nuevos. Cron remoto apagado; políticas comerciales continúan `review_required`. |
| Feedback y prueba cerrada Android | Backend, esquema `research`, formulario y triage están implementados en el proyecto enlazado. Antes de la pausa, el registro de testers y feedback estaban desactivados y el API confirmaba cohorte cerrada `0/20`; hoy el API no está disponible. No se enviaron correos ni invitaciones ni inició el reloj. | Falta enlace real de Play, upload key, AAB, ficha/declaraciones y aprobación separada para abrir reclutamiento. Audiencia Android: 18+; la futura app pública no activa bloqueo de menores. |
| Clics y captura de búsqueda | El registro de clics/proveedores sigue cerrado. La versión funcional anterior del API `c07c62a6-0c08-4226-a141-9f909e4445c8` tenía `PUBLIC_SEARCH_REVIEW_CAPTURE_ENABLED=false`; la versión de pausa actual `d8090ae6-dc38-4575-9cfe-0ced6b6826a9` devuelve `503`, por lo que la PWA no puede enviar nuevas búsquedas. Antes del kill switch, una consulta agregada read-only contó 11 filas históricas (8 `no_match`, 2 `ambiguous`, 1 ya resuelta); no se leyeron términos ni se borraron filas. | No borrar las 11 filas ni reactivar captura sin decisión explícita; antes de volver a operar, revisar que el aviso describa con precisión el periodo histórico. Ver D-019 y D-020. |
| Admin con temas, filtros y MFA | El Worker anterior era `4b16c144-bca9-4518-91c7-514036130181`. Desde el 25-sep está en `62fe579e-55d7-4021-bb7b-3c0c915989a0`; tras Cloudflare Access redirige al landing y no sirve assets Admin. El acceso sigue protegido por Access. | Restaurar la versión anterior sólo con aprobación para reanudar la operación. La solicitud anónima aún responde `302` al login de Access porque el control se aplica antes del Worker. |
| Documentos de proveedores | Configuración versionada cerrada por defecto; ver [cierre](../database/supabase/migrations/20260908100000_internal_document_freeze.sql) y [Worker](../apps/api/wrangler.toml). | No reabrir sólo cambiando una variable; necesita propuesta crítica y revisión coordinada. |
| Reclamación de perfiles | Flujo local implementado: expediente privado, estados, revisión Admin, comprobación de contacto, outbox de correo, solicitudes de privacidad y control de revisión; [referencia](PROVIDER_CLAIM_WORKFLOW.md). Contrato SQL local pasó. | `provider_intake_settings.enabled` y documentos siguen cerrados; faltan responsable legal, aviso integral, SMTP y verificación del destino antes de abrir. No se aplicaron estas migraciones al proyecto remoto. |
| Collectors | Corte 12-oct: ZIP oficial DENUE, sin token; 13,747 registros / 69,426 observaciones capturadas en `ingest`, fuente aprobada por licencia, corrida `succeeded`. Incluye 1,249 laboratorios y 322 hospitales. Diez revisiones separadas enlazaron 53 sedes pendientes de veintitrés nuevas marcas/instituciones, conservando 53 observaciones derivadas; no crearon ofertas. La revisión 07 conservó íntegra IMSS-Bienestar al añadir Zacatlán; la 08 incorporó Samalab y Omega con tres sedes pending, manteniendo 709 A y SN originales. La 09 incorporó LAC con dos sedes pending (11271977/3320300), conservando SN y discrepancias web 82/mapa 28. La 10 añadió Independencia y Humboldt, conservando 209, interior 22223 y MIGUEL ALEMANA; sitio Humboldt sólo candidato estatal. Rollback/commit, observaciones y auditoría comprobados. [Cobertura](PUEBLA_PROVIDER_COVERAGE.md). | Reconciliar siguientes identidades y comprobar estudios/sedes; 61 marcas y 140 ubicaciones no equivalen a cobertura comercial. Se conservan discrepancias de domicilio/CP; no se completaron por inferencia. El cron mensual continúa desactivado; fuentes comerciales permanecen `review_required`. |
| CI y despliegue DEV | Workflows presentes en [.github](../.github/workflows). | No se verificó aquí configuración de GitHub, ejecución reciente ni versión remota. |
| Landing SEO | Sigue publicado como `pruevia-landing`, versión `fdbd3693-c018-4ef6-a02c-ce77cd15a6ca`, y respondió `200` después de la pausa. Se ocultaron los enlaces a la app en el HTML, se mantuvo la llamada de explicación, privacidad y sitemap. | El formulario de testers permanece desactivado y la cohorte en `0/20`; revisar móvil real y Search Console. Indexación habilitada no garantiza aparición inmediata. |
| Identidad visual | Implementada localmente: libro abierto con P y líneas de orden, favicon de landing/admin, marca inline en Vue/Flutter, iconos PWA, Android/iOS y splash del paciente; Android incluye recursos heredados, adaptativos y monocromáticos dentro de la zona segura; [fuentes y renderer](../design/brand/README.md). | La variante Android compiló en debug; no se publicaron aplicaciones e iOS no se compiló en este entorno Windows. Los iconos funcionales de ubicación se conservaron deliberadamente. |
| Dominio Pruevia | Después de la pausa: landing `200`; `app` `302` a landing; API `503` tanto en `/health` como en una ruta de búsqueda; Admin anónimo `302` a Cloudflare Access. No se modificaron DNS ni políticas Access. | El API permanece fuera de servicio; no se verificó Admin con sesión autenticada del operador. |
| Aviso de privacidad | `https://pruevia.com.mx/privacidad/` responde `200`; usa identidad y domicilio cargados desde variables locales ignoradas por Git. El contenido publicado debe revisarse desde el navegador antes de compartirlo; no copiar los valores personales a logs/docs. | El operador expresó preocupación previa por hacer público su domicilio. La página ya está publicada; si decide retirarlo, preparar una corrección explícita y volver a desplegar. |
| Correo de contacto | Cloudflare Email Routing está activo para `pruevia.com.mx`; `contacto@pruevia.com.mx` reenvía a un destino privado verificado. El catch-all permanece desactivado con acción `drop`; los tres MX y los TXT SPF/DKIM se publicaron. | Falta enviar una prueba desde una cuenta distinta y confirmar recepción real antes de presentarlo como canal comprobado. No hay buzón saliente, notificaciones ni automatizaciones. |

## Estado del ledger remoto

La consulta `npx.cmd supabase@2.116.0 migration list --linked` del
19-sep-2026 confirmó `107/107` migraciones aplicadas hasta `20260919100000`.
El 21-sep-2026 se publicó `pruevia-api` en producción con versión
`7c78e0bc-f538-45b1-8111-400a64dcd10a`; `/health` respondió `200` mediante el
custom domain y la prueba real aceptó raíz, PWA y Admin, rechazando un origen
ajeno con `403`. El 22-sep-2026 el operador creó manualmente la aplicación Access
para `admin.pruevia.com.mx`, asociada a la política `Solo Miguel`, y se publicó
`pruevia-admin`; la revisión actual de interfaz corresponde a la versión
`fb7e18c8-5a2e-40df-8448-6ff172932597`. DNS público resolvió
el custom domain y una petición anónima obtuvo `302` hacia Cloudflare Access antes
de recibir assets. El operador completó después la sesión interactiva y mostró el
Admin con datos del API; la primera carga presentó un aviso transitorio de conexión
que se recuperó y no impidió la lectura. La PWA se publicó como `pruevia-patient`
y su corrección CSP/explorador corresponde a `eb00d88e-598f-4955-a1ea-6f6570829d6e`; el landing indexable quedó como
`pruevia-landing` versión `9562dd9e-f363-4bc1-b10a-65173a9f013c`. Las respuestas
públicas comprobaron enlaces, aviso, headers, sitemap y el piloto cerrado.
Los contratos remotos de feedback y cohorte/clics pasaron `22/22` cada uno, y
el contrato de privilegios pasó `30/30`. El Worker `pruevia-api-dev` se publicó
con versión `1dae2f0f-655d-40f0-abab-3fbcedb4abe4` y trigger `17 * * * *`.
`NORMALIZATION_REPROCESS_ENABLED` no está configurada, por lo que no ejecuta
escrituras automáticas. Mientras no exista un frontend HTTPS DEV,
`ALLOWED_ORIGINS` permite sólo el origen exacto del propio Worker: health y el
estado público del piloto responden `200`, un origen ajeno recibe `403` y las
rutas Admin/proveedor responden `401` sin token. El piloto devuelve cohorte
cerrada, `0/20`, duración 21 días y sin fecha de inicio; no se enviaron avisos.
El 24-sep-2026 se aplicaron en `pruevia-dev` las cuatro migraciones aditivas
preparadas para esta fase: grupos/cola de normalización, sugerencias ortográficas,
reprocesamiento exacto para el crawler y sugerencias de abreviaturas como `BH`.
El dry-run remoto confirmó `111/111` y ninguna migración pendiente. Los 30
contratos SQL pasan `518/518` aserciones; el contrato final de privilegios se
repitió dirigido después de actualizar su conteo a 35 RPC administrativas. La
suite API local pasa `143/143`; el smoke PostgreSQL 12 y typecheck también pasan.
Las RPC exactas sólo materializan evidencia ya elegible y reutilizan exactos o
aliases aprobados; ninguna ejecución `apply` se hizo en esta liberación.

Con autorización del usuario, el mismo día se publicaron los cuatro Workers:
API `pruevia-api` `f412ae67-dab4-4200-97b1-edb5027a1fc0`, Patient
`pruevia-patient` `303acaac-c5d0-4f39-a9ae-7e63ea1b5d31`, Admin privado
`pruevia-admin` `4b16c144-bca9-4518-91c7-514036130181` y Landing
`pruevia-landing` `d5cd3120-e60a-4a54-863e-2e0db4101e21`. El smoke de producción
obtuvo `200` en landing, PWA, manifest, service worker y `/health`; Admin anónimo
recibió `302` a Cloudflare Access. Chrome emulado contra producción verificó que
el landing no desborda en 320/360/390/430 px y que la PWA Android muestra la
acción nativa de instalación con manifest standalone y service worker activo.
Esto no sustituye comprobar el teléfono real ni volver a abrir la sesión Admin
autenticada después de este deploy.

El Worker de producción mantiene `NORMALIZATION_REPROCESS_ENABLED=false`; el
trigger horario no reprocesa. El preview remoto read-only del 25-sep devolvió
7,028 pendientes, 0 elegibles, 0 materializados y 0 procesados. No se activó el
cron de normalización ni se escribieron equivalencias u ofertas. El único
collector fuente aprobado encontrado es el directorio oficial DENUE. Su tarea
mensual está implementada como ruta del Worker API y la ingesta tiene una RPC
interna acotada. La migración está aplicada y el Worker está desplegado; la
captura sigue apagada (`DENUE_COLLECTION_ENABLED=false`) y requiere el token de
API de INEGI como secreto Cloudflare. No recolecta contactos ni publica sedes.
Las nueve fuentes comerciales de la cola continúan
`review_required`. El piloto Android continúa cerrado en `0/20`, sin fecha de
inicio ni notificaciones. Proveedores, feedback y analítica siguen cerrados en
la publicación patient-first; Admin no está enlazado públicamente.

El 25-sep-2026 se aplicó la migración aditiva `20260925100000` a la misma base
productiva; una consulta read-only al ledger confirmó `112` migraciones y última
`20260925100000`. El contrato DENUE pasó `13/13`; la suite completa quedó en
`31` contratos, `531/531` aserciones. API: `148/148` y typecheck limpio; smoke
PostgreSQL 12 pasó. Se desplegó `pruevia-api` versión
`780589b1-6b62-4789-8f40-9c90d9f323fa`; `/health` respondió `200`, CORS al app
permitido `204` y origen ajeno bloqueado `403`. El cron mensual está registrado,
pero `DENUE_COLLECTION_ENABLED=false` y no existe aún el secreto
`DENUE_API_TOKEN`: no hubo consulta externa ni captura DENUE. El cron de
normalización sigue apagado; el preview de 7,028 filas/0 elegibles no cambió y
no se modificaron equivalencias ni ofertas.

El 25-sep-2026, tras autorización del usuario para los cambios necesarios en
producción, se publicó `pruevia-api` versión
`c07c62a6-0c08-4226-a141-9f909e4445c8`. El bundle pasó API `150/150`, typecheck
y dry-run. Incluye el kill switch de captura pública de búsquedas, endpoints
agrupados para Admin y sugerencias de escritura separadas de resultados. Se
conservaron las banderas `PUBLIC_SEARCH_REVIEW_CAPTURE_ENABLED=false`,
`NORMALIZATION_REPROCESS_ENABLED=false` y `DENUE_COLLECTION_ENABLED=false`.
Verificación posterior: `/health` `200`, preflight CORS de la app `204` y origen
ajeno `403`. En Chrome móvil, Patient cargó Flutter con service worker activo y
acción nativa de instalación; el landing no desbordó horizontalmente en
320/360/390/430 px. También pasaron `flutter analyze`, las 39 pruebas Patient,
10 pruebas/typecheck del landing y `collectors/tests`. No se enviaron búsquedas ni
se hizo una prueba en teléfono físico. Las 11 filas históricas de revisión no se
borraron; revisar el aviso y resolver ese histórico antes de afirmar que nunca
se guardaron consultas.

Con autorización explícita del usuario del 25-sep-2026 para dejar sólo el landing
activo, se sustituyeron temporalmente los Workers de API, Patient y Admin sin
cambiar sus configuraciones normales ni tocar Supabase. API `pruevia-api` versión
`d8090ae6-dc38-4575-9cfe-0ced6b6826a9` responde `503` en todas sus rutas y declara
`crons = []`; Wrangler confirmó el despliegue de triggers. Patient
`pruevia-patient` versión `928c5957-4457-470f-b765-cd96a86e87ea` redirige a la
raíz del landing; Admin `pruevia-admin` versión
`62fe579e-55d7-4021-bb7b-3c0c915989a0` hace lo mismo después de la capa Access.
Landing `pruevia-landing` se actualizó a `fdbd3693-c018-4ef6-a02c-ce77cd15a6ca`:
los CTA de la app ya no aparecen, la página sigue indexable y el sitemap continúa
publicado. Pasaron sus 10 tests, typecheck, generación estática y dry-run.
La verificación HTTP obtuvo landing `200`, app `302` a landing, API `/health` y
`/v1/search` `503`, y Admin anónimo `302` a Access. No se verificó la redirección
Admin con una sesión autenticada. Cloudflare advierte que retirar crons puede
tardar hasta 15 minutos en propagarse; el API ya no tiene lógica programada y
DENUE/normalización estaban desactivados. PWA instalada puede conservar su shell
local; no conserva datos de búsqueda por su política de caché. Recuperación:
restaurar versiones funcionales anteriores API `c07c62a6-0c08-4226-a141-9f909e4445c8`,
Patient `303acaac-c5d0-4f39-a9ae-7e63ea1b5d31` y Admin
`4b16c144-bca9-4518-91c7-514036130181`; Landing anterior
`d5cd3120-e60a-4a54-863e-2e0db4101e21`; revalidar API y sus crons antes de reanudar.

## Corte de cobertura disponible

Fuente: [reconciliación Puebla](PUEBLA_PROVIDER_COVERAGE.md) y sus fixtures del
13–14 de septiembre. Reconsultar directorios/DB antes de tomar decisiones actuales.

- Salud Digna: inventario de 15 entradas, 13 con detalle de sucursal; centros
  293 y 299 pendientes de reconciliación. No equivale a catálogo completo por sede.
- Dr. Simi: feed con cuatro sedes, tres enlazadas; unidad 260 con discrepancia.
- Linfolab: seis registros RAW completos, tres ubicaciones enlazadas según el corte.
- DENUE: 489 registros fuente, 213 candidatos clínicos directos; 123 sin URL pública.
  Son leads del snapshot, no un censo actual ni 213 proveedores confirmados.
- Cola: la consulta remota de sólo lectura del 18-sep-2026 reportó 7,028 filas
  abiertas, pero agrupadas en 1,188 combinaciones proveedor+etiqueta de 8
  proveedores. Salud Digna concentra 6,804 filas en 967 etiquetas; SEMIN 140,
  Chopo 57 y el resto 27. El dashboard reportó 0 ambiguas, 7,028 sin
  cobertura abierta y 946 `no_match` ya cerradas en historial. El preview exacto
  no encontró coincidencias nuevas; no es una tasa de fallo del paciente.
- El reporte reproducible de priorización por proveedor/etiqueta está en
  [puebla_normalization_backlog.sql](../database/reports/puebla_normalization_backlog.sql);
  agrupa esas filas para revisión sin publicar cambios.
- El medidor de experiencia sobre el corpus público anonimizado está en
  [report_query_coverage.py](../database/scripts/report_query_coverage.py);
  separa resolución estricta, preparación, ambigüedad y resoluciones inesperadas.
- Los 946 `no_match` cerrados son historial. No contar cada fila `no_match` como
  tarea abierta: comprobar decisión final con la semántica del dashboard/cola.

Los conteos históricos de README, reportes y arquitectura pueden diferir porque
corresponden a otros cortes. No sumar corridas ni versiones de precios como si
fueran estudios distintos.

## Prioridades ejecutables

Las siguientes tareas preservan el objetivo de una base útil en Puebla. No son
promesas de fecha ni nuevas autorizaciones para operaciones externas.
Son el orden por defecto cuando el usuario no indica otra tarea. Una petición
explícita, como construir el landing, tiene prioridad y no necesita esperar el
backlog del core salvo dependencia funcional real. Construir y publicar son
acciones distintas; aplicar aprobación crítica cuando corresponda.

| ID / prioridad | Resultado y siguiente acción | Dependencia / aceptación |
| --- | --- | --- |
| PUE-01 / alta | Medir cobertura desde la experiencia paciente: reutilizar corpora existentes y preparar muestra de recetas desidentificadas con procedencia y alcance. Medir resolución por estudio, ofertas por zona, precios/frescura y receta completa/parcial. | Definir muestra representativa y metas con el usuario antes de usarlas como gate; reportar denominadores, errores y límites. No llamar “datos reales” a variantes sintéticas. |
| PUE-02 / alta | Reducir las brechas que revele PUE-01: agrupar cola por etiqueta/proveedor y frecuencia observada, revisar conceptos/mappings y publicar ofertas con evidencia de alcance. | Equivalencia revisada, trazabilidad, idempotencia y prueba end-to-end que muestre la mejora sin falsos positivos. Vaciar la cola no es el criterio. |
| PUE-03 / alta | Completar directorios prioritarios Salud Digna/Dr. Simi y contrastar Ruiz, Chopo, SEMIN, Linfolab y proveedores locales con fuentes oficiales. | Registrar sede enlazada o discrepancia explícita, fuente/fecha; separar sucursal de estudios ofrecidos. Los que no tienen web requieren evidencia alternativa. |
| PUE-04 / alta | Mejorar capturas fallidas con piloto por fuente; establecer corrida programada, métricas de caída/frescura y revisión de excepciones. | Adaptador probado y job realmente verificado. La cadencia sugerida no acredita automatización. Revisar costos/servicio nuevo si aplican. |
| OPS-01 / alta | Inventariar jobs y alertas realmente activos, cubrir las brechas de [mantenimiento continuo](CONTINUOUS_IMPROVEMENT.md) y revisar CI/dependencias relevantes. | Registrar horario, entorno, ejecución real, fallo/reintento y responsable; proponer servicio/costo nuevo antes de activarlo si requiere aprobación. |
| ADM-01 / media | Verificar operación del Admin con el volumen actual: búsqueda, periodos, paginación, cola y acciones auditables. | Consulta encuentra un registro fuera de la primera página o declara claramente su alcance; estados de red, vacío y sesión distinguibles. |
| REL-01 / posterior a cobertura | Preparar prueba externa de Puebla con gate medido, revisión de seguridad pendiente, Auth, orígenes, despliegue y recuperación. | Propuesta de liberación con resultados y limitaciones; aprobación explícita antes de apertura crítica. |
| REL-02 / alta antes de integrar frontends | Implementada en el Worker la opción opt-in `ALLOWED_ORIGINS`: lista exacta, preflight por origen y 403 sin reflejo para orígenes ajenos; conserva `ALLOWED_ORIGIN` por compatibilidad. | Elegir dominios reales, revisar la frontera de seguridad y aprobar la activación/configuración antes de desplegar. |
| FUT-01 / posterior | Publicar y ampliar SEO del landing, expansión geográfica y capacidades comerciales según [roadmap](02_FASES_IMPLEMENTACION.md). | Landing base ya implementado; publicación requiere destino, contenido legal/contacto revisado y aprobación crítica. Datos dinámicos y cobertura no se inventan para llenar páginas. |

PUE-01 y captura acotada PUE-03 pueden avanzar sin esperar expansión del catálogo.
PUE-02 debe usar evidencia para priorizar, evitando crecer por volumen sin utilidad.

## Puerta de liberación

Ya son requisitos de producto: no inventar equivalencias ni precios, mostrar
cobertura parcial/ambigüedad, preservar trazabilidad y autorización, y verificar
el flujo paciente en el entorno que se abrirá.

Siguen pendientes de definición/aprobación: tamaño y composición representativa
de la muestra, zona exacta del piloto, tasas objetivo de cobertura y tolerancia a
datos comerciales desactualizados. El agente debe proponerlos con la medición;
no inventar un porcentaje y presentarlo como requisito aprobado.

Los benchmarks v1/v2 respaldan sus consultas. La revalidación remota del
14-sep-2026 ejecutó los 25 contratos SQL (412 aserciones) con el runner fijado a
Supabase CLI 2.116.0: todos pasaron, incluyendo las 22 aserciones clínicas y el
contrato de paquetes 10/10. La prueba de paquetes se hizo determinista por
sucursal fixture porque el catálogo real puede ordenar antes ofertas de otros
proveedores. Repetir desde `database/` con
`python scripts/run_sql_contracts.py --cli npx.cmd --package supabase@2.116.0`
antes de liberar un cambio acoplado al esquema.

La propuesta de puerta conjunta para publicación, CORS y reducción controlada de
la cola está en [ADR-002](ADR-002-RELEASE-PILOT-GATES.md); permanece sin aprobar
y no autoriza acciones externas.

## Actualización y traspaso

22-sep-2026: identidad y domicilio indicados por el operador permanecen en
`apps/landing/.env`, excluido de Git, y se incorporaron al artefacto público del
aviso junto con `contacto@pruevia.com.mx`. El perfil versionado conserva esos
campos vacíos. Landing/PWA/Admin se publicaron y comprobaron en sus dominios;
el landing está indexable. Proveedores, feedback, analítica y registro Android
permanecen cerrados. Esta verificación técnica no sustituye revisión jurídica.

Validación documental y de implementación del 18-sep-2026: enlaces locales y anclas de la nueva entrada,
guías, decisiones y snapshot comprobados; `git diff --check` sin errores.
`AGENTS.md` se mantiene por debajo de 150 líneas. El landing pasó sus pruebas de
configuración, typecheck, auditoría npm, generación estática y revisión visual
local; la suite Python raíz pasó `357` pruebas con el `pytest.ini` versionado. El
símbolo de libro con P y líneas de orden se integró en las tres aplicaciones
visuales y se regeneraron 29 derivados PNG; la validación comprobó sus dimensiones
y ausencia de assets vacíos. El paciente pasó `flutter analyze`, 25 pruebas y `flutter build web`;
el Admin pasó 23 pruebas, typecheck y build con placeholders HTTPS. El build
sin configuración continúa rechazando la publicación como medida fail-closed.
También pasó un build debug Android con el package `com.pruevia.app`,
`targetSdk 36` y los flags del piloto. El release exige la
firma configurada y no se relajaron esas protecciones; no se subió ningún
artefacto a Google Play.
El Worker local, usando `.dev.vars` sin imprimir secretos, respondió `200` en health
y resolvió una orden de dos estudios con sufijos explícitos de ayuno, conservando
ambas notas y cobertura completa. No se ejecutaron despliegues ni se verificaron
DNS/servicios públicos. La variante indexable de la landing se
generó con destinos HTTPS de ejemplo y produjo sitemap/robots; los destinos reales
siguen sin verificarse.
El Worker actual fue desplegado como `pruevia-api-dev`, versión
`1dae2f0f-655d-40f0-abab-3fbcedb4abe4`, después de pasar 139 pruebas Vitest y
la validación de allowlist CORS exacta. `ALLOWED_ORIGINS` usa temporalmente el
origen HTTPS del propio Worker; debe sustituirse por los dominios exactos cuando
se publiquen los frontends DEV.
El corte de cohorte y clics pasó 139 pruebas del Worker, 23 del Admin, 8 del
landing, typecheck en las tres superficies, `flutter analyze` y 26 pruebas
Flutter. La migración se ensayó primero en PostgreSQL 12 efímero, donde se
detectó y corrigió un alias SQL incompatible; después se aplicó a DEV y su
contrato remoto pasó `22/22`. Falta la revisión visual con sesiones reales.
El corpus anonimizado de 64 consultas, medido contra el Worker HTTP local con
UTF-8, obtuvo 7/7 resoluciones estrictas y 9/9 resoluciones esperadas incluyendo
preparación, sin resoluciones inesperadas; 51 casos permanecen correctamente en
`no_match` y 4 en `ambiguous` según su intención no resoluble.
Los colores decorativos de la landing quedaron centralizados en sus tokens, sin
hexadecimales dispersos en CSS/SVG.

Se recorrieron estos escenarios contra las referencias y código local:

| Escenario | Orientación que aporta la guía |
| --- | --- |
| Cambiar colores | Ubica ambos archivos de tokens, coordinación CSS/Dart y revisión visual. |
| Incorporar proveedor | Ubica adapter/pipeline/renderers, evidencia, revisión y aceptación sin inventar ofertas. |
| Diagnosticar 401 | Ubica Auth/Worker, formato de UUID, sesión/factor y separación de 401/403. |
| Corregir resolver | Ubica RPC/wrappers, atributos a conservar y runner de contratos completos. |
| Preparar despliegue | Ubica workflow, configuración, aprobación crítica, verificación y recuperación. |

La revisión detectó además el límite actual de un origen CORS y la selección de
credenciales desactualizada del ADR: se documentó REL-02 y se reconcilió el ADR
con el código. La opción plural está preparada y probada, sin modificar permisos
remotos ni activar una frontera nueva.

Para una capacidad material registrar: fecha, commit/versión, entorno, evidencia
reproducible, resultado, límites y siguiente acción. Si un archivo/servicio no está
accesible, indicar “no verificado” y cómo comprobarlo. No almacenar datos clínicos,
credenciales o autorizaciones generales como memoria.

Actualizar esta página al cambiar prioridades/capacidades; los reportes detallados
retienen su fecha. Un pendiente terminado se retira de la tabla y se resume con
evidencia en su documento de área; no acumular un diario infinito aquí.
