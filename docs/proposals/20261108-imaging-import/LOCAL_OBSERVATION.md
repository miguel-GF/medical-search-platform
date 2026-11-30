# Observación real del núcleo en PostgreSQL 17.6 — 8-nov-2026

**Resultado local, no aplicación ni equivalencia nueva en producción.**
Se cargó una exportación actual de16tablas de catálogo y las siete funciones
reales de resolución, sin sustituir sus respuestas. Cada tabla se comparó por
igualdad JSONB multiconjunto de todos sus campos. Se conservaron tipos y65defaults
del origen; se reprodujeron las dos PK originales necesarias para las FK del
esquema de protocolos. No se sustituyó UUID por bigint.

La instancia nueva sólo escuchó en127.0.0.1 y usó contraseña aleatoria temporal.
No se conectó a producción. El proceso que obtiene la exportación hace sólo
SELECT; el observador no implementa cliente remoto. No utilizó entradas de
pacientes. [Ejecutor local](observe_local_core.py).

## Datos propuestos y alcance

Se insertaron temporalmente las130identidades y sus aliases de proveedor,
relaciones anatómicas, protocolos y vistas, usando los contratos congelados que
representan910contextos de fuente. Estos datos de propuesta se cargaron
directamente para observar el núcleo; **no se ejecutó el importador ingest** ni
se crearon decisiones reales del crawler. No es una prueba de910cierres.

Se ejecutaron las definiciones propuestas del esquema y de la guarda de
radiografías en PostgreSQL17.6. No se ejecutó la cadena pública de búsqueda,
receta, OCR o selección HTTP; las tablas/precios/geografía, JWT y permisos del
origen tampoco están replicados por esta observación.

## Resultado final observado

| Observación | Casos | Resultado |
| --- | ---: | --- |
| Título literal con proveedor | 130 | 130 seleccionan exactamente el ID propuesto |
| Nombre canónico completo sin proveedor | 130 | 130 seleccionan exactamente el ID propuesto |
| Título al que se añade INR | 130 | 130 sin coincidencia |
| Título al que se añade x2 | 130 | 130 sin coincidencia |
| Nombres completos anteriores | 585 | 585 conservan su ID resuelto |
| Radiografía legacy con AP o x2 añadidos | 2 | 2 no confirman el ID legacy |

En la ejecución final son1,692invocaciones principales de resolución:585antes,
520para las órdenes propuestas,585después y2legacy. Además se observaron520
llamadas directas a la guarda para las órdenes propuestas. Los controles
negativos no acreditan todas las negaciones, cantidades, errores o protocolos.

## Regresión encontrada y corregida

El primer candidato preservaba584de585nombres: degradaba
`RAYOS X ABDOMEN UNA POSICION-1` por carecer de un protocolo nuevo. Es la identidad
con una oferta activa documentada antes. Se corrigió la guarda para conservar
**su nombre canónico literal aprobado como orden nominal**, con resultado interno
`legacy_literal`. No se declara conocida la proyección técnica ausente.

La excepción no permite añadir AP/PA, cantidad, lado u otros requisitos a un
nombre sin protocolo. Las búsquedas legacy no literales siguen necesitando
aclaración bajo esta propuesta. La selección explícita de su nombre canónico
literal permanece posible; no se afirma equivalencia de abreviaturas legacy.

La segunda ejecución completa confirmó260/260identidades propuestas correctas,
585/585anteriores preservadas y ambos requisitos añadidos legacy sin confirmar.
La corrección cambia sólo el borrador: no sustituyó una función productiva.

## Reversión y continuidad

Las dos ejecuciones terminaron en ROLLBACK, con igualdad de huellas de las16tablas
contra el estado local cargado antes de la propuesta. Después se cerró cada
servidor y se retiró su archivo de contraseña. Esto acredita reversión **local**,
no un rollback productivo. Las columnas, restricciones, RLS, índices, funciones
públicas y auditoría no reproducidos siguen siendo límites reales.

Artefactos en `collectors/artifacts/imaging-integration-20261108/`:

- `core-export/`: exportación fresca, metadatos, huellas y recibo sin escrituras.
- `local-core-v1/`: ejecución completa que detectó la regresión, conservada.
- `local-core-v2/summary.json`, `identity-audit.json`,
  `legacy-requirement-observations.json` y `shutdown.json`: resultado final,
  reversión y cierre del8-nov15:37:30–31UTC.
- `candidate-v5/`: integración regenerada con la corrección. Sus tres fuentes API
  son idénticas a las comprobadas por TypeScript en v4; recibo de procedencia y
  verificación de los14archivos actuales. No se repitió el compilador sin cambio.

Faltan la evaluación del importador completo contra todo el conjunto elegible,
las fronteras públicas/receta/OCR, permisos y recuperación antes de pedir una
activación crítica. **El último corte productivo permanece en3,898pendientes.**
