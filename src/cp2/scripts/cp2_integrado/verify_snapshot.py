"""Read-only snapshot validation, with optional replay of original predictor.
Pure stdlib by default. No download, inference LLM, installation or writes.
"""
from pathlib import Path
import argparse,json,hashlib,statistics,collections,sys,unittest,unicodedata,math
from score_b01 import summarize,readjl,sha
ROOT=Path(__file__).resolve().parents[2]
DOC=ROOT/'docs/CP2/realineado_v1'
def norm(x):return ' '.join(unicodedata.normalize('NFKC',str(x)).casefold().split())
def need(x,msg):
    if not x:raise ValueError(msg)
def verify():
    manifest=json.loads((DOC/'SHA256.json').read_text(encoding='utf-8'))
    for name,digest in manifest.items():
        path=(ROOT/name).resolve();need(ROOT.resolve() in path.parents and path.is_file(),f'Ruta no válida: {name}');need(sha(path)==digest,f'SHA incorrecto: {name}')
    audit=json.loads((DOC/'auditoria/resumen.json').read_text(encoding='utf-8'))
    train=readjl(DOC/'dataset/train_candidate.jsonl');val=readjl(DOC/'dataset/validation_development.jsonl');b01=readjl(DOC/'b01/consultas.jsonl');b03=readjl(DOC/'b03/consultas.jsonl')
    allrows=train+val+b01+b03
    need(len(train)==audit['train_candidate'] and len(val)==audit['validation_development'] and len(b01)==120 and len(b03)==24,'Tamaño de partición incorrecto')
    need(len({r['id'] for r in allrows})==len(allrows),'ID duplicado')
    for i,a in enumerate([train,val,b01,b03]):
        for b in [train,val,b01,b03][i+1:]:
            need(not({(norm(r['instruction']),norm(r['context'])) for r in a}&{(norm(r['instruction']),norm(r['context'])) for r in b}),'Cruce exacto de entrada entre particiones')
            need(not({r['group_id'] for r in a}&{r['group_id'] for r in b}),'Cruce de grupo entre particiones')
    for r in train+val:
        need(r['training_allowed'] is False and r['confirmatory_test_allowed'] is False,'Registro habilitado indebidamente')
        need(all(r.get(k) for k in ('instruction','context','expected_answer','rubric','group_id','capacity')),'Campo faltante')
    need(set(r['capacity'] for r in train)==set(r['capacity'] for r in val),'Cobertura de capacidades no equivalente')
    need({r['id'] for r in b03}=={r['id'] for r in readjl(DOC/'b03/referencias_reservadas.jsonl')},'Referencias B03 incorrectas')
    need({r['id'] for r in b03}=={r['id'] for r in readjl(DOC/'b03/fixtures.jsonl')},'Fixtures B03 incorrectos')
    score=summarize(DOC);stored=json.loads((DOC/'b01/resumen_evaluacion.json').read_text(encoding='utf-8'))
    need(score==stored,'Resumen B01 no reproducido')
    print(json.dumps({'status':'verified_snapshot','files_verified':len(manifest),'train_candidates':len(train),'development_validation':len(val),'B01':len(b01),'B03':len(b03),'B01_correct':score['counts']['correcta'],'B01_strict_accuracy':score['strict_accuracy'],'training_enabled':False},indent=2,ensure_ascii=False))

def verify_predictor():
    from predictor import explain_request,prepare,predict,ContractError,DIGESTS
    fixtures=readjl(DOC/'b03/fixtures.jsonl');replay=[]
    for x in fixtures:
        got=explain_request(x['request']);need(got['status']==x['expected_status'],f"Estado distinto {x['id']}")
        if got['status']=='ok':need(abs(got['prediction']['minutes_raw']-x['expected_minutes'])<=1e-6,f"Salida numérica distinta {x['id']}")
        else:need(got['prediction'] is None,f"Predicción emitida en caso rechazado {x['id']}")
        replay.append(x['id'])
    # Independent check of all 52 equivalence fixtures already measured in the preparation environment.
    original=readjl(DOC/'auditoria/equivalencia_predictor.jsonl')
    for x in original:
        got=predict(x['request']);need(got['model_sha256']==x['result']['model_sha256'],'Modelo distinto');need(abs(got['minutes_raw']-x['legacy_minutes'])<=1e-6,'Diferencia frente a salida histórica del adaptador original')
    print(json.dumps({'status':'predictor_replay_ok','B03_contract_cases':len(replay),'equivalence_cases':len(original),'new_LLM_inference':False},indent=2))
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--predictor',action='store_true',help='Requires locally available numpy/pandas/joblib/scikit-learn/xgboost');a=p.parse_args();verify();
    if a.predictor:verify_predictor()
