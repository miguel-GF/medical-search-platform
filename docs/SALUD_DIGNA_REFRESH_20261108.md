# Salud Digna: captura vigente y crecimiento de Puebla — 8-nov-2026

## Captura ejecutada y comparación

Sin escrituras en producción. Se ejecutó el collector existente con TLS
verificado y sus límites de red; los resultados se conservan como bloque de
evidencia nuevo, separado de los RAW productivos.

| Captura | Resultado | Evidencia en collectors/artifacts/ |
| --- | ---: | --- |
| Municipio Libre | 830 registros válidos, cero rechazados | salud-digna-refresh-20261108/salud-digna-puebla/cc73cbca-770c-4e3e-acf3-bbe1c0d61a30 |
| Otras siete sucursales del lote | 6,102 válidos, cero rechazados | salud-digna-branches-refresh-20261108/salud-digna-puebla/4e39d6cf-5f57-419e-a4f8-272b8706f5e7 |
| Azcárate, San Andrés Cholula, San Martín Texmelucan, San Pedro Cholula y Tehuacán | 3,619 válidos, cero rechazados | salud-digna-state-expansion-20261108/salud-digna-puebla/ecbd0e1e-68a1-44b6-b3dc-f8023b6db1d9 |
| Directorio oficial de todo el estado | 16 candidatos válidos | salud-digna-locations-20261108/salud-digna-puebla-locations/6331efda-8546-40d3-bfc5-4c6741b0d0e9 |

Total de las ocho sucursales: **6,932 registros**, incluidos registros de
ubicación; no son6,932estudios únicos ni ofertas publicadas. Se conservan precio,
título, preparación y demás campos originales; no se homologan canales o tarifas.
Los runs terminaron `succeeded` y `records_published=0`.

Incluyendo las otras cinco sedes, se capturaron **13ubicaciones/10,551registros**:
13identidades físicas y10,538filas de catálogo. Es el alcance de las13sedes
canónicas existentes de este proveedor en Puebla; no incluye los tres candidatos
sin ficha física ni otros proveedores del estado.14filas no tienen clave de
precio `regular`; no se completan con cero. Recibo con hashes y categorías por
sede: `salud-digna-state-expansion-20261108/full-state-capture.json`. Se verificaron
también hashes de payload y ausencia de IDs de pacientes no vacíos en esta captura.

El [comparador](../database/scripts/compare_salud_digna_capture.py) valida hashes
de cada payload y compara por identidad de registro. Su lectura pública rechaza
IDs de pacientes no vacíos. El resultado completo es
`salud-digna-refresh-20261108/comparison-all-proposed-contexts.json`.

**Los966contextos de las138órdenes de radiografía propuestas coinciden con las
capturas actuales de sus respectivas sucursales**, por URL y etiqueta,
conservando categoría, descripción y preparación exactas. Esto renueva evidencia;
no acredita permisos de uso, equivalencia clínica o disponibilidad comercial.
Las políticas productivas se conservan sin cambios.

## Novedades demostradas en Municipio Libre

Comparación con captura28-oct:828→830registros; dos altas, tres cambios y cero
bajas. Los hashes de ambas capturas quedan en el recibo. Nuevos títulos:

- **UREA EN ORINA OCASIONAL**. No equiparar con urea sanguínea ni orina de24horas.
- **PCR M. TUBERCULOSIS, DETECCION (SANGRE)**. La preparación declara sangre total
  con EDTA; no trasladar la identidad existente de PCR en orina ni serología.

Cambios:

- ANCA ahora explicita **C-ANCA y P-ANCA** en el nombre. No reescribir el canónico
  anterior ni aprobar una composición sólo por similitud. La nueva ficha debe
  evaluarse conservando ambos componentes.
- Preparación de anticuerpos anti-SSA(RO) y anti-SSB(LA) modificada por el proveedor.
  Texto antes/después conservado en `changed-public-clinical-contexts.json`.
  Esta documentación no valida ni emite instrucciones médicas de preparación.

El reporte de tres cambios es de Municipio Libre. No representa una comparación
histórica completa de las otras siete sucursales ni demuestra ausencia de otros
cambios en ellas. No se actualizaron ofertas ni indicaciones públicas desde este
bloque; requiere reconciliación antes de ingerir.

## Directorio estatal: 16 entradas, 13 sedes canónicas actuales

Lectura remota de identidades, sin modificación: las13sedes de Salud Digna
registradas coinciden con13IDs del directorio oficial. Otros tres IDs son
candidatos sin dirección o coordenadas en esa fuente:

| ID oficial | Nombre del directorio | Estado de investigación |
| --- | --- | --- |
| 299 | CENTRO ANALITICO LABORATORIO PUEBLA | No atribuir atención al público ni estudios por el nombre |
| 293 | PET-CT PUEBLA | Falta ficha física; no inferir catálogo o disponibilidad |
| 414 | PUEBLA REFORMA | Falta ficha física; no inventar URL, dirección o coordenadas |

`salud-digna-locations-20261108/directory-reconciliation.json` conserva IDs,
fuente y motivo de retención. No se añadieron duplicados ni se aumentó el conteo
de316sedes por estas entradas incompletas. El sitemap oficial y el HTML del
localizador se guardaron en `public-pages-v2`: no aportan esas tres fichas.
Una búsqueda sin resultados no prueba cierre o inexistencia.

La apertura del navegador de investigación falló; el cliente existente recuperó
los recursos mediante el almacén de confianza del sistema, sin desactivar TLS.
El intento anterior con trust default de httpx falló por CA local y se conserva
como intento fallido; no se repitió con verificación deshabilitada.

## Comparación de los precios productivos actuales

El comparador existente `compare_current_source_prices.py` leyó234ofertas y691
filas de ámbito/precio, sin escribir. Las tres capturas nuevas permiten comparar
15filas por identidad exacta y sucursal:14importes iguales y uno diferente.
Las otras676filas quedan `unmatched_source`: este resultado no demuestra que su
precio esté mal ni que falte oferta; no se capturaron aquí todas sus fuentes.

La diferencia corresponde a **Mastografía, Municipio Libre**, SKU888477:
registro productivo285MXN frente a250MXN observados ahora en la fuente. La
observación que sostiene el precio productivo es de28-ago. Se conserva el recibo
en `salud-digna-current-prices-20261108/comparison.json`. Coincidencia o cambio de
importe no acreditan canal, condiciones o vigencia comercial. No se cambió el
precio, no se convirtieron tarifas en membresía y no se aprobó política de uso.
La puerta `review_required` documentada en ADR-004 sigue vigente; una captura
exitosa no reemplaza el permiso de uso/publicación exigido por esa política.

## Siguiente acción

Conservar este bloque para ingestión y revisión independiente; priorizar las
dos altas y el cambio de composición ANCA. No sustituir ni eliminar el último
dato productivo válido. La [publicación de138órdenes](proposals/20261108-imaging-import/RELEASE_REVIEW.md)
mantiene su aprobación clínica pendiente; la evidencia nueva no la activa.
