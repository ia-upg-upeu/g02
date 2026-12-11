# Datos del proyecto SIAGE-IA

## Fuentes de información

| Componente | Origen | Finalidad |
|---|---|---|
| Datos hospitalarios | Reportes institucionales del HNGAI – EsSalud | Predicción de permanencia posterior al triaje |
| Dataset de instrucciones | Elaboración y curación por el equipo investigador | Ajuste fino del modelo generativo mediante QLoRA |
| Corpus documental | Documentación metodológica y fuentes autorizadas | Recuperación de información mediante RAG |
| Datos artificiales | Ejemplos elaborados para pruebas técnicas | Validación computacional del piloto CP1 |

## Protección y confidencialidad

Los datos hospitalarios originales son de acceso restringido y no serán publicados en este repositorio.

No se incluirán:

- Registros individuales de pacientes.
- Identificadores personales.
- Credenciales institucionales.
- Bases de datos hospitalarias.
- Pesos de modelos predictivos institucionales.
- Documentos internos sin autorización de publicación.

## Preparación de datos

Durante el CP2 se documentarán los procedimientos de selección, limpieza, transformación, curación, particionamiento y control de contaminación entre conjuntos de entrenamiento y evaluación.

Se mantendrá la separación entre los datos empleados por los modelos predictivos y los utilizados para especializar y evaluar el modelo generativo.

## Reproducibilidad

El repositorio incluirá código fuente, configuraciones experimentales, ejemplos artificiales y resultados cuya publicación esté autorizada.

El acceso a información hospitalaria estará sujeto a los procedimientos institucionales correspondientes.

## Estado al cierre del CP1

El piloto de viabilidad técnica utilizó ocho ejemplos artificiales, sin utilizar registros individuales de pacientes para el ajuste fino.

La caracterización definitiva de los conjuntos de datos corresponde al CP2.

## CP2 — Datos preparados

Origen: reportes de triaje, atenciones en tópicos y solicitudes diagnósticas del HNGAI; datos generativos curados por el equipo. Desarrollo predictivo 2025 y evaluación temporal abril–septiembre 2026. Conjunto generativo: 282 entrenamiento y 52 validación. Los bancos de evaluación se conservan fuera del entrenamiento. Los datos institucionales no tienen licencia pública de redistribución acreditada; no existe enlace público de descarga. El acceso se gestiona por los canales institucionales con el equipo. Para reproducir, seguir [instrucciones CP2](../CP2/README.md) en la copia privada con los insumos autorizados. [Código](../src/cp2/README.md).
