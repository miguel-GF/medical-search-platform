# BAAR en orina, una muestra: revisión aplicada el 11-nov-2026

Salud Digna tenía el título `BAAR EN ORINA 1 MUESTRA` en ocho sedes, con
preparación para recolectar orina en recipiente estéril y hermético. Se creó una
identidad nominal y se resolvieron ocho filas. Se registró espécimen `urine`;
no se añadió método, cultivo, PCR, volumen, horario ni primera orina del día.

La transacción de observación revirtió sin cambios y pasó ocho controles: título
exacto y vecinos de dos muestras, cultivo, PCR, esputo y sangre. Se conservaron
595 nombres canónicos previos. El lote se aplicó una vez a las 20:37 Puebla; el
RAW quedó intacto y el ledger confirmó `already_applied`.

El título completo responde HTTP 200 en la API pública. La búsqueda corta `BAAR
en orina` devuelve la opción candidata y la llamada posterior con
`selected_service_id` respondió 200, confirmando selección explícita
`user_confirmed`. La variante `BAAR en orina 2 muestras` no devuelve este
concepto. No se probó Android instalado ni la interfaz visual.

En este corte intermedio quedaron 596 conceptos activos, 3,578 filas resueltas
y 3,810 pendientes. Recibos y contexto congelado:
`collectors/artifacts/catalog-review-20261112-baar-urine/`.

