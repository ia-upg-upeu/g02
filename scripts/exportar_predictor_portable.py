"""Export only on a trusted platform able to load the original, hashed CP2 snapshots."""
from pathlib import Path
import sys,json,hashlib,random,copy
import joblib,xgboost,pandas as pd,numpy as np
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'app'))
from siage import original_predictor as o
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
out=o.MODEL_DIR/'portable';out.mkdir(exist_ok=True)
fixtures=[json.loads(l) for l in (ROOT/'tests/fixtures_predictor.jsonl').read_text().splitlines() if l]
report={'purpose':'conversion sin reentrenamiento','xgboost':xgboost.__version__,'variants':{}}
rng=random.Random(42)
for v,d in o.DIGESTS.items():
    p=o.MODEL_DIR/(v+'.joblib')
    assert sha(p)==d
    b=joblib.load(p)
    m=out/(v+'.json'); pre=out/(v+'.preprocessor.joblib')
    b['model'].save_model(m)
    joblib.dump({k:b[k] for k in ('preprocessor','features','median')},pre,compress=3)
    portable=xgboost.XGBRegressor(n_jobs=4,enable_categorical=True);portable.load_model(m)
    pb=joblib.load(pre)
    tests=[f['request'] for f in fixtures if f['expected_status']=='ok' and f['request']['variant']==v]
    generated=[]
    for i in range(100):
        q=copy.deepcopy(tests[i%len(tests)])
        q.update(age=rng.randrange(0,121),priority=rng.randrange(1,6),sex=rng.choice(['M','F']),topic=rng.choice(sorted(o.TOPICS)))
        if v=='T60_solicitudes':q['group60']=rng.choice(sorted(o.GROUPS))
        generated.append(q)
    data=pd.DataFrame([o.prepare(q) for q in tests+generated])[['EDAD']+list(b['features'])]
    a=b['model'].predict(b['preprocessor'].transform(data))
    c=portable.predict(pb['preprocessor'].transform(data))
    assert np.array_equal(a,c), (v,float(np.max(np.abs(a-c))))
    report['variants'][v]={'source_snapshot_sha256':d,'model_sha256':sha(m),'preprocessor_sha256':sha(pre),'reference_cases':len(tests),'additional_artificial_cases':len(generated),'max_abs_diff_minutes':float(np.max(np.abs(a-c))),'tree_count':portable.get_booster().num_boosted_rounds()}
    print(v,report['variants'][v])
(ROOT/'evidencias'/'conversion_portable_R4_1.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
