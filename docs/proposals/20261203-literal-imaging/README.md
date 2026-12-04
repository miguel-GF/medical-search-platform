# Imagen literal y pendientes finales — 3-dic-2026 (D-033)

Aprobado por el usuario («sí, sigue con tomografía y todo lo demás»). Cierra los
pendientes del crawler que quedaban tras la guarda de radiografías.

| Paso | Contratos | Registros |
| --- | --- | ---: |
| Imagen Salud Digna (TC, RM, ultrasonido, densitometría, 83 radiografías sin protocolo, ECG, nutrición) | `contracts/contract-22…29.json` | 1,289 |
| Laboratorio/perfiles/patología e imagen de otros proveedores | `contract-30…32.json` | 280 |
| Encabezados que no son estudios (`no_match` con motivo, RPC oficial) | `no-match.json` | 14 |

**Regla:** cada concepto nuevo es el título literal del proveedor con modalidad,
contraste y lateralidad sólo si el título los declara. Reutilización de concepto
existente sólo con motivo escrito (D-031 o mismo pedido nominal). Las radiografías
creadas aquí no tienen protocolo: la guarda sólo acepta su nombre exacto.

**Evaluación previa con rollback** (`literal_probe.py`): imagen 925/925 búsquedas
existentes sin cambio, 249/251 nombres nuevos exactos (los dos de «miembros
inferiores» piden aclaración), 0 confusiones con calificadores añadidos; finales
1,176/1,176 sin cambio, 86/86 exactos, 0 confusiones. Resultados en `contracts/probe-*.json`.

Archivos: `render_literal_imaging.py` (SQL acotado sobre `reviewed_alias_batch`),
`build_contracts.py` y `build_final.py` + `final_specs.py` (contratos),
`literal_probe.py` (evaluación/aplicación) y `no_match_close.py`.
Recuperación: ocultar los conceptos del `review_id` (estado `hidden`) y rechazar
sus aliases; las decisiones quedan auditadas.
