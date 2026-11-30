# Catálogo: reanudación del 28-oct-2026

**Corte aplicado posterior,13:55:29 UTC:** once filas incorporadas: ocho de
cultivo paraVibrio cholerae y tres coproparasitoscópicos con cantidades1/2/3
conservadas por separado;568 conceptos,3,354 favorables y4,034 pendientes.
234 ofertas conservadas.
Envíos únicos y comprobaciones independientes completados. Detalle y límites al
final; el inventario inicial siguiente precede esas aplicaciones.

## Corte comprobado

Proyecto Supabase compartido/productivo `ymtcmfgwuzdqtsbuvzqf`, PostgreSQL17.6.
Inventario completo terminado a las **13:19:15 UTC** (07:19 de Puebla).
Lectura por páginas y UUID, con igualdad del estado agregado antes/después y
cola local intacta. No se ejecutaron escrituras remotas, suites, migraciones,
publicaciones ni cambios de funciones. El STOP de la cola global se conservó.

| Indicador | Antes | Después de esta investigación |
| --- | ---: | ---: |
| Marcas / sedes |207 /293|207 /293|
| Conceptos activos |564|564|
| Favorables / pendientes abiertos |3,343 /4,045|3,343 /4,045|
| Ofertas activas / migraciones |234 /117|234 /117|
| Históricos no_match separados |946|946|

El inventario contiene **744 grupos**,1,351 términos y memoria reconstruida de
67 revisiones aplicadas. El algoritmo existente clasificó los4,045 contextos
como `needs_source_evidence`; ninguno fue reutilización exacta aprobada.
Reconocer una sugerencia o un concepto existente no cerró casos. La lectura
posterior de representación volvió a consultar los contadores anteriores.

La revisión66 ya documentó22 grupos frecuentes/176RAW retenidos; las revisiones
75 y77 ya comprobaron campos omitidos de cinco productos SEMIN. Se reutilizaron
esas decisiones para escoger una hipótesis distinta: buscar la información
clínica que las fichas Chopo cargan después del HTML, en productos específicos
sin esa investigación documentada. No se trasladaron definiciones de otros
laboratorios al producto propio.

## Evidencia nueva: indicaciones Chopo omitidas de la captura histórica

Se releyeron tres RAW productivos completos y se capturaron sus fichas oficiales
Puebla. Las tres devuelvenHTTP200 y conservan el SKU exacto. El HTML contiene
configuración pública `x-magento-init` que declara una llamadaGET a
`redegal_indicaciones/indicaciones/indicacionesprocedimientosbyarray`, con el
SKU y laboratorio45 codificados. Se ejecutaron esas tres llamadas declaradas,
sin inventar identificadores ni parámetros. Todas devolvieronHTTP200.

La captura usaTLS con validación nativa de certificados y el transporte existente
que validaIP pública, límites de bytes y origen. Robots propio se consultó;
la comprobación inicial mediante `urllib.robotparser` fue incompleta: no interpretó
el comodín de `Disallow: /*?` y devolvió permiso para las llamadas con consulta.
Esa respuesta no acredita permiso de automatización. Se conservaron las capturas
realizadas y **no se repitieron llamadas AJAX** al detectar el límite. Su
automatización queda retenida; la herramienta acotada posterior añade bloqueo
conservador de esas reglas. No hubo acceso a resultados, cuentas ni datos de pacientes.
Las instrucciones de la ficha son evidencia de la fuente, no recomendaciones
médicas emitidas por Pruevia.

| Producto y fila pendiente | Dato adicional observado | Decisión |
| --- | --- | --- |
| [EMMA18136](https://www.chopo.com.mx/puebla/emma-marcador-de-inmunohistoquimica), `1a53f6c8-5813-57a4-886c-b9e7b97c28f5` | Pide entregar bloque de parafina e información clínica/histopatológica; el procedimiento figura temporalmente no disponible. | Conserva material histológico. No expandirEMMA aEMA/antígeno epitelial por aproximación: la ficha no declara esa diana. Pendiente. |
| [Desmina18125](https://www.chopo.com.mx/puebla/desmina-marcador-de-inmunohistoquimica), `b260282d-a5a9-5511-acd6-9bee263e77ad` | Pide bloque de parafina e información clínica/histopatológica; procedimiento temporalmente no disponible. El título declara inmunohistoquímica. | Identidad candidata: desmina por inmunohistoquímica en material histológico de bloque de parafina. Conservar método/material; no convertir a determinación sérica ni a anticuerpos circulantes. No aplicada. |
| [Anfetaminas séricas20183](https://www.chopo.com.mx/puebla/cuantificacion-de-anfetaminas-en-suero), `fbbde7ac-4559-57ee-ae7a-35a992f799a7` | Sólo indica que no requiere preparación especial; procedimiento temporalmente no disponible. | Falta composición exacta del conjunto de anfetaminas y carácter del ensayo. No inferir metanfetamina,MDMA/MDA, tamiz o confirmación. Pendiente. |

La frase de procedimiento no disponible es un campo informativo de esa sección;
no acredita que el estudio comercial completo esté indisponible. Tampoco el
botón de compra prueba disponibilidad en una sucursal. No se tocaron ofertas,
precios ni estados comerciales.

El HTML actual clasifica ambos marcadores como Histopatología; el RAW histórico
deEMMA conservaba Infectología. Es evidencia de enrutamiento diferente, no una
razón para corregir la identidad clínica ni sobrescribir elRAW.

## Impedimento concreto y preparación siguiente

La lectura remota actual confirmó que existe el código de muestra `tissue`
(Tejido), y que `health.lab_service_definitions` tiene campos `method` y `system`.
La existencia de ese código no demuestra que represente cualquier bloque de
parafina: la ficha no explicita órgano, biopsia frente a bloque celular ni fijador.
La búsqueda acotada de nombres/aliases activos por desmina/inmunohistoquímica/
epitelial/anfetaminas/metanfetaminas/EMMA no encontró vecinos. Esta búsqueda no
sustituye la comprobación completa de colisiones previa a un futuro lote.

El renderer existente limita nuevas muestras a suero,plasma,orina,heces,saliva
y moco nasal; no admite `tissue`. Además inserta definiciones sin `method` y
sus atributos fuente sólo aceptan muestra explícita en elRAW histórico. En este
caso el dato nuevo está en una respuesta propia separada: no se puede fingir
que ya venía en elRAW para superar la guarda. No se usóNULL u `other` para
omitir tejido/parafina o inmunohistoquímica.

Se preparó `desmin-proposal.json` **fuera de database/data**, sin identidad de
lote ejecutable ni SQL enviado. Define la diana/método/material conocidos y
los requisitos para una futura implementación acotada:

1. Determinar si el material documentado admite `tissue` o necesita una
   representación más específica; no asumirlo desde el registro de muestras.
   Preparar soporte de método/material en el importador conservandoSQL de lotes
   existentes y funciones clínicas compartidas.
2. Vincular evidencia enriquecida alSKU18125 y laboratorio45 mediante cuerpo,
   URL, fecha yhash; conservarRAW histórico e indicaciones originales separados.
3. Conservar la forma de material «bloque de parafina» en el concepto y su
   evidencia; no inferir formol, clon, órgano, resultado o escala desde otras fuentes.
4. Revalidar colisiones/estado vigente, observar enrollback el nombre completo,
   alias limitado aChopo y variantes de método/material/negación; comprobar
   recuperación independiente antes de considerar aplicación ordinaria.
5. Retener si el motor confunde métodos o pierde material. Una modificación de
   funciones compartidas requeriría su propuesta y aprobación crítica propia.

ParaEMMA falta primero una definición propia que explicite la diana. Para20183
falta composición/tipo del ensayo. Otra definición genérica en internet no
resuelve esas preguntas. El nuevoendpoint es una vía reproducible para enriquecer
otros productos propios que tengan una pregunta clínica concreta; no aprueba
equivalencias ni habilita un rastreo general sin límites.

## Artefactos y continuidad

Directorio local ignorado: `collectors/artifacts/catalog-resume-20261028/`.
Incluye `refresh.py`, observación, paginación, memoria, triage, pendientes completos,
RAW original de tres productos, HTML/cuerpos AJAX y sus recibosSHA256,
`representation.json`, propuesta de desmina, recibo de investigación y planificación.
`manifest-final-v2.json` fija hashes de la evidencia final; la versión inicial
se conserva como corte previo a precisar que bloque de parafina no demuestra
por sí solo biopsia frente a bloque celular. Los scripts de lectura conservan
marcadores que impiden sobrescribir observaciones previas.

**Resultado de la investigación inicial Chopo: cero cierres, cero conceptos
nuevos y cero ofertas nuevas.** Hay evidencia primaria nueva de material histológico y una dependencia del
importador identificada; no se presenta como cobertura conseguida. Siguiente
paso: preparar el soporte acotado de desmina con esas guardas; continuar casos
independientes si su observación no conserva método/material. El objetivo de
cobertura clínica/comercial permanece abierto.

## Lote independiente aplicado: cultivo para Vibrio cholerae

El usuario reactivó el objetivo de resolver estudios; se revisaron D-021/D-022
y se escogió un grupo independiente de ochoRAW, sin investigación previa localizada.
Su preparación propia declara una muestra de heces. La captura Salud Digna de
hoy confirma el mismo título y preparación del producto888589 de MunicipioLibre.
No se ingirió esa captura ni se trasladaron precios nuevos.

Se creó **Cultivo de Vibrio cholerae en heces**, ID
`fe6cca16-b821-5d81-8ed1-e682cf3cc0af`, componente `Vibrio cholerae culture`,
muestra existente `stool` y alias completo limitado aSalud Digna. El procedimiento
cultivo queda escrito en nombre/componente conforme al contrato de órdenes de
cultivo ya existente. No se infieren medioTCBS, serogrupoO1/O139, toxigenicidad,
antibiograma, PCR, propiedad, escala, duración, LOINC o resultado. No se confunde
con el coprocultivo genérico existente, cuya identidad no garantiza ese organismo.

La fuente propia se conserva en `vibrio/own-source-current.json`, con pin del
artefacto original y manifiesto. La referencia primaria
[CDC](https://www.cdc.gov/cholera/php/laboratories/cholera-clinical-detection.html)
distingue cultivo y métodos moleculares; sus atributos adicionales no se
trasladan al productoSaludDigna.

El preparador existente releyó las ocho filas/RAW, colisiones, alcance,
ledger y posibles contextos exactos ajenos; no encontró adicionales. Fixture:
[reviewed-aliases-20261028-01.json](../database/data/reviewed-aliases-20261028-01.json),
SHA256 `a0a90d0689743bcef59e4627cb6f66d8269590c9837cbe559dd2da95f41e1752`.

La observación transaccional terminó enROLLBACK y examinó24 consultas públicasSQL
y24 delcore con proveedor. El canónico completo resolvió; el alias limitado aSD
resolvió en su contexto. Las22 variantes de otros organismos, procedimientos,
muestras, seriesx2/x3, negación, antibiograma yO1/O139 no seleccionaron el nuevo
concepto como resuelto. Un cliente nuevo confirmó snapshot protegido idéntico,
cero sesiones marcadas y ledger `not_applied` antes de aplicar. No se ejecutó
una suite ni se acredita recorridoHTTP/JWT con estas observacionesSQL.

**Aplicación única verificada a las13:42:28 UTC.** Marcador persistido antes del
envío, SQL auditado enviado una vez, commit y ledger `already_applied` comprobados
desde otro cliente. Ocho decisiones y ocho candidatos exactos nuevos de puntuación1;
hash de todos los candidatos ajenos idéntico al anterior. LosRAW completos y
sus hashes originales quedaron intactos. Estado protegido de funciones,
permisos, políticas, triggers, fuentes, identidades, precios, disponibilidad y
ofertas conservado. Cola global ySTOP idénticos antes/después; sin despliegue
deWorkers ni nuevas ofertas. El concepto activo quedó en la base productiva
compartida y disponible al resolvedor; no fue una incorporación sólo local.

| Indicador | Antes del lote | Después comprobado |
| --- | ---: | ---: |
| Conceptos activos |564|565|
| Favorables |3,343|3,351|
| Pendientes abiertos |4,045|4,037|
| Marcas / sedes |207 /293|207 /293|
| Ofertas activas / migraciones |234 /117|234 /117|

Filas realmente resueltas:

```text
2e0203f3-9849-5e70-957f-1483fc1d30f8
570234fe-baaa-5aec-bfb0-e61a2cf0fafc
66310304-9135-58a4-98cf-00a45788a600
7a1832c7-65d6-58ed-8c3a-0f5aa2ae5970
7b7c1d95-40b2-5063-9fe2-fa7ba2816005
7d4c3f5e-1493-54fb-b367-ef51604ca2b1
bedaea78-8907-543f-84d4-fadd82bce71f
cef7d881-73bd-5ab3-8935-0d3303fee1c5
```

Recibos locales bajo `collectors/artifacts/catalog-resume-20261028/vibrio/`:
preparación, observación/recuperación, marcador único, aplicación y verificación,
snapshots protegidos y candidatos dentro/fuera del lote. La aceptación inicial
del verificador ya incluye el delta de candidatos, evitando el incidente del78.
No se reenviará la fixture.

FIT se consideró como posible siguiente grupo, pero la memoria de revisión56
ya retiene ochoSD: FIT no demuestra escala cualitativa; el canónicoSEMIN existente
sí exige detección cualitativa. El título actual no resuelve esa diferencia y
no se repitió captura ni se creó una equivalencia genérica para eludirla.
Siguiente acción: inventario/memoria posterior al lote, continuar grupos claros
representables y trabajar por separado las dependencias de método/material.
Ocho cierres de identidad no acreditan ocho ofertas o nueva cobertura comercial.

Inventario posterior completo terminado **13:46:59 UTC**:743 grupos/4,037 pendientes,
1,353 términos y68 revisiones aplicadas en memoria; cero pendientes reutilizables
exactos aprobados. Estado agregado y cola iguales antes/después. Recibos bajo
`collectors/artifacts/catalog-resume-20261028/after-vibrio/`. Este corte describe
la base después de los ocho cierres y no vuelve a aprobarlos.

## Segundo lote aplicado: coproparasitoscópico de una muestra

Ficha primaria propia [SEMIN5692](https://semindigital.com/semin-api/api/v3/catalog/informacion-catalogo/5692),
HTTP200: título completo de muestra única y heces coinciden con elRAW histórico.
No se traduce el plazo de entrega a duración de colección. El primer transporte
seleccionóIPv6 público y recibió rechazo antes deHTTP; una captura acotada por
IPv4 público validado conservóTLS,Host/SNI y límites. Robots propio200 declara
Allow:/ sin comodines de rutas. Se conservaron cuerpos/recibos completos.

Se creó **Examen coproparasitoscópico de una muestra de heces**, ID
`b4e164e7-bcd8-5bb9-ae13-4ede997eebfb`; una muestra escrita en nombre/componente,
`stool` ytime_aspectNULL. No se infieren tinción, concentración, organismos
incluidos, sensibilidad, número de preparaciones, escala oLOINC. Las órdenes
de dos y tres muestras permanecieron separadas y sin cerrar durante este lote.

Observación real24 públicasSQL/24core, conROLLBACK y recuperación independiente:
nombre/alias correctos;22 vecinos de otra cantidad, métodos, muestras y negación
no resolvieron al nuevo concepto. La orden genérica sin cantidad devolvió
únicamente candidato ambiguo público. No se consideró resuelta por sugerencia.

**Aplicación única verificada13:51:29.936912 UTC**: fila
`0230a6b4-c587-5af7-ab17-9b84df3c87fe` resuelta y candidato exacto nuevo de puntuación1.
Ledger `already_applied`; candidatos ajenos idénticos porhash; dos filas hermanas
de series2/3 conservaron su estado. Snapshot protegido,RAW/permisos/funciones,
ofertas ySTOP/cola íntegros.566 conceptos,3,352 favorables,4,036 pendientes,
207marcas/293sedes,234ofertas/117migraciones. Sin despliegue deWorkers.
El concepto activo está disponible en la base productiva compartida.

Fixture [reviewed-aliases-20261028-02.json](../database/data/reviewed-aliases-20261028-02.json),
SHA256 `64ecde08e3a80897f9411e0204cc9261fe816e1e5dbe68930153c69fbde3bacb`.
Recibos y observaciones en `collectors/artifacts/catalog-resume-20261028/copro-single/`.
No se ejecutaron suites ni se crearon ofertas. Siguiente grupo concreto:
productos propios5690/5691, sólo si conservan cantidades2/3 por separado y superan
controles cruzados de serie/muestra/método/negación antes de cualquier aplicación.

## Tercer lote aplicado: series de dos y tres muestras

Fuentes propias [SEMIN5690](https://semindigital.com/semin-api/api/v3/catalog/informacion-catalogo/5690)
y [SEMIN5691](https://semindigital.com/semin-api/api/v3/catalog/informacion-catalogo/5691),
HTTP200, títulos y heces coincidentes con losRAW. Se crearon dos conceptos
separados: **Examen coproparasitoscópico seriado de2 muestras de heces**
(`b76fde80-1676-500c-bbcc-4ede7335c8a2`) y **Examen coproparasitoscópico seriado
de3 muestras de heces** (`2ed52cab-5e59-5001-81fe-d6798142f24f`). Cantidades
escritas en nombre/componente, muestra`stool`,time_aspectNULL. No se infieren
días consecutivos/alternos,24horas ni intervalos desde plazos de entrega.

La observación real30 públicasSQL/30core terminóROLLBACK. Cada canónico resolvió
sólo su cantidad y cada alias su proveedor; las otras cantidades1/4/5,
calificadoresx2/x3, métodos/muestras incompatibles y negación no seleccionaron
ninguno de los nuevos conceptos como resuelto. El genérico sin cantidad quedó
como candidato ambiguo público. La orden de una muestra conservó su identidad.
Recuperación independiente íntegra, cero sesiones y ledger `not_applied`.

**Aplicación única verificada13:55:29.860748 UTC:** dos filas resueltas,
`599bc3f4-1efe-5091-9c7f-c35ff36cfa8a` (dos muestras) y
`b1435c21-d0fd-5c3d-bdad-77e057d8a57c` (tres muestras), cada una con su candidato
exacto propio de puntuación1. Ledger `already_applied`; candidatos ajenos
idénticos porhash;RAW y estado protegido conservados. Cola/STOP íntegros y sin
despliegue deWorkers ni ofertas nuevas. Los conceptos activos están disponibles
en la base productiva compartida.

Fixture [reviewed-aliases-20261028-03.json](../database/data/reviewed-aliases-20261028-03.json),
SHA256 `61e90cbfb0a06c86482287070fdf8cf0a1251861a07aef21e8050a6dde337fe9`.
Artefactos `collectors/artifacts/catalog-resume-20261028/copro-series/`.
No se ejecutaron suites. **Acumulado de esta reanudación:11filas realmente
resueltas,4conceptos,4aliases y0ofertas nuevas.**568conceptos,3,354favorables,
4,034pendientes,207marcas/293sedes,234ofertas/117migraciones en ese instante.
No se afirma nuevo inventario completo de grupos o memoria después de las series;
el último completo anterior fue743grupos/68revisiones, después deVibrio.

Escritor remoto liberado al terminar el lote; sin sesiones pendientes.
La investigación siguiente BAAR permanece de sólo lectura mientras se procesa
por separado identidad45, para no invalidar snapshots con escrituras simultáneas.

## Investigación siguiente retenida: BAAR en orina

Se reconsultaron16RAW SD y se cotejaron con los dos productos de la captura
oficial de hoy, sin cambiar datos remotos. Cada grupo conserva ocho contextos
y título/preparación propios iguales entre capturas:

| Orden escrita porSD | Atributos conocidos | Impedimento concreto |
| --- | --- | --- |
| BAAR EN ORINA1MUESTRA | Orina,una muestra,diana escritaBAAR. | Falta técnica propia. No transferir microscopía del producto de tres muestras ni convertir automáticamente enPCR/cultivo. |
| BAAR EN ORINA(MICROSCOPIA)3MUESTRAS | Orina,microscopía,tres muestras. | Importador actual no conserva un campo de método explícito; su guarda local ahora rechaza campos adicionales en vez de descartarlos. No omitir microscopía para ingresar la orden. |

La preparación del segundo producto recomienda genéricamente3–5muestras para
esputo y7–10para orina. Se conserva literalmente junto al título de tres muestras;
no se convierte esa recomendación en cantidad de la orden, instrucciones médicas
dePruevia, duración o una identidad compartida con esputo. La discrepancia se
deberá mantener visible en cualquier futura revisión del proveedor.

[CDC](https://www.cdc.gov/tb/hcp/testing-diagnosis/clinical-and-laboratory-diagnosis.html)
distingue examen de bacilos ácido-alcohol resistentes,cultivo/identificación y
amplificación de ácidos nucleicos. No se infiere especieM.tuberculosis,reactivo
Ziehl-Neelsen/auramina,escala,resultado o protocolo desde esa referencia.

Artefactos: `collectors/artifacts/catalog-resume-20261028/baar-urine/` contiene
16RAW completos,cotejo fuente actual,hallazgos y propuesta aislada no ejecutable
para la orden de tres muestras. Cero fixtures nuevas,cero observaciones con
escritura y cero cierresBAAR. Para una muestra falta definición propia de técnica;
para tres falta conservar método y observar después controles de cantidad,
muestra,técnica y negación con escritor exclusivo. No se reinicióSTOP ni se
abrió un segundo escritor mientras identidad45 estaba en preparación.

## Tres detalles propios SEMIN: hipótesis nuevas y retenciones fechadas

Después de liberar el escritor de los tres lotes se investigaron campos propios
no consultados en las revisiones anteriores. Cada detalle se solicitó una vez
por ID delRAW, sin copiar variantes de otros laboratorios;HTTP200, título y
muestra completos iguales a losRAW reconsultados. Transporte público acotado
conIPv4 validado,TLS yHost/SNI conservados; robots del mismo día reutilizado.

| Producto / observaciónUTC del28-oct | Evidencia nueva | Decisión y condición de siguiente revisión |
| --- | --- | --- |
| [Grasas en heces5693](https://semindigital.com/semin-api/api/v3/catalog/informacion-catalogo/5693),14:05:01 | sinAcro=`NA/`; beneficio de malabsorción y muestraheces, sin propiedad/escala. | Una fila retenida. Falta definición propia cualitativa/cuantitativa/esteatocrito; el tamaño de una nuez no decide el ensayo. |
| [TGO5746](https://semindigital.com/semin-api/api/v3/catalog/informacion-catalogo/5746),14:07:21 | sinAcro=`(Aspartato aminotransferasa / TGO / AST)`; conserva orina y categoría de análisis sanguíneos. | Una fila retenida. La incongruencia está también en la fuente actual, no se atribuye alcollector. Falta aclaración/corrección propia; no sustituir orina por suero. |
| [Estrona5460](https://semindigital.com/semin-api/api/v3/catalog/informacion-catalogo/5460),14:08:20 | sinAcro=`NA / ESTRONA`, sinE1; beneficio aún escribe estrógenos totales. | Una fila retenida. No aclara el conflicto de revisión48; falta definición analítica propia o corrección del beneficio. |

No se renovó unhold antiguo sin evidencia nueva: los tres cuerpos y campos
omitidos son observaciones actuales propias confecha/URL/hash, distintas de una
referencia genérica del analito. No contienen el dato que permitiría cerrar las
ambigüedades. No hubo fixtures, observaciones con escritura o cierres adicionales.
Recibos,RAW/cuerpos y`findings.json` están en `semin-fat/`,`semin-tgo/` y
`semin-estrone/`, bajo el directorio de esta reanudación. Cada hallazgo fijaSKU,
fecha y condición útil para evitar repetir la misma petición sin otra hipótesis.
