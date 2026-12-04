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

## Composición de perfiles (3-dic, `panel_components.py`)

Sólo donde la fuente lista los componentes; ensayo con rollback y aplicación con
auditoría `catalog.panel_composition_review` (`pruevia:panel-composition:20261203`).

| Perfil | Fuente | Componentes |
| --- | --- | ---: |
| Perfil hormonal masculino | Salud Digna, preparación «DETALLE DE PRUEBAS INCLUIDAS» | 11 |
| Química sanguínea de 3 elementos | SEMIN, título | 3 |
| Química sanguínea de 7 elementos | SEMIN, título | 7 |
| Perfil ginecológico (7 hormonas) | SEMIN, título; TEST = testosterona total por D-031 | 7 |
| Perfil hormonal masculino (PRL, FSH, LH, TEST) | SEMIN, título; D-031 | 4 |

Sin composición, por falta de declaración completa en la fuente: los demás perfiles
de Salud Digna (lupus, ENA, herpes, andrógenos, suprarrenal, neonatal, transmisión
sexual, etc.) y de Chopo; lípidos SEMIN («fracciones de colesterol» sin detalle);
química de 10 elementos (concepto compartido con otro proveedor que no declara su
lista); metanefrinas (faltan normetanefrina/metanefrina urinarias individuales).
`health.service_components` no participa hoy en búsqueda ni cobertura: es dato.
