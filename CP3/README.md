# CP3 — Modelo ajustado | SIAGE-IA R5


**Estado al 17/12/2026:** entrenamiento QLoRA, evaluación comparativa y verificación local completados. Evidencia técnica R5, informe R6 y presentación R8. Entrega académica en esta rama; sustentación y revisión docente pendientes.

### Objetivo y metodología

Evaluar la contribución del ajuste fino eficiente del modelo generativo Qwen2.5-1.5B-Instruct mediante QLoRA, frente al modelo original (E01). El modelo ajustado (E03) se evalúa sin RAG, bajo condiciones comparables. El predictor de permanencia T0/T+60 es un componente independiente; no se atribuyen al LLM cambios en su error predictivo.

| Configuración | Valor registrado |
|---|---|
| Modelo base | Qwen2.5-1.5B-Instruct |
| Método | QLoRA, cuantización NF4 de 4 bits y doble cuantización según script original |
| Entrenamiento / validación | 282 / 52 ejemplos |
| Épocas / pasos del optimizador | 3 / 108 |
| Microbatches registrados | 846 |
| Rank / alpha / dropout LoRA | 8 / 16 / 0,05 |
| Optimizador / tasa de aprendizaje | AdamW / 0,0002 |
| Acumulación / longitud máxima | 8 / 512 tokens |
| Semilla / hilos | 42 / 8 |
| Checkpoint seleccionado | Paso 108, época 3 |
| Parámetros del adaptador | 1 089 536 |

### Evidencia del entrenamiento

| Época | Pérdida de entrenamiento (media por paso) | Pérdida de validación (media por ejemplo) |
|---:|---:|---:|
| 1 | 1,6251 | 1,7993 |
| 2 | 1,1476 | 1,4751 |
| 3 | 0,8208 | 1,3433 |

La pérdida de validación disminuyó aproximadamente 25,34 % entre las épocas 1 y 3. Se registraron 6 807,36 segundos acumulados en pasos y 2,139 GiB como máximo RSS entre muestras; no equivalen a duración total ni al pico global de memoria.

### Comparación con la línea base

Banco B02: 60 consultas artificiales pareadas, mismo modelo base, consultas, prompt, semilla y límite de 160 tokens. La revisión posterior fue asistida, no ciega ni independiente. Se registró exactitud estricta cuando la respuesta satisfizo completamente la referencia sin error material; la alerta crítica incluye errores materiales numéricos, técnicos, clínicos o de privacidad.

| Indicador | E01: base | E03: QLoRA | Diferencia |
|---|---:|---:|---:|
| Respuestas estrictamente correctas | 16/60 (26,67 %) | 19/60 (31,67 %) | +5 puntos porcentuales |
| Alertas críticas | 15/60 (25,00 %) | 27/60 (45,00 %) | +20 puntos porcentuales (deterioro) |
| Latencia media | 95,69 s | 20,89 s | −78,17 % |
| Longitud media de respuesta | 94,30 tokens | 19,27 tokens | Respuestas más breves |

El ajuste mejora la concisión y la latencia observada, pero aumenta las alertas críticas. Diez consultas pasan a ser correctas y siete pierden el acierto. Estos resultados no demuestran superioridad global ni permiten atribuir toda la reducción de latencia a eficiencia computacional.

### Viabilidad, integridad y reproducibilidad

- Se verificaron 10 archivos del adaptador, 112 tensores, 1 089 536 parámetros, 240 hashes de respuestas y 120 registros de revisión asistida.
- Los hashes de entrenamiento, validación, runner y engine coincidieron; se verificó la existencia de tres módulos auxiliares.
- No se encontraron identificadores de ejemplos compartidos entre entrenamiento y validación ni coincidencias literales de consultas o referencias con B02. Esto no demuestra ausencia de fuga semántica ni independencia de familias.
- Entorno local: Python 3.11.9; torch 2.15.0+cpu, transformers 4.57.6, peft 0.22.0, bitsandbytes 0.50.2 y accelerate 1.16.0.
- Auditoría offline y prueba local de recarga/inferencia en Windows: PASS. Constituyen evidencia de integridad y operatividad, no una repetición completa del entrenamiento ni una prueba general de exactitud.

### Evidencias y disponibilidad

La entrega reúne el informe académico R6, la presentación R8, la matriz R5, la curva de pérdida y los JSON agregados de auditoría/preflight R5. Se incluye el runner original de entrenamiento, sin sus datos ni módulos auxiliares privados. El adaptador se aloja fuera de GitHub con acceso restringido. Los bancos y las respuestas completas se conservan bajo custodia privada. El material agregado puede publicarse únicamente tras verificar la autorización correspondiente. No se publicarán datos hospitalarios nominales ni fuentes restringidas.

### Conclusión del CP3

Se conserva el checkpoint 108 como artefacto experimental. No se recomienda sustituir el modelo original por E03 para uso autónomo ni se declara aptitud clínica. El CP4 abordará RAG, contraste numérico contra fuentes, abstención y evaluación independiente con un banco reservado. No utilizar B02 simultáneamente para seleccionar y confirmar el desempeño. La sustentación y la revisión docente corresponden a esta entrega.

**Fuentes:** informe académico SIAGE-IA CP3 R6; presentación CP3 R8; matriz CP3 R5; auditoría y preflight locales del 17/12/2026; reportes originales E01/E03 y entrenamiento R6; Dettmers et al. (2023), [QLoRA](https://arxiv.org/abs/2305.14314).



## Archivos y verificación

- [Resultados agregados](evidencias/resultados_agregados.json)
- [Cierre local agregado](evidencias/cierre_local_agregado.json)
- [Auditoría offline](codigo/auditar.py): requiere los ZIP originales y CSV de revisión restringidos, accesibles bajo autorización.
- [Verificador de agregados](codigo/verificar_agregados.py): comprueba coherencia interna y huellas de archivos públicos.

Desde la raíz del repositorio:

```cmd
python CP3/codigo/verificar_agregados.py
```

### Entregables académicos

- [Informe académico y ejecutivo R6](documentos/CP3_SIAGE_IA_INFORME_VISUAL_R6.docx)
- [Presentación visual R8](documentos/CP3_SIAGE_IA_PRESENTACION_VISUAL_R8.pptx)
- [Matriz de evaluación R5](documentos/CP3_MATRIZ_R5.xlsx)
- [Curva de pérdida del entrenamiento](evidencias/curva_perdida.png)
- [Huellas SHA-256 de los entregables](documentos/SHA256SUMS.txt)

No se incluyen datos nominales, pesos, bancos completos ni paquetes privados.

### Archivos requeridos por la plantilla CP3

- [Código original del ajuste QLoRA](../src/cp3/train_r6.py) y [guía de ejecución](../src/cp3/README.md).
- [Registro de experimentos e hiperparámetros](../docs/experiments.md#cp3--ajuste-fino-qlora-frente-a-la-línea-base).
- [Diapositivas del artículo científico base](../docs/presentations/base-paper.pdf).
- [Adaptador R6, checkpoint 108 (Google Drive, acceso restringido)](https://drive.google.com/file/d/1a0d-tYTjxBrzsnKhcpyjpyDpuOyy6jLS/view?usp=drivesdk).
  SHA-256 del ZIP: `53d9f91cdddb76a6441dce9b05eadfea6e4e97404b40ea1a579ccdf5aec36b35`.

El artefacto requiere autorización para su acceso y no se publica con acceso abierto.

### Fortalecimiento CP3 — 31/12/2026

- [Trazabilidad de requisitos Sesión 7](../docs/CP3_CIERRE_SESION_7.md).
- [Evaluación: curva, métricas y seis ejemplos de error](../eval/README.md).
- [Configuración reproducible registrada](../configs/cp3_r6.json).
- [Sustentación breve: seis diapositivas](../docs/presentations/CP3_SIAGE_IA_SUSTENTACION_BREVE_R12.pptx) y [guion de 5 minutos](../docs/CP3_GUION_5_MIN.md).
- [Presentación ejecutiva azul R11](../CP3/documentos/CP3_SIAGE_IA_PRESENTACION_AZUL_R11.pptx).
- Verificación adicional: `python eval/verificar_cp3.py` desde la raíz.

Se conserva el informe R6 y la evidencia R5/R8. B02 es desarrollo asistido, no test independiente de una sola ejecución. La prueba confirmatoria y la confirmación del acceso docente al adaptador siguen pendientes. No se prometen mejoras globales ni aptitud clínica.
