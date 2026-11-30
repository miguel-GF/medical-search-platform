# Consultas públicas reales: muestra y selección, 11-nov-2026

Pruebas no autenticadas al Worker productivo desde el origen de la app,
`https://app.pruevia.com.mx`, con términos de catálogo sin datos personales.
Todas respondieron HTTP 200.

| Búsqueda | Resultado del Worker | Selección explícita |
| --- | --- | --- |
| `biometria` | Una opción: Biometría hemática, marcada ambigua | HTTP 200, `user_confirmed` |
| `hematica` | La misma opción, marcada ambigua | HTTP 200, `user_confirmed` |
| `electrocardiograma` | Reposo, esfuerzo y pediátrico; los tres ambiguos | El primer candidato seleccionado respondió HTTP 200, `user_confirmed`; esto no recomienda reposo |
| `BAAR en orina` | Muestra el candidato BAAR en orina, una muestra | HTTP 200, `user_confirmed` |
| `frotis de sangre` | Muestra el frotis periférico | HTTP 200, `user_confirmed` |
| `orina` | Cero resultados y cero sugerencias | No hay opción para seleccionar |
| `sangre` | Cero resultados y cero sugerencias | No hay opción para seleccionar |

Lectura asociada del catálogo: hoy existen 53 servicios activos con espécimen
explícito `urine` y dos con `blood`. Por tanto, `orina`/`sangre` es una brecha
de búsqueda por muestra y presentación de opciones; no se debe elegir un estudio
arbitrario sólo por la palabra de muestra. Esta conclusión es una inferencia
de las respuestas del Worker y de los campos tipados disponibles.

Siguiente propuesta técnica: una búsqueda de exploración por muestra que liste
estudios y conserve el nombre de cada uno para que la persona elija. Debe usar
la muestra estructurada, paginar la lista y devolver identidad y enlaces a
opciones vigentes; no convertir `orina` o `sangre` en una equivalencia clínica.
Esa capacidad todavía no está implementada ni publicada.

Los términos `orina`, `sangre` y `electrocardiograma` no seleccionaron una
oferta para recomendar. Los resultados directos de búsqueda no prueban
existencia de precio o disponibilidad en todas las sucursales.

