# Dos órdenes de cultivo: dieciséis registros identificados

29-oct-2026. Base productiva compartida `ymtcmfgwuzdqtsbuvzqf`.
Aplicación ordinaria D-021/D-022, un envío definitivo; lectura independiente
completada a las **13:20:28UTC / 07:20 Puebla**.

## Alcance aplicado

| Orden propia Salud Digna | Identidad conservada | Registros |
| --- | --- | ---: |
| CULTIVO ANAL | Cultivo anal; ámbito escrito sin sustituirlo por rectal, heces o hisopo. | 8 |
| CULTIVO DE ABSCESOS | Cultivo de abscesos; sin inferir anatomía, aspirado, pus, tejido o hisopo. | 8 |

Son **identidades nominales de orden**, con método literal `Culture` / `Cultivo`
y asociación `culture_unspecified`. No constituyen definición de un protocolo
analítico completo ni equivalencia con una variante más específica.
Atmósfera aerobia/anaerobia/mixta, material exacto, microorganismos, identificación,
Gram, antibiograma, recuento, cantidad y duración siguen sin declararse.
Se conservó `specimen_uncertainty`, sin sustituirla por un código de muestra;
`system` y `time_aspect` permanecen NULL, sin asociaciones de muestra nuevas.
Dos conceptos y dos aliases exclusivos del proveedor; no se crearon ofertas.

UUID: anal `4c6f224a-e243-5615-bb3b-e48f67e7f598`; abscesos
`0fa422c2-f6f1-5594-9b12-51b78fa7eb7e`.

La [referencia de cultivo aerobio Labcorp](https://womenshealth.labcorp.com/tests/008649/aerobic-bacterial-culture-general)
y la de [cultivo combinado](https://www.labcorp.com/tests/008003/anaerobic-and-aerobic-culture)
documentan alcances/materiales distintos para abscesos. Se leyeron el29-oct para
evitar inferir uno de esos protocolos desde el nombre SD. No se equiparó el
servicio SD con los servicios externos ni se trasladaron instrucciones.
La palabra anal se conserva literalmente, sin inferir un microorganismo o
homologarla con otra región anatómica.

## Investigación de siete productos y siguientes pendientes

Se reconsultaron **56RAW**, siete productos con ocho contextos cada uno.
Título y preparación iguales a la captura propia fijada del28-oct13:03UTC;
no se afirma una captura nueva del29-oct. Se eligieron16para observar; los otros
40no se cerraron por esta revisión:

| Producto | Hecho propio conservado / siguiente trabajo |
| --- | --- |
| Heridas | Preparación limita a heridas superficiales. Preservar profundidad y comprobar variantes profundas antes de incorporar. |
| Hongos | Preparación incluye KOH. Representar ambos componentes, no reducir a cultivo solo; material no precisado. |
| Uñas | Preparación incluye KOH y material ungueal conocido. Conservar composición y material, sin inferir lateralidad o alcance fúngico no escrito. |
| Espermocultivo | Preparación declara muestra total de semen; título aporta cultivo. Hace falta conservar matriz y proteger los dos campos fuente, sin registrar muestra desconocida. |
| Vaginal | Pendiente de investigación en otro lote; no hubo decisión de equivalencia para este producto. No se presenta como un bloqueo ya demostrado del motor. |

Las preparaciones incluyen indicaciones sobre medicamentos; permanecen como
texto del proveedor en sus originales, sin validarlas ni transformarlas en
instrucciones médicas de Pruevia. Tampoco acreditan toma en fines de semana,
horarios, capacidad por sede o disponibilidad comercial.

## Comprobación operativa

**85/85 consultas** observadas con reversión: identidades completas, variantes
de atmósfera, otros microorganismos, métodos, materiales, cantidad, duración,
negación, profundidad y región. Los **572nombres existentes** conservaron sus
UUID resueltos. La identidad completa quedó acreditada públicamente en SQL y
en núcleo con proveedor; alias propio acreditado con proveedor. No se afirma
resolución universal de cultivos o equivalencia entre protocolos.

Recuperación independiente: datos, funciones, permisos y léxico iguales,
ledger no aplicado y cero sesiones. Tras un solo envío definitivo, otro cliente
confirmó16decisiones/candidatos exactos, RAW íntegros, dos definiciones y métodos,
incertidumbre de muestra exacta en auditoría, cuatro revisiones de evidencia,
16reprocesos y un lote. Filas ajenas, identidades, tipos de muestra, ofertas,
precios, funciones, permisos, léxico global y cola/STOP conservados.

Memoria reconstruida sólo para esta revisión a las13:22:21UTC: **16/16contextos
históricos exactos reutilizables**, con método y evidencia conservados en reglas
y plan, sin escrituras remotas. No es una reconstrucción completa ni aprobación
de un proveedor o contexto diferente. No hubo despliegue ni suites formales.

También se corrigió por inspección una pérdida potencial del preparador: rechaza
`reviewed_method` junto a `existing_catalog_item_id` antes de consultar la base.
El soporte actual escribe métodos sólo en conceptos nuevos; no debe aceptar un
método en una definición reutilizada y descartarlo al no crear ese concepto.
Esta guarda local no modifica métodos de identidades existentes.

## Corte y evidencia

| Indicador | Total verificado |
| --- | ---: |
| Conceptos activos | 574 |
| Registros favorables | 3,402 |
| Pendientes | 3,986 |
| Agrupaciones de proveedores / sedes | 230 / 316 |
| Ofertas activas / migraciones | 234 / 117 |

Inventario completo posterior de13:23:12UTC: **734grupos /3,986pendientes**,
cuatro páginas y agregado estable antes/después. Memoria completa no reconstruida.

Revisión `pruevia:evidence-review:20261029:04`, fixture
`database/data/reviewed-aliases-20261029-04.json`, SHA256
`200896a728f1f03a77a2705dcf1c26ae8718f91fdc2f064abc66622160c840f1`.
Captura propia fijada SHA256
`8cc9e49d1cbd67df9b1b821869f13a31d812d477ab7203b5b8bbb4f877577bef`.

Artefactos: `collectors/artifacts/culture-orders-20261029/`, con56RAW,
fuente propia, hallazgos de composición/profundidad, preparación,85controles,
snapshots, recuperación, marcador de un solo envío, `applied-verified.json`
y `memory-observed.json`. Inventario en
`collectors/artifacts/catalog-after-cultures-20261029/`.

Siguiente acción: revisar cultivos de fluidos cuya matriz aparece en el título;
conservar códigos de muestra explícitos y alcance antes de decidir equivalencia.
Para hongos/uñas, mantener KOH como requisito de composición; para semen,
preparar soporte de matriz y guardas de título/preparación.
