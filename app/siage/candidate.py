"""Private native LightGBM research candidate. Explicit artificial context, never a live data source."""
import json,hashlib,math
from pathlib import Path
from functools import lru_cache
import numpy as np
from . import original_predictor as orig
ROOT=Path(__file__).resolve().parents[2]
DIR=ROOT/'private'/'r6_candidates'
DEMAND=['demanda_60','demanda_180','topico_60','topico_180']
VITAL={'PRESARTSISTOLA':(1,350),'PRESARTDIASTOLICA':(1,250),'SATURACIONOXIGENO':(1,100),'PULSO':(1,300),'FRECRESPIRATORIA':(1,200),'ESCALAGLASGOW':(3,15)}
def portable_vector(schema,row):
    values=[];missing=[]
    for k,stat in zip(schema['numeric'],schema['statistics']):
        val=row.get(k)
        missing.append(val is None or (isinstance(val,float) and math.isnan(val)))
        if stat is not None:values.append(stat if missing[-1] else float(val))
    values += [float(missing[i]) for i in schema['indicator_indices']]
    for key,cats in zip(schema['categorical'],schema['categories']):
        val='__MISSING__' if row.get(key) is None else str(row[key])
        values += [float(val==c) for c in cats]
    if len(values)!=schema['features'] or not all(math.isfinite(x) for x in values):raise ValueError('Esquema de preprocessing incompatible')
    return np.asarray([values],dtype=float)
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
@lru_cache(maxsize=3)
def load(variant):
    from .r6 import analysis_data
    from lightgbm import Booster
    if variant not in orig.DIGESTS:raise ValueError('Horizonte inválido')
    registry=analysis_data()['models'][variant]['candidate_artifact']
    schema=DIR/(variant+'.json');model=DIR/(variant+'.txt')
    if not registry or digest(schema)!=registry['schema_sha256'] or digest(model)!=registry['model_sha256']:raise ValueError('Candidato sin integridad')
    data=json.loads(schema.read_text(encoding='utf-8'))
    if data['variant']!=variant or data['model_sha256']!=registry['model_sha256']:raise ValueError('Candidato incompatible')
    booster=Booster(model_file=str(model))
    if booster.num_feature()!=data['features']:raise ValueError('Cantidad de características incompatible')
    return data,booster
def config():
    """Catalog of only training-domain inputs (no individual values). CAS labels from the separately aggregated catalog."""
    catalog=json.loads((ROOT/'app'/'data'/'cas_catalog_r6.json').read_text(encoding='utf-8'))
    out={}
    for v in orig.DIGESTS:
        s,_=load(v)
        values=s['categories'][s['categorical'].index('CAS_ADSCRIPCION')] if 'CAS_ADSCRIPCION' in s['categorical'] else []
        out[v]={'candidate':s['candidate'],'numeric':s['numeric'],'cas':[{'id':k,'label':catalog.get(k,'CAS '+k)} for k in values if k!='__MISSING__' and k in catalog],'allow_missing_cas':'__MISSING__' in values}
    return out
def predict_research(req,context):
    orig.prepare(req)
    if req['topic'] in ('07','S3'):raise ValueError('Tópico fuera de alcance')
    v=req['variant'];row=orig.prepare(req);s,m=load(v)
    required=set(s['numeric'])|set(s['categorical']);extra=required-set(row)
    if not isinstance(context,dict) or set(context)!=extra:raise ValueError('Contexto experimental incompleto o no permitido')
    for k,x in context.items():
        if k in DEMAND or k in ('lab60','img60'):
            if type(x) is not int or not 0<=x<=10000:raise ValueError('Conteo artificial inválido')
        elif k in VITAL:
            if x is not None and (type(x) not in (int,float) or not math.isfinite(x) or not VITAL[k][0]<=x<=VITAL[k][1]):raise ValueError('Valor técnico fuera de dominio')
        elif k=='CAS_ADSCRIPCION':
            allowed=s['categories'][s['categorical'].index(k)]
            if (x is None and '__MISSING__' not in allowed) or (x is not None and (not isinstance(x,str) or x not in allowed)):raise ValueError('CAS no soportado')
        else:raise ValueError('Variable no autorizada')
    if set(DEMAND)<=set(context):
        if context['demanda_60']>context['demanda_180'] or context['topico_60']>context['topico_180'] or context['topico_60']>context['demanda_60'] or context['topico_180']>context['demanda_180']:raise ValueError('Conteos inconsistentes entre ventanas')
    if v=='T60_solicitudes':
        group='LAB+IMG' if context['lab60'] and context['img60'] else 'LAB' if context['lab60'] else 'IMG' if context['img60'] else 'NINGUNO'
        if group!=req['group60']:raise ValueError('Grupo y conteo de solicitudes no coinciden')
    row.update(context)
    # Validate categories against the training domain; no silently unknown categories.
    for k,values in zip(s['categorical'],s['categories']):
        val='__MISSING__' if row.get(k) is None else str(row[k])
        if val not in values:raise ValueError('Categoría no observada en ajuste: '+k)
    pred=float(m.predict(portable_vector(s,row),num_threads=2)[0])
    if not math.isfinite(pred):raise ValueError('Salida no finita')
    original=orig.predict(req)
    return {'status':'ok','variant':v,'original_min':float(original['minutes_display']),'candidate_min':round(max(0,pred),2),'candidate':s['candidate'],'model_sha256':s['model_sha256'],'scope':'Comparación artificial retrospectiva. Candidato no promovido; no uso asistencial. Conteos manuales ficticios.'}
