# Secreciones y órdenes genitales: cuarenta y ocho registros identificados

**29-oct-2026**, base productiva compartida `ymtcmfgwuzdqtsbuvzqf`.
Aplicación ordinaria D-021/D-022 a las **13:57:16UTC / 07:57 Puebla**;
lectura independiente terminada a las13:57:35UTC.

## Alcance aplicado

| Orden propia Salud Digna | Muestra conservada | Filas |
| --- | --- | ---: |
| Cultivo de secreción nasal | `nasal_secretion`, secreción nasal literal. | 8 |
| Cultivo de secreción ocular | `ocular_secretion`, sin conjuntiva/córnea/humores o lado inferidos. | 8 |
| Cultivo de secreción ótica (oído) | `otic_secretion`, sin oído externo/medio/interno o lado inferidos. | 8 |
| Cultivo de secreción uretral | `urethral_secretion`, sin equipararlo con orina, semen, próstata o muestra cervical. | 8 |
| Cultivo vaginal | Identidad nominal; material y forma de obtención no completados. | 8 |
| Cultivo vulvar | Identidad nominal; material y forma de obtención no completados. | 8 |

Se incorporaron seis conceptos, seis aliases exclusivos del proveedor y cuatro
referencias de muestra. Método literal `Culture` / `Cultivo`, asociación primaria
`culture_unspecified` en cada identidad. No se dedujeron atmósfera, microorganismos,
Gram, antibiograma, identificación, PCR, cantidad, volumen, duración o población.
No se equiparan vaginal/vulvar entre sí, ni con cervical/endocervical, uretral o rectal.

Las dos órdenes nominales conservan `specimen_uncertainty`, `system` NULL y
ninguna asociación de muestra. No heredaron las referencias de las otras cuatro.
Las cuatro matrices explícitas no se sustituyeron por hisopo, otra muestra o
muestra desconocida; secreción nasal no se homologó con moco nasal o nasofaringe.
Son identidades de orden con sus límites, no protocolos analíticos completos.

## Evidencia primaria

Se reconsultaron48RAW, todos pendientes antes del lote; título y preparación
iguales a la captura propia fijada del28-oct13:03UTC. No se afirma captura
nueva del29-oct. El preparador revisó colisiones exactas y contextos adicionales
que habilitarían los nuevos nombres; la búsqueda acotada de cultivos relacionados
no encontró vecinos. La observación posterior cubrió además los579nombres activos.

Se leyeron el29-oct la [ficha genital de Labcorp](https://www.labcorp.com/tests/008334/genital-culture-routine)
y su [guía de microbiología](https://www.labcorp.com/test-menu/resources/routine-microbiology).
Documentan materiales, sitios y procedimientos propios; no se transfirieron sus
dispositivos, protocolos, microorganismos, inclusiones/exclusiones o métodos de
identificación a Salud Digna. La identidad aplicada procede del título SD.

Las preparaciones originales contienen condiciones de recepción e indicaciones
farmacológicas. Se conservan íntegramente como texto del proveedor, sin validarlas
ni convertirlas en instrucciones médicas de Pruevia. No acreditan edad, embarazo,
toma, capacidad por sucursal, horario o disponibilidad comercial.

## Soporte local y comprobación

Se extendió la lista acotada de referencias literales con los cuatro nombres
de secreción. Las cinco matrices de líquidos anteriores mantienen sus códigos,
nombres y guardas. El título debe ser completo, positivo, literal y exclusivo
de proveedor; la forma ótica conserva la aclaración «oído».

Creación de referencias, guardas y evidencia utilizan el contrato ya existente
`specimen_references`; se comprueban por concepto y decisión. El ledger valida
identidad/estado del tipo de muestra y procedencia. Los tipos existentes
permanecen íntegros:15→19, sin esquema/migración, léxico global o funciones nuevos.

**282/282 consultas** observadas con reversión: identidad completa, matrices y
sitios mezclados, lateralidad, subregiones, otros métodos, microorganismos,
Gram/antibiograma, cantidades, tiempos, negaciones y especificidades no declaradas.
Los **579nombres anteriores** conservaron sus UUID resueltos. Nombres completos
acreditados públicamente en SQL y con proveedor; aliases propios acreditados con
proveedor. No se afirma cobertura universal de abreviaturas u órdenes incompletas.

Reversión recuperada mediante cliente separado: datos, funciones, permisos y
léxico iguales, ledger no aplicado y cero sesiones. Un envío definitivo y nueva
lectura independiente confirmaron48decisiones/candidatos exactos, RAW íntegros,
seis definiciones/métodos, cuatro asociaciones/referencias y16registros nominales
sin muestra completada. Doce revisiones,48reprocesos y un lote en auditoría.
Filas ajenas, identidades, referencias anteriores, ofertas, precios, funciones,
permisos, léxico global y cola/STOP conservados. Sin despliegue ni suites formales.

Memoria observada a las13:59:55UTC, sólo de esta revisión: **48/48contextos
históricos exactos reutilizables**, seis reglas. Las32propuestas de secreciones
conservan su referencia específica; las16nominales mantienen atributos de muestra
vacíos y ninguna referencia heredada. Sin cambio remoto o de cola/STOP.
No es reconstrucción completa de memoria ni aprobación de otro proveedor/contexto.

## Corte y evidencia

| Indicador | Total verificado |
| --- | ---: |
| Conceptos activos | 585 |
| Registros identificados favorablemente | 3,490 |
| Pendientes | 3,898 |
| Agrupaciones de proveedores / sedes | 230 / 316 |
| Ofertas activas / migraciones | 234 / 117 |

Inventario completo posterior de13:59:38UTC: **723grupos /3,898pendientes**,
cuatro páginas y agregado estable antes/después. Memoria completa no reconstruida.
No se crearon ofertas: identificar estas órdenes no demuestra cobertura comercial.

Revisión `pruevia:evidence-review:20261029:06`, fixture
`database/data/reviewed-aliases-20261029-06.json`, SHA256
`4432ee46f5810ca3b5fc2ab6fda9e4986ac82325cfcf618a9f94c629d8b16a5b`.
Captura fuente SHA256
`8cc9e49d1cbd67df9b1b821869f13a31d812d477ab7203b5b8bbb4f877577bef`.

Artefactos en `collectors/artifacts/secretion-cultures-20261029/`: originales,
fuentes, preparación,282controles, snapshots, recuperación, intento único,
`applied-verified.json` y `memory-observed.json`. Inventario en
`collectors/artifacts/catalog-after-secretion-cultures-20261029/`.

Siguiente acción: conservar las brechas de KOH/composición en hongos y uñas,
profundidad superficial de heridas y matriz de semen con evidencia en distintos
campos. No resolverlas suprimiendo esos hechos; continuar otros grupos con
identidad y atributos comprobables mientras se prepara su soporte.
