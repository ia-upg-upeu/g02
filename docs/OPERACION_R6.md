# Operación y preparación para futuro piloto institucional

La aplicación R6 está restringida a 127.0.0.1. El paquete no crea conexiones con base de datos hospitalaria ni modifica esquemas institucionales. El único origen externo opcional es la descarga del modelo público de embeddings. No se incorporan credenciales, aptitud clínica, decisiones de alta, ni datos identificables.

## Controles incluidos
- SHA-256 del paquete, modelo original y candidato, configuración y datos agregados. Verificación de esquema y equivalencia del candidato portable; no implica firma digital ni auditoría independiente.
- Puerto separado 8768; Python 3.12 para API/ML y Python 3.11 para worker CP3. El proceso QLoRA reutiliza su adaptador existente. Una ranura generativa, límite de tiempo y respaldo determinista.
- Protección local de origen/host, longitud JSON y cabeceras; validación del dominio y casos artificiales. La detección de términos de privacidad es defensa adicional, no una solución DLP.
- Indicadores, predicción y consulta histórica deterministas. QLoRA solo para selección documental ambigua; respuestas limitadas a citas recuperadas. Los contadores de sesión son agregados y se reinician.
- Registro de modelos en evidencias/benchmark_R6.json: horizonte, modelo, fechas de ajuste, métricas, huellas de modelo y preprocesador. Se conserva el original CP2 como referencia y no se promueve automáticamente el candidato.

## Criterios pendientes para piloto
1. Autorización y revisión de propósito, acceso y custodia institucional; separación de ambientes y registro de versiones.
2. Ventana posterior no utilizada para selección, con protocolo firmado y criterios de aceptación de MAE, sesgo por horizonte y tópico, P90 y cobertura. Comparar modelo frente a referencia simple y original sobre la misma población. Evaluar deriva, faltantes y retraso en disponibilidad de los datos.
3. Diseño explícito de extracción asistida, solo triaje y tópicos elegibles; comprobar trazabilidad en tiempo real de cada variable. No inferir ocupación de los conteos de triajes.
4. Evaluación de privacidad y seguridad institucional: autenticación, autorización por roles, TLS interno, pruebas de carga y penetración, dependencias, copias, auditabilidad y continuidad. No habilitar exposición de esta API a red.
5. Piloto en sombra sin mostrar estimación individual como instrucción clínica; supervisión de calidad y revisión de errores. Política de rollback y revisión periódica; autorización previa a cualquier uso operativo.
6. Los candidatos experimentales tienen sesgo negativo y empeoran P90 en T+60. Evaluar soluciones asimétricas/quantiles de forma preespecificada, sin ajustar sobre la ventana de contraste ya analizada.

R6 no es un dispositivo validado ni una certificación de software listo para producción hospitalaria. No utilizar para atención de pacientes reales.
