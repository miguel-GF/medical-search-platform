# Guarda de radiografías: candidato aislado, 8-nov-2026

**Preparado localmente; sin ejecutar SQL remoto, activar flag o publicar Worker.**
No altera todavía los130contratos/910registros propuestos ni los3,898pendientes.
El núcleo y la guarda ya se observaron en PostgreSQL17.6 aislado, con resultado
260/260identidades propuestas y585/585nombres anteriores; no es la cadena pública
completa. [Ejecución, corrección y límites](LOCAL_OBSERVATION.md).

## Implementación preparada

- [Esquema](protocol-schema-PROPOSED.sql): dos tablas con RLS, lectura únicamente
  para service_role, contrato fuente y vistas inmutables. La recuperación prevista
  desactiva la identidad nueva y conserva la historia; no borra canónicos.
- [Guarda de candidatos](radiography-gate-PROPOSED.sql): verifica servicio,
  anatomía, nombre y campos/vistas contra el contrato. No reutiliza una aprobación
  después de que esos datos cambien. Conserva proyecciones, posiciones y costados
  por separado. No promueve al único superviviente después de filtrar candidatos.
- [Guarda de receta](package-gate-PROPOSED.sql): comprueba cada candidato contra
  su línea original, también después de correcciones OCR. Al degradar un resultado
  elimina sus ofertas; no recalcula un faltante como cobertura. Un mapeo por índice
  incompleto impide confirmar el resultado. No añade candidatos ni ofertas.
- [Preparador](prepare_integration.py): toma una captura real de funciones y los
  bytes actuales de app.ts/batch.ts/types.ts; genera SQL y diffs aislados. Rechaza
  bases, anchors o conjuntos de callers distintos. Conserva los bytes no editados
  y fija hashes de bases, candidatos y plantillas.

La captura remota de14:56UTC contiene121funciones. El recorrido textual encuentra
cuatro callers directos de v6: search_items, los dos api_resolve_search_v4 y el
resolutor legacy de receta. El candidato dirige esos cuatro al decorador y añade
la comprobación de originales a api_resolve_package/api_resolve_ocr_package:
**seis sustituciones**, manteniendo intacto resolve_items_v6. Fija además el hash
de ese núcleo delegado. No reutiliza el candidato histórico de29funciones.
El recorrido textual no acredita SQL dinámico ni consumidores externos.

Las sustituciones se generan desde las definiciones reales con propietario,
ACL/configuración fijados; no emiten nuevos grants para funciones existentes.
Los helpers nuevos deniegan ejecución a PUBLIC/anon/authenticated. Esto es
intención del SQL preparado, no comprobación de permisos ya desplegados.

Actualización posterior: la [revisión de publicación](RELEASE_REVIEW.md) registra
138órdenes/966registros, importador real local y conservación de585nombres. No
confundir la observación local con la evaluación pendiente de la cadena pública.

## API candidata

El flag nuevo `RADIOGRAPHY_PROTOCOL_GUARD_ENABLED` está ausente de la configuración
activa y, por tanto, deshabilitado. El diff sólo existe en artefactos aislados.

1. Una elección manual comprueba el ID con la consulta original antes de buscar
   sus ofertas. No puede saltar las proyecciones incompatibles mediante una
   sugerencia. Una respuesta ausente o no afirmativa exige aclaración.
2. El parser conserva copias de las líneas antes de extraer preparación; la
   segmentación exacta conserva sus segmentos. La receta envía ambos arrays,
   originales y entradas de resolución, al RPC nuevo. La corrección OCR no pisa
   la línea original usada para la guarda final.
3. La guarda es específica de health_diagnostics; los otros dominios conservan
   su ruta. Los helpers no sustituyen autorización de servidor ni pertenencia a
   los candidatos de la búsqueda actual.

## Qué sabe hacer esta versión

La confirmación automática nueva se limita a las identidades literales revisadas
(título normalizado de fuente o nombre canónico) y conserva el estado del motor
anterior. Una coincidencia aproximada puede seguir necesitando elección. La
elección explícita permite completar detalles omitidos al ver el nombre completo;
no permite sustituir proyecciones exigidas ni descartar palabras/repeticiones que
el contrato no admite. Un rechazo exige que el usuario precise la búsqueda.

No es un parser radiológico general. Sinónimos, typos, plurales, eponimias,
negación, cantidades y calificadores fuera del vocabulario literal no se aprueban
por semejanza. El comportamiento conservador puede producir falsos negativos y
debe medirse con recetas antes de activar. No se afirma resolución del catálogo
completo ni equivalencia de resultados o disponibilidad comercial.

## Impacto demostrado antes de activación

La lectura remota del8-nov encuentra **una identidad radiography con una oferta
activa** y ningún protocolo registrado. El primer candidato la dejaba pendiente
de aclaración incluso por nombre completo. Tras observar esa regresión, el
candidato vigente conserva su nombre canónico literal como orden nominal, sin
declarar conocida la proyección ausente. Variantes legacy no literales requieren
aclaración. La oferta no se borra ni desactiva.
El conteo no acredita que actualmente se muestre en una sucursal concreta.

Hay además82identidades imaging con modalidad NULL y92ofertas activas asociadas.
Esta propuesta no las interpreta como radiografías ni les aplica esa degradación
sólo por faltar modalidad. Es una brecha de metadatos demostrada para investigar
por separado; el control nuevo no prueba seguridad de todos los estudios legacy.
TC/RM/US y otros tipos conservan sus rutas existentes.

## Comprobaciones realizadas y alcance

- Candidato vigente: `collectors/artifacts/imaging-integration-20261108/candidate-v5/`.
- SQL generado con seis sustituciones, siete fingerprints y ROLLBACK final;
  **no contiene los imports ni se ejecutó**. Hash SHA256:
  `7237a11381be3dcbb6ed1ed370b0d935f514c8542d821258280246b02e62ffa4`.
- Tres diffs API generados,14archivos runtime montados en carpeta aislada;
  TypeScript termina0, sólo src, sin suites ni instalación de dependencias.
  Recibo `candidate-v4/typecheck.json`; v5 tiene fuentes API idénticas, con recibo
  `typecheck-provenance.json`. Esto no prueba los RPC ni los permisos.
- Las fuentes raíz de API permanecen iguales a sus hashes de preparación. No se
  tocó configuración local/remota, cola, STOP, esquema o datos productivos.
- Los seis imports se regeneraron en `expanded-source-orders-v3/render-v3/` para
  guardar `clinical_contract` y `source_normalized_title`. No sumar versiones
  anteriores ni tratarlos como aplicados.

Se conservan intentos locales incompletos: el generadorv1 no aceptaba la forma
sin punto y coma de pg_get_functiondef; se corrigió el reconocimiento y la
terminación de cada definición. TypeScriptv2 detectó env fuera del alcance del
handler de receta; v3 incorporó el parámetro y v4 fija los originales antes de
extraer preparación. No se envió SQL durante ninguna de esas correcciones.

## Próxima ejecución y recuperación pendientes

Antes de pedir activación hay que preparar una evaluación conjunta de esquema,
seis cambios, imports y consultas de control con reversión y lectura independiente.
Los imports separados usan nombres temporales repetidos y transacciones propias;
no deben concatenarse ciegamente en una sola transacción. Faltan el ejecutor de
intento único para este alcance y la recuperación fijada al estado realmente
observado. El candidato no contiene una migración persistente aprobada.

La liberación requiere coordinación: RPC presentes antes de habilitar el flag,
API con comprobación de elección antes de exponer las identidades nuevas, y
guardas SQL activas durante la carga. Apagar sólo el flag no revierte las funciones
SQL ni constituye una recuperación del cambio clínico. La evaluación debe medir
la identidad/oferta legacy que se degradaría y los nombres previos completos.

La aprobación D-006 deberá cubrir el diff final, impacto, riesgos, alternativa,
verificación y recuperación. No se solicita aún aprobar trabajo que falta por
integrar; se continúa la preparación local autorizada.
