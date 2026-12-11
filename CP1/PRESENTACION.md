# CP1 — Presentación integrada

**SIAGE-IA: Sistema Inteligente de Analítica y Gestión de Emergencia basado en Inteligencia Artificial**

**Título del proyecto:** Integración de inteligencia artificial generativa a la predicción de la permanencia posterior al triaje en Tópicos de Emergencia del HNGAI.

**Integrantes:** Manuel Torres Zarate y César Antonio Jara Ortiz.

**Presentación:** 06/12/2026 — 5 minutos.

## Estructura de la exposición

1. SIAGE-IA: ampliación de la investigación predictiva de permanencia mediante inteligencia artificial generativa.
2. Triaje, atención en tópicos y alta médica: recorrido del episodio asistencial.
3. Ejemplo hipotético: si el triaje se registra a las 10:00 y el alta médica ocurre a las 13:00, la permanencia total es de 180 minutos. No corresponde a un paciente real ni a un resultado experimental.
4. Cohorte: conjunto de episodios seleccionados mediante criterios comunes.
5. Problema: consulta e interpretación de las estimaciones de permanencia T0 y T+60 y sus limitaciones.
6. Propuesta: el predictor calcula y el asistente explica. La integración efectiva corresponde al CP4.
7. Modelo Qwen, ajuste fino mediante ejemplos y recuperación documental mediante RAG.
8. Fundamento científico: QLoRA, Dettmers et al. (2023). https://arxiv.org/abs/2305.14314
9. Separación de datos predictivos, dataset generativo y corpus documental.
10. Viabilidad técnica comprobada mediante un piloto QLoRA en CPU con ocho ejemplos artificiales, un paso de optimización, 5,01 GiB de memoria máxima y 15 pruebas unitarias satisfactorias. Evaluación definitiva pendiente.
11. Cronograma: CP2 11/12, artículo científico 20/12, CP3 25/12, CP4 01/01 y entrega final 09/01.
12. Cierre de la presentación.

## Documentación complementaria

- [Guion de sustentación](GUION.md)
- [Resultados del piloto](RESULTADOS_PILOTO.md)
- [Evidencia experimental JSON](evidencia/piloto_qlora.json)
- [Artículo científico base](ARTICULO_MODELO.md)

El PowerPoint editable se conserva localmente. La publicación de documentación institucional está condicionada a la autorización correspondiente.