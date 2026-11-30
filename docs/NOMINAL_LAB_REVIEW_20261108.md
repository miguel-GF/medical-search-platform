# Revisión nominal de laboratorio, 8-nov-2026

Se incorporaron nueve órdenes de laboratorio respaldadas por títulos y contexto
vigentes de Salud Digna: cortisol en saliva; factores II, V, VII, IX, X, XI y
XII; y fibrinógeno. La escritura única se verificó el 8-nov a las 17:00 UTC:
nueve conceptos y 72 filas resueltas. No se crearon ofertas ni precios y no se
cambiaron funciones, permisos, fuentes o la cola de revisión.

La decisión conserva lo que la fuente no especifica. No añade horario, series,
actividad, antígeno, método, genética ni matriz de muestra por inferencia. Cada
factor conserva su número y queda separado de actividad, antígeno, inhibidor,
mutación o factor distinto. Nicotina en suero, GAD sin isoforma y paneles siguen
retenidos cuando la composición disponible no permite decidir con seguridad.

## Comprobación

Antes de aplicar, se observaron 161 consultas positivas y negativas sobre la
función pública SQL de búsqueda, junto con controles de los 585 conceptos
anteriores. Los controles comprobaron numerales, muestras, métodos, actividad,
antígeno, inhibidores, mutaciones, horarios, cantidades y series. Tras la
escritura se verificaron los conteos, las 72 filas y los datos protegidos. La
respuesta del ledger fue `already_applied`, con un solo intento. No se afirma
una prueba HTTP del Worker ni de la interfaz.

La revisión se preparó con capturas actuales de ocho sucursales de Salud Digna y
fuentes primarias de Mayo Clinic Laboratories y Labcorp. Las fichas externas
ayudaron a identificar diferencias entre ensayos; sus métodos o requisitos no
se trasladaron a la oferta de Salud Digna. El informe de evidencia detallado y
los recibos se conservan en `collectors/artifacts/nominal-lab-review-20261108/`.

## Estado fresco del catálogo

El 11-nov-2026 a las 20:11, hora de Puebla, una exportación de sólo lectura del
proyecto enlazado confirmó 594 conceptos activos y 3,826 filas pendientes en
714 grupos. La línea base lógica permaneció igual durante las 16 páginas; la
cola local y `STOP` no cambiaron. El inventario no aprueba equivalencias ni
modifica datos. El paquete de 138 órdenes de imagen continúa preparado y sin
publicar, sujeto a la aprobación específica D-006 indicada en su revisión.

## Archivos de evidencia

- `collectors/artifacts/nominal-lab-review-20261108/REPORT.md`
- `collectors/artifacts/nominal-lab-review-20261108/applied-verified.json`
- `collectors/artifacts/catalog-resume-20261111/verified.json`

