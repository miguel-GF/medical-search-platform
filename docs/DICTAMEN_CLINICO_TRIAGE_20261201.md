# Dictamen clínico de los casos del triage — 1-dic-2026

Resumen breve. Detalle y fuentes: [auditoría del 30-nov](NORMALIZATION_CANDIDATES_AUDIT_20261130.md).
Los lotes marcados como aplicados ya están en la base productiva.

## Ya hecho

- Triage corregido: sugerencias erróneas 19 → 2.
- Keep-alive de Supabase activo (GitHub Actions, dos veces al día). Probado.

## Lotes APLICADOS (2-dic, `applied_verified`)

| Lote | Contenido | Filas |
|---|---|---|
| `reviewed-aliases-20261201-01.json` | Anti-HCV SEMIN → anticuerpos totales hepatitis C | 1 |
| `reviewed-aliases-20261201-02.json` | D-031: colesterol → **Colesterol total** (concepto nuevo), testosterona SEMIN → total, AChR → unión | 18 |
| `reviewed-aliases-20261202-01.json` | D-032: TGO SEMIN → AST, sin muestra | 1 |
| `reviewed-aliases-20261202-02.json` | 10 estudios nuevos Salud Digna: anticardiolipina, transglutaminasa, gliadina, Leptospira, parotiditis, Chikungunya, Aspergillus y Coccidioides (IgG/IgM o IgG/IgA combinados), CK-MB e isoenzimas LDH | 80 |
| `reviewed-aliases-20261203-01…05.json` (3-dic) | 39 estudios nuevos Salud Digna: coagulación (anticoagulante lúpico, antitrombina III, cofactor de ristocetina, factor VIII antigénico, proteína S), autoinmunidad (anti-GAD, antifosfolípidos, LKM, RNP, células LE, factor reumatoide), serología (FTA-ABS IgG/IgM, hepatitis E), PTH, G6PD, IGRA, carga viral VIH, cariotipos, electroforesis, cadenas ligeras, catecolaminas, metanefrinas, microalbuminuria, prueba de embarazo, entre otros | 315 |
| `reviewed-aliases-20261203-06…21.json` (3-dic, ronda 2) | 140 órdenes de laboratorio de Salud Digna, SEMIN y otros laboratorios: serologías, cultivos, curvas, coagulación, inmunología, genética, paneles multiplex; alias de proveedor a conceptos existentes (MuSK, captación T3, estrona, PCR COVID, prueba de embarazo, cadenas ligeras) | 806 |

Aplicados con el ejecutor oficial (ensayo con rollback, commit, lectura final): 1,221 registros en total. Quedan 496 estudios (2,549 registros): 394 son imagen y esperan la aprobación D-006 del paquete de imagen. Comprobación independiente: 1 anti-HCV, 9 colesterol total, 1 testosterona total, 8 AChR unión, 1 AST. Sin ofertas ni precios.
Recibos en `collectors/artifacts/catalog-review-20261201-*/preparation/`.
Convenciones de imagen (TC simple, panorámica) esperan el importador de imagen.

## Casos claros (dictamen experto)

| Estudio | Equivale a | Qué lo frena |
|---|---|---|
| Anti-HCV totales (SEMIN) | Anticuerpos totales contra hepatitis C | Iniciar sesión en Supabase + aprobar la fuente SEMIN |
| TGO (SEMIN) | AST. La muestra «orina» es un error de captura de SEMIN | Tu aprobación: ligarlo a AST **sin muestra** |
| Densitometría columna y fémur | Densitometría columna y cadera | Falta el importador de imagen (D-006) |
| Colesterol (sin más) | Colesterol total | Tu aprobación de la regla de convención |
| Testosterona (sin más) | Testosterona total | Ídem |
| Anti-receptor de acetilcolina | Ensayo de unión | Ídem |
| Panorámica de columna total AP | Panorámica de columna AP | Ídem |
| TC columna cervical / senos paranasales | Versión simple | Ídem (confianza media-alta) |
| CK-MB, isoenzimas LDH, proteínas + A/G, bilirrubinas | Estudios nuevos (no ambiguos) | Solo crear el concepto; ya está permitido |

## Sin solución sin la ficha del laboratorio

Química sanguínea genérica, SARS-CoV-2 genérico, anticuerpos SARS-CoV-2
cuantitativos y RM de pierna contrastada (falta lado).

## Decisiones pendientes del usuario

1. **Regla de convención clínica — APROBADA (D-031, 1-dic)**: colesterol → total,
   testosterona → total, AChR → unión, TC sin calificador → simple y
   panorámica total = panorámica. Alias limitados al laboratorio y marcados como
   convención. Cambia una regla vigente, por eso requiere aprobación (D-006).
2. **Excepción de TGO — APROBADA y aplicada (D-032, 2-dic).**
3. **Iniciar sesión**: hecho el 1-dic.
4. **Fuentes SEMIN y Salud Digna (permiso legal)**: no hay permiso escrito de
   estos laboratorios para reutilizar su catálogo/precios ([auditoría 29-nov](PRODUCTION_BACKLOG_AUDIT_20261129.md#revisión-de-condiciones-públicas-de-uso)).
   Afecta **publicar ofertas y precios**, no aplicar estos lotes: los lotes sólo
   enseñan nombres (alias), igual que los lotes de octubre-noviembre aplicados
   con D-021. Opciones: pedir permiso escrito a cada laboratorio (recomendado),
   consultar al abogado o asumir el riesgo como dueño.

Con 1–3 se preparan todos los lotes con evidencia y vista previa SQL, sin
aplicarlos hasta tu revisión.
