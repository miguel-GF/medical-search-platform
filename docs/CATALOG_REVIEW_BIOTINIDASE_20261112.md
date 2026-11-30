# Biotinidasa: revisión y resolución aplicada, 12-nov-2026

La captura de Salud Digna Puebla tenía ocho filas con el título exacto
`BIOTINIDASA`, sin muestra ni método. Se incorporó una identidad canónica
`Biotinidasa` sin código de muestra. La búsqueda conserva el nombre del estudio,
pero no infiere suero, plasma, sangre seca, actividad, técnica o preparación.

Las fichas de otros laboratorios confirman que el mismo nombre puede venir con
matrices y detalles propios del laboratorio. Mayo publica una prueba sérica con
método colorimétrico y MLabs describe plasma y manejo preanalítico distintos.
Ninguno de esos atributos se trasladó a Salud Digna. [Mayo](https://www.mayocliniclabs.com/test-catalog/overview/88205),
[MLabs](https://mlabs.umich.edu/tests/biotinidase).

## Aplicación y verificación

- Revisión `pruevia:evidence-review:20261112:06`; fixture SHA-256
  `73a75fe0e23a58b065089e639282dac1e45e023f97b064e42f297ccac170441c`.
- El preparador comparó la captura actual con ocho filas exactas del mismo
  proveedor y el ledger previo quedó `not_applied`.
- El ejecutor realizó el SQL de reversión, comprobó que no persistiera y aplicó
  una sola transacción acotada. El recibo del ensayo fue 1 concepto, 1 alias,
  8 resoluciones y 0 ofertas; el recibo aplicado coincide y el ledger quedó
  `applied_verified`.
- Búsqueda pública real de `biotinidasa`: HTTP 200, una opción resuelta con
  coincidencia exacta y cero ofertas asociadas. La identidad ya es buscable;
  esto no acredita precio o disponibilidad.
- Línea base productiva al cierre: **598 conceptos activos, 3,594 filas crawler
  resueltas, 3,794 pendientes, 946 no-match terminales, 234 ofertas, 230 marcas,
  316 sedes y 117 migraciones**. Frente al corte anterior, este lote añadió
  1 concepto y resolvió 8 filas. No cambió ofertas, precios, migraciones,
  funciones, permisos ni fuentes.

El marcador local de pausa decía no reanudar sin nueva instrucción. La instrucción
actual del usuario (“continua”) fue la nueva indicación; se conservó el texto del
marcador como `STOP-cleared-20261112.txt` y se ejecutó sólo esta revisión aislada.
No se inició un worker continuo ni se procesó la cola histórica completa.

Artefactos auditables: `collectors/artifacts/catalog-review-20261112-biotinidase/`
y el recibo del ejecutor en `collectors/artifacts/local-review-queue/pruevia-evidence-review-20261112-06/`.

## Pendientes relacionados

La búsqueda por muestra `orina`/`sangre` aún devuelve cero sugerencias, según
la [observación del Worker](CATALOG_SEARCH_PUBLIC_PROBES_20261112.md). La prueba
de glutatión total en sangre completa quedó retenida: el importador no permite
reducir “sangre completa” al espécimen genérico `blood`. El paquete radiológico
D-006 sigue preparado localmente y no se activó.
