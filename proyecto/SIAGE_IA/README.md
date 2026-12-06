# SIAGE-IA — entorno técnico CP1

Prototipo futuro de integración de los modelos predictivos T0/T+60 de permanencia con una capa generativa de consulta y explicación. El piloto no implementa todavía dicha conexión. El CP1 contiene diagnóstico, instalación y piloto técnico, no la aplicación final. Desarrollo local Windows CMD/Visual Studio Code. No utilizar información asistencial en el piloto.

## Ejecución
Requisitos: Python 3.11.9 x64, espacio libre, conexión a Hugging Face y autorización TI para instalar software. Desde la raíz del repositorio:

```cmd
cd proyecto\SIAGE_IA
00_DIAGNOSTICO.bat
00_PREVUELO.bat
04_PRUEBAS.bat
01_INSTALAR.bat
01_INSTALAR_QLORA.bat
02_PILOTO.bat
```

Instalación base y bitsandbytes separadas para aislar fallas. El piloto usa ocho ejemplos aritméticos artificiales; puede ampliarse a veinte con .venv\Scripts\python.exe scripts\pilot.py --method qlora --examples 20. Acumulación 8 y normalización de último grupo parcial. Reporta versión de pesos, SHA-256, pérdida, cambio de adaptador, recarga, tiempos, memoria RSS y dependencias. Si falla, conservar el error; 03_PILOTO_LORA.bat es alternativa técnica, no sustitución automática del método científico. No ejecutar pilotos simultáneamente ni en servidor productivo.

El auditor local 05_AUDITAR.bat "D:\RUTA_FUENTES" "D:\RUTA\verificacion_fuentes.json" requiere el manifiesto institucional autorizado, que deliberadamente no se sube a GitHub. No extrae archivos.
Outputs, dependencias instaladas y adaptadores quedan excluidos. No subir registros, pesos ni documentos institucionales. Los rangos de dependencias no son lockfile certificado: pip freeze registra la instalación efectiva.

## Validación disponible
15 pruebas unitarias de lógica y auditoría en entorno de preparación Python 3.13.5, y compilación sintáctica, satisfactorias. En PC objetivo Windows 10/Python 3.11.9 se instalaron dependencias, descargaron pesos y ejecutó satisfactoriamente el piloto QLoRA CPU; 15/15 pruebas unitarias aprobadas en 0.012 s. Ver [resultados](../../CP1/RESULTADOS_PILOTO.md). Control de RAM cooperativo, no límite impuesto por el SO. Las pruebas no acreditan calidad del asistente.

El preflight no instala ni descarga: verifica Python 3.11.9 x64, 20 GiB de disco y 12 GiB de RAM disponible como umbrales propuestos, no como certificación. El piloto registra longitud real de secuencias; la extrapolación de ejemplos cortos no representa el entrenamiento definitivo.
