# Publicación propuesta de 138 radiografías — 8 de noviembre de 2026

## Addendum de línea base — 11 de noviembre de 2026, 20:43 Puebla

La base productiva enlazada ahora tiene **597 conceptos activos y 3,802 filas
pendientes**. Esta lectura posterior incorpora tres revisiones rutinarias de
laboratorio (24 filas) que no existían cuando se preparó este paquete. Los
contadores originales de 585/3,898 y la proyección 723/2,932 que aparecen abajo
son históricos, no el estado vigente. Si el lote original de 138/966 se mantiene
sin cambios y todas sus guardas pasan, la proyección aritmética sería 735
conceptos y 2,836 pendientes; aún no es una aplicación ni una validación nueva.

El paquete SQL/API no se rebasó con esta lectura. La aprobación específica D-006
sigue pendiente y no se ejecutó ninguna parte del paquete. Antes de pedir o usar
aprobación se debe volver a exportar el estado, recotejar los 966 registros y
regenerar la revisión con las huellas actuales.

## Estado y resultado para la persona usuaria

**Preparado y observado localmente; no publicado.** La petición de actualizar
producción se recibió en esta sesión. Conforme a AGENTS.md y D-006, la activación
de nuevas reglas clínicas requiere presentar primero este alcance concreto y
recibir su aprobación. No se solicita repetir permisos rutinarios de publicación.

La propuesta incorpora 138 nombres completos de radiografías publicados por
Salud Digna. Una búsqueda literal podrá identificar ese estudio sin la ambigüedad
provocada por su ausencia del catálogo. Son 966 registros repetidos por fuente,
no 966 estudios distintos. El catálogo pasaría de 585 a 723 conceptos activos y
los pendientes de 3,898 a 2,932, si el estado permanece igual y la aplicación pasa
todas las verificaciones. **No crea precios, ofertas ni disponibilidad confirmada
por sucursal.** No promete eliminar las ambigüedades clínicas reales.

## Cambio concreto y motivo

Para conservar región, proyecciones y posición se necesitan dos tablas de
protocolos, sus guardas, seis sustituciones de funciones de búsqueda/receta y
tres diffs de API. El núcleo v6 se conserva. La elección manual y la receta/OCR
deben comprobar la consulta original antes de confirmar una opción. Cargar sólo
los nombres dejaría esas rutas sin protección suficiente y no es la opción
recomendada. Se conservan títulos completos, evidencia y valores desconocidos.

Paquete congelado, sólo local:
`collectors/artifacts/imaging-integration-20261108/release-v2/`.
Contiene manifiesto con hashes, SQL de evaluación terminado en ROLLBACK y SQL de
recuperación también sin COMMIT. Los tres diffs están en `candidate-v5/`.
Los contratos son `imaging-import-20261108/expanded-source-orders-v4/`.
El primer borrador `release-v1` se retiró: usaba un estado de catálogo inexistente
en su recuperación; v2 usa el estado real `hidden`. Ninguno fue enviado.

## Evidencia terminada

Actualización16:37UTC: [fronteras observadas localmente](BOUNDARY_OBSERVATION.md):
690elecciones,552recetas diagnósticas, tres rechazos SQL de evidencia cambiada,
dos triggers de inmutabilidad y suspensión de138identidades conservando966
decisiones. Restauración de funciones/Worker y cadena pública siguen pendientes.
Se conservaron los mismos hashes de candidato y contratos sometidos a aprobación.
La [captura vigente de fuentes](../../SALUD_DIGNA_REFRESH_20261108.md) confirmó
966/966contextos del lote por sus sucursales, sin alterar contratos. Las dos
altas de laboratorio, el cambio ANCA y la diferencia de precio descubiertos no
se incorporan a esta aprobación clínica ni se publican por este paquete.

- `local-import-v2`: importador real ejecutado sobre una copia local de 28 tablas,
  con tipos, defaults, índices, triggers y restricciones disponibles del origen.
  Se crearon las 966 decisiones esperadas en seis bloques; las filas anteriores,
  fuentes y ofertas se conservaron. 414 consultas del buscador comprobaron los
  títulos y el rechazo de INR/x2 añadidos. ROLLBACK restauró las 28 huellas.
- `local-core-v3`: 276 búsquedas positivas seleccionan su ID exacto; 276 negativas
  no se resuelven. Los 585 nombres anteriores conservan su ID antes y después.
  Dos variantes legacy con requisitos añadidos tampoco se confirman. Auditoría
  independiente guardada en `identity-audit.json`.
- Servidores locales detenidos y contraseñas temporales retiradas.
- TypeScript de los fuentes candidatos compila; no acredita publicación real.
- Lectura productiva posterior: 585 conceptos, 3,490 favorables, 3,898 pendientes,
  230 agrupaciones, 316 sedes, 234 ofertas activas y 117 migraciones.

Los observadores no reproducen JWT/permisos productivos, llamadas HTTP, geografía,
precios ni toda la cadena pública de RPC. No se exportaron cuentas reales,
historial privado de auditoría ni datos de pacientes. Hay un actor diagnóstico
local. Las FK hacia padres de captura no exportados se registran como excluidas.
El primer intento local de carga no encontró la clase de índices trigram;
se corrigió el search_path local antes de la ejecución completa v2.

## Impacto, riesgos y alternativa

El alcance es la búsqueda pública y la resolución de recetas de estas órdenes.
No hay un servicio nuevo, costo nuevo, cambio de privacidad o apertura de cuentas.
El principal riesgo es una regresión de búsqueda o una guarda demasiado estricta;
sinónimos, errores de escritura y protocolos fuera del vocabulario aún pueden
necesitar aclaración. Las 82 imágenes antiguas sin modalidad y sus 92 ofertas no
se reclasifican automáticamente. La radiografía legacy con una oferta conserva
su nombre canónico literal. No se eliminan canónicos ni ofertas.

La alternativa es conservar el comportamiento productivo y este lote pendiente
mientras se amplía la evaluación. No mejora la cobertura identificada todavía.

## Ejecución que se somete a aprobación

1. Revalidar proyecto, estado, hashes de funciones/ACL, API desplegada y contratos;
   fijar respaldo de funciones, versión de Worker y conteos. Preparar el runner
   de intento único y la nueva migración desde este diff, sin ampliar su alcance.
2. Evaluar el candidato y los imports con reversión en la base original;
   comprobar la cadena pública de búsqueda, receta/OCR y elección, requisitos
   incompatibles, nombres anteriores, permisos y recuperación. Una prueba local
   o un código de salida no sustituyen esas comprobaciones.
3. **Sólo si pasa**, publicar la migración aditiva y la API coordinada, habilitar
   `RADIOGRAPHY_PROTOCOL_GUARD_ENABLED` antes de exponer las identidades nuevas e
   importar los seis bloques con las guardas activas. No repetir envíos de estado
   desconocido. Abortar si cambian las bases o aparece una oferta inesperada.
4. Leer el resultado de forma independiente y comprobar 138 identidades,
   966 decisiones con sus contratos, conteos previstos y conservación de ofertas.
   Documentar IDs de despliegue, migración, recibos y límites reales observados.

## Recuperación y sus límites

Antes de confirmar cambios, cualquier fallo aborta la transacción. Para una
incidencia posterior se suspenden las identidades nuevas (`hidden`) y sus aliases,
se restauran las seis funciones anteriores y el Worker fijado, conservando toda
la evidencia. Apagar sólo el flag no revierte el SQL. El paquete contiene ese
diff de recuperación; su ejecución completa aún debe observarse durante la
evaluación autorizada. No se borra historia ni se promete devolver el contador
de pendientes al valor anterior: las decisiones quedan conservadas y suspendidas.
Si ya hubiera ofertas nuevas, la recuperación aborta para revisar su impacto.

## Decisión concreta pendiente

Autorizar **la evaluación controlada en la base productiva y, únicamente si pasa,
la publicación coordinada de este lote de 138 estudios/966 registros y estas
guardas**, con la recuperación descrita. Esta autorización no cubrirá ampliar
equivalencias a otros protocolos, borrar datos, modificar precios o añadir costos.
