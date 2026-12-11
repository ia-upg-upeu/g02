# Guion CP1 — máximo 5 minutos

Manuel: diapositivas 1–6 (2:40). César: 7–12 (2:20). Ensayar.

1. Presentamos SIAGE-IA, ampliación de nuestra investigación sobre predicción de permanencia en Emergencia del HNGAI.
2. El triaje establece prioridad. Los tópicos son áreas de atención; el alta médica cierra el episodio estudiado.
3. Como ejemplo hipotético, si el registro de triaje fue a las diez y el alta a la una, la permanencia fue de tres horas. No es solo espera.
4. Una cohorte agrupa episodios bajo las mismas reglas. El estudio utiliza registros de 2025 y abril a septiembre de 2026.
5. Comparamos modelos para estimar el tiempo total al triaje y el restante a los sesenta minutos. El error aún es elevado. Queremos facilitar el acceso a estimaciones y explicar sus límites.
6. El predictor calcula; el asistente explica. Una estimación ilustrativa de tres horas no garantiza una hora de salida. La integración está prevista.
7. Usaremos Qwen. El ajuste fino enseña a responder con ejemplos revisados y RAG recupera documentos de respaldo. No sustituye al predictor.
8. QLoRA de Dettmers y colaboradores permite adaptar modelos con menos memoria. Se aplica a la capa generativa, no a XGBoost. Validación docente pendiente.
9. Reportes reales sustentan la predicción; preguntas y respuestas enseñan al asistente; documentos autorizados respaldan explicaciones. No publicar datos individuales.
10. Probamos ajuste mínimo con ocho ejemplos artificiales en CPU: viabilidad inicial. Compararemos cuatro configuraciones y verificaremos que las cifras del predictor no cambien.
11. CP2 datos y baseline, CP3 ajuste de Qwen, CP4 integración del predictor y RAG. Ambos evaluamos y defendemos.
12. Muchas gracias. Queremos aprovechar la investigación existente mediante una interfaz que permita consultar y comprender sus predicciones.
