# Inventario y diccionario académico
Fuentes: reportes secundarios de triaje, tópicos y solicitudes diagnósticas del HNGAI. Seis ZIP, 43 archivos de datos (13 CSV, 30 TXT) y dos directorios internos; aproximadamente 354 MB comprimidos. Coincidencia SHA-256 y CRC comprobada contra manifiesto original. No equivale a reconstrucción de cohortes. Los nombres, hashes, conteos de episodios y métricas institucionales detallados se preservan en el paquete local para revisión autorizada.
Acceso restringido; autorización de reutilización declarada, formalización y divulgación pendientes. Los originales no se publican.

| Variable | Tipo/significado | Horizonte |
|---|---|---|
| EDAD | Edad, años | T0 |
| SEXO | Sexo registrado, categórica | T0 |
| PRIORIDAD | Codigo de prioridad registrado en triaje; dominio sujeto a validacion de la cohorte predictiva | T0 |
| TOPICO_DESTINO | Destino registrado | T0 |
| HORA_TRIAJE | Hora registrada | T0 |
| DIA_SEMANA | Día derivado | T0 |
| MES | Mes calendario | T0 |
| FIN_SEMANA | Indicador derivado | T0 |
| GRUPO_60 | NINGUNO, LAB, IMG, LAB+IMG | T+60 |
| Permanencia | Minutos hasta alta médica | Desenlace posterior |
| Tiempo restante | Permanencia menos 60 min | Desenlace posterior |

T0 usa fecha-hora registrada en triaje, no fin de triaje. T+60 aplica a episodios aún abiertos tras 60 minutos; categoría expresa solicitudes válidas vinculadas dentro de la ventana inclusive, no disponibilidad del resultado. NINGUNO no prueba ausencia clínica de exámenes. Claves de enlace no son predictores. Excluir CAS_ADSCRIPCION vigente al extraer, REGRESULTADO, FECHAMODIFICA, identificadores y alta futura. La cohorte está condicionada retrospectivamente al alta; evaluación temporal previa no es prueba nueva.
## Activos distintos
- Predictivo: fuentes y etiquetas cuantitativas de permanencia, no se transfieren al LLM.
- Dataset generativo: JSONL propuesto con id, family_id, scenario_id, instruction, context_id, expected_answer, evidence_ids, task_type, split, is_artificial y reviewer_status. Meta 600 ejemplos, 480/60/60; aún no construido. Revisiones humanas y adjudicación; separar familias y escenarios.
- Corpus RAG: documentos autorizados, document_id, version, sección/página, fecha y hash. Sin identificadores ni respuestas reservadas. Base operacional separada de solo lectura.
