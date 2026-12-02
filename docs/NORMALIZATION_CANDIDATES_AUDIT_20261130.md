# Auditoría de candidatos clínicos del triage — 30-nov-2026

## Alcance y resultado

Se investigaron los 19 grupos con sugerencias del informe local de triage de
solo lectura `normalization-triage-production-readonly-20261129-run-03.json`:
32 sugerencias sobre 91 filas (84 filas Salud Digna y 7 de otros proveedores).
La base productiva no se consultó ni modificó durante esta auditoría; no se
aprobaron equivalencias, fuentes, ofertas ni decisiones de publicación.

El resultado semántico no es “19 coincidencias”. Tres grupos ya tienen
conclusiones de identidad nominal: anti-HCV coincide con el concepto y tiene
captura SEMIN, pero la fuente no está aprobada para publicar; TGO coincide por
nombre, pero su registro SEMIN conserva una discrepancia de muestra; y la
densitometría Salud Digna columna/fémur corresponde probablemente al concepto
estándar columna/cadera. En los demás grupos la sugerencia pierde, agrega o deja
sin definir atributos del estudio. El triage sirve para orientar la revisión,
no para convertir similitud léxica en equivalencia.

## Decisión por grupo

| Origen / etiqueta observada | Sugerencia(s) | Resultado de investigación | Siguiente acción concreta |
| --- | --- | --- | --- |
| Salud Digna — anticuerpos anti receptor de acetil colina (8; ID fuente 888655) | Moduladores, bloqueadores, unión/fijadores; además anti-receptor TSH | **Retener.** La etiqueta no indica tipo de anticuerpo; las modalidades de AChR son ensayos distintos y anti-TSH tiene otro blanco. No elegir una variante. | Obtener ficha oficial de ese identificador y saber si el producto mide uno o varios tipos. |
| Salud Digna — anticuerpos cuantitativos anti SARS-CoV-2 (8; ID fuente 869129) | Anticuerpos IgG | **Retener.** “Cuantitativos” no especifica isotipo. Una prueba de anticuerpos tampoco equivale a antígeno/PCR. La fuente oficial localizada de Salud Digna nombra anticuerpos cuantitativos, pero no basta para asignar IgG al registro de ocho sedes. | Revisar la ficha del producto y confirmar isotipo/antígeno medido; mantener método y muestra sólo si constan. |
| Salud Digna — bilirrubinas (8; ID fuente 888347) | Total; directa | **Retener.** Etiqueta plural sin composición: no prueba que incluya sólo directa y total, ni que sean dos órdenes separadas. | Recuperar descripción o desglose del paquete de la fuente; si es panel, definir la composición antes de modelarlo. |
| Salud Digna — colesterol (8; ID fuente 888361) | LDL, HDL, VLDL | **Rechazar las tres como equivalencias únicas.** La etiqueta no declara fracción ni perfil. SEMIN tampoco se resuelve por `COL/CHOL`; véase revisión 77. | Mantener abierto hasta que la ficha de cada producto declare colesterol total o una fracción concreta. |
| Salud Digna — creatinin fosfoquinasa fracción MB (8; ID fuente 868814) | CK/CPK total | **Rechazar.** CK-MB es una fracción específica; CK/CPK sin fracción mide CK total. | Crear/reutilizar concepto CK-MB sólo tras revisar la definición exacta del estudio y atributos de origen; no reutilizar CK total. |
| Salud Digna — isoenzimas de deshidrogenasa láctica (8; ID fuente 888753) | LDH total | **Rechazar.** MedlinePlus distingue medir cada isoenzima de medir la cantidad total de LDH. | Mantener una definición para isoenzimas/fraccionamiento y no mapearla al concepto LDH total. |
| Salud Digna — proteínas totales y relación A/G (8; ID fuente 919292) | Proteínas totales | **Rechazar como equivalencia completa.** La etiqueta agrega una relación albúmina/globulina al analito de proteínas totales. | Confirmar si la fuente comercializa un panel compuesto; representar ambos componentes/relación o dejarlo pendiente. |
| Salud Digna — densitometría ósea de columna y fémur (7; ID fuente 888287) | Columna+cadera; columna lumbar; columna+antebrazo | **Equivalencia nominal probable con columna/cadera.** La captura oficial de Salud Digna dice “columna y fémur”; la preparación aclara que sólo a personas con peso mayor de 120 kg se les realiza densitometría de antebrazo. RadiologyInfo/ACR describe DXA central habitual de columna lumbar/cadera y diferencia el antebrazo periférico. Esto respalda columna/cadera como el estudio estándar y deja antebrazo como excepción de preparación, no como sustituto del candidato. | Preparar asociación limitada a Salud Digna con la captura y hashes conservados; no crear alias para antebrazo ni inferir una oferta actual desde la observación histórica. |
| Salud Digna — panorámica de columna total AP (7; ID fuente 972704) | Panorámica de columna AP | **Retener.** AP es la proyección; “total” agrega alcance anatómico. El nombre del candidato no demuestra que incluya columna completa. | Confirmar campo anatómico del estudio del catálogo y conservar “total” como requisito hasta entonces. |
| Salud Digna — SARS-CoV-2/COVID-19 (6; ID fuente 888902) | Prueba rápida de antígeno | **Retener.** La etiqueta no dice antígeno, rapidez, serología ni PCR. El candidato añade método y tipo de analito. | Recuperar ficha de proveedor. No mostrar este candidato como resolución hasta documentar el método/tipo. |
| Salud Digna — TC de columna cervical (4; ID fuente 762797) | TC simple de columna cervical | **Retener.** La sugerencia agrega “simple”; la etiqueta no afirma ausencia de contraste. Los protocolos de TC cervical pueden variar por contexto clínico. | Confirmar protocolo/contraste en ficha de producto; mantener modalidad y anatomía observadas. |
| Salud Digna — TC de senos paranasales (4; ID fuente 792908) | TC simple de senos paranasales | **Retener.** La sugerencia agrega “simple”. La imagen indicada para senos puede usar o no contraste según el contexto. | Revisar protocolo del producto, sin inferir “simple” por frecuencia. |
| Laboratorios Xonaca — química sanguínea (1; ID fuente `3f5d3fa7…`) | Química básica; ampliada | **Retener ambas.** La página oficial del proveedor enumera presentaciones de 5, 6, 12, 24, 27 y 35 elementos. El registro no identifica cuál es ni su composición. | Resolver primero el ID de producto y elementos incluidos; no seleccionar por la palabra genérica. |
| SEMIN — anticuerpos anti-hepatitis C totales, inmunocromatografía (1) | Anticuerpos totales contra hepatitis C | **Equivalencia nominal respaldada por captura oficial local.** El RAW y el detalle capturado del producto `5899` dicen anticuerpos totales anti-HCV; la inmunocromatografía y el suero quedan como evidencia del producto, no se infieren al canónico. La captura es de 13-sep-2026 y no acredita vigencia comercial actual ni oferta publicable. | Candidato apto para preparar un alias limitado a SEMIN cuando se satisfaga el gate de política de fuente; conservar método y suero en la evidencia de esa fuente. No crear oferta ni precio. |
| SEMIN — antígeno SARS-CoV-2 (1) | Antígeno nasal, prueba rápida | **Candidato parcialmente respaldado; falta confirmar “rápida”.** La captura oficial del 13-sep identifica proteínas de membrana del virus, isopado nasofaríngeo y resultado en 2 h. Eso apoya antígeno y muestra nasal, pero el plazo no demuestra un método rápido. | Revisar la definición del método de SEMIN ID `5987`. Si no usa “rápida” como método declarado, usar un concepto de antígeno nasal sin añadir ese calificador. |
| SEMIN — colesterol (1) | LDL, HDL, VLDL | **Rechazar las tres como equivalencias únicas.** Ficha SEMIN ID `5726`: `sinAcro: (COL/ CHOL)`, suero y título genérico; esos datos no expresan fracción ni total. Resultado ya documentado en revisión 77. | Esperar ficha con componente medido; no repetir la consulta de abreviatura `sinAcro` sin una hipótesis nueva. |
| SEMIN — resonancia magnética de pierna contrastada (1) | Angiorresonancia de pierna derecha/izquierda con contraste | **Rechazar ambas como resolución automática.** La fuente no dice angiografía ni lateralidad; ambas sugerencias añaden atributos clínicos. “Contrastada” no prueba que sea MRA. | Obtener ficha SEMIN ID `5895` y aclarar modalidad vascular/lado. Conservar sin resolver hasta entonces. |
| SEMIN — testosterona (1) | Total; libre | **Retener ambas.** La captura oficial confirma suero y sala de análisis sanguíneos, pero el título y descripción no declaran total ni libre. El tipo de muestra no resuelve la fracción. El caso genérico ya constaba como abierto en el historial de revisión. | Revisar si existe una definición analítica del producto SEMIN ID `5652`; resolver sólo si declara la fracción. |
| SEMIN — transaminasa glutámico oxalacética (1) | AST/TGO | **Nombre equivalente, registro de proveedor retenido por contradicción.** TGO corresponde al nombre de AST, pero la ficha SEMIN ya revisada asocia el producto con orina estéril mientras clasifica el servicio como análisis sanguíneo. No convertir esa observación en una oferta de AST urinaria ni cambiar la muestra a suero. | Resolver la contradicción directamente con ficha/catálogo del proveedor. El nombre se puede reconocer en búsqueda; el registro comercial no queda aprobado por eso. |

## Evidencia clínica y de origen reutilizada

- [MedlinePlus: CK total y CK-MB/isoenzimas](https://medlineplus.gov/lab-tests/creatine-kinase-test/) explica CK total y formas CK-MM/CK-MB distintas.
- [MedlinePlus: isoenzimas LDH](https://medlineplus.gov/spanish/pruebas-de-laboratorio/examen-de-isoenzimas-de-la-lactato-deshidrogenasa-ldh/) separa fraccionamiento de LDH de LDH total.
- [MedlinePlus: anticuerpos COVID-19](https://medlineplus.gov/ency/article/007773.htm) indica que anticuerpos señalan respuesta previa/vacuna y no diagnostican por sí solos infección actual; [CDC/MedlinePlus: tipos de pruebas COVID](https://medlineplus.gov/covid19testing.html) separa pruebas virales (antígeno/PCR) de serología.
- [Mayo Clinic Laboratories: AChR modulador](https://www.mayocliniclabs.com/test-catalog/Overview/610029) distingue ensayos AChR de unión, bloqueo y modulación; [AChR de unión](https://prd1.mayocliniclabs.com/test-catalog/overview/8338) documenta el tipo específico.
- [RadiologyInfo: DXA](https://www.radiologyinfo.org/en/info/dexa) explica medición central en cadera y columna y equipos periféricos de antebrazo; [criterios ACR/RSNA para densidad ósea](https://www.radiologyinfo.org/en/info/acs-osteoporosis-and-bmd) separan columna/cadera de antebrazo.
- [RadiologyInfo: TC de columna](https://www.radiologyinfo.org/en/info/spinect) e [imagen de senos](https://www.radiologyinfo.org/en/info/acs-sinonasal-disease) muestran que la elección de contraste depende del contexto; no permiten inferir el protocolo del producto Puebla.
- [MedlinePlus: hepatitis C](https://medlineplus.gov/ency/article/000284.htm) distingue anticuerpos de PCR/genotipo. La ficha del nombre candidato no demuestra el método SEMIN; hace falta contrastar el ID de proveedor.
- [Lab Xonaca: química sanguínea](https://labxonaca.com/services/quimica-sanguinea/) enumera seis tamaños de paquete (5–35 elementos), pero el registro RAW genérico no identifica el paquete contratado.
- SEMIN colesterol y renina: [revisión local 77](CATALOG_RESEARCH_77_20261022.md), con evidencia oficial de API y hash. Para TGO, testosterona genérica, bilirrubinas y otros retenidos: [operación Puebla, revisión clínica 11–13](PUEBLA_LOCAL_OPERATION_20261009.md). Estos registros previos son evidencia de la investigación hecha entonces, no una ficha actualizada de cada producto.
- Captura oficial SEMIN ya conservada en `collectors/artifacts/semin-catalog-puebla-live/semin-catalog-puebla/bf7282c5-9aee-44d7-bb5c-f61bc278b2ae/raw_records.jsonl`, observada el 13-sep-2026: producto `5899` declara anticuerpos totales anti-HCV por inmunocromatografía y suero; `5987` declara antígeno, proteínas de membrana, isopado nasofarín y plazo de 2 h; `5895` declara resonancia de pierna contrastada, región anatómica de pierna, sin angiografía ni lateralidad; `5652` declara testosterona y suero, sin fracción. Los precios de esas capturas están marcados como referencia no verificada y no se usaron en esta auditoría. La herramienta web no pudo abrir los endpoints individuales en esta revisión; los hallazgos SEMIN de este punto proceden de ese snapshot local, no de una consulta en vivo.
- Captura Salud Digna de `888287`: `collectors/artifacts/live/salud-digna-puebla/e6037a75-fb7c-47a2-8037-c142fdee7d43/raw_records.jsonl`, observada el 28-ago-2026, SHA-256 `d07b31d676ac9c017fdca1c531473c411ee652327cea4ec53562d20f5d950b4f`. El texto del producto es “DENSITOMETRIA OSEA DE COLUMNA Y FEMUR”; su preparación especifica antebrazo para personas con peso mayor de 120 kg. El concepto candidato existente es Ruiz `DENSITOMETRÍA ÓSEA COLUMNA Y CADERA (1)` en `database/fixtures/catalog_golden_v1.json`. Referencia clínica: [RadiologyInfo/ACR-RSNA: densidad mineral ósea](https://www.radiologyinfo.org/en/info/acs-osteoporosis-and-bmd).

## Implicación para el algoritmo

La auditoría apoya mantener el comportamiento actual del triage: mostrar candidatos
para inspección y explicar qué palabra/atributo falta, sin que el puntaje fuzzy
decida el estudio. Las siguientes mejoras útiles son mecánicas y acotadas:

1. Incorporar bloqueos de atributos para CK-MB/CK total, isoenzimas/LDH total,
   antígeno/anticuerpo, fracción (testosterona/colesterol), lateralidad y
   simple/contrastada.
2. Hacer visible el calificativo que impide aceptar una sugerencia, incluso
   cuando el porcentaje léxico sea alto.
3. Separar tres estados en el informe: posible equivalencia nominal, conflicto
   de atributos clínicos y evidencia comercial insuficiente.
4. Densitometría columna/fémur puede pasar a preparación de asociación de
   proveedor con el concepto de columna/cadera; conservar la excepción de
   antebrazo como condición de la captura, sin cambiar la oferta comercial.
5. Anti-HCV total puede pasar a preparación de alias limitado al proveedor con
   la captura ya conservada; antes de publicar oferta, mantener el gate de
   política de fuente y la revisión independiente.

**Corrección aplicada (30-nov, posterior a la auditoría).** Causa: la comparación
de atributos era unidireccional; sólo rechazaba cuando el candidato perdía o
contradecía un calificador de la etiqueta, nunca cuando lo *añadía* (colesterol →
LDL, TC → simple, testosterona → total). `normalization_triage.py` ahora rechaza
`candidate_adds_unstated_specificity` y reconoce fracción (total/libre/directa/
LDL/HDL/VLDL/MB/isoenzimas), clase de analito (anticuerpo/antígeno/PCR), modo de
ensayo de receptor, método «rápida», relación (rel A/G), muestra nasal, alcance
«ampliada», fémur y blanco del receptor (acetilcolina ≠ TSH). Los términos ya
aprobados (exact/alias con score 1.0) quedan exentos y se corrigió también su
rechazo previo por `no_shared_core_terms` (p. ej. `bh`), que hacía fallar dos
pruebas existentes. Lectura productiva sólo lectura del 30-nov
(`collectors/artifacts/normalization-triage-production-readonly-20261130-run-04.json`):
707 grupos / 3,770 filas, sugerencias 19 → 2 grupos (anti-HCV total SEMIN y
TGO/AST), las dos respaldadas arriba; ninguna sugerencia nueva. Densitometría
columna/fémur queda rechazada por anatomía (fémur ≠ cadera literal): su asociación
sigue por la vía manual descrita. Pruebas: collectors sin los cuatro módulos que
requieren `psycopg` en el entorno usado. No se escribieron datos ni aliases.

**Lotes solicitados (1-dic).** Anti-HCV SEMIN: definición e informe en
`collectors/artifacts/catalog-review-20261201-anti-hcv-semin/` (revisión
`20261201:01`, alias limitado a SEMIN hacia `a4b7818f…`, suero como atributo del
contexto). La fixture no se generó: `prepare_researched_alias_review.py` requiere
la sesión del CLI de Supabase (`Supabase CLI:supabase`), ausente en este equipo.
No encolar mientras la política de fuente SEMIN siga `review_required`.
TGO SEMIN 5746: **no se prepara**; la captura sigue declarando «Orina / Recipiente
esteril» en un producto clasificado como análisis sanguíneo (contradicción ya
retenida el 9–11-oct). Requiere confirmación del proveedor. Densitometría Salud
Digna 888287: **no se prepara con este flujo**; el preparador sólo admite
`lab_test` y el importador de imagen sigue pendiente de D-006.

La auditoría original no modificó código ni el criterio de decisión. El siguiente
paso de investigación es verificar las fichas oficiales Salud Digna de los grupos
retenidos y, para SEMIN, aclarar si `5987` declara un método rápido. El corte
global del backlog sigue siendo el del 29-nov descrito en
[CURRENT_STATE](CURRENT_STATE.md); esta auditoría no vuelve a contar pendientes.
