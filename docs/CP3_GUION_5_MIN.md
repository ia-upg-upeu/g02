# Guion de sustentación CP3 — 5 minutos

| Diapositiva | Tiempo | Mensaje |
|---|---:|---|
| 1. Problema y mejora | 0:30 | SIAGE-IA ayuda a interpretar estimaciones de permanencia en tópicos de Emergencia HNGAI, desde triaje hasta alta. El artículo de Dettmers et al. motiva QLoRA: conservar los predictores y adaptar el asistente con bajo costo de memoria. |
| 2. Línea base | 0:45 | E01 es Qwen2.5-1.5B-Instruct sin ajuste ni RAG. En B02, 16/60 respuestas correctas, 15/60 alertas críticas. Se mantienen 60 consultas, prompt, semilla 42 y límite 160 tokens. Revisión asistida, no independiente. |
| 3. Mejora | 1:00 | QLoRA congela el modelo y entrena adaptadores de rango 8, alpha 16, dropout 0,05. 282 ejemplos de entrenamiento y 52 de validación; AdamW, tasa 0,0002, acumulación 8, máximo 512 tokens, 3 épocas en CPU. Se elige checkpoint 108 por mínima pérdida de validación: 1,3433 frente a 1,7993. |
| 4. Comparación | 1:30 | La exactitud sube de 26,67% a 31,67% (+5 pp), alertas de 25% a 45% (+20 pp), latencia media baja de 95,69 a 20,89 s y la longitud de 94,30 a 19,27 tokens. Diez aciertos nuevos y siete perdidos; menor tiempo no demuestra mayor eficiencia computacional porque las respuestas son más cortas. 6 807,36 segundos acumulados en pasos, RSS muestreado 2,139 GiB. El ajuste no es globalmente superior. |
| 5. Errores y límites | 0:45 | Tres correcciones: medianas, horizonte T+60, disponibilidad temporal. Tres persistentes: proporción, confusión validación/test e integridad por hash. B02 no es test independiente; una semilla, sin uso asistencial. |
| 6. CP4 y cierre | 0:30 | Integrar recuperación de fuentes, herramientas deterministas, contraste numérico y abstención; conservar predictores originales y reservar test independiente sin usarlo para ajustar. Gracias. |

Total programado: 5:00. Ensayar con cronómetro; no se certifica una duración real sin ensayo.
