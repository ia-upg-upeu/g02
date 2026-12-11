# Viabilidad técnica medida — CP1

Fuente: salida de consola proporcionada por el integrante que ejecutó el piloto en Windows 10, Python 3.11.9 x64, CPU i7-10700, 16 procesadores lógicos, 31.72 GiB de RAM. Evidencia JSON transcrita de dicha salida, no una ejecución remota independiente. Sin datos asistenciales.

- Qwen2.5-1.5B-Instruct, revisión 989aa7980e4cf806f80c7fef2b1adb7bc71aa306.
- Descarga: 630.806 s; carga: 8.053 s; total: 681.762 s.
- QLoRA NF4, rank 8, q/v; 1,089,536 parámetros entrenables de 1,544,803,840 reportados (0.07053%).
- Ocho ejemplos aritméticos artificiales de 44–45 tokens, un paso de optimizador; adaptadores modificados.
- Tiempo medio por microbatch: 2.7464 s; pico RSS del proceso: 5.0062 GiB.
- Diferencia máxima de logits después de recarga: 0.0, en la entrada técnica probada.
- Pérdida registrada por ejemplo, no curva de convergencia: media 1.4299 aproximadamente. Los ejemplos son diferentes y se procesaron antes de una única actualización.
- Extrapolación a 480 ejemplos de igual longitud: 1,318 s (~22 min); no estima secuencias de 256 tokens ni entrenamiento definitivo.

El piloto acredita viabilidad de la ruta CPU para esta configuración y tamaño de secuencia, no calidad del asistente, generalización, convergencia, rendimiento a plena escala ni aptitud clínica. Mantener entorno instalado; PEFT advierte de futura incompatibilidad con Transformers <5.6, sin impedir esta ejecución. No actualizar automáticamente.

[Evidencia JSON](evidencia/piloto_qlora.json). Conservar informe original y adaptador localmente. Pruebas unitarias en PC objetivo: 15/15 aprobadas en 0.012 s, según salida de consola del integrante (Python 3.11.9).
