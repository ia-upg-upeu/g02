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

## CP2 — Resultados

| Banco | n | Correctas | Parciales | Incorrectas | Exactitud estricta |
|---|---:|---:|---:|---:|---:|
| B01 | 120 | 33 | 35 | 52 | 27,50 % |
| B03 | 24 | 6 | 2 | 16 | 25,00 % |

Modelo base Qwen2.5-1.5B-Instruct, sin ajuste fino ni RAG. Evaluación descriptiva asistida por IA. B01/B03 son bancos exploratorios expuestos; no constituyen prueba independiente. Prevuelo de 491 tokens: un paso sintético, RSS máxima 5,0116 GiB. [Evidencias y configuración](../CP2/README.md).
