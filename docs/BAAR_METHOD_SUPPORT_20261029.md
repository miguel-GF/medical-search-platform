# BAAR: dependencia real de representación y método

29-oct-2026 UTC. Base productiva compartida `ymtcmfgwuzdqtsbuvzqf`.
Diagnóstico inicial de sólo lectura, seguido de aplicación ordinaria de datos.

## Aplicación verificada — 29-oct, 12:40:21 UTC / 06:40 Puebla

Revisión `pruevia:evidence-review:20261029:01`: ocho contextos Salud Digna del
producto **BAAR EN ORINA (MICROSCOPIA) 3 MUESTRAS** resueltos a
`d16c0e65-5e3c-5acf-b5a1-bdcb2909c8c6`, «Búsqueda microscópica de bacilos
ácido-alcohol resistentes en 3 muestras de orina». Una definición y un alias
exclusivo del proveedor. Método `Microscopy` y asociación primaria
`microscopy_unspecified` / `Microscopía` conservados explícitamente.

Observación previa: **42/42 controles**, incluidos PCR, cultivo, tinciones,
fluorescencia, otras muestras/cantidades, negaciones y tiempos no declarados.
Los **568 nombres canónicos anteriores** mantuvieron sus UUID resueltos.
Reversión comprobada mediante conexión independiente, sin sesiones remanentes.
El nombre canónico completo resuelve públicamente y con proveedor; el alias
BAAR abreviado sólo quedó acreditado dentro del proveedor. No se acredita
búsqueda pública genérica de BAAR ni interpretación global nueva.

Un único envío definitivo, seguido de lectura independiente. Corte:
**569 conceptos / 3,362 registros favorables / 4,026 pendientes / 229 agrupaciones
de proveedores / 315 sedes / 234 ofertas / 117 migraciones**.
Sin ofertas nuevas ni disponibilidad comercial acreditada.

RAW originales, filas ajenas al lote, funciones, permisos, léxico global y
cola/STOP conservados. Método y discrepancia de preparación constan en ambas
revisiones de auditoría y las ocho decisiones. No se infirieron especie,
tinción, escala o intervalo de recolección. Los ocho registros separados de
una muestra siguen pendientes; no se les transfirió la técnica.

La primera comprobación local posterior al commit omitió el incremento esperado
de una asociación de muestra; también consultaba todos los eventos del request
mientras esperaba sólo dos revisiones. Se conservó el fallo y se completó una
verificación **de sólo lectura**, comprobando dos revisiones, ocho reprocesos
y un evento de lote. No se repitió la escritura ni se cambió el SQL aplicado.
Verificación final: 12:42:22 UTC. No se ejecutaron suites formales.

Artefactos en `collectors/artifacts/lab-method-baar-20261029/`:
`observation-summary.json`, `rollback-recovery.json`, `apply-send-attempt.json`,
`apply-result.json`, `apply-readback.json`, `applied-verified.json`,
`verification-correction.json` y snapshots anteriores/posteriores.
La [extensión aislada](proposals/20261029-literal-lab-method/render_baar_method.py)
conserva estos atributos. **No ejecutar esta revisión con el renderer genérico
ni añadirla a la cola global**. Fixture y caso acompañante se preservan junto
a la extensión como evidencia del lote aplicado, no como entrada pendiente.

Siguiente acción: elegir otro grupo por frecuencia y evidencia faltante. Ampliar
interpretación global de métodos sigue sujeto a propuesta D-006 concreta.
Inventario posterior completo a las12:44:06UTC: **739 grupos / 4,026 pendientes**,
con cuatro páginas, agregado antes/después estable y cola/STOP conservados.
Recibos en `collectors/artifacts/catalog-next-20261029/`; no se reconstruyó
memoria ni se aprobó otro grupo mediante esa lectura.

## Diagnóstico inicial, anterior a la aplicación

La [investigación anterior](CATALOG_RESUME_20261028.md) retiene dos grupos SD de
ocho filas: una muestra sin técnica propia y tres muestras con microscopía
explícita. Se conserva la discrepancia entre título de tres muestras y preparación
genérica que menciona otras cantidades; no se adopta como instrucción de Pruevia.

## Hallazgo de la lectura actual

`health.lab_service_definitions` tiene un campo de texto `method`, pero las
guardas del resolvedor comprueban los métodos reconocidos mediante
`health.service_methods` y el léxico de consulta. Escribir sólo ese campo de
texto no acredita que el motor distinga la técnica solicitada.

La consulta actual devuelve un solo grupo de métodos, electromiografía,
utilizado por dos servicios. El léxico de tipo método contiene dos frases,
ambas para electromiografía. No hay código aprobado ni frase de microscopía
en esas tablas. La búsqueda acotada de canónicos activos por bacilo, BAAR o
microscopía tampoco encontró vecinos; no sustituye una revisión completa de
colisiones antes de un lote futuro.

Recibos de sólo lectura:
`collectors/artifacts/baar-method-research-20261029/{contract,receipt}.json`.
Se revisó también el contrato del esquema y el uso de métodos en la migración115.
No se ejecutaron suites ni se crearon conceptos, aliases o reglas nuevas.

## Próxima implementación y comprobación

Preparar una propuesta aislada que conserve método, muestra y cantidad en
definición, evidencia y resolución. Debe comprobar variantes de PCR, cultivo,
otras técnicas/muestras/cantidades, negación y nombres existentes antes de
considerar aplicación. No completar especie, tinción o protocolo desconocidos.

La ausencia de léxico explícito no demuestra por sí sola que una orden completa
con método literal sea imposible de incorporar. El siguiente paso acotado es
preparar un renderer aislado para esta definición propia, conservando el método
en `lab_service_definitions` y `service_methods`, sin modificar funciones ni
léxico global. Observar la identidad completa y las variantes incompatibles
con reversión conforme al procedimiento ordinario D-021/D-022. Si los controles
no distinguen métodos, retener; no activar la definición ni añadir una regla
global como atajo. En este corte inicial aún no se había ejecutado la
observación; el resultado posterior está documentado arriba.

Añadir interpretación global de métodos puede afectar consultas de otros
estudios. Conforme AGENTS/D-006, ese cambio necesita su propuesta concreta y
aprobación antes de ejecutarse o activarse; la autorización ordinaria de datos
no habilita relajar guardas ni publicar una regla clínica global nueva.
No se solicitó aprobación de un cambio todavía sin diff y comprobación suficientes.
Continúan los casos independientes autorizados mientras se prepara esa dependencia.

En el diagnóstico inicial los **16 registros seguían pendientes**. La aplicación
posterior cerró únicamente los ocho con técnica propia explícita.
