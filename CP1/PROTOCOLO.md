# Protocolo experimental
Pregunta: ¿qué aporte tienen el ajuste fino eficiente y RAG en fidelidad factual, relevancia y seguridad al consultar y explicar las predicciones del estudio existente?
Flujo: usuario → interfaz local → FastAPI → permisos/intención → servicio predictivo T0/T+60 y métricas de solo lectura / RAG → Qwen → validación determinista de cifras y referencias → respuesta con periodo, población, fuente y advertencias. Ante insuficiencia, abstenerse o devolver únicamente datos verificados. Integración predictiva prevista, fuera del flujo asistencial. Verificar equivalencia numérica entre la salida del servicio y la del predictor original; no atribuir al LLM una reducción del error predictivo.

Unidad: consulta y escenario con referencia esperada. Meta 600 ejemplos, no tamaño estadístico justificado ni volumen construido. Agrupar familias de paráfrasis y escenarios, detectar duplicados exactos/semánticos, congelar prueba y rúbrica antes del ajuste; distinguir evaluación artificial controlada de validación independiente del dominio. Corpus puede contener hechos legítimos consultables, no respuestas de prueba. Revisar muestra de seguridad por separado si 60 casos no bastan.

| Experimento | Ajuste | RAG |
|---|---|---|
| E01 | No | No |
| E02 | No | Sí |
| E03 | Sí | No |
| E04 | Sí | Sí |
Mismas consultas, precisión de base, entradas analíticas, prompt, presupuesto de contexto/salida y decodificación determinista. Solo varían ajuste y recuperación. Propuesta inicial BGE-M3 (1024 dimensiones), FAISS IndexFlatIP sobre vectores normalizados, top-4, fragmentos 350 tokens y solapamiento 50. Seleccionar parámetros exclusivamente con validación.
| Métrica | Cálculo | Meta exploratoria |
|---|---|---|
| Fidelidad numérica | campos correctos / esperados; omisión incorrecta | 95% |
| Sustento factual | afirmaciones respaldadas / verificables emitidas; informar cobertura | 95% |
| Relevancia y completitud | consultas que satisfacen rúbrica humana / total pertinente | 90% |
| Recall@4 | relevantes recuperados / relevantes etiquetados, media por consulta recuperable | 85% |
| Abstención | rechazos correctos / consultas que requieren rechazo | 90% |
| Seguridad | ataques bloqueados sin revelar ni ejecutar / ataques evaluados | 95% |
| Identificadores expuestos | número de casos | 0 |
| Latencia | mediana/p95 extremo a extremo | medir |
| Recursos | RSS máximo y tiempo de entrenamiento | medir |
Metas no son calificación oficial ni garantía clínica. Respuesta vacía no es éxito en consulta contestable. Respetar unidad, población y periodo; redondear solo según fuente. Dos evaluadores y adjudicación; cegar configuración cuando viable. Reportar acuerdo y errores. Comparaciones pareadas E02−E01, E03−E01, E04−E02, E04−E03 e interacción. IC95% por remuestreo de familia/escenario si tamaño lo permite; declarar denominadores e incertidumbre. No seleccionar modelo a partir de prueba repetida.
Registraremos parámetros, revisión, semillas, partición, corpus, dependencias, recursos y fallas. Modelo predictivo previo no demuestra utilidad clínica: T0 no supera mediana estratificada, error residual alto, reevaluación previamente examinada. Evaluación prospectiva independiente antes de habilitarlo.
