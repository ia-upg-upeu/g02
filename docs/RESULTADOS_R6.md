# Resultados del fortalecimiento R6

**Evaluación retrospectiva sobre datos previamente examinados; no evaluación independiente ni prospectiva.**

La unidad de análisis es el episodio elegible de centro 002, desde triaje hasta alta médica en tópicos. Se requiere vínculo consistente entre triaje, atención y alta; se excluyen episodios con pasos por localizaciones fuera del catálogo permitido dentro del acto vinculado (incluidas salas de observación). El cambio de alcance modifica la población evaluada y explica en parte por qué los MAE originales recalculados difieren de los históricos de CP2. No debe interpretarse esa diferencia entre cohortes como mejora del modelo.

## Flujo de cohorte

| Periodo | T0 elegibles | Abiertos a T+60 |
|---|---:|---:|
| 2025 | 72,857 | 52,107 |
| Q1_2026 | 18,614 | 13,274 |
| Abr_Sep_2026 | 39,708 | 28,361 |

Ajuste enero–septiembre 2025; selección octubre; calibración noviembre–diciembre, con alta antes de los cortes indicados. Enero–marzo y abril–septiembre 2026 se presentan por separado; toda la ventana ya había sido examinada. No se empleó como entrada la duración final, resultado de exámenes, alta, ni solicitudes posteriores al corte. Conteos previos: triajes registrados, no ocupación real ni capacidad instalada; cobertura calendaria de solicitudes no implica completitud operativa. No se incorporó personal, camas, hospitalización ni interconsultas.

## Comparación pareada (MAE, minutos; menor es mejor)

| Horizonte | Periodo | n | CP2 | Mediana estratificada | LightGBM | Reducción vs CP2 | IC95% diferencia candidato−CP2 (min) |
|---|---|---:|---:|---:|---:|---:|---|
| T0 | Q1_2026 | 18,614 | 205.01 | 190.93 | 188.62 | 7.99% | -17.72 a -15.12 |
| T0 | Abr_Sep_2026 | 39,708 | 183.60 | 167.17 | 166.42 | 9.36% | -18.08 a -16.25 |
| T60_triaje | Q1_2026 | 13,274 | 249.90 | 228.21 | 221.23 | 11.47% | -30.83 a -26.42 |
| T60_triaje | Abr_Sep_2026 | 28,361 | 222.29 | 194.72 | 191.50 | 13.85% | -32.25 a -29.32 |
| T60_solicitudes | Q1_2026 | 13,274 | 244.29 | 226.47 | 214.43 | 12.22% | -32.81 a -27.01 |
| T60_solicitudes | Abr_Sep_2026 | 28,361 | 217.52 | 193.57 | 186.46 | 14.28% | -32.97 a -29.42 |

Bootstrap por persona, 1.000 réplicas; incertidumbre descriptiva de diferencia pareada, sin borrar la naturaleza retrospectiva del estudio. La selección se efectuó en 2025 con MAE; candidatos de mediana global/estratificada, bosque aleatorio, XGBoost, LightGBM, CatBoost. Los tres elegidos por MAE son LightGBM L1 con contexto. No se justifica una promoción automática, en especial frente al benchmark simple estratificado.

## Riesgo de subestimación y cola del error (abril–septiembre 2026)

| Horizonte | Sesgo original | Sesgo candidato | P90 error original | P90 error candidato | R² original | R² candidato | Cobertura residual candidato |
|---|---:|---:|---:|---:|---:|---:|---:|
| T0 | -13.33 | -79.67 | 349.23 | 340.59 | 0.052 | 0.030 | 82.14% |
| T60_triaje | 11.34 | -86.66 | 401.17 | 418.56 | 0.026 | 0.016 | 82.70% |
| T60_solicitudes | 11.99 | -82.42 | 378.46 | 392.70 | -0.014 | 0.036 | 82.75% |

Sesgo = predicción menos observación. El candidato subestima más y en T+60 empeora el P90 absoluto; R² sigue bajo. La banda residual de radio calibrado nominal 80% no es intervalo clínico individual ni garantía de cobertura futura. La interfaz utiliza la banda histórica del original y permite comparación artificial explícita del candidato. No se infiere capacidad de planificación por paciente ni se promete alta.

## Recuperación documental: casos artificiales de desarrollo

| Banco | Método | Hit top3 positivos | Top1 positivos | Abstenciones negativas | Correctos |
|---|---|---:|---:|---:|---:|
| B04 | lexical | 13/16 | 13/16 | 8/8 | 21/24 |
| B04 | semantic | 14/16 | 11/16 | 8/8 | 22/24 |
| B04 | hybrid | 15/16 | 15/16 | 8/8 | 23/24 |
| B05 | lexical | 7/8 | 7/8 | 8/8 | 15/16 |
| B05 | semantic | 8/8 | 7/8 | 7/8 | 15/16 |
| B05 | hybrid | 8/8 | 8/8 | 8/8 | 16/16 |

B04 heredado y B05 redactado para desarrollo; sin evaluación humana externa. Solo se permite seleccionar citas del corpus verificado; el LLM no calcula ni cambia predicciones.

## Decisión

**R6 es candidato técnico de investigación, no versión asistencial autorizada.** La evidencia muestra avance medible, pero exige revisar sesgo por tópico y permanencias largas, evaluar en una ventana futura no utilizada, asegurar datos de disponibilidad real al corte, verificar seguridad y autorización institucional. Las métricas históricas de CP2 se conservan como referencia de la población original y no se mezclan con esta reevaluación.

Evidencia pública: [benchmark agregado](../CP4/evidencias/benchmark_R6_agregado.json) y [evaluación RAG](../CP4/evidencias/rag_R6.json).
