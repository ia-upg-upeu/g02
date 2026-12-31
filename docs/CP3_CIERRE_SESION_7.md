# CP3: trazabilidad de la actividad post-clase (Sesión 7)

Actualización documental del 31/12/2026 sobre el CP3 publicado. No sustituye la revisión docente ni modifica los resultados históricos.

| Requisito docente | Evidencia | Estado |
|---|---|---|
| Entrenamiento final y selección por validación | [configuración](../configs/cp3_r6.json), [curvas](../eval/curvas_validacion.csv) | Documentado: 108 pasos, época 3 |
| Probar una vez en test, sin elegir checkpoint con test | [alcance](../eval/README.md) | Pendiente: banco independiente reservado no ejecutado |
| Curvas y métricas de validación y prueba | [eval/](../eval/README.md) | Curvas de validación y evaluación B02 disponibles; test independiente pendiente |
| Comparación contra línea base, mismo conjunto y métricas | [README §5](../README.md#5-mejora-sobre-la-línea-base-cp3), [CSV](../eval/metricas.csv) | Documentado, n=60 por brazo |
| 2–3 casos corregidos y 2–3 persistentes | [6 ejemplos](../eval/errores_cp3.csv) | Documentado; causas hipotéticas |
| Limitaciones, tamaño, variación y riesgos | [eval/](../eval/README.md) | Documentado; variación entre semillas no medida |
| Configuración, versión, datos, hiperparámetros, semilla | [JSON](../configs/cp3_r6.json) | Documentado |
| Registrar experimento y decisiones, conectar artículo | [experiments](experiments.md), [decisions](decisions.md), [artículo base](presentations/base-paper.pdf) | Documentado |
| Pesos externos y disponibilidad | [README §5](../README.md#5-mejora-sobre-la-línea-base-cp3) | Enlace restringido; acceso docente pendiente de confirmación |
| Código y reproducibilidad | [runner](../src/cp3/README.md), [verificador](../eval/verificar_cp3.py) | Verificación offline de agregados; reproducción completa requiere dependencias privadas |
| Presentación 6 diapositivas / 5 min | [PPT R12](presentations/CP3_SIAGE_IA_SUSTENTACION_BREVE_R12.pptx), [guion](CP3_GUION_5_MIN.md) | Preparado; ensayo cronometrado pendiente |

**Conclusión:** la evidencia demuestra viabilidad del ajuste y menor latencia, pero no superioridad global debido al incremento de alertas críticas. No se declara listo para producción ni validación clínica. El resultado negativo parcial es científicamente válido.
