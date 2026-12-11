# g02 – SIAGE-IA

**Sistema Inteligente de Analítica y Gestión de Emergencia basado en Inteligencia Artificial**

| Campo | Descripción |
|---|---|
| Grupo | g02 |
| Integrantes | Manuel Torres Zarate (@Manuel4081) y César Antonio Jara Ortiz |
| Cliente | Hospital Nacional Guillermo Almenara Irigoyen – EsSalud |
| Modalidad | Texto – Inteligencia Artificial Generativa |
| Estado | CP1 incorporado en main; CP2 preparado para revisión |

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

La preparación, curación y particionamiento se documentan en [CP2 — Datos preparados](CP2/README.md): 282 ejemplos de entrenamiento y 52 de validación, con auditoría de coincidencias exactas y bancos de evaluación separados. Los insumos restringidos no se distribuyen públicamente.

## 4. Línea base (CP2)

Se evaluará el modelo Qwen2.5-1.5B-Instruct sin ajuste fino ni RAG como referencia experimental.

La comparación permitirá determinar posteriormente el aporte de cada componente de la solución.

La línea base se ejecutó sobre 144 consultas: 39 correctas, 37 parciales y 68 incorrectas (27,08 % de exactitud estricta). Evaluación descriptiva asistida por IA, sin calificaciones humanas independientes. Véase [resultados CP2](CP2/README.md).

## 5. Mejora sobre la línea base (CP3)

Se propone utilizar ajuste fino eficiente mediante QLoRA, sujeto a validación del docente.

Se comparará el modelo base con el modelo especializado mediante condiciones experimentales equivalentes.

## 6. Aplicación con LLM: RAG y herramientas (CP4)

### Arquitectura propuesta

Usuario → Interfaz web → API → Modelos predictivos T0/T+60 → Qwen especializado → Verificación → Respuesta explicativa.

La recuperación documental mediante RAG proporcionará información de respaldo para las respuestas.

El sistema conservará las estimaciones originales de los modelos predictivos y evitará sustituirlas por cifras generadas libremente.

### Tecnologías propuestas

- Python.
- Machine Learning.
- XGBoost.
- Qwen.
- QLoRA.
- RAG.
- FastAPI.
- FAISS.

## 7. Resultados, riesgos y limitaciones

El proyecto se desarrolla inicialmente en un entorno experimental.

Los principales riesgos identificados son la generación de información incorrecta, la exposición de datos sensibles, la interpretación inadecuada de las predicciones y las limitaciones computacionales.

SIAGE-IA no sustituirá el criterio médico ni emitirá decisiones clínicas. Su implementación hospitalaria estará condicionada a validación y autorización institucional.

No se afirma que incorporar inteligencia artificial generativa reduzca automáticamente el error de los modelos predictivos.

## 8. Cómo ejecutar

El prototipo técnico del CP1 se encuentra en:

`proyecto/SIAGE_IA/`

Requisitos:

- Python 3.11.9.
- Windows.
- Git.
- Visual Studio Code.
- Dependencias documentadas en el proyecto.

Los procedimientos de diagnóstico, instalación, pruebas y ejecución del piloto están disponibles en la documentación técnica.

La aplicación integrada definitiva se desarrollará en las siguientes etapas.

## 9. Informe final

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
| CP2 | 11/12/2026 | Preparado para revisión |
| Artículo base | 20/12/2026 | Pendiente |
| CP3 | 25/12/2026 | Pendiente |
| CP4 | 01/01/2027 | Pendiente |
| Final | 09/01/2027 | Pendiente |

## Documentación complementaria

- [Propuesta académica CP1](CP1/README.md)
- [Artículo científico y modelo](CP1/ARTICULO_MODELO.md)
- [Protocolo experimental](CP1/PROTOCOLO.md)
- [Resultados del piloto](CP1/RESULTADOS_PILOTO.md)
- [Presentación](CP1/PRESENTACION.md)
- [Guion de sustentación](CP1/GUION.md)
- [Documentación técnica](proyecto/SIAGE_IA/README.md)

- [Informe y presentación CP2](CP2/README.md)
