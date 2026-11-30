# Puebla: once centros y unidades rurales, identidad46

Aplicación única y verificación independiente terminada el **29-oct-2026,
04:25:01 UTC** (28-oct, 22:25 de Puebla). Operación local ordinaria D-021/D-022
contra la base productiva compartida `ymtcmfgwuzdqtsbuvzqf`.

## Incorporación

Once agrupaciones independientes `verification_pending` y once sedes `pending`.
Nombre, domicilio, coordenadas y clasificación DENUE conservados. Los nombres
distintos de CLUES quedan en la investigación, sin sustituir el nombre de sede
ni asignar operador actual. Website NULL en las once, sin sitio propio acreditado.

| DENUE | Nombre DENUE / localidad | Domicilio DENUE | CLUES |
| --- | --- | --- | --- |
| 3502410 | Centro de Salud / San Esteban Cuautempan | Calle Miguel Hidalgo SN | PLIMB000486 |
| 3494782 | Centro de Salud 1 Núcleo Básico General Felipe Ángeles / San Pablo de las Tunas | Avenida 16 de Septiembre SN | PLIMB000981 |
| 3293439 | Clínica de Salud Rural de Ocotlán / Ocotlán de Betancourt | Calle Venustiano Carranza SN | PLIMB003035 |
| 9541490 | Unidad de Salud IMSS Bienestar Temextla | Calle 2 Poniente SN | PLIMB003863 |
| 3437582 | Clínica de Salud SSA / San Cristóbal Tepeteopan | Calle Miguel Hidalgo SN | PLIMB003945 |
| 3264559 | Centro de Salud / San Jerónimo Ocotitlán | Avenida Reforma Sur SN | PLIMB005362 |
| 3528847 | Unidad Médica Rural IMSS / Atlequizayan | Calle Guadalupe Victoria SN | PLIMS001916 |
| 3429692 | Clínica Unidad Médica Rural / Jopala | Calle Vicente Suárez SN | PLIMS002126 |
| 3495833 | Unidad Médica Rural San Pedro Yeloixtlahuaca | Calle Guadalupe Victoria SN | PLIMS002645 |
| 3472990 | Unidad Médica Rural / Soltepec | Avenida Reforma SN | PLIMS002715 |
| 3278485 | Unidad Médica Rural IMSS Bienestar Tochimilco | Calle Libertad SN | PLIMS003292 |

La tabla facilita la lectura; la fixture y los RAW conservan las cadenas fuente
exactas, incluidas sus grafías y nombres completos. Tres sedes mantienen tipo
`office` por clase 621112 y ocho `clinic` por clase 621116.

Los nombres con SSA, IMSS o IMSS Bienestar son texto histórico DENUE. La
institución declarada por CLUES no demuestra sucesión, red legal u operador
actual; ninguna de estas unidades se agrupó bajo una marca institucional.
Las agrupaciones son candidatos administrativos, no once nuevas entidades
jurídicas verificadas. No se acreditaron operación actual, acceso, estudios,
horarios, precios, disponibilidad o derechohabiencia.

## Investigación y procedencia

Se investigó individualmente la diferencia entre nombres genéricos de centro,
clínica o unidad rural y las denominaciones de localidad de CLUES. En cada
pareja coinciden entidad, municipio y localidad —códigos y nombres normalizados—,
código postal, tipo de vía y vía. DENUE declara exterior vacío/letra SN y CLUES
SIN NÚMERO; no se convirtió un número desconocido en SN. Interiores vacíos;
asentamientos y descriptores conservados sin homologación.

Cuautempan mantiene San Esteban Cuautempan como localidad; General Felipe
Ángeles mantiene San Pablo de las Tunas. No se cambiaron localidades para
hacer coincidir un título. El nombre de referencia de San Jerónimo Ocotitlán
incluye dos núcleos básicos, que no se transfirieron como composición de servicios.
SSA frente a IMB y el nombre IMSS Bienestar frente a IMS en Tochimilco quedan
documentados sin resolverlos como operador actual.

Las once claves completas de dirección investigadas tienen una sola pareja;
sin binding previo ni sede registrada en la zona revisada de ±0.005°. Se
releyeron los RAW remotos y hashes, política aprobada y corrida DENUE completa
`f406e330-28ad-47de-9bf4-77debaa55cff`; todos coinciden con la investigación.
Fuente INEGI del 20-may-2026, capturada el 9-oct, sin afirmar vigencia comercial hoy.

Se reutilizó el [XLSX oficial CLUES de agosto](https://gobi.salud.gob.mx/historico_clues/ESTABLECIMIENTO_SALUD_202608.xlsx?v=1.1)
fijado por SHA256 `5a1cfbe7062b41d9e51249aa4b5fc8a1e623e935882e97fb5f0aac797165c95b`.
La extracción recorrió 64,450 filas nacionales y 3,779 de Puebla; once claves
emitidas, sin faltantes ni duplicados. No hubo nueva descarga del XLSX ni
incorporación de CLUES como fuente de ingesta. Su estado mensual no se convirtió
en operación actual de la sede.

## Ejecución y comprobación

Se reutilizaron el renderer de identidades y el procedimiento de envío único
de identidad45, ajustando sólo fixture, marcador y conteos esperados. No se
modificaron funciones clínicas, permisos, esquema o políticas.

- ROLLBACK observado y recuperación lógica independiente a las 04:24:00 UTC.
  Cero sesiones marcadas y cola/STOP intactos. Sólo el tamaño físico de base
  queda fuera de la comparación lógica; las demás guardas se conservan.
- Nuevo snapshot igual al recuperado antes del commit. Marcador guardado y un
  solo envío definitivo, sin replay.
- Cliente independiente confirmó once marcas, sedes, bindings, observaciones
  y auditorías exactos. Nombres, domicilios, clase, coordenadas y estados previstos.
- Marcas y sedes anteriores íntegras; hashes de bindings, observaciones y
  auditorías ajenos iguales. RAW, catálogo clínico, ofertas, precios, disponibilidad,
  funciones, permisos y otros grupos protegidos conservados. Cero sesiones.

| Indicador | Antes | Después verificado |
| --- | ---: | ---: |
| Agrupaciones / sedes | 218 / 304 | 229 / 315 |
| Conceptos activos | 568 | 568 |
| Favorables / pendientes | 3,354 / 4,034 | 3,354 / 4,034 |
| Ofertas activas / migraciones | 234 / 117 | 234 / 117 |

No hubo estudios u ofertas nuevos, despliegues o suites formales. La incorporación
es persistente en la base productiva, con verificación comercial pendiente.

## Artefactos, recuperación y continuación

Fixture: [provider-identity-review-20261029-01.json](../database/data/provider-identity-review-20261029-01.json),
SHA256 `09721f2ebc6f7dc40968b42401205e8122e7488adf21b67c0db02821aa50d67d`.
Directorio ignorado `collectors/artifacts/identity46-research-20261029/`:
hipótesis, lectura vigente, extracción, decisiones individuales, preparación,
SQL, marcadores, snapshots y `applied-verified.json`. Las fases ya enviadas
no deben ejecutarse de nuevo. Un vínculo futuro se corrige con revisión
compensatoria acotada y conservando evidencia, sin borrar registros.

El agente clínico se detuvo por límite de uso; no queda ejecutando investigación
en segundo plano. El trabajo continúa con el agente principal. Siguiente acción:
estudios representables, evidencia comercial propia y candidatos privados aún
sin corroboración; no convertir cantidades de identidades en cobertura comercial.
