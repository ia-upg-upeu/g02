# CP3: ajuste QLoRA (E03)

`train_r6.py` es una copia byte a byte del runner original de entrenamiento,
registrado en el reporte de ejecución local R6 (SHA-256
`b67f4e83ac5e8e051a877743179e94eaff8628457c994dc1d3819ffac090a7c8`).
Su ubicación dentro de este repositorio cumple la estructura de entrega; no
se ha modificado para simular que todos sus requisitos privados están disponibles.

El runner original se ejecuta desde `scripts/avance/train_r6.py` del proyecto
local, en Python 3.11.9. Requiere los módulos originales
`scripts/cp3/engine.py`, `scripts/cp3/smoke_resume.py`,
`scripts/cp2_integrado/prepare_sft.py` y `scripts/avance/common.py`, los
datos autorizados y el modelo base local. Los módulos y el dataset no forman
parte de esta copia pública. El propio código valida hashes, versión y
autorización antes de entrenar.

Desde el proyecto local original, para auditoría sin entrenamiento:

```cmd
python scripts\avance\train_r6.py
```

El entrenamiento real requiere el argumento `--train` y el documento
de autorización, además de los demás requisitos del script. No se recomienda
reentrenar sin la autorización institucional correspondiente.

Para verificar las evidencias públicas desde la raíz de este repositorio:

```cmd
python CP3/codigo/verificar_agregados.py
```

[Configuración y evaluación](../../docs/experiments.md) |
[CP3](../../CP3/README.md)

Configuración original registrada: [configs/cp3_r6.json](../../configs/cp3_r6.json). Verificación offline: `python eval/verificar_cp3.py` desde la raíz. Los módulos y datos privados siguen siendo necesarios para reentrenar; el paquete R12 no afirma reproducibilidad completa sin ellos.
