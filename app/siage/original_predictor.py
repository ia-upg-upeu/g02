"""Experimental structured predictor bridge. No patient IDs, database, network or clinical actions.
Load only the verified, locally authorized artifacts shipped with this package.
"""
from pathlib import Path
from datetime import datetime,timedelta
from functools import lru_cache
import hashlib, math, json, re
ROOT=Path(__file__).resolve().parents[2]
MODEL_DIR=ROOT/'private/cp2_predictive'
DIGESTS={'T0':'60dec2a7d1eed006c74e70b0f5c619540ea9e347f3c2059b9f07ac30ca72bd49','T60_triaje':'eb70d2f98b50a121e83900aefaf345b4a969c674ecf4c262fa08da79b24a6a8b','T60_solicitudes':'fbc1b8167e4c69d49bf82c20322c7e6e7513b8a4aad4b3a4111a1a66b7688ab6'}
PORTABLE_DIGESTS={'T0': {'model': 'c34aeae00ca355d322a4ecc3e5575e512d9734ae5f51c8671280a43da57f8810', 'preprocessor': 'd97b377ddad3cd0147b1b94456e774c915e2293e26aecfa74b95cb126a7f4ef8'}, 'T60_triaje': {'model': '932cc392fc5a9a5aeb1e15b36fcad19cd89639fae6d154806e4997615dbf12eb', 'preprocessor': 'd9993be637a19d30d465231c630efd29ddb55935520a5ca0335c1270210797f2'}, 'T60_solicitudes': {'model': 'bd38e387570231862f30a4d3ba84c151d0047e77ac4bf817a14b75aa385efce2', 'preprocessor': 'a98c3799ef76b1565cf0cedbb3c2ed14525f9c92a0f98b1355489f2d9d786190'}}
PORTABLE_DIR=MODEL_DIR/"portable"
GROUPS={'NINGUNO','LAB','IMG','LAB+IMG'}
BASE={'variant','age','sex','priority','topic','triage_at','as_of','artificial_case'}
EXTRA={'open_at_60','window_complete','group60'}
TOPICS={'02','03','05','06','07','08','16','19','50','83','S4','N5','S3'}
class ContractError(ValueError): pass

def require(condition,message):
    if not condition: raise ContractError(message)

def timestamp(s):
    require(isinstance(s,str) and re.fullmatch(r'\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}-05:00',s) is not None,'Fecha-hora ISO 8601 local con -05:00 requerida')
    try:return datetime.fromisoformat(s)
    except ValueError:raise ContractError('Fecha-hora inválida') from None

def artifact_paths(variant):
    require(variant in DIGESTS,'Variante no permitida')
    return (MODEL_DIR/(variant+'.joblib'),PORTABLE_DIR/(variant+'.json'),PORTABLE_DIR/(variant+'.preprocessor.joblib'))

def artifact_integrity(variant):
    a,m,p=artifact_paths(variant)
    expected=(DIGESTS[variant],PORTABLE_DIGESTS[variant]['model'],PORTABLE_DIGESTS[variant]['preprocessor'])
    return all(path.is_file() and hashlib.sha256(path.read_bytes()).hexdigest()==h for path,h in zip((a,m,p),expected))

@lru_cache(maxsize=3)
def load_bundle(variant):
    import joblib
    import xgboost
    require(variant in DIGESTS,'Variante no permitida')
    require(artifact_integrity(variant),'Artefacto original o portable ausente o huella no coincide')
    _,model_path,pre_path=artifact_paths(variant)
    # No deserializar un Booster encapsulado en Joblib: modelo nativo portable.
    b=joblib.load(pre_path)
    expected=['SEXO','PRIORIDAD','CODTOPDEST','hora','dia','mes','fin']+(['GRUPO_60'] if variant=='T60_solicitudes' else [])
    require(list(b['features'])==expected,'Esquema de artefacto inesperado')
    model=xgboost.XGBRegressor(n_jobs=4,enable_categorical=True)
    model.load_model(model_path)
    require(model.get_booster().num_boosted_rounds()==200,'Número de árboles inesperado')
    b['model']=model
    return b

def prepare(req):
    require(type(req) is dict,'Entrada estructurada requerida')
    v=req.get('variant'); require(isinstance(v,str) and v in DIGESTS,'Variante no permitida')
    fields=BASE|({'open_at_60','window_complete'} if v!='T0' else set())|({'group60'} if v=='T60_solicitudes' else set())
    require(set(req)==fields,'Campos ausentes o no permitidos; nunca introducir identificadores, resultados ni alta futura')
    require(req['artificial_case'] is True,'Prototipo CP2 solo admite casos artificiales; no es servicio clínico')
    a=req['age'];p=req['priority'];s=req['sex'];topic=req['topic']
    require(type(a) in (int,float) and math.isfinite(a) and 0<=a<=120,'Edad inválida')
    require(type(p) is int and 1<=p<=5,'Prioridad inválida')
    require(isinstance(s,str) and s in {'F','M'},'Sexo fuera del dominio evaluado')
    require(isinstance(topic,str) and topic in TOPICS,'Código de tópico no documentado')
    t=timestamp(req['triage_at']); asof=timestamp(req['as_of'])
    require(asof==t+timedelta(minutes=0 if v=='T0' else 60),'El instante debe coincidir con T0 o exactamente T+60')
    if v!='T0':
        require(req['open_at_60'] is True,'No emitir T+60 si el episodio no está abierto o no consta su estado')
        require(req['window_complete'] is True,'No emitir T+60 sin cobertura verificada de la primera hora')
    if v=='T60_solicitudes':require(isinstance(req['group60'],str) and req['group60'] in GROUPS,'GRUPO_60 inválido; solo solicitudes elegibles, nunca resultados')
    row={'EDAD':a,'SEXO':s,'PRIORIDAD':str(p),'CODTOPDEST':topic,'hora':str(t.hour),'dia':str(t.isoweekday()),'mes':str(t.month),'fin':str(int(t.isoweekday()>=6))}
    if v=='T60_solicitudes':row['GRUPO_60']=req['group60']
    return row

def predict(req):
    row=prepare(req); v=req['variant']; b=load_bundle(v)
    import pandas as pd
    frame=pd.DataFrame([row])[['EDAD']+list(b['features'])]
    val=float(b['model'].predict(b['preprocessor'].transform(frame))[0])
    require(math.isfinite(val) and val>=0,'Salida no finita o negativa: abstención, no recorte silencioso')
    enc=b['preprocessor'].named_transformers_['cat']
    unknown=[k for k,c in zip(b['features'],enc.categories_) if row[k] not in c]
    return {'variant':v,'minutes_raw':val,'minutes_display':f'{val:.2f}','unit':'min','target':'permanencia_total_desde_triaje' if v=='T0' else 'permanencia_restante_desde_minuto_60','model_sha256':DIGESTS[v],'portable_model_sha256':PORTABLE_DIGESTS[v]['model'],'preprocessor_sha256':PORTABLE_DIGESTS[v]['preprocessor'],'as_of':req['as_of'],'unseen_categories':unknown,'source_kind':'original_model_on_artificial_input','clinical_use':False}

def safe_render(result):
    """Deterministic comparator: no text generation; never replace raw output with LLM numbers."""
    target='permanencia total desde el registro de triaje' if result['variant']=='T0' else 'tiempo restante desde el minuto 60'
    msg=f"Estimación experimental de {target}: {result['minutes_display']} minutos. Caso artificial; no predice una hora garantizada de alta ni permite decisiones clínicas."
    if result['unseen_categories']:msg+=' Categorías no vistas en ajuste: '+', '.join(result['unseen_categories'])+'; codificación original conservada.'
    return msg

def explain_request(req):
    try:
        result=predict(req)
        return {'status':'ok','prediction':result,'canonical_explanation':safe_render(result)}
    except ContractError as e:
        return {'status':'abstain','reason':str(e),'prediction':None}
