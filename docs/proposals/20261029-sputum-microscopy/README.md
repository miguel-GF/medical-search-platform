# Extensión de datos para microscopía en esputo

**Aplicada y verificada,29-oct-2026**. [Resultado y límites](../../BAAR_SPUTUM_20261029.md).

`render_sputum.py` renderiza exclusivamente dos órdenes propias Salud Digna con
fuente y RAW fijados. Conserva microscopía, esputo y dos/tres muestras por separado,
añade el tipo de muestra explícito y registra preparación/discrepancia en decisiones
y auditoría. No ejecuta SQL, crea reglas globales o interpreta órdenes inéditas.

Las copias de fixture y caso son evidencia de la preparación ya aplicada, no
entradas pendientes. El renderer exige originales y captura en artefactos locales.
**No reenviar ni mover la fixture a `database/data` o a la cola genérica**:
el renderer genérico no escribe la asociación de método.

La incorporación de `sputum` es un dato de referencia para estas identidades;
no añadió frases al léxico global ni modificó funciones compartidas. Interpretación
global nueva requiere su propuesta D-006. La comprobación acredita67consultas y
conservación de569nombres; no prueba toda variante posible ni cobertura comercial.
