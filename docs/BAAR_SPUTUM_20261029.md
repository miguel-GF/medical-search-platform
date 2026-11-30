# BAAR en esputo: dieciséis registros resueltos

**29-oct-2026, 12:55:43 UTC / 06:55 Puebla**, verificación independiente
completada a las12:56:01UTC. Operación ordinaria de datos D-021/D-022 en la
base productiva compartida `ymtcmfgwuzdqtsbuvzqf`.

## Qué se incorporó

Dos identidades propias Salud Digna, con ocho contextos cada una:

- Búsqueda microscópica de bacilos ácido-alcohol resistentes en **2 muestras de esputo**.
- Búsqueda microscópica de bacilos ácido-alcohol resistentes en **3 muestras de esputo**.

Dos conceptos y dos aliases exclusivos del proveedor. Se conservan `Microscopy`
en definición y `microscopy_unspecified` / `Microscopía` en asociación de método.
Se añadió el dato de referencia `sputum` / `Esputo`, que faltaba entre los nueve
tipos de muestra existentes, y dos asociaciones primarias. No se sustituyó
esputo por saliva, hisopo, otra muestra o muestra desconocida.

Esto añade datos y soporte local de importación/ledger, sin modificar funciones
remotas, permisos, esquema, interpretación global de consultas o léxico global.
El importador exige título completo positivo, exclusivo de proveedor, con
«en esputo», guard exacto y sin matrices mezcladas/negación; rechaza atributos
clínicos adicionales que no sabe conservar. La extensión de método permanece
aislada y sólo admite estas dos órdenes fijadas.

## Investigación y preparación conservadas

Se reconsultaron los24RAW pendientes de tres grupos BAAR en esputo. Títulos
y preparación coinciden exactamente con la captura propia del28-oct13:03UTC,
incluido el espacio final del título de dos muestras. Fuente fijada:
`collectors/artifacts/salud-digna-refresh-20261028/salud-digna-puebla/e0870341-fec3-411f-b3db-a976b6cbd44c/raw_records.jsonl`,
SHA256 `8cc9e49d1cbd67df9b1b821869f13a31d812d477ab7203b5b8bbb4f877577bef`.

Las órdenes de dos y tres muestras declaran microscopía. La preparación genérica
recomienda tres muestras y días consecutivos; se conserva literalmente en RAW,
auditoría y decisiones, separada de la identidad y sin convertirla en instrucciones
médicas de Pruevia. La orden de dos muestras conserva la discrepancia de cantidad
para aclaración del proveedor; no se convirtió en tres. `time_aspect` permanece NULL.

No se infirieron especie, tinción o escala. La referencia primaria
[CDC](https://www.cdc.gov/tb/hcp/testing-diagnosis/clinical-and-laboratory-diagnosis.html)
consultada el29-oct distingue microscopía, amplificación y cultivo; la presencia
de BAAR no identifica por sí sola M.tuberculosis. No se transfirieron instrucciones
de recolección de esa referencia a estos productos.

Los ocho registros **BAAR EN ESPUTO 1 MUESTRA --EXPECTORACION--** siguen pendientes
por falta de técnica propia. Tampoco se modificaron los ocho de una muestra de
orina. No se transfiere el método entre productos vecinos.

## Comprobación y resultado

**67/67 consultas observadas**, incluyendo cantidades, matrices, saliva, lavado
bronquial, aspirado gástrico, PCR, cultivo, técnicas adicionales, tinción,
negación, repetición y tiempos no declarados. Los **569 nombres completos
anteriores** conservaron sus UUID resueltos. Nombre canónico completo acreditado
en consulta pública SQL y núcleo con proveedor; aliases abreviados acreditados
con proveedor. No se afirma resolución pública genérica de «BAAR».

Observación con reversión y recuperación independiente: datos, funciones,
permisos, léxico y cola/STOP iguales, ledger no aplicado y cero sesiones.
Un fallo local inicial de render por registros de captura sin `raw_study`
se corrigió antes de generar/enviar SQL; no hubo escritura o intento remoto
que repetir por ese fallo.

Un solo envío definitivo. Cliente independiente confirmó16decisiones y
16candidatos exactos, los16RAW íntegros, dos definiciones/métodos/asociaciones,
el nuevo tipo de muestra y auditoría: cuatro revisiones,16reprocesos y un lote.
Todas las filas anteriores ajenas al lote, identidades, ofertas, precios,
funciones, permisos, léxico y cola/STOP conservados. Sin sesiones remanentes.
No hubo despliegue ni suites formales.

| Indicador | Total verificado |
| --- | ---: |
| Conceptos activos | 571 |
| Registros favorables | 3,378 |
| Pendientes | 4,010 |
| Agrupaciones de proveedores / sedes | 230 / 316 |
| Ofertas activas / migraciones | 234 / 117 |

No se crearon ofertas: identificar la orden no acredita disponibilidad comercial.
Inventario completo posterior de sólo lectura,12:57:46UTC: **737 grupos /
4,010 pendientes**, cuatro páginas y agregado estable antes/después. Memoria
no reconstruida; artefactos en `collectors/artifacts/catalog-after-sputum-20261029/`.

## Evidencia y siguiente acción

Revisión `pruevia:evidence-review:20261029:02`. Artefactos operativos:
`collectors/artifacts/baar-sputum-research-20261029/`, con investigación,
originales, preparación,67controles, resultados, recuperación, snapshots,
marcador de aplicación único y `applied-verified.json`.
Fixture SHA256 `2a425c1a13346ba72ce116f12fe37879c9ceccb8062ceb8d5da3002cd97081ea`.
Caso SHA256 `5a6fe31635773ce19f1d3791736663d56af0123c61d976e893e4d27eebf05417`.

[Extensión y copias de evidencia](proposals/20261029-sputum-microscopy/README.md).
**No reenviar ni añadir estas fixtures a la cola genérica**, que no conserva
su método. Mantener ambas revisiones BAAR aisladas hasta que exista un contrato
genérico que preserve todos sus atributos y sus recibos.

Siguiente acción: investigar otro grupo con fuente propia suficiente; para BAAR
de una muestra, sólo reconsiderar al obtener técnica explícita de ese producto.
