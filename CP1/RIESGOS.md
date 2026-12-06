# Riesgos y aceptación institucional
| Riesgo | Control | Evidencia prevista |
|---|---|---|
| Fuga de datos | división por familia y escenario; prueba congelada | auditoría CP2 |
| Fuga temporal | predictores disponibles al horizonte | reglas de enlace |
| Sobreajuste | baseline y comparación pareada | CP3 |
| Alucinaciones | cálculos deterministas, referencias, abstención | pruebas CP4 |
| Prompt injection | corpus como datos, servicios permitidos, sin SQL libre | batería de ataques |
| Datos personales | minimización, autorización y revisión de commits | pruebas de no exposición |
| Insuficiencia hardware | piloto, modelo menor/LoRA | resultados reales y cambio comunicado |
| Uso clínico incorrecto | fuera del flujo asistencial; supervisión humana | validación independiente |
| Drift | monitoreo y reevaluación | aceptación del responsable |
| Producción insegura | RBAC, HTTPS, secretos, logs mínimos, backups, rollback | preproducción y pruebas de carga |
| GitHub público | publicación selectiva sin datos originales | revisión de commits y Pull Request oficial |

El prototipo académico no autoriza producción. Fase institucional: Linux autorizado, MariaDB solo lectura y consultas parametrizadas, control de acceso a documentos, validación contra consultas oficiales, carga/concurrencia, restauración, control de versiones y conformidad. No permitir al LLM decidir alta, diagnóstico o tratamiento. Las metas experimentales no sustituyen la aceptación institucional.
