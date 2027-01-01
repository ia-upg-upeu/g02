# Reproducción privada y controlada del análisis

Trabajar únicamente sobre una copia del repositorio y en un entorno autorizado. No introducir bases nominales en GitHub, Biblioteca ni logs. La rutina lee las fuentes localmente, utiliza claves pseudonimizadas temporales en RAM y exporta solamente agregados, modelos y configuración. Esos modelos/archivos se mantienen bajo custodia privada. No incluye datos hospitalarios.

Instalar dependencias desde la raíz con Python 3.12:
```bat
python -m pip install -r research\requirements.txt
```
Ejecutar con las rutas reales de los ZIP originales:
```bat
python research\benchmark.py --historico "D:\datos\2025.zip" --q1 "D:\datos\2026_1.zip" --q2 "D:\datos\2026_2.zip" --lab "D:\datos\Laboratorio.zip" --img "D:\datos\Imagenologia.zip" --examenes "D:\datos\Examenes.zip" --lab_complemento "D:\datos\ayd_SolicitudesPorTipoDeExamen_Pat_202611150759.zip" --out "D:\experimentos\benchmark_R6_replicacion.json" --artifact-dir "D:\experimentos\candidatos_R6"
```
Las rutas son ejemplos. Las fuentes exactas se identifican por SHA-256 en evidencias/benchmark_R6.json. La estimación utiliza cohortes estrictas del centro 002 y particiones temporales. El pipeline compara modelos y ajusta en 2025, calibra mediante residuos y vuelve a evaluar 2026; no es contraste independiente. Bootstrap con semilla fija, pero el orden de grupos pseudonimizados utiliza sal aleatoria: los extremos del IC pueden variar ligeramente; no se exige igualdad binaria entre plataformas. Los nuevos artefactos no deben reemplazar el registro validado sin revisión explícita.

Los modelos nativos LightGBM (.txt) y los esquemas JSON fueron exportados y contrastados numéricamente contra su pipeline; los CP2 se mantienen con sus hashes originales y exportación portable verificada. No utilizar pickle de procedencia desconocida; solo archivos de custodia propia y SHA esperado. El nombre de fuente y el esquema de características no contienen datos individuales.
