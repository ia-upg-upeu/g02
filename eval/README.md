# Evaluación CP3 — Sesión 7

Fuente canónica: [resultados agregados R5](../CP3/evidencias/resultados_agregados.json) y reportes originales R6/E01/E03 privados. No se realizó un nuevo entrenamiento ni se alteraron resultados.

- [Curva de pérdida](curva_perdida.png) y [valores por época](curvas_validacion.csv): 282 ejemplos de entrenamiento y 52 de validación; se seleccionó la época 3, paso 108, por menor pérdida de validación.
- [Métricas comparativas](metricas.csv): 60 consultas artificiales pareadas B02, mismo modelo, prompt, semilla, límite, consultas y ausencia de RAG. Exactitud estricta = respuestas completamente correctas / 60; alerta crítica = respuestas con error material crítico / 60. Latencia y tokens son medias observadas.
- [Errores por tema](tabla_errores_agregada.csv): seis bloques de 10 consultas; los bloques no constituyen grupos independientes demostrados.
- [Seis casos ilustrativos](errores_cp3.csv): tres corregidos y tres persistentes; veredictos extraídos de revisión asistida original. Resúmenes no literales, posibles causas hipotéticas, no diagnósticos causales. No se incluye banco ni respuesta íntegra.
- [Configuración registrada](../configs/cp3_r6.json): modelo/revisión, huellas y parámetros.

## Alcance de validación

B02 es una evaluación de desarrollo asistida, no ciega ni independiente. No hay evidencia de una prueba final independiente ejecutada una sola vez; no debe presentarse como test confirmatorio ni reutilizarse para seleccionar y confirmar el resultado. La separación de IDs y coincidencias literales no acredita ausencia de fuga semántica. No se repitió el ajuste con semillas distintas ni se estima la variación entre ejecuciones. La prueba final reservada queda pendiente de ejecución con protocolo congelado. No se autoriza uso asistencial.

## Reproducibilidad de agregados

`python CP3/codigo/verificar_agregados.py` y `python eval/verificar_cp3.py` desde la raíz verifican integridad y coherencia descriptiva; no reevalúan las respuestas ni sustituyen una revisión independiente. Las métricas de validación son pérdidas; las métricas de B02 son de desarrollo, no de test final.
