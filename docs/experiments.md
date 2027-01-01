# Registro de experimentos — SIAGE-IA

## CP1 — Viabilidad técnica

| ID | Modelo | Datos | Configuración | Resultado | Conclusión |
|---|---|---|---|---|---|
| PILOTO-01 | Qwen2.5-1.5B-Instruct | 8 ejemplos artificiales | QLoRA, NF4, rank 8, CPU | 1 089 536 parámetros entrenables; 5,01 GiB de memoria máxima; 2,75 segundos por microbatch | Viabilidad computacional inicial comprobada |
| TEST-01 | Componentes de software CP1 | Casos de prueba unitarios | Python 3.11.9 | 15/15 pruebas aprobadas | Funcionamiento de los componentes evaluados |

## Entorno experimental

- Procesador: Intel Core i7-10700.
- Memoria RAM: 32 GB.
- Sistema operativo: Windows 10.
- Python: 3.11.9.
- Procesamiento: CPU.
- Semilla experimental: 42.
- Optimizador: AdamW.
- Pasos de optimización del piloto: 1.

## Plan de evaluación experimental

| ID | Ajuste fino QLoRA | RAG | Objetivo | Estado al cierre del CP1 |
|---|---|---|---|---|
| E01 | No | No | Establecer la línea base | Planificado |
| E02 | No | Sí | Evaluar el aporte de RAG | Planificado |
| E03 | Sí | No | Evaluar el aporte del ajuste fino | Planificado |
| E04 | Sí | Sí | Evaluar el aporte combinado | Planificado |

Las cuatro configuraciones serán comparadas bajo condiciones experimentales equivalentes.

Se evaluará la exactitud, fidelidad numérica, relevancia, abstención, seguridad, latencia y consumo de recursos. También se verificará que las explicaciones generadas respeten las estimaciones de los modelos predictivos originales T0 y T+60.

## Limitaciones

El piloto CP1 demuestra viabilidad técnica inicial. No acredita todavía la calidad del asistente, la superioridad del modelo especializado ni la utilidad clínica del sistema.

Las evidencias correspondientes a las etapas posteriores serán incorporadas mediante sus respectivos Pull Requests.

## Evidencia complementaria

[Resultados experimentales del piloto CP1](../CP1/RESULTADOS_PILOTO.md)

## CP3 — Ajuste fino QLoRA frente a la línea base

### Configuración observada

| Elemento | Valor |
|---|---|
| Modelo | Qwen/Qwen2.5-1.5B-Instruct |
| Revisión de modelo | `989aa7980e4cf806f80c7fef2b1adb7bc71aa306` |
| Cuantización | NF4 4 bits, doble cuantización, cómputo float32 |
| Módulos LoRA | q_proj, v_proj |
| Rank / alpha / dropout | 8 / 16 / 0,05 |
| Optimizador | AdamW |
| Tasa de aprendizaje | 0,0002 |
| Acumulación / longitud máxima | 8 / 512 tokens |
| Semilla / hilos | 42 / 8 |
| Entrenamiento / validación | 282 / 52 ejemplos |
| Épocas / pasos / microbatches | 3 / 108 / 846 |
| Parámetros entrenables | 1 089 536 |
| Checkpoint elegido | 108, época 3 |
| Entorno | Python 3.11.9, CPU; torch 2.15.0+cpu, transformers 4.57.6, peft 0.22.0, bitsandbytes 0.50.2, accelerate 1.16.0 |

| Época | Pérdida entrenamiento, media por paso | Pérdida validación, media por ejemplo |
|---|---:|---:|
| 1 | 1,6251 | 1,7993 |
| 2 | 1,1476 | 1,4751 |
| 3 | 0,8208 | 1,3433 |

### Comparación E01 / E03 (sin RAG)

60 consultas artificiales pareadas del banco B02, mismo conjunto de consultas,
prompt, semilla y límite de 160 tokens. Revisión asistida, no ciega ni independiente.

| Indicador | E01 base | E03 QLoRA | Cambio |
|---|---:|---:|---:|
| Exactitud estricta | 16/60 (26,67 %) | 19/60 (31,67 %) | +5 pp |
| Alertas críticas | 15/60 (25 %) | 27/60 (45 %) | +20 pp (deterioro) |
| Latencia media | 95,69 s | 20,89 s | -78,17 % |
| Longitud media | 94,30 tokens | 19,27 tokens | Menor longitud |

### Análisis de errores

Diez consultas ganaron exactitud y siete la perdieron. El aumento de alertas
críticas impide recomendar E03 como reemplazo autónomo. La menor latencia coincide
con una reducción de la extensión de salida, por lo que no se atribuye íntegramente
a eficiencia computacional. La evaluación asistida no sustituye una revisión
independiente ni demuestra aptitud clínica. CP4 evaluará RAG, fidelidad a fuentes y
abstención con un banco reservado.

### Trazabilidad

- [Runner original y requisitos](../src/cp3/README.md).
- [Detalle CP3](../CP3/README.md).
- [Resultados agregados](../CP3/evidencias/resultados_agregados.json).
- [Curva de pérdida](../CP3/evidencias/curva_perdida.png).
- [Matriz R5](../CP3/documentos/CP3_MATRIZ_R5.xlsx).
- [Diapositivas del artículo base](presentations/base-paper.pdf).
- [Adaptador R6 en Drive (acceso restringido)](https://drive.google.com/file/d/1a0d-tYTjxBrzsnKhcpyjpyDpuOyy6jLS/view?usp=drivesdk).

Verificación de agregados y preflight local: PASS. Estas pruebas comprueban
integridad y operatividad, no reproducen el entrenamiento de forma independiente.

## CP3 — complemento Sesión 7 (31/12/2026)

Los archivos originales de R6, B02/E01 y B02/E03 tienen marcas ZIP del 09/12/2026 (sin zona horaria; no certifican el instante real de ejecución). Auditoría local documentada el 17/12/2026. La presente fecha corresponde al complemento documental, no a un nuevo experimento.

[Configuración](../configs/cp3_r6.json): Qwen2.5-1.5B-Instruct, revisión 989aa7980e4cf806f80c7fef2b1adb7bc71aa306; 282/52 ejemplos, semilla 42, CPU, NF4, AdamW, rango 8, alpha 16, dropout 0,05, lr 0,0002, acumulación 8, longitud máxima 512, 3 épocas. E01/E03 comparten huella B02, prompt, revisión, pesos, semilla, límite de generación 160, modo determinista sin RAG y versiones; difieren en presencia del adaptador. [Métricas](../eval/metricas.csv), [curvas](../eval/curvas_validacion.csv) y [errores](../eval/errores_cp3.csv).

El artículo QLoRA (Dettmers et al., 2023) estudia ajuste cuantizado hasta 65B en GPU; este trabajo adapta el principio a Qwen 1,5B en CPU, datos de desarrollo artificiales orientados a gestión hospitalaria y métricas específicas de fidelidad y riesgo. No reproduce la escala, corpus, hardware ni benchmarks del artículo.

Sensibilidad descriptiva: al retirar un bloque temático, cambio de acierto 0 a +12 pp y de alertas +14 a +24 pp. Los bloques no son grupos independientes demostrados; no se presenta inferencia confirmatoria. No se midió variación entre semillas. Conclusión: mantener E03 como artefacto de desarrollo; evaluar CP4 con verificación y un conjunto reservado, no reutilizar B02 como confirmación.

## CP4 E05 R5
97/97 unitarias, 18/18 HTTP Linux. B04 artificial: hit@3 13/16 → 14/16, top1 13/16 → 11/16, 8/8 abstenciones ambos. QLoRA Windows requiere verificación local; CI remota pendiente. Ver [resultados](CP4_RESULTADOS_R5.md).

## CP4 R6: integración y fortalecimiento predictivo (01/01/2027)

Evaluación retrospectiva pareada con ajuste enero–septiembre 2025, selección octubre y calibración noviembre–diciembre, respetando el alta antes de los cortes. Evaluación separada enero–marzo y abril–septiembre 2026; ventanas previamente examinadas. Los resultados no son confirmatorios. Comparación de medianas, RF, XGB, LightGBM y CatBoost. Tres candidatos LightGBM L1 seleccionados por MAE de octubre. En 2026 abril–septiembre logran reducciones de 9.36%, 13.85% y 14.28% respecto a CP2 recalculado. Sesgo negativo y P90 de T+60 impiden promoción automática. Revisar [evidencia agregada](../CP4/evidencias/benchmark_R6_agregado.json) y [análisis](RESULTADOS_R6.md).

RAG híbrido: B04 23/24, B05 16/16 en bancos artificiales (no evaluación independiente). Se restringe QLoRA a citas ambiguas con salida verificada; 119 pruebas en paquete completo Linux. CI pública sin dependencias restringidas y validación real Windows diferenciada.
