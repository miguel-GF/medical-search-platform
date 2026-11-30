# Inventario completo para priorizar el algoritmo — 8-nov-2026

## Evidencia local recuperada

Se cruzaron los723grupos/3,898registros del corte29-oct13:59UTC con los
contextos completos exportados28-oct. Todos los conteos por proveedor y etiqueta
coinciden y todos los identificadores representativos están presentes. Cada
grupo tiene un único contexto clínico en esa exportación. Esto evita volver a
investigar cada sucursal, pero no demuestra equivalencia entre estudios ni que
la información sea suficiente. Tampoco es una lectura actual de producción.

La clasificación inicial por palabras ocultaba una concentración relevante:
la categoría literal de origen `RAYOS X` reúne1,546registros. Muchos títulos
empiezan por la anatomía —por ejemplo, `CODO AP`— y no contienen «radiografía».
`LABORATORIO` reúne1,495; `TOMOGRAFIA`,268; `RESONANCIA MAGNETICA`,240;
`ULTRASONIDO`,167. El detalle completo conserva las demás categorías.

## Consecuencia para el siguiente trabajo

La mayor oportunidad demostrada exige revisar en conjunto las representaciones
de imagen: anatomía, proyecciones, posición y condición comparativa. Una familia
de títulos no autoriza elegir el mismo protocolo. No basta con ampliar aliases
de laboratorio para cerrar este inventario. Las propuestas anteriores de imagen
deben contrastarse con el motor vigente; no se activaron por este análisis.

## Artefactos y límites

`collectors/artifacts/catalog-full-audit-20261108/` conserva el cruce completo,
recibo de conservación, hashes, prioridad por volumen y categorías literales.
`complete-historical-contexts.json`, `historical-context-receipt.json` y
`source-category-routing.json` no crean decisiones ni ofertas. No se renovó la
vigencia de una memoria vencida ni se pasó su salida antigua por aprobación.
No se ejecutaron suites de pruebas. La actualización remota fue interrumpida
por `INACTIVE`; la reactivación autorizada se registra por separado en D-030.

## Actualización remota completada

Después de reactivar la base se exportaron los3,898pendientes/723grupos y
1,393términos actuales. Corte completo14:28:59UTC con baseline idéntico antes y
después. La reconstrucción de memoria completa falló antes con HTTP544 durante
un ledger; no se presenta como terminada ni se usaron memorias vencidas.

Una segunda exportación directa terminó14:30:34UTC: dieciséis páginas por UUID,
conteos e identidades completos, baseline lógico, cola y STOP conservados. El
nuevo [exportador](../database/scripts/export_pending_catalog.py) permite leer
evidencia sin depender de la memoria ni de las consultas administrativas de
candidatos. Ambas observaciones son lecturas operativas, no suites de pruebas.

El cruce de todos los grupos con todos los términos actuales encuentra **cero
coincidencias literales normalizadas** con ámbito global o del mismo proveedor.
No demuestra que no exista ningún concepto equivalente; demuestra que repetir
el mecanismo de reutilización exacta no puede cerrar estos grupos por su etiqueta
actual. Fuzzy sólo puede proponer una equivalencia para investigación.

El [descriptor local de imagen](../database/scripts/describe_pending_imaging.py)
prepara **422grupos/2,263registros** de categorías de imagen. Conserva originales,
contextos y spans de palabras de proyección, posición, costado, contraste,
comparación, maniobra y cantidad. No transforma «lateral» en lado anatómico ni
el número de proyecciones mencionadas en cantidad de exposiciones. El resto del
texto queda sin interpretar; no se declara anatomía o protocolo completos.

La lectura del esquema a las14:32UTC confirma dos sitios anatómicos genéricos,
modalidad/lateralidad/contraste en `health.services` y ninguna tabla de protocolo,
proyección o imagen. El importador vigente crea únicamente `lab_test`. Por ello
una parte mayoritaria del backlog requiere soporte real de representación e
importación de imagen, además de investigar equivalencias; no basta con seguir
ejecutando el algoritmo actual. Las propuestas clínicas permanecen sin activar.

Fuentes primarias consultadas8-nov: el [modelo LOINC/RSNA](https://loinc.org/kb/radiology/loinc-rsna-radiology-playbook-user-guide)
separa modalidad, localización/lateralidad, vistas, maniobra y sustancia/vía;
la [referencia ACR](https://acrsupport.acr.org/support/solutions/articles/11000134445-dir-dr-anatomical-views)
documenta vistas anatómicas y protocolos de adquisición. Son apoyo para el
contrato, no evidencia de que una sucursal realice un estudio ni una aprobación
de todos los títulos de proveedor. No se asignaron códigos LOINC por similitud.

Artefactos remotos y derivados: `catalog-full-refresh-20261108/`, especialmente
`inventory-only/observation.json`, `direct-context-export/verified.json`,
`exact-term-preflight.json`, `imaging-descriptors.json` y
`imaging-representation-current.json`. **Cero cierres nuevos en esta tarea.**
Siguiente acción: preparar el importador de imagen y el contrato completo para
conservar estos atributos; contrastar la integración con el motor vigente antes
de solicitar la activación crítica conforme D-006.
