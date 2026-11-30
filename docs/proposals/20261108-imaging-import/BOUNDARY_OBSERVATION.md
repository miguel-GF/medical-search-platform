# Elección, receta y suspensión — observación local del 8-nov-2026

## Resultado

`collectors/artifacts/imaging-integration-20261108/local-import-v4/` terminó
el8-nov a16:37UTC, usando el mismo lote138/966 y los mismos SQL propuestos.
No se cambió el candidato clínico ni se ejecutaron operaciones remotas.

| Observación | Casos | Resultado exigido y observado |
| --- | ---: | --- |
| Evidencia congelada cambiada | 3 | SQL rechaza preparación, URL o política de fuente distinta antes de procesar filas |
| Elección manual literal | 138 | El helper permite el ID literal |
| Elección con INR/x2/costado/contraste añadidos | 552 | El helper no permite confirmar el ID |
| Receta literal diagnóstica | 138 | Conserva candidatos y el marcador diagnóstico asociado |
| Original con INR/x2 ausente del texto corregido | 276 | Sin coincidencia ni marcador asociado |
| Receta sin originales alineados | 138 | Aclaración sin candidatos ni marcador asociado |
| Servicio tipado modificado tras importar | 1 | Su aprobación anterior deja de permitir elección |
| UPDATE de protocolo y de vistas revisadas | 2 | Triggers reales rechazan modificar el contrato inmutable |
| Suspensión de las identidades nuevas | 138 | Estado hidden, aliases dejan de estar aprobados y ninguna selección se permite |
| Decisiones conservadas durante suspensión | 966 | Ninguna se elimina; savepoint devuelve el estado anterior |

Además se repitieron la carga real de seis bloques/966decisiones y414consultas
del buscador. Se conservaron filas previas y fuentes/ofertas; el ROLLBACK final
restauró las28huellas y el servidor local se detuvo. Contraseña retirada.

## Qué se ejecutó

[Observador de importación](observe_local_import.py) y
[observaciones de fronteras](observe_protocol_boundaries.py). Se ejecutaron las
definiciones SQL reales de selección y la primera función del archivo de receta,
sin sustituirlas por funciones simuladas. Los payloads de receta son entradas
diagnósticas explícitas con la forma del contrato exportado. El marcador de
oferta **no es un precio ni disponibilidad real**. La guarda se observa frente
a originales conservados; no se ejecuta extracción OCR real.

La parte de datos del SQL de recuperación se ejecutó literalmente dentro de
un savepoint y se revirtió. La restauración de seis funciones originales y
del Worker sigue pendiente de evaluación conjunta; no está acreditada por esto.
No se reprodujeron HTTP, JWT, MFA, permisos productivos o geografía/precios.

## Intento anterior conservado

`local-import-v3` cargó los966registros y pasó las414consultas del buscador, pero
su entrada diagnóstica omitía `reason_code`, que el contrato real siempre emite.
La comparación estricta de objetos detectó la diferencia al añadirse el campo
NULL; se corrigió la entrada para representar el contrato real y se ejecutó un
intento nuevo completo. No se modificó la guarda para hacer pasar la observación.
El intento incompleto se conserva, con servidor detenido y sin cambios remotos.

## Próxima acción

El [alcance de publicación y aprobación D-006](RELEASE_REVIEW.md) continúa vigente.
Estos resultados reducen incertidumbre local, sin autorizar ni demostrar por sí
solos la publicación del lote.
