# CP4 R6 — Aplicación integrada SIAGE-IA
Grupo G02 · UPeU · IA · Manuel Torres Zarate y César Antonio Jara Ortiz
## Alcance
Aplicación local académica para permanencia desde triaje a alta médica en tópicos elegibles. CP1: problema y ajuste piloto; CP2: predictores originales; CP3: QLoRA; CP4: integración controlada RAG + herramientas, añadiendo evaluación comparativa R6. No uso con pacientes reales.
## Flujo
Documentos → limpieza → fragmentos con metadatos → embeddings → índice FAISS + TF-IDF → RRF → QLoRA únicamente en consulta ambigua → validación de citas → respuesta/abstención. Cálculo, predicción CP2 y reproducción histórica siguen rutas deterministas. El candidato LightGBM se evalúa independientemente del LLM y no se promueve.
## Ejecución
**Código y CI del repositorio:** Python 3.12; los cuatro comandos de la sección 8 del README raíz prueban contratos públicos sin artefactos privados. CI usa vectores sintéticos de prueba, no QLoRA ni embeddings reales.
**Demostración documental (sin modelo privado):**
```bat
py -3.12 -m venv .venv_cp4
.venv_cp4\Scripts\python.exe -m pip install -r requirements-cp4.txt
.venv_cp4\Scripts\python.exe -m pip install torch==2.9.1 --index-url https://download.pytorch.org/whl/cpu
.venv_cp4\Scripts\python.exe -m pip install -r requirements-semantic.txt
.venv_cp4\Scripts\python.exe scripts\preparar_embeddings.py
.venv_cp4\Scripts\python.exe app\r6_app.py --port 8768
```
Abrir http://127.0.0.1:8768. Esta modalidad usa el modelo público local de embeddings; sin artefactos CP2/R6 ni QLoRA, las rutas dependientes se abstienen o quedan deshabilitadas. Los resultados agregados de investigación se muestran sin detalle operativo.
**Demostración completa:** solicitar acceso autorizado al paquete privado CP4_SIAGE_IA_R6 y entorno CP3, descomprimir fuera de Git, ejecutar VALIDAR_E_INICIAR_R6.bat. La ruta predeterminada es D:\Python\SIAGE_IA_CP1. Variables: .env.example; no introducir secretos en Git. La ejecución valida 119 pruebas privadas, HTTP, RAG y QLoRA real. No confundir las pruebas públicas CI con la validación privada.
## Evidencia
- [Benchmark agregado](evidencias/benchmark_R6_agregado.json)
- [Resultados RAG B04/B05](evidencias/rag_R6.json)
- [99 pruebas públicas en entorno limpio](evidencias/validacion_ci_local_R6.json) — CI remota pendiente.
- [Preparación real Linux](evidencias/validacion_preparacion_R6.json)
- [Resultados completos interpretados](../docs/RESULTADOS_R6.md)
- [Arquitectura y decisiones](../docs/decisions.md)
- [Guion cinco minutos](../docs/CP4_GUION_5_MIN_R6.md)
La ejecución Windows se incorpora como evidencia agregada al publicar; PASS de ingeniería no equivale a aptitud para producción.
