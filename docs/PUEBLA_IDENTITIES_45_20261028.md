# Puebla: once centros de salud con domicilio explícito sin número

Aplicación única y verificación independiente terminada el **28-oct-2026 a las
14:02:45 UTC**. Operación ordinaria D-021/D-022 con herramientas locales contra
la base productiva compartida `ymtcmfgwuzdqtsbuvzqf`.

## Incorporación y límites

Se añadieron once agrupaciones independientes `verification_pending` y once
sedes `pending`. El nombre literal y la dirección de cada sede proceden de
DENUE; la etiqueta de agrupación añade su municipio para distinguir nombres
genéricos. No se asignó operador actual ni se agruparon bajo IMSS, IMSS-Bienestar
o SSA. Se conservan las palabras institucionales presentes en el nombre
histórico, sin convertirlas en una afirmación de pertenencia legal actual.

| DENUE | Localidad / municipio | Domicilio DENUE | Referencia CLUES |
| --- | --- | --- | --- |
| 3265925 | Santa María Nenetzintla / Acajete | Avenida Insurgentes Sur SN | PLIMB000013 |
| 3516988 | San Juan Tejupa / Atzitzihuacán | Calle Melchor Ocampo SN | PLIMB000346 |
| 3499228 | Chigmecatitlán | Avenida Guadalupe SN | PLIMB000800 |
| 3498825 | Huatlatlauca | Calle Reforma SN | PLIMB001022 |
| 9703718 | Xaltepec / Huauchinango | Calle Agustín Melgar SN | PLIMB001116 |
| 3533092 | Santiago Alseseca / Tecamachalco | Calle 2 Poniente SN | PLIMB002463 |
| 3495639 | Las Lomas / Zacapoaxtla | Calle Venustiano Carranza SN | PLIMB003373 |
| 3295701 | Jicolapa / Zacatlán | Calle Moctezuma SN | PLIMB003460 |
| 8120033 | San Francisco Tepeyecac / San Martín Texmelucan | Calle Iztaccíhuatl SN | PLIMB004196 |
| 3487868 | San Francisco / Xiutetelco | Calle Miguel Hidalgo SN | PLIMB006214 |
| 3307150 | San Sebastián Villanueva / Acatzingo | Calle Jalisco SN | PLIMB006943 |

Tres sedes conservan tipo `office` por clase DENUE 621112; ocho conservan
`clinic` por clase 621116. No se convirtieron en laboratorios. Website NULL en
las once, sin atribuir un directorio oficial como si fuera su página propia.

Estas identidades no prueban operación actual, acceso a pacientes, horarios,
servicios, disponibilidad o derechohabiencia. **No se añadieron ofertas,
estudios ni precios por estos establecimientos.**

## Hipótesis y evidencia

La investigación anterior de domicilios numerados había excluido estas filas.
La nueva pregunta fue si ambos registros declaraban expresamente ausencia de
número, conservando el resto de componentes coincidentes. DENUE mantiene
`numero_ext` vacío y `letra_ext: SN`; CLUES declara `SIN NÚMERO`. No se interpretó
un exterior desconocido como si fuera SN ni se completó un número.

En cada una de las once parejas coinciden entidad, municipio y localidad por
código, código postal, tipo de vía y vía normalizada; interiores vacíos. El
nombre CLUES identifica el centro de salud de esa localidad y corrobora el
nombre DENUE, a veces genérico. Asentamientos literales y discrepancias de
descripción se conservaron sin homologación. Hay una sola pareja en la clave
completa de dirección investigada, sin bindings anteriores ni sedes existentes
en la zona revisada de ±0.005° de las coordenadas DENUE.

Se releyeron los RAW remotos completos, hashes y política aprobada de la corrida
DENUE `f406e330-28ad-47de-9bf4-77debaa55cff`; todos coinciden con la investigación.
La descarga DENUE es del 20-may-2026 y se capturó el 9-oct; esto no acredita
vigencia comercial en octubre.

El [XLSX oficial CLUES de agosto](https://gobi.salud.gob.mx/historico_clues/ESTABLECIMIENTO_SALUD_202608.xlsx?v=1.1)
se reutilizó desde la captura local fijada por SHA256
`5a1cfbe7062b41d9e51249aa4b5fc8a1e623e935882e97fb5f0aac797165c95b`.
La extracción de hoy recorrió 64,450 filas nacionales y 3,779 de Puebla;
emitió once claves, sin faltantes ni duplicados. No se afirma nueva descarga
del XLSX hoy. Se usaron campos de identidad como corroboración histórica, sin
incorporar CLUES como nueva fuente de publicación ni transferir su institución
o estado mensual a un operador actual.

El candidato DENUE 3509927, centro de salud de Venustiano Carranza, quedó
retenido: tres parejas comparten la clave completa de dirección y hay una sede
registrada en el entorno revisado. Esa sede es un establecimiento distinto;
no se fusionaron por proximidad ni se eligió una de las tres parejas.

## Operación y comprobación

El preparador mantuvo la revisión fuera de `database/data` hasta verificar su
aplicación. No se modificó el renderer de identidades, funciones clínicas,
esquema, permisos o políticas. Se mantuvo un solo escritor remoto, coordinado
con el agente del catálogo para evitar alterar sus snapshots.

1. Observación provisional enviada una vez; recibo de once identidades seguido
   de ROLLBACK. Un cliente independiente confirmó recuperación lógica íntegra,
   cero sesiones marcadas y cola/STOP intactos a las 14:01:19 UTC.
2. Nuevo estado leído antes del commit, igual al recuperado. Se excluyó sólo el
   tamaño físico de base de la comparación, porque no determina recuperación
   lógica; las demás comprobaciones se conservaron.
3. Marcador persistido antes del envío y un solo commit, sin replay.
4. Cliente independiente confirmó once marcas, sedes, bindings DENUE,
   observaciones y auditorías exactos, nombres, direcciones, clasificación,
   coordenadas y estados previstos.
5. Todas las marcas y sedes anteriores quedaron idénticas. Se conservaron hashes
   de bindings, observaciones y auditorías ajenos; RAW, datos clínicos, precios,
   ofertas, disponibilidad, funciones, permisos y otros grupos protegidos
   permanecieron sin cambios. Cero sesiones de la operación y STOP/cola intactos.

| Indicador | Antes de identidad45 | Después verificado |
| --- | ---: | ---: |
| Agrupaciones de proveedores / sedes | 207 / 293 | 218 / 304 |
| Conceptos activos | 568 | 568 |
| Favorables / pendientes | 3,354 / 4,034 | 3,354 / 4,034 |
| Ofertas activas / migraciones | 234 / 117 | 234 / 117 |

No hubo despliegue de Workers ni suites formales ejecutadas. La incorporación
es persistente en la base productiva; no fue sólo una propuesta local.

## Artefactos y continuidad

Fixture aplicada: [provider-identity-review-20261028-01.json](../database/data/provider-identity-review-20261028-01.json),
SHA256 `6e5b8dbe55ef6c25972689ced6c63ac41c80a25949d3beeace805e63a44d83d2`.
Directorio ignorado `collectors/artifacts/identity45-research-20261028/`: hipótesis
y retención, lectura remota completa, extracción CLUES, decisiones individuales,
preparación, SQL, marcadores de intento, snapshots, recibos y
`applied-verified.json`. No ejecutar de nuevo las fases ya enviadas.

Para corregir un vínculo futuro se requiere una revisión compensatoria acotada
que conserve evidencia; no borrar registros ni reenviar el mismo lote.
Siguiente trabajo: continuar estudios pendientes desde
[el corte clínico](CATALOG_RESUME_20261028.md), investigar candidatos aún sin
corroboración y obtener evidencia comercial propia antes de atribuir servicios.
