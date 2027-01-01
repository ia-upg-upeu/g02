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

## Decisiones del complemento CP3 — 31/12/2026

| Decisión | Alternativa | Justificación |
|---|---|---|
| Mantener checkpoint 108 | Elegir por resultados B02 | Menor pérdida registrada en validación, sin seleccionar por el banco comparativo. |
| Conservar E01 y E03 | Reemplazar E01 por E03 | Mayor alerta crítica pese a mejor latencia; no se acredita superioridad global. |
| Reportar B02 como desarrollo | Etiquetarlo prueba independiente | Revisión asistida y ausencia de independencia acreditada. |
| Añadir eval/ y configuración | Publicar respuestas o datos brutos | Trazabilidad sin publicar material restringido. |
| Reservar evaluación independiente | Usar B02 para confirmar CP4 | Evitar selección y confirmación con los mismos casos. |

## CP4 R5
Se incorpora FAISS real, k=3, umbral 0.45; se compara con TF-IDF. Se mantiene QLoRA con verificación de citas y respaldo determinista, sin nueva precisión predictiva ni uso asistencial.

## CP4 R6 — decisiones del 01/01/2027

| Fecha | Tema | Alternativas | Decisión y motivo |
|---|---|---|---|
| 01/01/2027 | Recuperación | TF-IDF, FAISS, fusión | RRF conserva ambos criterios; k=3, umbral semántico 0.45, empate léxico; bancos B04/B05 de desarrollo. |
| 01/01/2027 | Uso del adaptador CP3 | LLM en toda respuesta / solo ambigüedad | QLoRA selecciona citas en ambigüedad, JSON verificado; cálculos y modelos no dependen del texto generativo. |
| 01/01/2027 | Predicción | CP2 original, medianas, RF, XGB, CatBoost, LightGBM | CP2 referencia; LightGBM L1 candidato con contexto. No promoción por sesgo/P90. |
| 01/01/2027 | Datos | Cohorte amplia / triaje–alta en tópico | Cohorte estricta, sin hospitalización, interconsulta, trauma shock ni observación; cortes temporales y exclusión de fuga. |
| 01/01/2027 | Publicación | Incluir artefactos y datos / separar | Código y métricas globales en Git; modelos, catálogo y detalle operativo bajo custodia privada. |
| 01/01/2027 | Seguridad | Red / loopback | Loopback, guardas locales, pruebas; autorización institucional y validación prospectiva pendientes. |
