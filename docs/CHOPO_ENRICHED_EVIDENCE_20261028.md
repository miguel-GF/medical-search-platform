# Evidencia adicional Chopo: captura acotada y límite de robots

Fecha: 28-oct-2026. Entorno: Windows local; consultas públicas a Chopo Puebla.
Sin escrituras SQL, cambios de funciones clínicas, migraciones o despliegues.

## Cambio realizado

Se añadió `collectors/src/pruevia_collectors/cli_chopo_evidence.py`, ejecutable
también como `pruevia-chopo-evidence` tras instalar el paquete actualizado.
Recibe hasta 20 productos explícitos y conserva la configuración Magento de la
ficha, SKU/laboratorio declarados y, cuando la política lo permite, el cuerpo
de indicaciones separado del RAW histórico. No ejecuta JavaScript ni inventa
parámetros. No aprueba equivalencias, disponibilidad o precios.

Cada ejecución tiene su carpeta nueva con contextos congelados antes de la
captura, cuerpos originales y recibos con fecha, URL y SHA256. Se exige TLS
verificado, IP pública, origen fijo, respuesta acotada y pausa entre peticiones.
No hay reintentos ni redirecciones automáticos; discrepancias de configuración,
SKU o forma de respuesta detienen el lote y conservan la evidencia parcial.
La entrada atribuye los IDs del contexto; debe revalidarse contra la base antes
de utilizarla en una revisión, pues este comando no consulta la base.

## Observación real y corrección

La primera ejecución sobre desmina 18125 terminó a las 13:40:04 UTC: robots,
ficha e indicaciones HTTP 200. Conservó SKU 18125/laboratorio 45 y el texto que
solicita un bloque de parafina. **No equivale a una revisión clínica aplicada.**
Directorio local ignorado:
`collectors/artifacts/chopo-evidence/79a6192a-eed1-4646-871b-4487715cdcd8/`.

La inspección posterior del cuerpo de robots detectó `Disallow: /*?`.
`urllib.robotparser` dio permiso porque no interpreta ese asterisco como
comodín. Por ello, el permiso informado inicialmente era insuficiente y la
primera ejecución no acredita cumplimiento de esa regla. Se conserva sin
alterar como evidencia del incidente; no se repite la llamada AJAX.

Se añadió una denegación conservadora para reglas `Disallow` con `*` o `$`,
además del parser estándar. Puede bloquear más de lo necesario cuando existan
grupos o reglas Allow específicas; esa incertidumbre no permite continuar.
No se cambió el collector genérico ni el comportamiento de otros proveedores.

La segunda ejecución terminó a las 13:41:44 UTC en
`collectors/artifacts/chopo-evidence/6d9276e1-cb52-4116-83f6-d21b5acf042b/`:
robots y ficha HTTP 200; identificó la configuración y **bloqueó la llamada de
indicaciones antes de enviarla**, con `reason: robots_policy`.
No hay cuerpo `instructions-18125.body` en esa segunda ejecución. El resumen
conserva `stopped_error` y cero productos enriquecidos.

La observación anterior comprueba el recorrido real concreto y el bloqueo
actual; no es una suite automatizada ni acredita todos los errores posibles.
No se añadieron ni ejecutaron pruebas automatizadas.

## Resultado y continuación

Cero estudios o pendientes cerrados por esta herramienta. La evidencia previa
de desmina no distingue biopsia frente a bloque celular; el código `tissue`
existente tampoco resuelve esa pregunta. No se amplió el importador para fingir
una muestra inequívoca ni se omitieron método/material para forzar aprobación.

La captura AJAX automatizada permanece detenida por la política actual. No
cambiar verbos, rutas o parámetros para evitarla. Continuar grupos de otras
fuentes con evidencia suficiente; una eventual vía de Chopo necesita permiso
o una fuente propia permitida que responda la pregunta concreta.

Hallazgo independiente registrado para mantenimiento: el collector genérico
y otros adapters también utilizan `urllib.robotparser`; revisar sus políticas
con comodines antes de ampliar rastreos. Este corte no acredita haberlos corregido.

Recuperación local: el módulo nuevo es independiente y no se conecta a la cola;
retirarlo del uso no altera datos remotos. Conservar las capturas y recibos.
La investigación clínica y sus contadores viven en
[el corte de catálogo](CATALOG_RESUME_20261028.md).
