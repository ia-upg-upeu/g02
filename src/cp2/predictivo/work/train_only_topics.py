import json
from pathlib import Path
import joblib
import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import RandomForestRegressor
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LinearRegression
from sklearn.metrics import mean_absolute_error, median_absolute_error, r2_score, root_mean_squared_error
from sklearn.preprocessing import OneHotEncoder
from xgboost import XGBRegressor

OUT=Path('work/modelos_topicos')
KEYS=['id','ACTO_MED']
CATS=['SEXO','PRIORIDAD','CODTOPDEST','hora','dia','mes','fin']
VARIANTS={'T0':CATS,'T60_triaje':CATS,'T60_solicitudes':CATS+['GRUPO_60']}
METRICS={'MAE':mean_absolute_error,'RMSE':root_mean_squared_error,'R2':r2_score,'MedianAE':median_absolute_error}

def read(stage,year):
    d=pd.read_pickle(f'work/sensibilidad/{year}.pkl' if stage=='T0' else f'work/t60_{year}.pkl')
    if stage=='T0':
        d=d.assign(remaining=d.y)
    flags=pd.read_pickle(f'work/obs_scope_{year}.pkl')
    d=d.merge(flags,on=KEYS,how='left',validate='one_to_one',sort=False)
    assert d.obs_discharge.notna().all()
    return d

def frame(data,cats):
    x=data[['EDAD']+cats].copy()
    for c in cats:
        x[c]=x[c].astype('string').fillna('__MISSING__').astype(str)
    return x

def metrics(y,p):
    return {n:float(f(y,p)) for n,f in METRICS.items()}

def interval(y,p,q,groups):
    diff=np.abs(y.to_numpy()-p)-np.abs(y.to_numpy()-q)
    aggregate=pd.DataFrame({'id':groups.to_numpy(),'d':diff}).groupby('id').d.agg(['sum','size']).to_numpy()
    rng=np.random.default_rng(20261107)
    estimates=[]
    for _ in range(2000):
        t=aggregate[rng.integers(len(aggregate),size=len(aggregate))].sum(axis=0)
        estimates.append(t[0]/t[1])
    return {'delta':float(diff.mean()),'CI95':np.quantile(estimates,[.025,.975]).tolist()}

def candidates():
    return {'RLM':LinearRegression(),
            'RF':RandomForestRegressor(n_estimators=100,max_depth=12,min_samples_leaf=10,random_state=42,n_jobs=4),
            'XGB':XGBRegressor(objective='reg:absoluteerror',n_estimators=200,max_depth=4,learning_rate=.05,random_state=42,n_jobs=4,tree_method='hist')}

def train():
    OUT.mkdir(exist_ok=True)
    results={}
    for label,cats in VARIANTS.items():
        stage='T0' if label=='T0' else 'T60'
        historical=read(stage,2025)
        d=historical.loc[~historical.obs_discharge]
        train=d[d.t.lt('2025-10-01')&d.b.lt('2025-10-01')]
        val=d[d.t.ge('2025-10-01')&d.b.lt('2026-01-01')]
        med=float(train.remaining.median())
        prep=ColumnTransformer([('age',SimpleImputer(strategy='median'),['EDAD']),
                                ('cat',OneHotEncoder(handle_unknown='ignore'),cats)])
        xtr=prep.fit_transform(frame(train,cats))
        xv=prep.transform(frame(val,cats))
        models=candidates()
        scores={'mediana':metrics(val.remaining,np.full(len(val),med))}
        for model_name,model in models.items():
            model.fit(xtr,train.remaining)
            scores[model_name]=metrics(val.remaining,model.predict(xv))
        winner=min(models,key=lambda name:scores[name]['MAE'])
        joblib.dump({'preprocessor':prep,'model':models[winner],'features':cats,'median':med},OUT/f'{label}.joblib')
        results[label]={'n_historical':len(d),'n_train':len(train),'n_selection':len(val),'median':med,'winner':winner,
                        'scores':scores}
        print(label,results[label],flush=True)
    (OUT/'selection.json').write_text(json.dumps(results,indent=2),encoding='utf-8')

def evaluate():
    selection=json.loads((OUT/'selection.json').read_text(encoding='utf-8'))
    out={}
    for stage,labels in [('T0',['T0']),('T60',['T60_triaje','T60_solicitudes'])]:
        b=read(stage,2026)
        excluded=int(b.obs_discharge.sum())
        b=b.loc[~b.obs_discharge]
        if stage=='T60':
            b=b.loc[b.t+pd.Timedelta(minutes=60)<pd.Timestamp('2026-10-01')]
        assert len(b)==(44103 if stage=='T0' else 32644)
        preds={'mediana':np.full(len(b),selection[labels[0]]['median'])}
        for label in labels:
            saved=joblib.load(OUT/f'{label}.joblib')
            x=saved['preprocessor'].transform(frame(b,saved['features']))
            preds[label]=saved['model'].predict(x)
        selected=labels[-1]
        def report(mask,inference=True):
            y=b.remaining[mask]
            ps={k:v[mask] for k,v in preds.items()}
            d={'n':len(y),'patients':int(b.id[mask].nunique()),'metrics':{k:metrics(y,v) for k,v in ps.items()}}
            if inference:
                for ref in preds:
                    if ref!=selected:
                        d[f'vs_{ref}']=interval(y,ps[selected],ps[ref],b.id[mask])
            return d
        main=b.t.notna()
        out[stage]={'excluded_obs_discharge':excluded,
                    'main':report(main),'sin_observacion_en_trayecto':report(~b.obs_before),
                    'sin_discordancias':report(~(b.pre|b.post)),
                    'sin_ultimas_48h':report(b.t.lt('2026-09-29')),
                    'hasta_24h':report(b.y.le(1440),inference=False),
                    'meses':{m:report(b.t.dt.month.eq(m),inference=False) for m in range(4,10)}}
        tail=b.y.gt(10080)
        errors=np.abs(b.remaining.to_numpy()-preds[selected])
        out[stage]['cola_7dias']={'n':int(tail.sum()),'proporcion_error_absoluto':float(errors[tail].sum()/errors.sum())}
        print(stage,out[stage]['main'],flush=True)
    (OUT/'evaluation.json').write_text(json.dumps(out,indent=2),encoding='utf-8')

if __name__=='__main__':
    import sys
    action=sys.argv[1:]
    if action==['ajustar']:
        train()
    elif action==['evaluar']:
        evaluate()
    else:
        raise SystemExit('Uso: python work/train_only_topics.py ajustar|evaluar')
