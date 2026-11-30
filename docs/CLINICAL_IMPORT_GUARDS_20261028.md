# Guardas locales: no descartar atributos clínicos adicionales

Fecha: 28-oct-2026. Entorno: código local del preparador y renderer.
Sin migración, cambio de motor clínico ni activación de nuevas equivalencias.

Actualización posterior29-oct: se implementó un contrato opcional explícito
`reviewed_method` que sí conserva método y evidencia en SQL/ledger/memoria.
El rechazo de claves no admitidas continúa. No convierte un campo libre `method`
en soporte aprobado. [Recorrido real y límites](REVIEWED_METHOD_IMPORT_20261029.md).

## Problema y arreglo

El preparador construía cada concepto tomando sólo campos conocidos del JSON.
El renderer también tomaba campos conocidos, sin rechazar claves adicionales.
Una propuesta con `method` o material específico podía perder esos campos al
convertirse en fixture/SQL. Añadirlos al JSON no significaba que se conservaran.

Se añadieron listas explícitas de campos admitidos en:

- `database/scripts/prepare_researched_alias_review.py`: rechaza definiciones
  con claves adicionales antes de consultar la base o producir una fixture.
- `database/scripts/reviewed_alias_batch.py`: rechaza campos de conceptos nuevos
  que el SQL actual no sabe conservar. También protege la entrada directa de
  fixtures que no pasan por el preparador.

El rechazo exige conservar la propuesta aislada. No se habilitó `tissue`, un
método nuevo, un material adicional ni otra identidad clínica. No se ampliaron
los atributos permitidos de las fuentes ni se tocaron funciones remotas.
El código que genera SQL para los campos vigentes permanece sin cambios.

## Revisión y límites

Antes del arreglo se inspeccionaron las claves de conceptos nuevos en 78
fixtures `database/data/reviewed-aliases-*.json`, incluida la revisión Vibrio
del 28-oct. Todas usan exclusivamente los campos conservados por el renderer;
ninguna contenía claves adicionales. Esta inspección no ejecutó sus lotes.
No se añadieron ni ejecutaron pruebas automatizadas; no se afirma una
comparación ejecutada de todos los SQL históricos.

Después del arreglo, las revisiones SEMIN de una muestra y de series de dos/tres
muestras pasaron por el preparador actualizado y se aplicaron como datos
ordinarios con sus observaciones y recuperación. Eso acredita esos recorridos
válidos concretos, no una suite de rechazo de todos los campos adicionales.
[Recibos y alcance clínico](CATALOG_RESUME_20261028.md).

Las nuevas guardas sólo impiden pérdida silenciosa de campos estructurados.
No validan por sí mismas si el nombre, la muestra o una equivalencia son
correctos. Sigue siendo necesaria evidencia propia y observación con reversión
antes de aplicar cada revisión; un informe en texto libre no sustituye un
atributo clínico que el motor deba distinguir.

La propuesta de desmina con método/material explícitos sigue fuera de
`database/data`; no reducirla a los campos admitidos para superar el rechazo.
El soporte futuro debe conservar los atributos y observar sus variantes antes
de autorizar su uso, con aprobación propia si requiere cambiar el motor.

Recuperación: son guardas del flujo local, sin datos nuevos que revertir.
Conservar las propuestas retenidas y sus campos; no retirar validaciones para
forzar la aplicación de un lote incompatible.
