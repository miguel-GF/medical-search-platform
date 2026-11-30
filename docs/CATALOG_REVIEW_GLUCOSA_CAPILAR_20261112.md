# Glucosa capilar, revisión aplicada el 11-nov-2026

El título `GLUCOSA CAPILAR` aparecía pendiente en ocho sucursales de Salud
Digna. Se creó una identidad nominal de laboratorio y se resolvieron esas ocho
filas. La fuente no presenta preparación, método ni momento de toma; el título
conserva la condición capilar sin equipararla con glucosa venosa, plasmática,
en ayunas o con carga.

El modelo vigente no tiene un código de espécimen capilar. Por eso el concepto
no afirma `blood`, `serum` ni `plasma` como muestra estructurada. Tampoco se
añadieron dispositivo, técnica, resultado, precio, disponibilidad o sede.

## Comprobaciones y resultado

El 11-nov-2026 a las 20:24, hora de Puebla, el lote se aplicó una sola vez en el
proyecto productivo enlazado. La lectura independiente confirmó un concepto y
ocho registros resueltos, con los ocho RAW conservados. El ledger quedó
`already_applied` y no se permite repetir el envío.

Antes de aplicar, siete consultas al resolver SQL en una transacción revertida
comprobaron el literal positivo, mayúsculas, y variantes de glucosa simple,
venosa, plasma, ayuno y carga. Se conservaron los 594 nombres canónicos previos.
Después de aplicar, siete consultas directas adicionales al resolver SQL
confirmaron el mismo comportamiento. `glucosa` continúa resolviendo a la
identidad genérica existente; las variantes con calificadores no seleccionan
el nuevo concepto. No se probó HTTP del Worker ni la pantalla de la app.

El corte productivo posterior quedó en **595 conceptos activos, 3,570 filas
resueltas, 3,818 pendientes, 234 ofertas y 117 migraciones**. Marcas y sedes
permanecieron en 230 y 316. No cambiaron funciones, permisos, políticas de
fuente, precios, ofertas, cola local ni `STOP`.

La investigación y el recibo de aplicación se conservan en
`collectors/artifacts/catalog-review-20261112-glucose-capillary/`.

