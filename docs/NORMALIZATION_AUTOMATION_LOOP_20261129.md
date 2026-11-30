# Ciclo de resolución automática del catálogo — 29-nov-2026

## Qué se automatizó

El triage read-only ahora genera una cola de trabajo reproducible además de las
sugerencias por grupo. Agrupa la investigación de términos una vez por origen
web aunque las fichas tengan cientos de URLs de sucursal/producto; deja la
reconciliación administrativa de cada registro de fuente como paso separado.
La investigación clínica sigue separada por proveedor y etiqueta. Ordena las tareas
por filas afectadas, conserva los motivos y asigna posiciones estables. El
ranking mide prioridad operativa, no certeza clínica.

Esto conecta mejor el ciclo existente: snapshot de producción → triage y cola
priorizada → investigación con evidencia → fixture de revisión con hash →
ensayo y aplicación acotada → comprobación del ledger → memoria shadow de las
decisiones verificadas. La memoria ayuda a reutilizar decisiones sólo dentro
del mismo contexto investigado; no transfiere una muestra, método o permiso a
otro proveedor.

## Cómo ejecutarlo

Desde `collectors/`, en el entorno Python del proyecto con sus dependencias:

```powershell
$env:PYTHONPATH = "src"
python -m pruevia_collectors.cli_normalization_triage `
  --env-file ..\apps\api\.dev.vars `
  --output artifacts\normalization-triage-production-readonly-20261129-run-04.json
```

El comando usa credenciales sólo para leer las RPC administrativas, no imprime
encabezados ni respuestas en errores y no escribe en Supabase. El JSON local
contiene los grupos públicos de crawler, los candidatos, retenciones y la cola
ordenada. Para una ejecución desconectada se pueden pasar ambos fixtures con
`--groups-fixture` y `--terms-fixture`.

La cola prioriza:

1. Una tarea por origen web con política pendiente, agregando nombres de fuente,
   marcas, grupos, URLs observadas y filas. La decisión final se registra en
   cada registro de fuente que corresponda.
2. Una tarea clínica por grupo proveedor/etiqueta, con candidatos aceptables,
   candidatos rechazados, retenciones y siguiente acción.

Cada tarea declara `safe_for_automatic_apply: false`. Las coincidencias exactas
siguen sujetas a los gates existentes; el texto parecido, los alias de otro
proveedor y una respuesta de IA no aprueban una equivalencia.

## Estado observado y límites

La lectura productiva del 29-nov identificó 3,770 filas en 707 grupos; todas
las fuentes de esos grupos permanecían `review_required`. Los previews exactos
de la cola general y de crawler dieron cero filas elegibles. Un ranking local
separado encontró cuatro sugerencias léxicas fuertes y las retuvo por
diferencias de anatomía, extensión, población o muestra. La cola actualizada
se ejecutó en modo read-only con 707 grupos, 3,770 filas y 601 conceptos. Generó
707 tareas clínicas y ocho investigaciones de origen web que cubren esos
grupos. Tras exigir un término central compartido, 19 grupos conservan 32
candidatos; 76 candidatos con incompatibilidad o sin base léxica suficiente
quedan rechazados con motivo. Antes del ajuste eran 23 grupos sugeridos: cuatro
grupos genéricos de “ultrasonido” ya no apuntan a estudios 4D/renales
específicos. Reporte local ignorado:
`collectors/artifacts/normalization-triage-production-readonly-20261129-run-03.json`.
[Auditoría productiva](PRODUCTION_BACKLOG_AUDIT_20261129.md).

No hay un worker activo que investigue y aplique estudios por sí solo. La
mejora organiza el siguiente trabajo y evita repetir investigación común; cada
caso nuevo aún necesita evidencia primaria y un destino canónico capaz de
representar sus calificadores. Las fuentes sin permiso documentado y los
atributos clínicos no inferibles siguen retenidos. No se escribieron datos,
alias, decisiones ni migraciones durante esta actualización.

## Cómo se pule con cada lote

Al cerrar una revisión, conservar el reporte de investigación, sus hashes,
límites de fuente y el ledger aplicado. Después reconstruir la memoria desde
fixtures verificados, volver a ejecutar el triage contra el catálogo vigente y
comparar: tareas/filas liberadas, conflictos nuevos, conceptos que faltan y
regresiones de vecinos. Si un candidato inseguro sobrevive o uno válido se
pierde, corregir las reglas de triage con el caso y su evidencia; no bajar el
umbral global para inflar la resolución. El resultado esperado de cada ciclo es
menos trabajo repetido y más casos claros resueltos, mientras las ambigüedades
siguen visibles.
