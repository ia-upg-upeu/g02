# Registro de decisiones — SIAGE-IA

| Fecha | Decisión | Alternativas consideradas | Justificación |
|---|---|---|---|
| 2026-12-04 | Ampliar la investigación predictiva de permanencia del HNGAI mediante IA generativa | Desarrollar un asistente independiente | Aprovechar los modelos predictivos existentes y mantener la continuidad científica. |
| 2026-12-04 | Seleccionar Qwen2.5-1.5B-Instruct | Modelos de lenguaje de mayor tamaño | Compatibilidad con los recursos computacionales disponibles y licencia Apache 2.0. |
| 2026-12-04 | Aplicar QLoRA | Ajuste fino completo y LoRA convencional | Reducir los requerimientos de memoria y facilitar la adaptación del modelo. |
| 2026-12-04 | Incorporar RAG | Utilizar únicamente el modelo generativo | Respaldar las respuestas mediante información documental verificable. |
| 2026-12-04 | Conservar los predictores T0 y T+60 | Sustituirlos por estimaciones generativas | Preservar la metodología y los resultados de la investigación original. |
| 2026-12-04 | Evaluar cuatro configuraciones experimentales | Evaluar únicamente el sistema integrado | Identificar el aporte individual y combinado del ajuste fino y RAG. |
| 2026-12-04 | Ejecutar un piloto QLoRA en CPU | Entrenamiento mediante GPU | Comprobar la viabilidad técnica con los recursos disponibles. |
| 2026-12-04 | Restringir la publicación de datos hospitalarios | Publicar los conjuntos completos | Proteger la confidencialidad y respetar las restricciones institucionales. |
| 2026-12-05 | Utilizar el repositorio oficial ia-upg-upeu/g02 | Mantener exclusivamente el repositorio personal | Cumplir el procedimiento académico de entrega y revisión mediante Pull Request. |

Las decisiones metodológicas están sujetas a la revisión del docente y a la validación experimental correspondiente.

## CP2 — Decisiones

- Mantener separados episodios predictivos y ejemplos generativos; usar variables disponibles en cada horizonte.
- Congelar 282 ejemplos de entrenamiento y 52 de validación; separar bancos de evaluación y registrar hashes.
- Mantener las calificaciones históricas asistidas por IA y declarar sus límites; no atribuir revisión independiente.
- Conservar el límite de 512 tokens para evitar truncamiento de las secuencias auditadas.

[Detalle metodológico](../CP2/README.md).
