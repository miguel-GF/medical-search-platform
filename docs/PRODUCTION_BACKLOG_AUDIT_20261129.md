# Auditoría de cola y ejecución productiva — 29-nov-2026

## Alcance

Lecturas de sólo consulta al proyecto Supabase `ymtcmfgwuzdqtsbuvzqf`, que la
configuración del repositorio identifica como `pruevia-dev` y que aquí también
se usa como base productiva. No se aplicaron cambios, migraciones ni decisiones
clínicas. El preview del procesador se ejecutó con `p_apply=false`.

## Estado leído en producción

- 601 conceptos activos y 234 ofertas activas.
- 3,780 normalizaciones pendientes: 3,778 sin coincidencia y 2 ambiguas; 946
  cierres históricos sin coincidencia.
- 32 fuentes activas y 46 corridas registradas; 13 corridas fallidas o en
  cuarentena. La corrida más reciente registrada era del 9-oct-2026.
- Sin alertas, alertas críticas ni incidencias de calidad abiertas en la lectura.
- La cola de crawler contiene 3,770 filas en 707 grupos. Todos los grupos están
  en `no_match` y todas las fuentes consultadas tienen política
  `review_required`: Salud Digna 570, Semin 72, Chopo 43, Family Labs 11,
  Laboratorios Xonaca 5, Verkenlab 3, Lafer 2 y RIEX 1.
- El preview exacto y seguro reportó 0 elegibles de 3,770 filas; no procesó ni
  materializó registros. La política SQL requiere fuente aprobada, por lo que
  no se cambiaron fuentes ni se intentó forzar coincidencias.
- La consulta de grupos ambiguos no mostró grupos. El tablero sí muestra dos
  normalizaciones ambiguas en agregado; no se verificó aquí su tipo de entrada,
  procedencia o candidato, así que no se cuentan como casos resueltos.

Estos números son un corte de lectura y pueden cambiar después de la fecha del
reporte. Una sugerencia del buscador, similitud textual o captura nueva no basta
para aprobar una equivalencia clínica.

## ¿Se ejecutan los Workers cada lunes?

No se encontró una programación semanal de lunes:

- El workflow de GitHub Actions para SEMIN tiene cron diario `17 14 * * *`, pero
  depende de que `PRUEVIA_COLLECTOR_SCHEDULE_ENABLED` esté en `true`. Las cinco
  corridas programadas más recientes (25–29-nov) terminaron como `skipped`.
- La configuración versionada de la API declara un disparador de normalización
  cada hora y una colecta DENUE mensual. Sus flags están en `false`.
- No se pudo comprobar desde Cloudflare cuál es el cron actualmente desplegado:
  no había sesión/token de lectura disponible. El archivo local por sí solo no
  prueba que esa configuración esté publicada.
- La última corrida que aparecía en la base leída fue del 9-oct; por tanto no hay
  evidencia de una colecta semanal ejecutándose en producción.

## Servicios públicos consultados

El portal de proveedores, la PWA paciente y la comprobación de salud de la API
respondieron HTTP 200. El endpoint público de ingreso de proveedores también
respondió 200, pero informó `enabled=false`, `documents_enabled=false` y
`mail_ready=false`.

## Siguiente trabajo seguro

Investigar los términos y permisos de uso de cada fuente; registrar evidencia y
decisión separadas por fuente. Después, volver a generar el preview y procesar
sólo filas exactas de fuentes cuya política haya sido aprobada. Mantener las
ambigüedades y los no-match sin evidencia suficiente para revisión.

## Revisión de condiciones públicas de uso

Consulta de páginas oficiales el 29-nov-2026; esto es un inventario de evidencia,
no una conclusión jurídica ni una licencia:

- [Salud Digna: página de laboratorio](https://www.salud-digna.org/laboratorio)
  explica sus servicios al público, pero la página revisada no concede permiso
  para reutilizar o redistribuir su catálogo. Los términos de los portales
  [Empresas](https://empresas.salud-digna.org/terminos-condiciones) y
  [Médicos Aliados](https://medicos.salud-digna.org/medicos/TerminosCondiciones)
  contienen restricciones expresas sobre el contenido de esos portales; su
  alcance no se extrapola automáticamente al sitio público de pacientes.
- [Chopo: términos del sitio](https://www.chopo.com.mx/terminosycondiciones)
  indica que las fichas son informativas y que los estudios pueden no ofrecerse
  en todas las sucursales. Esa advertencia ayuda a separar catálogo y oferta,
  pero no es autorización explícita de reutilización. Los términos del programa
  no se aplican automáticamente a la página pública del catálogo.
- No se localizó una política oficial de SEMIN que conceda permiso para
  reutilizar el catálogo. Los resultados no oficiales no se tomaron como base.

Conclusión operativa: mantener estas fuentes en `review_required`. Una página
pública prueba lo que el proveedor comunica, no por sí sola el permiso para
copiar o publicar sus datos. Siguiente opción: obtener permiso escrito por
fuente o identificar fuentes con licencia explícita; en paralelo, continuar la
revisión clínica sin publicar filas sujetas a esa barrera.

## Segundo corte de coincidencias

Después del mensaje del operador del 29-nov para avanzar aunque falten esos
permisos, se volvió a ejecutar el preview general de coincidencia exacta. Aun
sin filtrar por política de fuente dio **0 elegibles de 3,780**; el preview de
crawler también dio 0. Por lo tanto, cambiar sólo la política de fuente no
liberaría filas.

Se compararon los 707 grupos de crawler contra 1,425 nombres y aliases activos
con una métrica léxica local para ordenar investigación. No aprueba equivalencias.
Sólo cuatro grupos quedaron con similitud alta y candidato principal separado;
los cuatro se retuvieron por diferencias clínicas explícitas:

| Texto observado | Candidato léxico | Motivo para no asignarlo |
| --- | --- | --- |
| Ultrasonido renal y de vías urinarias | Ultrasonido vías urinarias | El texto añade renal; alcance anatómico puede ser distinto. |
| Panorámica de columna total AP | Panorámica de columna AP | “Total” cambia la extensión anatómica. |
| 17 alfa hidroxiprogesterona neonatal | 17 alfa-hidroxiprogesterona | “Neonatal” puede identificar población, muestra o protocolo distinto. |
| Transaminasa glutámico oxalacética (SEMIN) | Aspartato aminotransferasa (AST/TGO) | La observación de SEMIN contiene una incongruencia de muestra orina; hace falta aclararla antes de mapear. |

El resto no produjo un candidato léxico suficientemente aislado con ese umbral.
No se crearon aliases ni decisiones; esto reduce el riesgo de falsos positivos,
pero confirma que la cola requiere fichas canónicas nuevas o investigación
específica, además del permiso de uso de fuente. La métrica léxica fue una
herramienta de priorización y no una evaluación clínica.
