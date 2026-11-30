# Método explícito reutilizable y cultivo aerobio de sangre

**29-oct-2026**, base productiva compartida `ymtcmfgwuzdqtsbuvzqf`.
Aplicación ordinaria D-021/D-022 a las **13:08:08UTC / 07:08 Puebla**;
lectura independiente terminada a las13:08:26UTC.

## Resultado clínico aplicado

Ocho registros Salud Digna «CULTIVO DE SANGRE AEROBIO» resueltos a
**Cultivo aerobio de sangre**, UUID `0883ae9b-95b7-5673-91a4-2cab498e46ee`.
Un concepto y un alias exclusivo de proveedor. Muestra literal sangre, con
código existente `blood`; método `Aerobic culture`, asociación primaria
`aerobic_culture` / `Cultivo aerobio`. No se añadió otro tipo de muestra.

No se infirieron fracción, anticoagulante, origen arterial/venoso, volumen,
frascos, series, edad, organismo, identificación, antibiograma o incubación.
La preparación contiene indicaciones sobre antimicrobianos: permanece como
texto del proveedor en los RAW originales; no se validó ni convirtió en
instrucciones médicas de Pruevia. No se amplió el producto a anaerobio o mixto.

La captura propia del **28-oct13:03UTC** se reutilizó por hash; no se presenta
como una captura nueva del29-oct. Los ocho RAW se reconsultaron y conservaron
título y preparación exactamente iguales a esa captura. La búsqueda acotada
de canónicos activos por hemocultivo/cultivo en sangre no encontró vecinos;
el preparador comprobó colisiones exactas de nombres, aliases y términos.
La observación posterior revisó además todos los571nombres vigentes.

La [referencia primaria Bronson](https://bronsonlab.testcatalog.org/show/BCUL-Blood-Culture)
consultada el29-oct muestra protocolos propios con alcances aerobios/anaerobios
y diferencias por edad. No se transfirieron a Salud Digna sus combinaciones,
cantidades, antibiogramas, PCR o instrucciones. La identidad aplicada procede
del título propio de SD, no de equiparar servicios entre instituciones.

## Qué mejora en el algoritmo local

El preparador, renderer y ledger admiten ahora un campo **`reviewed_method`**
con contrato explícito: `code`, `name`, `text`, `source_terms`, `evidence_note`.
Su presencia no se infiere ni se aprueba por similitud. Para utilizarlo exige
investigación previa, alias exclusivo de proveedor, título completo positivo
con guard exacto y todos los términos literales de método. No acepta títulos
negados, aliases globales o targets adicionales para esta ruta.

El renderer conserva método en `lab_service_definitions`, asociación en
`service_methods` y evidencia idéntica en auditorías de concepto/alias y decisiones.
Abortará si pierde ese método o si los conteos de evidencia no coinciden.
El ledger comprueba también método, estado, nombre, asociación primaria y
evidencia; un concepto existente sin esos hechos no se considera aplicado.

Para sangre se requiere título literal completo «de/en sangre», sin matrices
mezcladas. La validación local rechaza fracciones/vías explícitas como sangre
total, completa, arterial, venosa, capilar o de cordón que este contrato general
no conserva. Ese endurecimiento posterior no altera el SQL de la orden aplicada.
Los atributos clínicos no admitidos continúan provocando rechazo; no se omiten.

La memoria de normalización conserva este método en reglas y propuestas de
reutilización, y trata discrepancias de métodos entre reglas como ambigüedad.
Se reconstruyó **sólo esta revisión aplicada**, leyendo el ledger real:
**8/8 contextos históricos exactos reutilizables**, con método conservado en
reglas y plan. Lectura de13:10:10UTC sin cambio remoto ni de cola/STOP.
No se afirma reconstrucción completa de la memoria ni aprobación de otro
proveedor, de otra sucursal nueva o de un contexto diferente.

Archivos locales afectados:

- `database/scripts/prepare_researched_alias_review.py`.
- `database/scripts/reviewed_alias_batch.py`.
- `database/scripts/run_local_review_queue.py`.
- `database/scripts/normalization_memory.py`.

Esto permite preparar siguientes métodos literales con el flujo existente,
sin crear un renderer especial para cada producto. No cambia funciones remotas,
léxico global, equivalencias previas, permisos, esquema o flags de automatización.
La cola global sigue detenida; no se activó un cron ni un proceso de aprobación.

Las dos revisiones BAAR anteriores siguen con sus fixtures originales y
extensiones aisladas: no contienen el nuevo contrato y mantienen sus hashes.
No moverlas a la cola genérica ni interpretarlas como migradas por este cambio.

## Comprobación y corte

**40/40 consultas públicas SQL y de núcleo** con controles de condición anaerobia,
matrices, fracciones, vías, edad, cantidad, negación, repetición y requisitos
adicionales. Los **571 nombres anteriores** conservaron sus UUID resueltos.
Nombre canónico completo acreditado públicamente y con proveedor; alias propio
acreditado con proveedor. No se afirma resolución pública genérica de hemocultivo.

Reversión y recuperación lógica independientes, ledger no aplicado, cero sesiones.
Un envío definitivo; nuevo cliente confirmó ledger sensible al método, ocho
decisiones/candidatos exactos y RAW íntegros, definición/método/muestra y
auditoría esperados. Filas ajenas, identidades, tipos de muestra, ofertas,
precios, funciones, permisos, léxico global y cola/STOP conservados.
No hubo despliegue ni suites formales; es evidencia de este recorrido concreto.

| Indicador | Total verificado |
| --- | ---: |
| Conceptos activos | 572 |
| Registros favorables | 3,386 |
| Pendientes | 4,002 |
| Agrupaciones de proveedores / sedes | 230 / 316 |
| Ofertas activas / migraciones | 234 / 117 |

Inventario completo posterior a las13:10:21UTC: **736grupos /4,002pendientes**,
cuatro páginas y agregado estable antes/después. Sin memoria completa nueva.
Identificar estas órdenes no acredita oferta, precio o disponibilidad comercial.

## Evidencia y siguiente acción

Revisión `pruevia:evidence-review:20261029:03`.
Fixture `database/data/reviewed-aliases-20261029-03.json`, SHA256
`2ef09b87e3248b40482d04ecbc36711293a7850d59b3275580297abeee7ac094`.
Captura fuente SHA256
`8cc9e49d1cbd67df9b1b821869f13a31d812d477ab7203b5b8bbb4f877577bef`.

Artefactos en `collectors/artifacts/aerobic-blood-20261029/`: originales,
investigación, colisiones, SQL, controles, snapshots, recuperación,
`applied-verified.json` y `memory-observed.json`.
Inventario en `collectors/artifacts/catalog-after-aerobic-20261029/`.

Siguiente acción: elegir otro grupo cuyo método/muestra estén declarados en su
fuente y se puedan preservar. La estructura reutilizable no decide métodos
ausentes ni elimina la revisión de variantes antes de cada aplicación.
