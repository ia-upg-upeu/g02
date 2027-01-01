"""CP4 integration around the exact CP2 predictor. No clinical data or retraining."""
from . import original_predictor as original
from .core import Invalid, sha
from threading import RLock
import importlib.metadata as metadata
import json,logging
from .core import DATA

LABELS={'T0':'T0 · permanencia total','T60_triaje':'T+60 · triaje','T60_solicitudes':'T+60 · triaje y solicitudes'}
LOCK=RLock()
def integrity():
    return {v:original.artifact_integrity(v) for v in original.DIGESTS}
def config():
    return {'variants':[{'id':v,'label':LABELS[v]} for v in original.DIGESTS],
            'topics':sorted(original.TOPICS),'groups':sorted(original.GROUPS),
            'integrity':integrity(),'scope':'Solo casos artificiales; no uso asistencial.',
            'mae_historical':historical_metrics()}
def historical_metrics():
    p=DATA/'metricas_predictor.json'
    raw=p.read_bytes()
    import hashlib
    if hashlib.sha256(raw).hexdigest()!='50e3de0e1fa43dbdd6db8889ace508652f2bf76bc21ef57e7d4b8e0689ec27d0':raise Invalid('Métricas históricas no íntegras.')
    return json.loads(raw)['rows']

def version_check():
    expected={'joblib':'1.6.0','scikit-learn':'1.8.0','xgboost-cpu':'3.4.1','numpy':'2.3.5','pandas':'2.2.3','scipy':'1.17.0'}
    for key,want in expected.items():
        try: got=metadata.version(key)
        except metadata.PackageNotFoundError: got='no instalado'
        if got!=want: raise Invalid('Entorno predictivo incompatible: '+key+' (requiere '+want+').')
def run(req):
    try:
        # Validate the input before deserialization, verify the exact release artifacts.
        original.prepare(req)
        version_check()
        with LOCK:
            p=original.predict(req)
        return {'status':'ok','mode':'inferencia_original','variant':p['variant'],
                'value':p['minutes_display'],'minutes_raw':p['minutes_raw'],'unit':'min',
                'target':p['target'],'as_of':p['as_of'],'model_sha256':p['model_sha256'],'portable_model_sha256':p['portable_model_sha256'],'preprocessor_sha256':p['preprocessor_sha256'],
                'unseen_categories':p['unseen_categories'],'clinical_use':False,
                'method':'Nueva inferencia del modelo original CP2, con su preprocesador. '+
                ('Permanencia total desde triaje.' if p['variant']=='T0' else 'Tiempo restante desde el minuto 60. No es T0 menos 60.')+
                ' Estimación sobre un caso artificial; no garantiza el alta.'+
                (' Categorías no vistas: '+', '.join(p['unseen_categories'])+'.' if p['unseen_categories'] else '')}
    except original.ContractError as e: raise Invalid(str(e)) from None
    except Invalid: raise
    except Exception:
        logging.getLogger(__name__).exception('Fallo de inferencia portable; consulta artificial omitida del registro')
        raise Invalid('Inferencia original no disponible. Revise la validación local y las dependencias.') from None
