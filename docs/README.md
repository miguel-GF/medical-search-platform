# Documentación de Pruevia

Entrada para agentes: [AGENTS](../AGENTS.md). Después lee
[estado y prioridades](CURRENT_STATE.md) y la referencia de tu tarea.
La conversación original no es lectura obligatoria para incorporarse.

## Documentos vigentes

| Documento | Responsabilidad |
| --- | --- |
| [Producto y lógica](PROJECT_GUIDE.md) | Objetivos, usuarios, conceptos, componentes y contratos. |
| [Guías de trabajo](WORK_GUIDE.md) | Procedimientos por tipo de cambio y traspaso. |
| [Operación](OPERATIONS_GUIDE.md) | Directorios, comandos, comprobaciones y alcance de resultados. |
| [Estado y prioridades](CURRENT_STATE.md) | Capacidades y pendientes con evidencia fechada. |
| [Dictamen clínico y decisiones pendientes, 1-dic](DICTAMEN_CLINICO_TRIAGE_20261201.md) | Resumen breve: casos claros, bloqueos y las cuatro decisiones del usuario. |
| [Auditoría de candidatos del triage,30-nov](NORMALIZATION_CANDIDATES_AUDIT_20261130.md) | 19 grupos/32 sugerencias investigados; diferencias clínicas, límites de fuente y siguientes verificaciones. |
| [Ciclo de automatización de normalización, 29-nov](NORMALIZATION_AUTOMATION_LOOP_20261129.md) | Cola local priorizada para procesar el backlog por fuente y grupos clínicos, con gates de evidencia intactos. |
| [Glucosa capilar,11-nov](CATALOG_REVIEW_GLUCOSA_CAPILAR_20261112.md) | Ocho registros resueltos conservando la distinción de muestra y sin inferir modalidad. |
| [Búsquedas públicas,11-nov](CATALOG_SEARCH_PUBLIC_PROBES_20261112.md) | Worker real: opciones ambiguas seleccionables y consultas `orina`/`sangre` aún sin propuestas. |
| [Biotinidasa aplicada,12-nov](CATALOG_REVIEW_BIOTINIDASE_20261112.md) | Ocho filas Salud Digna resueltas sin inferir muestra; el estudio aparece en la API y no tiene ofertas asociadas. |
| [HTLV I/II aplicado,12-nov](CATALOG_REVIEW_HTLV_20261112.md) | Ocho filas; conserva anticuerpos contra ambos tipos, separado de PCR y sin inferir muestra. |
| [Brucella IgG/IgM aplicada,12-nov](CATALOG_REVIEW_BRUCELLA_20261112.md) | Ocho filas; título combinado resuelto y búsquedas por un isotipo conservadas como ambiguas. |
| [Borrelia burgdorferi IgG/IgM aplicada,12-nov](CATALOG_REVIEW_BORRELIA_20261112.md) | Ocho filas; título combinado resuelto y búsqueda por un isotipo conservada como ambigua. |
| [Portal de proveedores, preparación 13-nov](PROVIDER_PORTAL_PRODUCTION_READINESS_20261113.md) | Dominio separado solicitado; verificación productiva de DNS, CORS y puertas legales; no se publicó ni abrió el alta. |
| [Portal de proveedores, operación y revisión 21-nov](PROVIDER_PORTAL_RELEASE_REVIEW_20261120.md) | Operación publicada, propuesta local de precios aún sin migración remota, puertas de cuenta/correo. |
| [Proveedor ficticio para pruebas](PROVIDER_TEST_FIXTURE.md) | SQL manual transaccional para crear una sucursal de prueba no publicable y vincular un usuario existente. |
| [Sangre oculta en heces retenida,12-nov](CATALOG_HOLD_OCCULT_BLOOD_20261112.md) | Ocho filas Salud Digna; alias SEMIN conserva alcance cualitativo propio, sin homología automática. |
| [BAAR en orina,11-nov](CATALOG_REVIEW_BAAR_URINE_20261112.md) | Ocho filas con orina/una muestra explícitas; búsqueda abreviada comprobada con selección. |
| [Frotis periférico,11-nov](CATALOG_REVIEW_PERIPHERAL_BLOOD_SMEAR_20261112.md) | Ocho filas con sangre explícita; separado de biometría hemática y selección comprobada. |
| [Revisión nominal de laboratorio,8-nov](NOMINAL_LAB_REVIEW_20261108.md) | Nueve órdenes/72 filas aplicadas y guardas revisadas; inventario histórico de 594 conceptos/3,826 pendientes. |
| [Inventario completo,8-nov](CATALOG_FULL_AUDIT_20261108.md) | 723grupos con contextos históricos completos; prioridad de rayos X y límites de automatización. |
| [Salud Digna: fuente vigente,8-nov](SALUD_DIGNA_REFRESH_20261108.md) | 13sedes/10,551registros capturados;966contextos de propuesta renovados; dos títulos nuevos, tres cambios y diferencia de precio retenida. |
| [Importador de imagen,8-nov](proposals/20261108-imaging-import/README.md) | 138órdenes/966decisiones observadas con importador real local; [publicación y alcance D-006](proposals/20261108-imaging-import/RELEASE_REVIEW.md) pendientes. |
| [Secreciones y órdenes genitales,29-oct](SECRETION_CULTURES_20261029.md) | Cuarenta y ocho registros, cuatro muestras explícitas y dos órdenes nominales; 282 controles y memoria sin herencia de muestra. |
| [Cinco cultivos de líquidos,29-oct](FLUID_CULTURES_20261029.md) | Cuarenta registros con matrices separadas; 226 controles, referencias auditadas y límites de P.LUMBAR. |
| [Órdenes de cultivo,29-oct](CULTURE_ORDERS_20261029.md) | Dieciséis registros identificados con incertidumbres conservadas; 85 controles y pendientes de KOH/profundidad/muestra. |
| [Método reutilizable y cultivo aerobio,29-oct](REVIEWED_METHOD_IMPORT_20261029.md) | Ocho cierres, importador/ledger/memoria que conservan método explícito, 40 controles y límites de reutilización. |
| [BAAR esputo,29-oct](BAAR_SPUTUM_20261029.md) | Dieciséis registros aplicados con microscopía y esputo explícitos; 67 controles y 569 nombres conservados. |
| [Hospital Los Pilares, identidad47](PUEBLA_IDENTITY_47_20261029.md) | Una sede candidata incorporada; 316 sedes, sin operador o cobertura inferidos. |
| [Once unidades, identidad46,29-oct UTC](PUEBLA_IDENTITIES_46_20261029.md) | Nombres y direcciones preservados; 315 sedes registradas, sin servicios u operador inferidos. |
| [Microscopía BAAR,29-oct UTC](BAAR_METHOD_SUPPORT_20261029.md) | Ocho registros aplicados conservando método; 42 controles y 568 nombres, sin reglas globales nuevas. |
| [Hospital Los Pilares, investigación29-oct UTC](PUEBLA_PRIVATE_DISCOVERY_20261029.md) | Candidato privado con referencias de ubicación; sin incorporación ni relación jurídica inferida. |
| [Catálogo reanudado,28-oct](CATALOG_RESUME_20261028.md) | Investigación primaria, revisión de Vibrio aplicada y contadores con límites clínicos/comerciales. |
| [Once centros, identidad45,28-oct](PUEBLA_IDENTITIES_45_20261028.md) | Direcciones explícitas sin número corroboradas, incorporación única y 304 sedes sin cobertura inferida. |
| [Guardas del importador,28-oct](CLINICAL_IMPORT_GUARDS_20261028.md) | Rechazo local de atributos que el SQL no conserva; sin ampliar equivalencias ni motor remoto. |
| [Evidencia adicional Chopo,28-oct](CHOPO_ENRICHED_EVIDENCE_20261028.md) | Captura acotada, corrección de comodines robots y AJAX actual bloqueado. |
| [Direcciones por sucursal,23-oct](BRANCH_ADDRESSES_20261023.md) | API/PWA publicadas, lectura porID,13 direcciones contrastadas y presentación móvil comprobada. |
| [Conteos internos y cuatroURLs,23-oct](AGGREGATE_USAGE_PUBLICATION_20261023.md) | Publicación coordinada, reporte privado, aviso, contador real y permisos; pendientes separados. |
| [Actualización dePWA y capturas,23-oct](PWA_REFRESH_20261023.md) | Entrada por contenido publicada, cuatro botones al ancho móvil y Ajustes sin analítica desactivada; límite del teléfono no inspeccionado. |
| [Reparación clínica publicada,23-oct](CLINICAL_RECONCILIATION_RELEASE_20261023.md) | Evaluación con reversión, migración115, alcance autorizado, respaldo y límites; expansión pausada. |
| [Reconciliación de16 nombres,23-oct](proposals/20261023-canonical-reconciliation/README.md) | Fuente Ruiz renovada,564 /564 nombres recuperados y86 controles adicionales en local; sin activación productiva. |
| [Puebla y captura SD,23-oct](PUEBLA_SOURCE_REFRESH_20261023.md) | Inventario actual, transporte recuperado y6,916 registros en bloque local separado para evaluación. |
| [Identidad explícita,23-oct](proposals/20261023-explicit-identity/README.md) | Comparación de564 nombres; fuzzy como propuesta,16 rechazos previos diagnosticados y variante sin activar. |
| [Publicación y registro Android,23-oct](ANDROID_INTAKE_PUBLICATION_20261023.md) | Nombre/Gmail guardados desde formulario público, versiones, medidas móviles y recuperación. |
| [Evaluación local completa,23-oct](ALGORITHM_LOCAL_EVALUATION_20261023.md) | 4,045 pendientes,744 grupos, núcleo realPG12/17, controles y límites sin cierres automáticos. |
| [Adición Android para abogado,23-oct](legal/ADICION_ANDROID_20261023.md) | Datos y finalidades de la convocatoria ahora abierta, en lenguaje común. |
| [Evaluación del algoritmo,22-oct: resultado y corrección](proposals/20261022-clinical-evaluation-results/README.md) | Primer intento autorizado falló por FK incompatible y se revirtió; corrección y comprobaciones locales, nuevo intento aún sin enviar. |
| [Atzala y Naupan, identidad44 aplicada,22-oct](PUEBLA_IDENTITIES_44_20261022.md) | Dos clínicas candidatas independientes; fuente DENUE, corroboración CLUES y aplicación única verificada. |
| [Gram retenido e identidad44,22-oct](proposals/20261022-gram-retained/README.md) | Ocho casos sin aplicar por pérdida de serie/negación y confusión de método; contraste fresco de hipótesis de establecimientos. |
| [Lafer, revisión78 aplicada,22-oct](CATALOG_REVIEW_78_20261022.md) | Dos órdenes urinarias resueltas conservando condición posterior a eyaculación; aplicación única y comprobación independiente. |
| [Inventario y Lafer,22-oct](CATALOG_REFRESH_AND_LAFER_20261022.md) | Recuento completo fresco, memoria y planificación ejecutadas; tres definiciones de proveedor aclaradas con seis filas aún abiertas. |
| [Fichas SEMIN, revisión77,22-oct](CATALOG_RESEARCH_77_20261022.md) | Dos fuentes oficiales nuevas; abreviaturas insuficientes, retención documentada sin cierres ni cambios productivos. |
| [Evaluación controlada preparada,22-oct](proposals/20261022-controlled-evaluation/README.md) | Ejecutor de intento único, snapshot real y comparación antes/después; aprobación D-006 pendiente, sin sustituciones ejecutadas. |
| [Candidato combinado SQL/API,22-oct](proposals/20261021-combined-clinical/README.md) | Guardas de requisitos, paneles e imagen compuestas sin sobrescribir filtros; preparado sin ejecutar. |
| [Imagen: fuentesPatient recuperadas,21-oct](proposals/20261021-imaging-patient/README.md) | Base runtime publicada reconstruida por hash y diff aislado de dos archivos; sin activación clínica. |
| [ISSSTE Texmelucan y categorías de origen,21-oct](PUEBLA_IDENTITY_43_AND_SOURCE_ROUTING_20261021.md) | Una sede incorporada, tres candidatos retenidos y backlog separado por categoría sin inferir equivalencias clínicas. |
| [Identidad42 y memoria de investigación,21-oct](PUEBLA_IDENTITIES_42_AND_RESEARCH_PLANNER_20261021.md) | Cinco vínculos aplicados sin duplicar sedes; algoritmo local evita repetir casos con bloqueo documentado. |
| [Corte limpio,21-oct](CLEAN_CUT_20261021.md) | Contadores reconsultados, cola detenida, borradores preservados y límites de automatización. |
| [Dos sedes y evidencia SEMIN,21-oct](PUEBLA_IDENTITIES_41_AND_SEMIN_EVIDENCE_20261021.md) | Identidad41 aplicada; collector conserva referencias y diferencia canales comerciales sin inferir disponibilidad. |
| [Moco nasal y retención74,21-oct](CATALOG_REVIEW_74_20261021.md) | Representación local compatible; observación del motor y ausencia de altas persistentes. |
| [Cinco identidades40,21-oct](PUEBLA_IDENTITIES_40_20261021.md) | Coapan, Jesús Nazareno, dos consultorios escolares y Best; SEMIN excluido por vínculo previo. |
| [Bence Jones y ocho identidades,21-oct](PUEBLA_REVIEW_73_AND_IDENTITIES_39_20261021.md) | Ocho registros resueltos, ocho establecimientos y evaluación del motor preparada sin ejecutar. |
| [Evaluación anterior retirada,21-oct](proposals/20261021-requirements-rollback-evaluation.md) | No ejecutar aquella versión; sustituida por preparación combinada aún sin enviar. |
| [MuSK/T3 y cinco identidades,21-oct](PUEBLA_REVIEW_72_AND_IDENTITIES_38_20261021.md) | Dos órdenes incorporadas, cinco establecimientos y observación local del fallo INR/x2. |
| [Cuatro UMF y trigo retenido,21-oct](PUEBLA_IDENTITIES_37_AND_REVIEW_71_20261021.md) | Identidades incorporadas sin cobertura inferida; observación de pérdida de isotipo, serie y negación. |
| [Anticuerpos séricos70,21-oct](CATALOG_REVIEW_70_20261021.md) | Tres órdenes incorporadas con isotipo/muestra propios; observaciones y referencias separadas de fallos HTTP. |
| [Factor XIII y título de muestra69,21-oct](CATALOG_REVIEW_69_20261021.md) | Orden incorporada, guard íntegro y compatible del importador, observación de variantes y recarga ordenada. |
| [Seis identidades privadas36,21-oct](PUEBLA_IDENTITIES_36_20261021.md) | Instituciones candidatas en Puebla, Tehuacán y Teziutlán; nombres, direcciones y límites comerciales conservados. |
| [Dos estudios e identidades35,21-oct](PUEBLA_REVIEW_68_AND_IDENTITIES_35_20261021.md) | Dos órdenes y dos establecimientos incorporados; retenciones LE/factorXIII y recuperación auditada de cola local. |
| [Pasteur y revisión66,20-oct](PUEBLA_WEBSITE_AND_REVIEW_66_20261020.md) | Enlace de identidad aplicado,176RAW clasificados y propuesta FTA sin activar; límites y siguiente acción. |
| [Selección y navegación móvil, 20-oct](SEARCH_SELECTION_MOBILE_20261020.md) | Confirmación explícita de candidato y pantallas móviles; preparado localmente, publicación pendiente. |
| [Anti-Chagas y proveedores pequeños, revisión 65](CATALOG_REVIEW_65_20261020.md) | Ocho registros incorporados, inventario completo y sitio Pasteur preparado sin nuevas ofertas. |
| [Calcio ionizado y PlGF, revisión 64](CATALOG_REVIEW_64_20261020.md) | Dos identificaciones incorporadas, alcance observado y retenciones de muestra/composición. |
| [Puebla, vínculo de identidad 34](PUEBLA_IDENTITY_LINK_34_20261019.md) | Tehuacán enlazado sin duplicar sede, snapshot íntegro y discrepancia Municipio Libre. |
| [Recuento e historial, 19-oct](CATALOG_STATUS_20261019.md) | Resueltos, pendientes abiertos, 946 históricos y comparación shadow sin reapertura. |
| [Puebla, CLUES e identidad 33](PUEBLA_CLUES_IDENTITIES_33_20261019.md) | 35 ubicaciones candidatas incorporadas, extractor local y límites de estados/sucesión. |
| [Puebla, identidades31–32](PUEBLA_IDENTITIES_31_32_20261019.md) | Cinco unidades candidatas incorporadas, domicilios numerados y diferencias conservadas. |
| [Muestras y calificadores, revisión63](CATALOG_REVIEW_63_20261019.md) | Soporte local de saliva, compatibilidad53 lotes y borrador retenido por horario/serie/método. |
| [FSH y precisión administrativa, revisión62](CATALOG_REVIEW_62_20261018.md) | Alias aplicado sin duplicar concepto, discrepancia de muestra conservada y filtro de sugerencias. |
| [Catálogo y Atenayuca, revisión61](CATALOG_REVIEW_61_20261018.md) | Ocho registros incorporados y un establecimiento candidato; recuento y límites comerciales. |
| [Propuesta para conservar INR](proposals/20261018-preserve-inr-requirement.md) | Causa observada enTP/TPT, diff aislado, impacto y verificación pendiente; sin activar. |
| [Coagulación y estudios frecuentes, revisión59](CATALOG_REVIEW_59_20261018.md) |74RAW investigados; borrador TP/TPT retenido por pérdida deINR observada en rollback. |
| [Actualizaciones PWA,18-oct](PWA_UPDATES_20261018.md) | Detección de build, aviso para reiniciar y primera recepción en una instalación anterior. |
| [Catálogo y ubicaciones, revisión58](CATALOG_REVIEW_58_20261018.md) |24 cierres nominales, siete unidades públicas candidatas y sus límites comerciales. |
| [Controles móviles,18-oct](MOBILE_CONTROLS_20261018.md) | Radio8px, ancho de CTAs y acciones de receta; comparación de publicación real. |
| [Catálogo y revisión comercial,17-oct](CATALOG_AND_COMMERCIAL_REVIEW_20261017.md) | Reanudación, cierres aplicados, instituciones candidatas y capturas separadas sin revisar. |
| [Corrección de búsqueda y controles,17-oct](PATIENT_SEARCH_FIX_20261017.md) | Botones,móvil,analítica oculta,candidatos seleccionables,sugerencias y límites del perfil hepático. |
| [Privacidad para abogado](legal/REVISION_PRIVACIDAD_PARA_ABOGADO_20261015.md) | Explicación en lenguaje común, pendientes y ubicación del PDF privado con los avisos exactos. |
| [Reapertura pública, 15-oct](PRIVACY_PUBLICATION_20261015.md) | Versiones publicadas, controles cerrados, observaciones y recuperación. |
| [Operación local y crecimiento Puebla, 9–11 oct](PUEBLA_LOCAL_OPERATION_20261009.md) | Reanudación Supabase, inventario estatal DENUE y equivalencias investigadas aplicadas. |
| [Cierre de catálogo, 16-oct](PUEBLA_CATALOG_CLOSE_20261016.md) | Revisiones 45–50, identidades 18–24, evidencia aplicada y ambigüedades conservadas. |
| [Catálogo y centros públicos, revisión52](PUEBLA_CATALOG_REVIEW_52_20261016.md) | Revisiones 51–52, laboratorios pequeños, hospitales comunitarios y fuente federal para centros públicos. |
| [Grupos prioritarios y paquetes, 16-oct](PUEBLA_PRIORITY_GROUPS_20261016.md) | Lotes54–55,104 registros incorporados y66 grupos de paquetes ordenados por volumen; límites de composición y conteo de establecimientos. |
| [Importador de imagen e integración](proposals/20261016-imaging-importer-and-integration.md) | Propuesta aislada para conservar proyecciones; avances y brechas antes de solicitar aprobación crítica. |
| [Decisiones](DECISIONS.md) | Autonomía, aprobación de cambios críticos y evolución de reglas. |
| [ADR de liberación Puebla](ADR-002-RELEASE-PILOT-GATES.md) | Propuesta de puerta conjunta para datos, orígenes y publicación. |
| [ADR de publicación pacientes primero](ADR-003-PATIENT-FIRST-PUBLICATION.md) | Propuesta crítica para conectar pruevia.com.mx, PWA/API y preparar Android sin abrir proveedores. |
| [Opciones de dominio](DOMAIN_OPTIONS.md) | Investigación de disponibilidad, arquitectura de subdominios y verificación previa a compra. |
| [Mantenimiento y discovery](CONTINUOUS_IMPROVEMENT.md) | Iniciativa, cadencias, actualización del código y crecimiento medido. |
| [Entorno](ENVIRONMENT.md) | Variables, ejemplos y límites de exposición de credenciales. |
| [Automatización de normalización](NORMALIZATION_AUTOMATION_RUNBOOK.md) | Cómo reducir la cola de etiquetas y configurar soporte por correo. |
| [ADR-004 de autonomía de normalización](ADR-004-NORMALIZATION-AUTONOMY.md) | Evidencia, algoritmo propuesto, límites clínicos y aprobación pendiente. |
| [Memoria y alternativas API, 11-oct](proposals/20261011-normalization-memory-and-apis.md) | Herramientas locales de planificación/candidatos, investigación de servicios y reutilización entre estados; sin aprobación automática nueva. |
| [Estrategia de costo cero](ZERO_COST_PATIENT_FIRST_STRATEGY.md) | Propuesta pacientes primero: privacidad, PWA, comunidad, Android y sostenibilidad sin gasto mensual inicial. |
| [Prueba cerrada Android](ANDROID_CLOSED_TEST_RUNBOOK.md) | Firma, ficha, Data Safety, declaración de salud, pista cerrada y evidencia de los 21 días. |
| [Flujo de reclamaciones](PROVIDER_CLAIM_WORKFLOW.md) | Solicitudes de proveedores, revisión asíncrona, documentos y privacidad. |

## Qué leer según la tarea

Primera vez en el proyecto: [guía de arranque para agentes](AGENT_HANDOFF.md).
Todo en un solo lugar (levantar, variables de entorno, servicios y accesos): [operación completa](OPERACION_COMPLETA.md).

| Voy a… | Referencia inicial | Profundizar sólo si corresponde |
| --- | --- | --- |
| Cambiar colores, filtros o pantallas | [Guía UI](WORK_GUIDE.md#cambiar-admin-paciente-o-temas) | [Paciente](../apps/patient/README.md), componentes y tokens enlazados. |
| Añadir un laboratorio o sucursal | [Cobertura](WORK_GUIDE.md#ampliar-cobertura-de-puebla) | [Inventario Puebla](PUEBLA_PROVIDER_COVERAGE.md), [collectors](../collectors/README.md). |
| Implementar reclamación de un perfil | [Flujo de reclamaciones](PROVIDER_CLAIM_WORKFLOW.md) | [Seguridad](SECURITY_HARDENING_20260904.md), migraciones y pruebas locales. |
| Corregir resolución u OCR | [Resolver](WORK_GUIDE.md#modificar-resolver-catálogo-u-ocr) | [Benchmark v1](RESOLVER_BENCHMARK_V1.md), [v2](REAL_QUERY_RESEARCH_V1.md), [LOINC](LOINC_INTEGRACION.md), [corpus OCR](OCR_PUBLIC_CORPUS.md). |
| Diagnosticar login/401 | [Diagnóstico Admin](WORK_GUIDE.md#investigar-un-401-o-fallo-de-conexión-del-admin) | [Errores](ERROR_HANDLING.md), [entorno](ENVIRONMENT.md), pruebas Auth. |
| Cambiar API/esquema o desplegar | [Operación](OPERATIONS_GUIDE.md) | [Database](../database/README.md), [seguridad](SECURITY_HARDENING_20260904.md), [ADR Worker](ADR-001-WORKER-SUPABASE-REST.md), [ADR liberación](ADR-002-RELEASE-PILOT-GATES.md). |
| Decidir qué construir después | [Prioridades](CURRENT_STATE.md) | [Decisiones](DECISIONS.md), roadmap como referencia de largo plazo. |
| Mantener datos/código al día y detectar crecimiento | [Mantenimiento y discovery](CONTINUOUS_IMPROVEMENT.md) | [Cobertura Puebla](PUEBLA_PROVIDER_COVERAGE.md), corridas, alertas y CI del área. |
| Construir el landing u otra tarea independiente | [Guía de capacidad independiente](WORK_GUIDE.md#construir-una-capacidad-independiente-ejemplo-landing) | [Producto](PROJECT_GUIDE.md), identidad visual y arquitectura prevista. El backlog del core no es un bloqueo automático. |

## Autoridad y discrepancias

- Las instrucciones aplicables de la sesión y las decisiones aprobadas definen
  el alcance. Los documentos no otorgan permisos externos por sí mismos.
- Las guías vigentes describen intención y reglas; código, tipos y migraciones
  describen implementación versionada; inspeccionar el destino acredita lo desplegado.
- Una diferencia se registra y se resuelve: no aceptar un bug porque está en código
  ni afirmar que una función existe porque está prevista en arquitectura.
- Los reportes conservan fecha y entorno. Una afirmación sin evidencia suficiente
  queda como no verificada.
- Toda decisión crítica requiere la [propuesta y aprobación](DECISIONS.md#cambios-críticos-y-aprobación)
  del usuario antes de ejecutarse. Las tareas rutinarias conservan autonomía.

## Referencias y archivo

| [Auditoría productiva de cola y schedules,29-nov](PRODUCTION_BACKLOG_AUDIT_20261129.md) | Conteos consultados, cron diario omitido y preview sin escrituras; base productiva compartida. |

Estos documentos retienen detalle técnico o antecedentes. Sus fechas y secciones
propuestas deben respetarse; no sustituyen el estado actual.

| Referencia | Uso |
| --- | --- |
| [Arquitectura canónica](01_ARQUITECTURA_CANONICA.md) | Diseño transversal; mezcla implementación y destino futuro. |
| [Arquitectura DB](DB_ARCHITECTURE_V1.md), [tablas](DB_TABLE_CATALOG_V1.md), [ERD](ERD.mmd) | Modelo de referencia; contrastar esquema final. |
| [Fases](02_FASES_IMPLEMENTACION.md) | Roadmap y cortes acumulados; no backlog activo. |
| [Conversación original](00_CONVERSACION_CANONICA.md) | Origen y razones históricas, por consulta dirigida. |
| [Revisión de integración](03_REVISION_INTEGRACION.md) | Evaluación del corte documentado. |
| [Operación anterior](DEV_OPERATIONS.md) | Comandos detallados por fase; validar precondiciones actuales. |
| [Prueba interna Admin](INTERNAL_ADMIN_RELEASE.md) | Plan y evidencia de su corte; bloqueos antiguos pueden estar resueltos. |
| [Auditoría septiembre](SECURITY_AUDIT_20260901.md), [endurecimiento](SECURITY_HARDENING_20260904.md) | Hallazgos, revalidaciones y pendientes; no garantía general de seguridad. |
| [Cobertura agosto](COBERTURA_REAL_20260831.md), [evidencia proveedores](PROVIDER_CLAIMS_EVIDENCE_20260831.md) | Resultados históricos con procedencia. |
| [README anterior](PROJECT_SNAPSHOT_20260914.md) | Snapshot archivado al reorganizar esta documentación. |

## Mantenimiento

Actualizar reglas/guías cuando cambia el comportamiento y el estado cuando cambia
una capacidad comprobada. Registrar decisiones materiales con motivo y alcance;
mantener una sola referencia responsable por cada procedimiento y enlazar el resto.
No agregar contadores vivos al README ni diarios extensos al archivo de reglas.
