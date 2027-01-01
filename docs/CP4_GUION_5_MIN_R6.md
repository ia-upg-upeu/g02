# CP4 R6 — Guion de sustentación, cinco minutos

**1. Contexto, 35 s.** SIAGE-IA busca estimar permanencia de triaje a alta médica en tópicos del HNGAI. CP1 definió problema y piloto; CP2 construyó predictor T0/T+60; CP3 ajustó QLoRA; CP4 integra software, RAG, herramientas y comparación R6.

**2. Arquitectura y metodología, 50 s.** Mostrar flujo documentos → fragmentos con metadatos → MiniLM multilingüe 384 → FAISS + búsqueda léxica → RRF → si hay ambigüedad, QLoRA selecciona citas → verificador → respuesta/abstención. Predicción y cálculos deterministas, sin alucinación numérica.

**3. Demostración, 60 s.** Abrir aplicación CP4 R6: proporción 37/50 = 74%; pregunta de horizonte T+60 y fuente; inferencia nueva T0 sobre caso artificial; comparación experimental y rechazo de una solicitud identificable. No usar casos reales.

**4. Ciencia de datos, 65 s.** Cohorte estricta; ajuste 2025, selección octubre, calibración noviembre-diciembre; evaluación retrospectiva 2026. Comparar CP2 recalculado y LightGBM sobre los mismos episodios. T0 183.60→166.42 min (9.36%, n=39 708); T+60 triaje 222.29→191.50 (13.85%, n=28 361); T+60 solicitudes 217.52→186.46 (14.28%, n=28 361). No se comparan con números históricos de otra población.

**5. Evidencia y decisión, 70 s.** B04 híbrido 23/24 frente a 21/24 léxico y 22/24 semántico; B05 16/16, bancos de desarrollo. 119 pruebas privadas y HTTP real aprobadas en preparación; mostrar evidencia Windows y CI según estado efectivo. Candidato no promovido: sesgo negativo, P90 T+60 empeora; falta evaluación prospectiva. Ingeniería de software, reproducibilidad y seguridad local verificadas sin afirmar aptitud clínica.

**6. Cierre, 20 s.** La contribución de CP4 R6 es una aplicación integrada, trazable y un fortalecimiento predictivo medido. El paso posterior es un piloto autorizado, separado de la entrega del curso. **Gracias.**
