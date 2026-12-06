# CP1 — Definición del proyecto SIAGE-IA

UPeU · Ciencia de Datos · Inteligencia Artificial · Dr. Marcondes Ricarte
Manuel Torres Zarate y César Antonio Jara Ortiz
Entrega: 04/12/2026, 23:59. Presentación: 06/12/2026, 5 minutos + 3 de retroalimentación.

## 1. Problema, cliente y beneficiario
El Hospital Nacional Guillermo Almenara Irigoyen (HNGAI, EsSalud) dispone de reportes de triaje, atención en tópicos y solicitudes diagnósticas. El estudio predictivo previo documenta su integración retrospectiva mediante scripts, tablas y métricas. La interpretación conjunta de estimaciones, referencias y limitaciones requiere consultar distintas salidas técnicas. La propuesta se dirige a responsables de gestión y analistas de Emergencia. Evidencia inicial documental: perfil Prefinal y anexos; no se ha medido el tiempo del proceso actual ni realizado una entrevista específica sobre el asistente. Se validará una tarea con un representante en CP4.

## 2. Solución y alcance
Título: Integración de inteligencia artificial generativa a la predicción de la permanencia posterior al triaje en Tópicos de Emergencia del HNGAI.
Pregunta: ¿cómo contribuyen el ajuste fino eficiente y RAG a consultar y explicar las predicciones del estudio existente con fidelidad, relevancia y seguridad?
Objetivo: integrar y evaluar una capa generativa sobre los modelos predictivos T0 y T+60 existentes. El predictor calcula y Qwen explica; la conexión efectiva está prevista para CP4. Entrada: consulta en español y filtros; procesamiento: predictor reproducible, servicios analíticos deterministas, recuperación documental y Qwen; salida: estimación y explicación verificables con unidades, periodo, población y advertencias. FastAPI y cliente web local; sin decisiones clínicas ni SQL libre. No se afirma reducción del error predictivo.

## 3. Artículo base y modelo
Dettmers, T., Pagnoni, A., Holtzman, A., & Zettlemoyer, L. (2023). QLoRA: Efficient Finetuning of Quantized LLMs. NeurIPS, 36. https://arxiv.org/abs/2305.14314
Artículo propuesto para validación docente y sustentación del 20/12. Se adaptan congelación de pesos, NF4, doble cuantización y LoRA; no se reproduce escala GPU ni optimizador paginado. El apéndice D.2 advierte que adaptar solo q/v no igualó el ajuste completo en su experimento LLaMA-7B/Alpaca; nuestro rank 8 y q/v son un piloto de viabilidad, no una configuración óptima demostrada.
Modelo Qwen/Qwen2.5-1.5B-Instruct, 1.54B parámetros, 28 capas, Apache-2.0, generación de texto y seguimiento de instrucciones. Pesos públicos y ficha: https://huggingface.co/Qwen/Qwen2.5-1.5B-Instruct . SHA de revisión y pesos registrados en la evidencia del piloto. La relación con QLoRA es metodológica. RAG: BGE-M3 y FAISS denso, coseno normalizado, top-4; fragmentos de 350 tokens y 50 de solapamiento, ajustables solo en validación.

## 4. Datos
Reportes institucionales secundarios CSV/TXT de acceso restringido. Seis ZIP verificados contra el manifiesto de auditoría, 43 archivos de datos y dos directorios internos; volumen físico aproximado de 354 MB comprimidos. El inventario detallado, hashes y cifras de cohortes permanecen localmente por confidencialidad. Autorización de reutilización declarada; formalización y autorización de divulgación pendientes. El perfil delimita T0 (registro triaje hasta alta médica) y T+60 (tiempo restante si abierto después de 60 min; solicitudes, no resultados). No usar datos individuales en el LLM.
Dataset generativo JSONL distinto: instrucción, contexto autorizado, respuesta de referencia, evidencia, familia, escenario, partición, estado de revisión. Meta inicial 600 ejemplos: 480/60/60, ampliable según capacidad y calidad. No es un dataset ya construido. Corpus RAG separado, versionado, sin identificadores ni respuestas reservadas.

## 5. Viabilidad técnica
PC Windows 10 x64, i7-10700, 32 GB RAM, CPU sin CUDA. Python 3.11.9 x64, Git y VS Code operativos; autenticación Git local completada, no necesaria para ejecutar el ZIP. Piloto QLoRA CPU NF4 y FP32, rank 8, alpha 16, dropout .05, q_proj/v_proj, microbatch 1, acumulación 8, 256 tokens, AdamW LR 2e-4, semilla 42, 8 hilos. Teoría: 28 × 8 × (1536+1536+1536+256) = 1 089 536 parámetros entrenables (~0.071% de 1.54B); recuento real confirmado. VRAM dedicada: 0 GB en CPU; pesos FP32 idealizados 6.16 GB, NF4 0.77 GB antes de sobrecargas. Umbral RSS cooperativo 24 GiB, no límite duro. Si microbatch demora 10–60 s, 480 ejemplos requieren 1.33–8 h más sobrecarga; hipótesis, no benchmark. Piloto inicial 8 ejemplos artificiales, ampliable a 20: carga, pérdida, actualización, memoria y recarga. Piloto CPU Windows 10 completado: 8 ejemplos artificiales de 44–45 tokens, un paso de optimizador, 2.75 s/microbatch, 5.01 GiB RSS máximo, 1,089,536 parámetros entrenables, cambio de adaptador y recarga con diferencia máxima de logits 0.0. Proyección para 480 ejemplos de igual longitud: ~22 min, no representativa de secuencias de 256 tokens. Alternativa si falla el escalamiento: modelo menor o LoRA FP32, previa comunicación metodológica al docente. Ver [resultados](RESULTADOS_PILOTO.md).

## 6. Adaptación y evaluación
Factorial 2×2: E01 base sin RAG, E02 base con RAG, E03 ajustado sin RAG, E04 ajustado con RAG. Misma prueba reservada, precisión de base, entrada analítica, instrucciones y presupuesto de salida; decodificación determinista. Separación por familias/escenarios, sin paráfrasis cruzadas; congelar prueba antes de ajustar. Métricas: fidelidad numérica, sustento factual, cobertura, relevancia humana, recall@4, abstención, resistencia a inyección, latencia y RAM. No asumir superioridad. Registrar versiones, semillas, fallos y tiempos. T0 no supera referencia estratificada exploratoria y error residual alto; no inferir utilidad clínica. Verificar equivalencia de las predicciones con el predictor original y evaluar predictor por separado y limitarlo a pruebas fuera del flujo asistencial hasta autorización para modo sombra y validación independiente.

## 7. Plan y responsabilidades
CP2 11/12: datos, particiones y baseline; presentación artículo 20/12; CP3 25/12: ajuste y comparación; CP4 01/01: integración, evaluación y prueba de usuario; final 09/01: demostración, repositorio, informe Overleaf y PDF. División propuesta: Manuel pipeline/entrenamiento/API; César evidencia/etiquetado/RAG/evaluación; ambos revisión y defensa. Reparto sujeto a acuerdo del equipo.

## 8. Anexos
- [Análisis crítico y ficha técnica](ARTICULO_MODELO.md)
- [Inventario y diccionario académico](DATOS.md)
- [Protocolo experimental](PROTOCOLO.md)
- [Riesgos y producción](RIESGOS.md)
- [Material de exposición](PRESENTACION.md), [guion](GUION.md) y [preguntas](PREGUNTAS.md)
- [Matriz de cumplimiento](RUBRICA.md)
- [Ejecución local](../proyecto/SIAGE_IA/README.md)

## Estado
Revisión documental y 15 pruebas unitarias de lógica/auditoría superadas en entorno de preparación (Python 3.13.5; no Windows ni entrenamiento). En la PC objetivo, 15/15 pruebas aprobadas en 0.012 s (Python 3.11.9) y piloto QLoRA exitoso. Pendientes: ensayo del PowerPoint integrado local, validación docente, formalización institucional y revisión del Pull Request oficial. No publicar cifras clínicas detalladas ni anexos restringidos sin autorización. Migración al repositorio oficial en curso; aceptación académica pendiente.
