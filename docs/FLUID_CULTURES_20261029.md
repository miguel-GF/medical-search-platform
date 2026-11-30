# Cinco cultivos de líquidos: cuarenta registros identificados

**29-oct-2026**, base productiva compartida `ymtcmfgwuzdqtsbuvzqf`.
Aplicación ordinaria D-021/D-022 a las **13:39:27UTC / 07:39 Puebla**;
verificación independiente terminada a las13:39:47UTC.

## Qué se incorporó

Cinco conceptos, cinco aliases exclusivos de Salud Digna y cinco referencias
de muestra explícitas. Cada producto conserva ocho contextos originales:

| Identidad de orden | Código de muestra | Filas |
| --- | --- | ---: |
| Cultivo de líquido ascítico | `ascitic_fluid` | 8 |
| Cultivo de líquido pericárdico | `pericardial_fluid` | 8 |
| Cultivo de líquido pleural | `pleural_fluid` | 8 |
| Cultivo de líquido sinovial | `synovial_fluid` | 8 |
| Cultivo de líquido cefalorraquídeo (P. lumbar) | `cerebrospinal_fluid` | 8 |

Método literal `Culture` / `Cultivo`, código `culture_unspecified`, asociado
por separado a cada identidad. Las matrices tienen nombre español, código e
identidad propios; no se registraron como otro líquido o muestra desconocida.
El calificador **P.LUMBAR** del producto cefalorraquídeo se conservó literalmente
en nombre, componente, guard y evidencia. No se afirma que el proveedor realiza
la punción, la incluye en el precio o acepta cualquier otra vía de recolección.

Atmósfera aerobia/anaerobia/mixta, organismos, Gram, identificación, antibiograma,
volumen, cantidad, lateralidad, anatomía adicional e incubación no se completan.
`time_aspect`, propiedad, escala y LOINC permanecen sin inferir. Son identidades
de orden con muestra/método explícitos; no protocolos analíticos completos.

## Investigación primaria

Se reconsultaron los40RAW, todos aún pendientes antes del lote. Cada título y
preparación coincidió exactamente con la captura propia del28-oct13:03UTC,
incluidos espacios finales de tres títulos. No se presenta como nueva captura
del29-oct. La búsqueda acotada de nombres de cultivos de líquidos no encontró
vecinos; el preparador comprobó colisiones exactas y contextos habilitados por
los nuevos nombres. La observación posterior cubrió además los574nombres activos.

Se consultaron el29-oct la [guía de cultivos de UW Medicine](https://testguide.labmed.uw.edu/view/FLDBC?tabs=no),
que distingue materiales y alcances propios, y la referencia de
[recolección de LCR de MedlinePlus](https://medlineplus.gov/spanish/ency/article/003428.htm),
que describe distintas vías de obtención. No se trasladaron sus protocolos,
Gram, frascos, volúmenes, tiempos o procedimientos al producto SD; tampoco se
homologó líquido ascítico con cualquier peritoneal o de diálisis/lavado.

Las preparaciones originales incluyen indicaciones farmacológicas; se preservan
como texto del proveedor, sin validarlas ni convertirlas en instrucciones médicas
de Pruevia. No prueban toma por sucursal, horario o disponibilidad comercial.

## Soporte reutilizable de datos

El preparador/renderer/ledger local admite el campo explícito
`specimen_references` para estos cinco códigos de líquido. No infiere referencias
desde consultas públicas ni añade frases al léxico global.

- Lista acotada; código/nombre/normalización/UUID estables y fuente obligatoria.
- Cada referencia exige un concepto nuevo y sus títulos literales propios,
  positivos, completos y exclusivos de proveedor. No se crean referencias huérfanas.
- La matriz debe aparecer en el título; no admite mezclas ni otro material
  como sustituto. Esta ruta está limitada a las formas de cultivo observadas.
- La creación aborta si código o UUID ya existen: no sobrescribe una referencia
  previa o la reutiliza silenciosamente con otra definición.
- Referencia y procedencia quedan en auditoría de concepto, metadata de alias
  y decisiones; el ledger comprueba filas, estado y evidencia esperados.
- Las referencias existentes se conservan íntegramente. El total de tipos de
  muestra pasó de10a15; no hubo cambio de esquema o migración.

La memoria conserva método y referencia específica en reglas y propuestas.
Se reconstruyó sólo esta revisión aplicada a las13:42:50UTC: **40/40contextos
históricos exactos reutilizables**, cinco reglas, con código de muestra y
referencia coherentes en cada propuesta. No es una reconstrucción completa del
backlog ni aprobación de otro proveedor o contexto diferente.

Se añadió también una guarda local posterior: la forma de fuente LCR aquí
soportada debe conservar su calificador lumbar en el nombre canónico. No cambió
el SQL aplicado ni los datos existentes; evita preparaciones futuras que lo omitan.
Archivos locales: preparador, renderer, ledger y memoria de normalización.

## Verificación

**226/226 consultas** observadas con reversión: identidades completas, matrices
mezcladas, otros fluidos, rutas/qualificadores LCR, atmósfera, métodos, organismos,
cantidad, tiempo, negación, lateralidad y especificidades no declaradas.
Los **574nombres anteriores** conservaron sus UUID resueltos. Nombres completos
acreditados en consulta pública SQL y núcleo con proveedor; aliases propios
acreditados con proveedor. No se afirma cobertura universal de abreviaturas.

Recuperación independiente: referencias nuevas sin persistencia, datos,
funciones, permisos y léxico iguales; ledger no aplicado y cero sesiones.
Un envío definitivo; otro cliente confirmó40decisiones/candidatos exactos,
RAW íntegros, cinco definiciones/métodos/asociaciones y referencias, con evidencia
estructurada. Diez revisiones,40reprocesos y un lote en auditoría.
Filas ajenas, identidades, tipos de muestra anteriores, ofertas, precios,
funciones, permisos, léxico y cola/STOP conservados. Sin despliegue o suites formales.

La preparación inicial encontró un error local: una variable de referencia
sobrescribía el parámetro del proyecto al leer el ledger, generando una ruta
Management HTTP404. Se corrigió y se conservó el recibo del fallo; era una lectura,
antes de cualquier observación/escritura. No se repitió una aplicación incierta.

## Corte y evidencia

| Indicador | Total verificado |
| --- | ---: |
| Conceptos activos | 579 |
| Registros favorables | 3,442 |
| Pendientes | 3,946 |
| Agrupaciones de proveedores / sedes | 230 / 316 |
| Ofertas activas / migraciones | 234 / 117 |

Inventario completo posterior de13:42:35UTC: **729grupos /3,946pendientes**,
cuatro páginas, suma de ocurrencias completa y agregado estable antes/después.
No se reconstruyó la memoria completa. No se crearon ofertas: estas identidades
no acreditan disponibilidad, precio o capacidad comercial.

Revisión `pruevia:evidence-review:20261029:05`, fixture
`database/data/reviewed-aliases-20261029-05.json`, SHA256
`c08f65b62e8966a1a0b2f67423b79f07eb52499bcb1ffb39965237a553f305de`.
Captura propia fijada SHA256
`8cc9e49d1cbd67df9b1b821869f13a31d812d477ab7203b5b8bbb4f877577bef`.

Artefactos: `collectors/artifacts/fluid-cultures-20261029/`, con fuentes/RAW,
preparación, fallo de lectura conservado,226controles, snapshots, recuperación,
intento único, `applied-verified.json` y `memory-observed.json`. Inventario en
`collectors/artifacts/catalog-after-fluid-cultures-20261029/`.

Siguiente acción: investigar otros grupos con fuente suficiente, reutilizando
las matrices conocidas sin copiar protocolos. Hongos/uñas mantienen requisito
de KOH; heridas conserva profundidad superficial; semen requiere su matriz y
guardas de título/preparación antes de incorporar.
