# g02 – SIAGE-IA

**Sistema Inteligente de Analítica y Gestión de Emergencia basado en Inteligencia Artificial**

| Campo | Descripción |
|---|---|
| Grupo | g02 |
| Integrantes | Manuel Torres Zarate (@Manuel4081) y César Antonio Jara Ortiz |
| Cliente | Hospital Nacional Guillermo Almenara Irigoyen – EsSalud |
| Modalidad | Texto – Inteligencia Artificial Generativa |
| Estado | CP4 R6: aplicación integrada y fortalecimiento predictivo; revisión docente pendiente |

## 1. Problema y cliente (CP1)

El Servicio de Emergencia del Hospital Nacional Guillermo Almenara Irigoyen dispone de información asistencial que permite estudiar el tiempo de permanencia de los pacientes desde el registro del triaje hasta el alta médica en tópicos.

Como parte de una investigación previa, el equipo desarrolló modelos de Machine Learning para estimar la permanencia total desde el triaje (T0) y el tiempo restante después de los primeros 60 minutos de atención (T+60).

Sin embargo, consultar e interpretar estas predicciones requiere conocimientos técnicos especializados. Por ello, proponemos ampliar la investigación existente mediante SIAGE-IA, un sistema que integre los modelos predictivos con inteligencia artificial generativa.

El predictor calculará las estimaciones y el asistente permitirá consultarlas, explicarlas e interpretar sus limitaciones mediante lenguaje natural.

Los beneficiarios serán los responsables de gestión hospitalaria y los profesionales encargados del análisis de información del Servicio de Emergencia.

### Objetivo

Integrar inteligencia artificial generativa a los modelos predictivos de permanencia posterior al triaje, evaluando la fidelidad, relevancia y seguridad de las respuestas generadas.

### Métricas de éxito

- Fidelidad numérica y factual.
- Exactitud de las respuestas.
- Relevancia de las explicaciones.
- Equivalencia con las predicciones originales.
- Capacidad de abstención ante información insuficiente.
- Seguridad y protección de datos.
- Tiempo de respuesta y consumo de recursos.

### PEAS del agente/aplicación

| Desempeño | Entorno | Actuadores | Sensores |
|---|---|---|---|
| Exactitud, fidelidad, relevancia, seguridad y latencia | Entorno experimental de análisis hospitalario | Respuestas en lenguaje natural, explicaciones y presentación de predicciones | Consultas del usuario, variables predictivas, resultados de los modelos y documentos autorizados |

## 2. Artículo científico base (CP1)

**Referencia:**

Dettmers, T., Pagnoni, A., Holtzman, A., & Zettlemoyer, L. (2023). QLoRA: Efficient finetuning of quantized LLMs. Advances in Neural Information Processing Systems, 36.

https://arxiv.org/abs/2305.14314

**Idea central:** QLoRA permite adaptar modelos de lenguaje preentrenados mediante cuantización de cuatro bits y adaptadores de bajo rango, reduciendo los requerimientos de memoria.

**Adaptación al proyecto:** se utilizará esta metodología para especializar un modelo generativo en la consulta y explicación de las predicciones hospitalarias. Se complementará con recuperación documental mediante RAG.

La técnica QLoRA se aplicará al modelo generativo, conservando los modelos predictivos originales.

Artículo propuesto, pendiente de validación docente.

### Modelo preentrenado

- Modelo: Qwen2.5-1.5B-Instruct.
- Licencia: Apache 2.0.
- Modalidad: generación de texto.
- Fuente: https://huggingface.co/Qwen/Qwen2.5-1.5B-Instruct

### Viabilidad técnica

Se realizó satisfactoriamente un piloto de ajuste fino eficiente mediante QLoRA utilizando CPU.

| Indicador | Resultado experimental |
|---|---|
| Procesador | Intel Core i7-10700 |
| Memoria RAM | 32 GB |
| GPU dedicada | No utilizada |
| Ejemplos artificiales del piloto | 8 |
| Pasos del optimizador | 1 |
| Parámetros entrenables | 1 089 536 |
| Memoria máxima del proceso | 5,01 GiB |
| Tiempo promedio por microbatch | 2,75 segundos |
| Pruebas unitarias | 15/15 aprobadas |

Estos resultados demuestran viabilidad computacional inicial, no la calidad definitiva del asistente.

## 3. Datos (CP2)

El proyecto utilizará tres componentes diferenciados:

- Información hospitalaria procedente de la investigación predictiva original.
- Dataset de instrucciones y respuestas para especializar el modelo generativo.
- Corpus documental autorizado para RAG.

Los datos hospitalarios completos y los modelos predictivos institucionales no serán publicados en este repositorio.

La preparación, curación, particionamiento y evaluación de los datos corresponden al CP2.

## 4. Línea base (CP2)

Se evaluará el modelo Qwen2.5-1.5B-Instruct sin ajuste fino ni RAG como referencia experimental.

La comparación permitirá determinar posteriormente el aporte de cada componente de la solución.

Los resultados del CP2 se incorporarán mediante su correspondiente Pull Request.

La comparación E01/E03 de CP3 (60 consultas B02 por brazo) se registra en la sección 5: exactitud estricta 26,67 % frente a 31,67 %; alertas críticas 25 % frente a 45 %; latencia media 95,69 s frente a 20,89 s. Se trata de una evaluación de desarrollo asistida, no prueba independiente. [Tabla completa](eval/metricas.csv).

## 5. Mejora sobre la línea base (CP3)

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

Material técnico de consulta: [CP3/README.md](CP3/README.md).

- [Informe académico y ejecutivo R6](CP3/documentos/CP3_SIAGE_IA_INFORME_VISUAL_R6.docx)
- [Presentación visual R8](CP3/documentos/CP3_SIAGE_IA_PRESENTACION_VISUAL_R8.pptx)
- [Matriz de evaluación R5](CP3/documentos/CP3_MATRIZ_R5.xlsx)
- [Curva de pérdida del entrenamiento](CP3/evidencias/curva_perdida.png)
- [Huellas SHA-256 de los entregables](CP3/documentos/SHA256SUMS.txt)

### Archivos requeridos por la plantilla CP3

- [Código original del ajuste QLoRA](src/cp3/train_r6.py) y [guía de ejecución](src/cp3/README.md).
- [Registro de experimentos e hiperparámetros](docs/experiments.md#cp3--ajuste-fino-qlora-frente-a-la-línea-base).
- [Diapositivas del artículo científico base](docs/presentations/base-paper.pdf).
- [Adaptador R6, checkpoint 108 (Google Drive, acceso restringido)](https://drive.google.com/file/d/1a0d-tYTjxBrzsnKhcpyjpyDpuOyy6jLS/view?usp=drivesdk).
  SHA-256 del ZIP: `53d9f91cdddb76a6441dce9b05eadfea6e4e97404b40ea1a579ccdf5aec36b35`.

El artefacto requiere autorización para su acceso y no se publica con acceso abierto.


### Fortalecimiento CP3 — 31/12/2026

- [Trazabilidad de requisitos Sesión 7](docs/CP3_CIERRE_SESION_7.md).
- [Evaluación: curva, métricas y seis ejemplos de error](eval/README.md).
- [Configuración reproducible registrada](configs/cp3_r6.json).
- [Sustentación breve: seis diapositivas](docs/presentations/CP3_SIAGE_IA_SUSTENTACION_BREVE_R12.pptx) y [guion de 5 minutos](docs/CP3_GUION_5_MIN.md).
- [Presentación ejecutiva azul R11](CP3/documentos/CP3_SIAGE_IA_PRESENTACION_AZUL_R11.pptx).
- Verificación adicional: `python eval/verificar_cp3.py` desde la raíz.

Se conserva el informe R6 y la evidencia R5/R8. B02 es desarrollo asistido, no test independiente de una sola ejecución. La prueba confirmatoria y la confirmación del acceso docente al adaptador siguen pendientes. No se prometen mejoras globales ni aptitud clínica.

## 6. Aplicación integrada con RAG y QLoRA (CP4 R6)

SIAGE-IA integra los originales CP2 (T0 y dos variantes T+60), el adaptador QLoRA CP3, 14 herramientas deterministas y RAG híbrido (TF-IDF + FAISS IndexFlatIP). R6 añade evaluación temporal, un candidato LightGBM por horizonte, análisis retrospectivo agregado y monitoreo anónimo. Se conserva el predictor original como referencia y el candidato como comparación artificial, no promovido.

**Arquitectura documental:** documentos autorizados → limpieza Unicode → fragmentación 450 caracteres/50 solape (ocho fragmentos actuales, con metadatos) → embeddings MiniLM multilingüe 384 dimensiones → FAISS (coseno, k=3, umbral 0.45) + TF-IDF → fusión de rangos RRF → cuando hay ambigüedad, QLoRA local selecciona citas JSON → verificación de IDs → respuesta respaldada o abstención. Los hechos se recuperan; el adaptador orienta la selección/formato. Los cálculos y predicciones siguen una ruta determinista, sin modificar cifras. Agente: enrutamiento controlado, no agente autónomo.

Ejemplos artificiales: proporción 37/50 → 74%; consulta horizonte T+60 → S02; predictor nuevo con entrada artificial → modelo original; DNI, ausencia de fuente o denominador cero → abstención. La comparación candidata requiere contexto artificial explícito. Solo triaje y tópicos elegibles; se excluyen shock trauma, observación, hospitalización e interconsultas.

| Horizonte | n (abr–sep 2026) | MAE CP2 recalculado | MAE candidato R6 | Reducción |
|---|---:|---:|---:|---:|
| T0 | 39 708 | 183.60 | 166.42 | 9.36% |
| T+60 triaje | 28 361 | 222.29 | 191.50 | 13.85% |
| T+60 solicitudes | 28 361 | 217.52 | 186.46 | 14.28% |

MAE en minutos; comparación pareada sobre cohorte estricta R6, retrospectiva previamente examinada. No comparar directamente con MAE históricos CP2 de distinta población. El sesgo negativo y degradación P90 en T+60 impiden promoción. B04: 23/24 respuestas correctas con híbrido frente a 21/24 léxico y 22/24 semántico; B05: 16/16, bancos artificiales de desarrollo. Preparación Linux y validación Windows: 119 pruebas privadas aprobadas; API y RAG PASS. En Windows, QLoRA quedó en REVIEW: 13 contratos aprobados, una selección aceptada y un respaldo determinista en dos consultas ambiguas. La CI remota original y la de CP4 se aprobaron en el commit `c824dd6d68c934ed9868ba471530213afc510784` (99 pruebas CP4 y cuatro originales). No se declara validez clínica ni evaluación independiente.

- [Aplicación y guía CP4 R6](CP4/README.md).
- [Resultados y metodología](docs/RESULTADOS_R6.md); [decisiones](docs/decisions.md); [experimentos](docs/experiments.md).
- [Benchmark agregado](CP4/evidencias/benchmark_R6_agregado.json), [evaluación RAG](CP4/evidencias/rag_R6.json), [evidencia de preparación](CP4/evidencias/validacion_preparacion_R6.json), [99 pruebas públicas en entorno limpio](CP4/evidencias/validacion_ci_local_R6.json).
- [Validación Windows R6 agregada](CP4/evidencias/validacion_windows_R6_agregada.json).
- [Informe académico final CP4 R6](docs/report/CP4_SIAGE_IA_INFORME_FINAL_R6.docx).
- [Presentación CP4 R6 con demostración de software en video integrado](docs/presentations/CP4_SIAGE_IA_PRESENTACION_VIDEO_R6.pptx).

## 7. Resultados, riesgos y limitaciones

El proyecto se desarrolla inicialmente en un entorno experimental.

Los principales riesgos identificados son la generación de información incorrecta, la exposición de datos sensibles, la interpretación inadecuada de las predicciones y las limitaciones computacionales.

SIAGE-IA no sustituirá el criterio médico ni emitirá decisiones clínicas. Su implementación hospitalaria estará condicionada a validación y autorización institucional.

No se afirma que incorporar inteligencia artificial generativa reduzca automáticamente el error de los modelos predictivos.

## 8. Cómo ejecutar (CP4 R6)

CP1 se conserva en `proyecto/SIAGE_IA/`. Requiere Python 3.12. CI pública sin pesos, artefactos privados ni acceso a datos hospitalarios:

```bash
python -m pip install -r requirements-ci.txt
python -m unittest discover -s tests -p test_e05.py -v
python -m unittest discover -s tests -p test_r3.py -v
python -m unittest discover -s tests -p test_r5.py -v
python -m unittest discover -s tests -p test_r6_public.py -v
```

Demostración completa privada: extraer CP4_SIAGE_IA_R6, instalar con el BAT incluido `VALIDAR_E_INICIAR_R6.bat` y abrir http://127.0.0.1:8768. El paquete completo utiliza el entorno CP3, tres artefactos CP2, tres candidatos R6 y snapshot público de embeddings. Solo acceso autorizado: no publicar el paquete privado ni pesos, catálogo de contexto, detalle por mes/tópico ni bases nominales. El repositorio conserva código y métricas académicas agregadas; sin estos artefactos privados la predicción nueva se abstiene y la comparación candidata no está disponible. El demo documental puede iniciarse con el snapshot público en modo determinista, según CP4/README.md. `.env.example` documenta configuración. La validación completa se registra separadamente.

## 9. Informe final

El informe académico del CP4 está disponible en la sección 6; no sustituye el informe científico de la entrega Final.

El informe científico y el proyecto Overleaf se incorporarán conforme al cronograma académico.

## 10. Créditos y licencias

- Universidad Peruana Unión.
- Especialización en Ciencia de Datos.
- Curso: Inteligencia Artificial.
- Docente: Dr. Marcondes Ricarte.
- Modelo Qwen2.5-1.5B-Instruct: Apache 2.0.
- Metodología QLoRA: Dettmers et al. (2023).
- Desarrollo e integración: Grupo 02.
- Información hospitalaria: acceso institucional restringido.

## 11. Bitácora de entregas

| Entrega | Fecha programada | Estado |
|---|---|---|
| CP1 | 04/12/2026 | Preparado para revisión |
| CP2 | 11/12/2026 | En desarrollo |
| Artículo base | 20/12/2026 | Pendiente |
| CP3 | 25/12/2026 | Cierre técnico y documental; revisión docente pendiente |
| CP4 | 01/01/2027 | Integración R6; revisión docente pendiente |
| Final | 09/01/2027 | Pendiente |

## Documentación complementaria

- [Propuesta académica CP1](CP1/README.md)
- [Artículo científico y modelo](CP1/ARTICULO_MODELO.md)
- [Protocolo experimental](CP1/PROTOCOLO.md)
- [Resultados del piloto](CP1/RESULTADOS_PILOTO.md)
- [Presentación](CP1/PRESENTACION.md)
- [Guion de sustentación](CP1/GUION.md)
- [Documentación técnica](proyecto/SIAGE_IA/README.md)
