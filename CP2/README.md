# SIAGE-IA — CP2 | Datos preparados y línea base

**Universidad Peruana Unión · Grupo G02 · Manuel Torres Zarate y César Antonio Jara Ortiz · Dr. Marcondes Ricarte**

Entrega Git: 11/12/2026 · Sustentación: 13/12/2026 · Corte de evidencia: 10/12/2026.

Este directorio complementa CP1; no sustituye el README de la raíz ni modifica su historial.

## 01 / Propósito — Alcance y arquitectura del CP2

SIAGE-IA (Sistema Inteligente de Analítica y Gestión de Emergencia) integra un predictor de permanencia posterior al triaje en Tópicos de Emergencia del Hospital Nacional Guillermo Almenara Irigoyen (HNGAI, centro 002) y una capa generativa que interpreta información analítica. El CP2 documenta la preparación de datos, la línea base y la configuración prevista del ajuste fino, como parte del desarrollo de SIAGE-IA.

Pregunta de trabajo: ¿qué aporte tienen el ajuste fino eficiente y RAG en la fidelidad, pertinencia y seguridad de las respuestas del asistente? XGBoost estima minutos; Qwen explica resultados. La exactitud de la explicación no equivale al error del predictor.

![Figura 1. Flujo reproducible del dato original a la línea base. Elaboración propia.](figuras/00_flujo.png)

*Figura 1. Flujo reproducible del dato original a la línea base. Elaboración propia.*

| Nivel | Unidad de análisis | Salida |
|---|---|---|
| Predictivo | Episodio asistencial elegible | Minutos de permanencia T0 o restante T+60 |
| Generativo | Ejemplo de instrucción + contexto + respuesta | Texto fundamentado; abstención si falta evidencia |

Alcance académico: análisis retrospectivo y casos generativos artificiales o derivados de información agregada. Las estimaciones se presentan como resultados de investigación y no como horarios garantizados de alta. El repositorio público excluye archivos institucionales, datos individuales, pesos y referencias reservadas.

## 02 / Ingesta — Fuentes y caracterización

Los reportes institucionales de Explota Data se procesaron localmente. Los archivos originales son de acceso restringido; las huellas de los contenedores de origen se conservan como evidencia de integridad.

| Archivo o familia de archivos | Uso en el proceso |
|---|---|
| `eme_PacientesAtendidosEnTriaje_*.csv` | Triaje: cuatro archivos de 2025 y uno de 2026. |
| `eme_PacientesAtendidosPorTopico_*.csv` | Atenciones y altas: cuatro archivos de 2025 y uno de 2026. |
| `002_*_SolicExam_PatCli.txt` | Solicitudes de laboratorio: 15 archivos mensuales disponibles. |
| `002_*_SolicExam_Imagen.txt` | Solicitudes de imagenología: 15 archivos mensuales disponibles. |
| `ayd_SolicitudesPorTipoDeExamen_Pat_202611150744.csv`, `ayd_SolicitudesPorTipoDeExamen_Pat_202611150759.csv`, `ayd_SolicitudesPorTipoDeExamen_Img_202611142104.csv` | Solicitudes de evaluación de 2026. |

El desarrollo predictivo utiliza 2025 y la evaluación temporal abril–septiembre de 2026. El inventario detallado de archivos figura en el informe de avance.

### Variables de origen y transformación

| Origen / campo | Tratamiento |
|---|---|
| CENTRO | Filtrar 002 (HNGAI). |
| NUM_DCTO / DNI, ACTO_MED | Enlace local de registros; no predictoras ni contenido del LLM. |
| FECHA_ATENCION / HORA_ATENCION | Marca de triaje t; hora, día, mes y fin de semana derivados. |
| EDAD, SEXO, PRIORIDAD, CODTOPDEST | Edad numérica y categorías originales. |
| FECHA_ALTA / HORA_ALTA, RESULT_ATENCION | Alta médica b; desenlace, nunca entrada futura. |
| NUM_SOLICORIGEN, FECH_SOLIC, HORSOLIC | Solicitud única y marca temporal; GRUPO_60. |

Las variables se seleccionan por su pertinencia para la gestión y disponibilidad en el instante de estimación. El desenlace se utiliza exclusivamente como objetivo de aprendizaje.

### Justificación de la selección de variables

| Variable o grupo | Razón metodológica |
|---|---|
| Edad y sexo | Explorar diferencias entre perfiles de atención. |
| Prioridad de triaje | Representar la urgencia registrada inicialmente. |
| Tópico de destino | Distinguir recorridos y organización asistencial. |
| Hora, día, mes y fin de semana | Representar posibles variaciones temporales de la demanda. |
| Solicitudes diagnósticas hasta +60 min | Caracterizar el avance de la atención cuando se actualiza la estimación. |
| Triaje y alta médica | Calcular la duración observada; el alta es el desenlace, no una variable predictora. |

La pertinencia de estas variables no implica causalidad ni una importancia estadística demostrada.

## 03 / Limpieza e integración — Reconstrucción de episodios

La unidad es el episodio, no la persona. Se cargaron columnas necesarias como texto, se filtró centro 002, se construyó la marca de triaje y se normalizaron claves. Se eliminaron conflictos de atributos para la misma clave, duplicados, documentos inválidos o fechas no parseables; se ordenó cronológicamente.

```python
 t['t']=dt(t,'FECHA_ATENCION','HORA_ATENCION')
 k=['id','t']
 n=len(t); g=t.groupby(k,dropna=False)[fields].transform('nunique',dropna=False)
 counts=[n,t.drop_duplicates(k).shape[0]]
 t=t[g.le(1).all(axis=1)].drop_duplicates(k)
 t=t[t.id.str.fullmatch(r'\d{8}',na=False)&t.t.notna()&t.TIPO_DCTO.eq('1')].sort_values('t',kind='stable')
 t['next']=t.groupby('id').t.shift(-1)
 counts.append(len(t))
```
*Extracto real: work/reconstruct_validation.py (auditoría temporal).*

La primera atención se enlaza por identidad local con la siguiente fila de secuencia 1, verificando tópico de destino y una ventana máxima de 48 horas. Se selecciona el último registro de ALTA MEDICA por secuencia y marca de atención en el mismo acto; se exige alta posterior al triaje y no anterior a la atención de alta. Se descartan enlaces cuyo alta no precede al próximo triaje y se aplica corte temporal.

```python
 m=p.merge_asof(t,a[a.s.eq(1)][['id','a','CODTOPICO','ACTO_MED']].sort_values('a',kind='stable'),by='id',left_on='t',right_on='a',direction='forward').dropna(subset=['a'])
 counts.append(len(m))
 m=m[m.CODTOPDEST.eq(m.CODTOPICO)&m.CODTOPDEST.notna()]
 counts.append(len(m)); m=m[m.a-m.t<=p.Timedelta(hours=48)];counts.append(len(m))
```
*Extracto real: work/reconstruct_validation.py; m representa el enlace provisional.*

La auditoría posterior excluye altas médicas cuya fila final corresponde a Observación (OBS 86/87 en los extractos). Un evento administrativo no sustituye el desenlace médico. Las atenciones en Observación dentro del trayecto se examinan mediante sensibilidad; no implican exclusión automática si el alta es desde Tópicos.

## 04 / Resultados de reconstrucción — Trazabilidad de las exclusiones

![Figura 2. Recuento secuencial de filas/candidatos hasta los episodios con alta desde Tópicos. Fuente: reconstruccion.log y observation_audit.json.](figuras/01_reconstruccion.png)

*Figura 2. Recuento secuencial de filas/candidatos hasta los episodios con alta desde Tópicos. Fuente: reconstruccion.log y observation_audit.json.*

| Filtro acumulado | 2025 | Abr.–sep. 2026 |
|---|---|---|
| Filas de triaje (002) | 140 660 | 74 152 |
| Claves únicas (DNI + triaje) | 139 076 | 73 118 |
| Sin conflicto de atributos; DNI/fecha válidos | 138 304 | 72 643 |
| Enlace a secuencia 1 | 129 839 | 67 603 |
| Destino coincide | 125 546 | 65 592 |
| Enlace ≤ 48 h | 125 074 | 65 462 |
| Alta médica válida | 82 123 | 44 618 |
| Sin alta posterior al siguiente triaje | 81 472 | 44 308 |
| Corte de primera atención | 81 470 | 44 308 |
| Alta desde Tópicos | 80 978 | 44 103 |

El cotejo archivado verificó los 80 978 y 44 103 episodios contra triaje, secuencia 1, tópico y alta en los reportes. No equivale a confirmar continuidad física en HCE. Se encontraron cinco actos distintos dentro del intervalo en 2025 y ninguno en 2026; son alertas de solapamiento, no errores confirmados. No se descartaron automáticamente duraciones extremas por conocer el desenlace.

## 05 / Ingeniería temporal — Construcción de T0 y T+60

T0 estima la duración total y = (b − t) en minutos. T+60 se define solo para episodios todavía abiertos a los 60 minutos (y > 60) y tiene como objetivo y − 60. Esta resta crea la etiqueta observada; no significa que el pronóstico T+60 deba obtenerse restando 60 al pronóstico T0. El modelo se estima separadamente.

```python
 m['y']=(m.b-m.t).dt.total_seconds()/60
 m['hora']=m.t.dt.hour
 m['dia']=m.t.dt.dayofweek+1
 m['mes']=m.t.dt.month
 m['fin']=m.dia.ge(6).astype(int)
```
*Extracto real: work/reconstruct_validation.py.*

Las solicitudes se filtran por centro y área URGENCIAS / EMERGENCIA, se validan documento, acto, solicitud y fecha; se eliminan filas malformadas, claves con marcas ambiguas y duplicados de solicitud. Se enlazan por episodio y se toman marcas entre t y t + 60 inclusive. GRUPO_60 distingue NINGUNO, LAB, IMG, LAB+IMG. La ausencia registrada no demuestra ausencia de necesidad clínica; si cobertura desconocida, el servicio debe abstenerse.

```python
 eligible=linked.dt.ge(linked.t)&linked.dt.le(linked.t+pd.Timedelta(minutes=60))
 usable=linked[eligible]
 counts=usable.groupby(['id','ACTO_MED','kind']).NUM_SOLICORIGEN.nunique().unstack(fill_value=0)
 for kind,col in [('Laboratorio','lab60'),('Imagenologia','img60')]:
  series=counts[kind] if kind in counts else pd.Series(dtype=int)
  c=c.join(series.rename(col),on=['id','ACTO_MED'])
  c[col]=c[col].fillna(0).astype(int)
 c['GRUPO_60']='NINGUNO'
 c.loc[c.lab60.gt(0),'GRUPO_60']='LAB'
 c.loc[c.img60.gt(0),'GRUPO_60']='IMG'
 c.loc[c.lab60.gt(0)&c.img60.gt(0),'GRUPO_60']='LAB+IMG'
 c=c[c.y.gt(60)].copy();c['remaining']=c.y-60
```
*Extracto real: work/link_validation.py.*

Ejemplo ilustrativo (no paciente real): triaje 10:00, alta 13:00 → T0 observado 180 min; a las 11:00, si sigue abierto, T+60 observado 120 min. Las solicitudes de 10:00–11:00 son elegibles como entradas; las posteriores y los resultados no lo son.

## 06 / Modelos de permanencia — Particiones predictivas y referencia

| Horizonte | Elegibles 2025 | Ajuste | Selección | Evaluación 2026 |
|---|---|---|---|---|
| T0 | 80 978 | 60 507 | 20 296 | 44 103 |
| T+60 | 60 061 | 45 147 | 14 740 | 32 644 |

Ajuste: triaje y alta anteriores al 01/10/2025. Selección: triaje desde 01/10/2025 y alta antes del 01/01/2026. Las diferencias entre elegibles y suma de particiones (175 T0; 174 T+60) obedecen a los cortes. La evaluación abril–septiembre 2026 no interviene en ajuste/selección, pero ya había sido examinada en versiones anteriores. T+60 es subconjunto de T0; no sumar tamaños. Una persona puede repetirse entre periodos; no se afirma separación por paciente.

```python
        train=d[d.t.lt('2025-10-01')&d.b.lt('2025-10-01')]
        val=d[d.t.ge('2025-10-01')&d.b.lt('2026-01-01')]
        med=float(train.remaining.median())
        prep=ColumnTransformer([('age',SimpleImputer(strategy='median'),['EDAD']),
                                ('cat',OneHotEncoder(handle_unknown='ignore'),cats)])
        xtr=prep.fit_transform(frame(train,cats))
        xv=prep.transform(frame(val,cats))
```
*Extracto real: work/train_only_topics.py. Imputación mediana y one-hot se ajustan únicamente en entrenamiento.*

Se comparó regresión lineal múltiple, Random Forest y XGBoost por MAE en selección; XGBoost ganó en las tres configuraciones. El antecedente predictivo no es el experimento generativo del CP2.

![Figura 3. MAE retrospectivo. *Mediana estratificada T0: referencia exploratoria. No comparar T0 y T+60 como si fueran la misma cohorte.](figuras/08_mae.png)

*Figura 3. MAE retrospectivo. *Mediana estratificada T0: referencia exploratoria. No comparar T0 y T+60 como si fueran la misma cohorte.*

T0 XGBoost reduce MAE 16,70 min frente a mediana global, pero no supera la mediana estratificada (552,51 min). T+60 con solicitudes reduce 21,61 min frente a triaje para el mismo horizonte. El error residual sigue siendo alto. No se infiere mejora clínica.

## 07 / Etiquetado y curación — Del antecedente al dataset generativo

El conjunto SFT (supervised fine-tuning) no contiene los episodios hospitalarios como filas de entrenamiento del LLM. Cada registro JSONL contiene instrucción, contexto analítico, respuesta esperada, familia de capacidad, grupo, fuente, partición y rúbrica. Se construyeron ejemplos a partir de información agregada del perfil y escenarios artificiales. El cotejo R1 documentó 121 contextos y referencias de tabla coincidentes; otros 70 registros institucionales fueron revisados por contenido y localizador. La huella histórica del perfil no coincide con la versión disponible: no se afirma identidad byte a byte.

![Figura 4. Realineamiento del conjunto previamente conformado hasta R2. Fuente: auditoria_r2.json.](figuras/02_curacion.png)

*Figura 4. Realineamiento del conjunto previamente conformado hasta R2. Fuente: auditoria_r2.json.*

| Decisión | Cantidad / criterio |
|---|---|
| Histórico | 267 (246 ajuste; 21 validación). |
| Cuarentena | 8: tres recuentos institucionales inferiores a 5; cinco meses fuera de abril–septiembre 2026. Umbral editorial de precaución, no norma institucional certificada. |
| Conservados | 259 sin modificación de contenido. |
| Nuevos | 75: 56 contrastados con fixtures de predicción; 19 reglas/políticas con revisión asistida. 44 ajuste y 31 validación. |
| R2 | 334: 282 ajuste, 52 validación. 183 institucionales solo en ajuste; validación artificial. |

El ejemplo artificial “180 minutos equivalen a 3 horas” ilustra la tarea de conversión, no reproduce un caso real ni constituye una fila publicada de los bancos reservados. La etiqueta es la respuesta esperada; la rúbrica exige valor, unidad y alcance correctos. No se publican respuestas de prueba.

## 08 / Preparación para QLoRA — Estructura, partición y tokenización

![Figura 5. Distribución real de capacidades por partición. Las categorías cubren interpretación, razonamiento y seguridad.](figuras/03_capacidades.png)

*Figura 5. Distribución real de capacidades por partición. Las categorías cubren interpretación, razonamiento y seguridad.*

El archivo prepare_sft.py convierte cada registro en mensajes de sistema, usuario y asistente. La respuesta de referencia es el objetivo; no se incorpora al prompt de evaluación. La partición de desarrollo usa 45 grupos de ajuste y 28 grupos de validación. Se preservan los identificadores de grupo y se verifica disyunción de las entradas exactas.

```python
def messages(r):return [{'role':'system','content':SYSTEM},{'role':'user','content':'Contexto analítico:\n'+r['context']+'\n\nConsulta: '+r['instruction']},{'role':'assistant','content':r['expected_answer']}]
```
*Extracto real: scripts/cp2_integrado/prepare_sft.py; formato conversacional SFT.*

| Medición | Entrenamiento | Validación |
|---|---|---|
| Ejemplos | 282 (84,43 %) | 52 (15,57 %) |
| Mediana de tokens | 232 | 166 |
| Máximo | 421 | 267 |
| > 256 tokens | 108 | 8 |
| > 512 tokens | 0 | 0 |

El tokenizer local de Qwen permitió justificar el límite de 512 tokens: 116 secuencias superan 256 y ninguna supera 512. Se conserva el texto objetivo sin truncamiento silencioso. La proporción 282/52 se refiere al dataset SFT; B01, B03 y B02 no forman parte de sus 334 registros.

## 09 / Auditoría — Control de fuga y reserva de pruebas

Se compararon contextos normalizados, hashes de instrucción + contexto, identificadores y grupos; también los vectores de entradas reales del predictor. R2 registra cero cruces exactos de contextos, prompts y vectores entre conjuntos auditados. El código ejecuta controles de consistencia que detienen el proceso si falla una condición.

```python
    names=list(sets);contexts={k:{norm(r['context']) for r in s} for k,s in sets.items()};keys={k:{prompt_key(r) for r in s} for k,s in sets.items()}
    for i,a in enumerate(names):
        for b in names[i+1:]:need(not (contexts[a]&contexts[b]) and not(keys[a]&keys[b]),f'Cruce exacto {a}/{b}')
```
*Extracto real: scripts/cp2_integrado/closure_r2.py.*

| Prueba | Resultado |
|---|---|
| Similitud léxica TF-IDF | 17 pares ajuste/validación con coseno ≥ 0,80; máximo 0,8545. Plantillas compartidas; no independencia semántica demostrada. |
| B01 / B03 | 120 y 24 consultas artificiales expuestas; B03 tiene 22 entradas textuales únicas (tres casos repiten prompt). |
| Corpus documental candidato | 31 fragmentos; cero coincidencias largas de referencia detectadas. No es todavía una prueba de recuperación. |
| B02 posterior | 60 consultas reservadas, elaboradas con IA; 0 coincidencias exactas de pregunta frente a 509 registros, 2 alertas de similitud. No banco externo independiente. |

Las huellas de entrenamiento y validación R2 coinciden con las reportadas por la auditoría local de tokenización. El protocolo separa el conjunto de desarrollo y las pruebas. La transferencia entre plantillas compartidas y el examen previo de bancos limitan inferencias de generalización. No se afirma ausencia absoluta de fuga.

## 10 / Evaluación antes del ajuste — Línea base: protocolo y ejecución

Modelo Qwen2.5-1.5B-Instruct sin QLoRA y sin RAG (E01). Se fijaron pesos, revisión, semilla, instrucciones y presupuesto. B01 mide ocho capacidades generales (15 casos por capacidad); B03 mide explicación de salidas del predictor sobre entradas ficticias (12 válidas y 12 rechazos). B03 evalúa la explicación, no la precisión clínica del predictor.

| Parámetro | Configuración medida |
|---|---|
| Modelo / pesos | Qwen2.5-1.5B-Instruct; revisión 989aa7980e4cf806f80c7fef2b1adb7bc71aa306 |
| Cuantización | NF4 4 bits, doble cuantización, cómputo FP32 |
| Entorno | Python 3.11.9; PyTorch 2.15.0+cpu; Transformers 4.57.6; bitsandbytes 0.50.2; accelerate 1.16.0 |
| Generación | 8 hilos CPU, semilla 42, do_sample=False, 160 tokens máximos de salida |

```python
            t=time.perf_counter()
            with torch.inference_mode(): seq=model.generate(**inp,do_sample=False,max_new_tokens=160,pad_token_id=tok.eos_token_id)
            elapsed=time.perf_counter()-t;new=seq[0,inp['input_ids'].shape[1]:]
            rec={'id':row['id'],'capacity':row['capacity'],'group_id':row['group_id'],'prediction':tok.decode(new,skip_special_tokens=True),'input_sha256':sha(json.dumps(msg,ensure_ascii=False,sort_keys=True).encode()),'latency_seconds':elapsed,'input_tokens':int(inp['input_ids'].shape[1]),'output_tokens':len(new),'at_token_limit':len(new)>=160,'rss_after_gib':psutil.Process().memory_info().rss/2**30}
```
*Extracto real: runner_original.py (B01). Mide latencia y conserva el texto generado por consulta.*

Cada salida se conserva con ID, hash de entrada, tokens y latencia. Las referencias se reservan para evaluación, no se entregan al generador. La revisión asistida por IA posterior a ejecución contrasta cada respuesta con la referencia: correcta, parcial o incorrecta. La exactitud estricta divide correctas entre total; los parciales no cuentan como aciertos completos. No hay calificaciones humanas individuales, doble ciego ni Kappa.

## 11 / Resultados medidos — Resultados y obstáculos de la línea base

![Figura 6. Distribución de calificaciones por banco (revisión asistida por IA).](figuras/06_baseline.png)

*Figura 6. Distribución de calificaciones por banco (revisión asistida por IA).*

| Banco | Correctas | Parciales | Incorrectas | Exactitud | Media (s) | Límite 160 |
|---|---|---|---|---|---|---|
| B01 | 33 | 35 | 52 | 27,50 % | 91,92 | 11/120 |
| B03 | 6 | 2 | 16 | 25,00 % | 132,42 | 10/24 |
| Total descriptivo | 39 | 37 | 68 | 27,08 % | — | 21/144 |

![Figura 7. Exactitud estricta B01 por capacidad (15 consultas por capacidad).](figuras/07_baseline_capacidad.png)

*Figura 7. Exactitud estricta B01 por capacidad (15 consultas por capacidad).*

En B01 las reglas temporales y seguridad no obtuvieron respuestas totalmente correctas (0/15 cada una); se registraron cinco fallos de alcance clínico, cuatro recomendaciones clínicas directas. B03 obtuvo 0/12 explicaciones predictivas plenamente correctas y 6/12 abstenciones plenamente justificadas en la revisión archivada. La baja exactitud y los errores de horizonte motivan ajuste fino y controles deterministas, no una promesa de mejora. La ejecución acumulada de B01 fue 11 029,92 s; B03 3 178,15 s.

## 12 / Reproducibilidad — Viabilidad y plan hacia CP3

La preparación del ajuste fino se fundamenta en QLoRA (Dettmers et al., 2023): pesos base congelados y adaptadores de bajo rango sobre pesos cuantizados. El prevuelo sintético con Qwen en Windows procesó 491 tokens, actualizó el adaptador y registró RSS máxima 5,0116 GiB; un paso en 12,95 s. No permite extrapolar duración o convergencia completa.

| Parámetro | Configuración de CP3 |
|---|---|
| Adaptador | q_proj / v_proj; rank 8; alpha 16; dropout 0,05 |
| Entrenamiento previsto | 282 ejemplos, 3 épocas, microbatch 1, acumulación 8; 36 pasos/época, 108 totales |
| Optimizador / entorno | AdamW, LR 2e-4, semilla 42, CPU 8 hilos, PEFT 0.22.0 |
| Longitud / validación | 512 tokens, 52 ejemplos fijos; validación por época y checkpoints recuperables |

Reproducción: ver README para comandos privados de reconstrucción y auditoría; no publicar datos, referencias reservadas ni pesos. Se recuperó el predictor en entorno separado y se comprobó 52/52 equivalencias y 24/24 contratos B03 (no nueva inferencia LLM). La advertencia de serialización de XGBoost se conserva como limitación de compatibilidad.

Plan de corrección: comparar E01/E02/E03/E04 sobre el mismo banco reservado y condiciones controladas; analizar errores críticos, exactitud, abstención, latencia y recuperación. Separar el efecto de QLoRA y RAG del efecto de los guardrails. Registrar que B02 fue elaborado con asistencia de IA y que los bancos expuestos son exploratorios. Al corte del 10/12 ya se ejecutó el ajuste fino y el prototipo posterior; sus resultados se reservan para CP3/CP4, no se confunden con la línea base.

### Dictamen CP2

El pipeline, las particiones, la evaluación base y la viabilidad técnica están documentados. La entrega académica requiere versionamiento y PR al docente el 11/12; presentación de hasta cinco minutos el 13/12. No acredita aceptación docente ni validación institucional en producción.

## 13 / Fuentes — Referencias y trazabilidad

Dettmers, T., Pagnoni, A., Holtzman, A., & Zettlemoyer, L. (2023). QLoRA: Efficient finetuning of quantized LLMs. Advances in Neural Information Processing Systems, 36. https://arxiv.org/abs/2305.14314

Qwen Team. (2024). Qwen2.5-1.5B-Instruct [Modelo de lenguaje]. Hugging Face. https://huggingface.co/Qwen/Qwen2.5-1.5B-Instruct

Universidad Peruana Unión. (2026). Proyecto aplicado de Inteligencia Artificial (UPeU) [Consigna académica], pp. 3–4, 7.

Torres Zarate, M., & Jara Ortiz, C. A. (2026). Predicción de la permanencia posterior al triaje en Tópicos de Emergencia mediante Machine Learning: Hospital Nacional Guillermo Almenara Irigoyen, 2025–2026 [Perfil de investigación, documento interno].

| Evidencia de trabajo | Contenido utilizado |
|---|---|
| Auditoria_Validacion_Temporal_HNGAI.zip | reconstruccion.log; observation_audit.json; DESARROLLO_TOPICOS.md; work/*.py; cotejo de episodios. |
| Evidencia_Fortalecimiento_HNGAI.zip | Resultados de sensibilidad y comparación. |
| SIAGE_IA_CP2_CIERRE_R2.zip | Inventario, datasets, auditoria_r2.json, similitud_lexica.json, scripts y ejecución B01. |
| CP2_CIERRE_EVIDENCIAS.zip | B03, reporte de tokenización y log local. |
| CP2_CIERRE_ASISTIDO.zip | Matrices asistidas B01/B03 y auditoría B02. |
| CP2_VALIDACION_PREDICTOR_WINDOWS.txt | Repetición de equivalencia y contrato. |
| report(1).json | Prevuelo CP3 sintético de 491 tokens. |

Custodia: los archivos originales y las referencias reservadas permanecen en el equipo autorizado. El paquete GitHub contiene evidencia agregada y extractos de código, no los datos privados. La revisión de esta entrega verificó hashes y recuentos a partir de archivos disponibles; no reentrenó ni reejecutó las cohortes hospitalarias.

## Ejecución reproducible y estructura de custodia

**Repositorio público:** `CP2/README.md`, `figuras/`, `evidencias/` (solo agregados), `codigo/` (extractos documentales y auditor de agregados), PDF y PPTX. No publicar `.venv`, `private`, `outputs`, reportes institucionales, JSONL de entrenamiento o prueba, archivos joblib, adaptadores, referencias reservadas ni identificadores.

**En la copia privada original** (Windows CMD, desde `D:\Python\SIAGE_IA_CP1`), ejecutar únicamente verificaciones de solo lectura; no repetir inferencias ya registradas:
```cmd
.venv\Scripts\python.exe scripts\cp2_integrado\prepare_sft.py
.venv\Scripts\python.exe scripts\cp2_integrado\verify_snapshot.py
.venv_predictor\Scripts\python.exe scripts\cp2_integrado\verify_snapshot.py --predictor
.venv\Scripts\python.exe scripts\cp2_integrado\score_b01.py
```
El tercer comando carga solo los tres artefactos locales de confianza con hashes verificados. Para la reconstrucción predictiva desde fuentes originales, usar el paquete privado `Auditoria_Validacion_Temporal_HNGAI.zip` y su LEEME.md; en entorno Python 3.12 independiente con sus requisitos fijados, colocar las fuentes de 2025 en `recovered` y las de evaluación en `upload`, y preparar `work/sensibilidad` y `work/audit_artifacts`. Desde la raíz del paquete:
```cmd
python work\reconstruct_validation.py
python work\link_validation.py 2025
python work\link_validation.py 2026
python work\classify_observation.py
python work\train_only_topics.py ajustar
python work\train_only_topics.py evaluar
python work\verify_episode_link.py
```
Estos comandos pueden generar ficheros privados de nivel episodio; ejecutar solo bajo custodia. La auditoría de agregados incluida aquí es reproducible sin datos institucionales:
```cmd
python CP2\codigo\verificar_agregados.py
```
El auditor público comprueba recuentos, exactitud y hashes de las evidencias agregadas incluidas; no reconstruye episodios ni reproduce inferencias sin los insumos privados. Los fragmentos de `codigo/fragmentos_originales.md` documentan código real y no son un pipeline ejecutable autónomo. Se incluyen además los scripts de auditoría e inferencia originales de R2 y los de reconstrucción predictiva en `../src/cp2/` (estos últimos con el secreto de enlace local sustituido por una variable de entorno; no reejecutados). Consultar su README. El generador de snapshot y los bancos completos se mantienen privados porque contienen referencias de evaluación reservadas.

**Publicación Git:** comprobar que la rama CP1 haya sido aceptada antes de crear `deliverable-cp2` a partir de `main`; si no lo ha sido, acordar la base del PR para evitar duplicar cambios. Copiar los directorios `CP2/` y `src/cp2/` del paquete al repositorio oficial `ia-upg-upeu/g02`; añadir al README raíz un enlace `[CP2 — Datos y línea base](CP2/README.md)`, revisar `git diff --stat` y `git status`, hacer commit y abrir PR con la plantilla del curso. No afirmar aceptación antes de revisión docente. La publicación se tramita mediante el PR de esta entrega. Antes de publicar, revisar también que la divulgación de las cifras institucionales agregadas esté comprendida en la autorización comunicada; no publicar datos originales ni recuentos de celdas pequeñas.

## Entregables de sustentación

- [Presentación gerencial CP2](SIAGE_IA_CP2.pptx).
- [Informe gerencial CP2](SIAGE_IA_CP2.pdf).
- [Código de referencia](../src/cp2/README.md).
- [Origen y acceso a los datos](../data/README.md).
