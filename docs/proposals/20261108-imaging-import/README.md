# Importador de radiografías — preparación aislada del 8-nov-2026

**Propuesta local. No aplicada. No es una migración ni una cola ejecutable.**
El [generador](render_imaging_review.py) produce SQL que termina exclusivamente
en ROLLBACK. No tiene cliente remoto ni modo apply. Requiere un contrato
investigado; no acepta la salida del extractor de menciones como aprobación.

## Resultado material

Actualización posterior: se prepararon **138 grupos/966 registros/26 anatomías**
en `expanded-source-orders-v4`. Incluye ocho grupos de muñeca. Quedan83grupos/
580registros de esa categoría fuera del perfil. Importador real observado en
local con966decisiones y reversión de28tablas; sin aplicación productiva.
[Resultado actualizado y propuesta concreta de publicación](RELEASE_REVIEW.md).
Los conteos que siguen documentan la preparación anterior de130órdenes.

Se prepararon **130 grupos / 910 registros / 25 referencias anatómicas** en seis
contratos de hasta25órdenes/175registros. Son propuestas de órdenes nominales de
proveedor: no constituyen equivalencia analítica, técnica de adquisición completa
ni cobertura comercial. **No se cerró ninguno de los3,898pendientes.**

El inventario de la categoría literal SD `RAYOS X` queda separado completamente:

| Preparación | Grupos | Registros |
| --- | ---: | ---: |
| Contratos de región y proyecciones enumeradas | 130 | 910 |
| Atributos todavía sin representar o región fuera del contrato | 91 | 636 |
| Total de esa categoría | 221 | 1,546 |

Otros grupos de imagen, TC/RM/US y proveedores siguen fuera de este importador.
No se convierten eponimias, pluralidades, regiones múltiples, rotaciones, ángulos,
edad o posiciones especiales en una proyección genérica. Ejemplos retenidos:
Towne, Waters, Caldwell, codo con rotación interna/externa, rodilla con ángulos,
las alternativas lateral **u** oblicuas. La salida de terminal había mostrado
mal la Ñ de MUÑECA; se comprobó que el archivo fuente sí tiene Unicode correcto.

## Conservación de significado y evidencia

- Región literal registrada en anatomía; huesos y calificadores escritos se
  conservan también en el nombre completo y en el contrato auditado.
- Contraste, costado anatómico y variante de adquisición permanecen desconocidos
  cuando la fuente no los declara. `comparative` es true si aparece; si no,
  permanece NULL. No significa bilateralidad ni comparación con una placa previa.
- AP, PA, lateral, oblicua, axial y tangencial son valores distintos. El ordinal
  conserva la enumeración textual, no una secuencia temporal de adquisición.
- `view_count` permanece NULL en estas órdenes. Contar tipos de proyección no
  demuestra cantidad de exposiciones. Decúbito no se transforma en supino.
- `projection_set_complete=true` propone que el conjunto nominal de proyecciones
  del título está enumerado; **no** que la técnica, cantidad de exposiciones o
  protocolo clínico completo estén acreditados. Esta interpretación necesita
  revisión D-006 junto con el consumidor antes de activación.
- Se fija cada ID pendiente, etiqueta, proveedor, texto completo, contexto
  clínico, URL y metadatos de fuente. El SQL aborta si cambia cualquiera de ellos
  o aparece una decisión terminal. No deriva disponibilidad de las otras sedes.
- Las diferencias entre título y descripción en70registros son sólo espacios.
  La comparación normalizada las acepta; el guard conserva los originales exactos
  por separado. Preparación original conservada, sin presentarla como indicación
  médica de Pruevia.

## Implementación del borrador

Reutiliza `reviewed_alias_batch.render` para aliases **de proveedor**, colisiones,
conteos, auditoría, procesamiento exacto acotado y preservación de políticas y
ofertas. Inserta antes los nuevos servicios imaging/radiography, sus relaciones
anatómicas y protocolos propuestos. No crea muestras ni definiciones lab_test.
La evidencia estructurada se agrega a cada decisión y se comprueba al final con
conteos de servicios/anatomía/protocolos, campos y vistas completos.

Las referencias nuevas abortan ante colisión de ID, código o nombre normalizado;
no hay upsert. Los lotes posteriores dependen de referencias creadas por los
anteriores. Esa dependencia está preparada, no observada en una base de prueba.
La validación local rechaza nombres de referencia con codificación dañada.

El SQL exige además una variable de transacción cuyo valor coincida con el hash
del contrato y la presencia de las tablas de protocolo. La variable es una guarda
contra envío accidental, **no sustituye aprobación ni permisos de servidor**.

## Ejecución realizada y límites

Se generaron los seis archivos SQL y sus hashes, sin ejecutar SQL ni suites.
Esto prueba que los contratos pasan la validación del generador Python; no
prueba sintaxis/semántica SQL, permisos, reversión ni integración pública.
La observación posterior sí ejecutó el esquema y la guarda en PostgreSQL17.6
aislado:260/260identidades propuestas correctas y585/585nombres anteriores
preservados. No ejecutó estos imports ni la cadena pública.
[Resultado y límites de esa observación](LOCAL_OBSERVATION.md).

Versión vigente de artefactos:
`collectors/artifacts/imaging-import-20261108/expanded-source-orders-v3/`:

- `contract-01-PROPOSED.json` a `contract-06-PROPOSED.json`.
- `excluded-source-qualifiers.json`: todo lo excluido y el texto pendiente.
- `render-v3/import-*-ROLLBACK-PROPOSED.sql` y `render-v3/render-receipt.json`.

El recibo fija hashes de cada contrato/SQL y del generador base y extendido.
El renderer vigente tiene SHA256
`e322a8af0ecdd2489f0f3b98c0e47b098e1aeea1f0e1ea1391459af7067d9ba7`.
Esta versión guarda también el contrato clínico y título normalizado en el
protocolo. Los SQL render-v1/v2 anteriores no corresponden al esquema extendido.
La primera selección de35órdenes y las versiones intermedias se conservan como
historia, no se suman a los130. `expanded-source-orders-v2` tenía referencias
acentuadas dañadas por la canalización de PowerShell; se retiró antes de render
y se regeneró en UTF-8 como v3. El primer preparador falló al usar una exportación
sin URL: se corrigió usando la exportación completa con procedencia. Ningún fallo
envió SQL o produjo un cierre.

## Lo necesario antes de activación

1. El esquema y la guarda para las regiones propuestas ya tienen un candidato
   aislado; falta observar su ejecución SQL e integración, no sólo generarlos.
   [Esquema, búsqueda, selección, receta y OCR](INTEGRATION.md). El piloto
   torácico anterior no sustituye esta evaluación.
2. Preparar un paquete de evaluación y recuperación con fingerprints actuales,
   permisos, ofertas y consultas protegidas; no reenviar el candidato viejo de
   29funciones. El entorno actual carece de las tablas de protocolo.
3. Presentar el diff final, impacto, riesgos, alternativa, verificación y
   recuperación para aprobación D-006 antes de cualquier sustitución productiva.
4. Observar reversión y, tras autorización persistente y resultado válido,
   aplicar de forma acotada con lectura independiente. No considerar los910
   registros identificados sólo porque aquí se haya generado SQL.

Las altas de nombres canónicos son globalmente consultables aunque el alias sea
de proveedor. Activar estos datos sin la guarda clínica podría exponer respuestas
que no distingan proyecciones; ese es un riesgo real de integración pendiente.
Se continúa preparando el cambio local; no se solicita aprobar una integración
que todavía no está terminada.

Base de evidencia y fuentes: [inventario completo](../../CATALOG_FULL_AUDIT_20261108.md).
