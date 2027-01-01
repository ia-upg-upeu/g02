"""Reevaluation only. Fixed train/selection/calibration periods; no patient-level output."""
import argparse,json,sys,time,secrets,hashlib
from pathlib import Path
import numpy as np,pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.preprocessing import OneHotEncoder
from sklearn.impute import SimpleImputer
from sklearn.pipeline import Pipeline
from sklearn.ensemble import RandomForestRegressor, HistGradientBoostingRegressor
from sklearn.metrics import r2_score
from xgboost import XGBRegressor
from lightgbm import LGBMRegressor
from catboost import CatBoostRegressor
from cohort import *
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'app'))
from siage.original_predictor import load_bundle
VARIANTS=['T0','T60_triaje','T60_solicitudes']
def metrics(y,p):
    y,p=np.asarray(y),np.asarray(p)
    e=np.abs(y-p)
    return dict(n=len(y),MAE=float(e.mean()),MedAE=float(np.median(e)),RMSE=float(np.sqrt(np.mean((y-p)**2))),R2=float(r2_score(y,p)),bias=float((p-y).mean()),p90_abs_error=float(np.quantile(e,.9)))
def cp2(d,v):
    b=load_bundle(v);x=d[['EDAD']+b['features']].copy()
    for c in b['features']: x[c]=x[c].astype('string').fillna('__MISSING__').astype(str)
    return b['model'].predict(b['preprocessor'].transform(x))
def paired(y,p,q,groups):
    d=pd.DataFrame({'g':groups,'delta':np.abs(y-p)-np.abs(y-q)}).groupby('g').delta.agg(['sum','size']).to_numpy()
    rng=np.random.default_rng(20270101);b=[]
    for _ in range(1000):
        s=d[rng.integers(0,len(d),len(d))].sum(axis=0);b.append(s[0]/s[1])
    return {'delta_MAE':float(np.mean(np.abs(y-p)-np.abs(y-q))),'CI95_person_cluster':np.quantile(b,[.025,.975]).tolist()}
def predict_checked(model,x):
    p=np.asarray(model.predict(x),dtype=float)
    if not np.isfinite(p).all():raise ValueError('nonfinite candidate')
    # Nonnegative projection declared up-front, applied only to challengers.
    return np.maximum(0,p)
def group_med(train,keys,minimum=50):
    global_med=float(train.y.median());tab=train.groupby(keys,dropna=False).y.agg(['median','size'])
    lookup={k:float(r['median']) for k,r in tab.iterrows() if r['size']>=minimum}
    lower=train.groupby(keys[:2],dropna=False).y.agg(['median','size']);low={k:float(r['median']) for k,r in lower.iterrows() if r['size']>=minimum}
    def pred(d):return np.asarray([lookup.get(row,low.get(row[:2],global_med)) for row in d[keys].itertuples(index=False,name=None)])
    return pred
def frame(d,cats,nums):
    x=d[nums+cats].copy()
    for c in cats:x[c]=x[c].astype('string').fillna('__MISSING__').astype(str)
    return x
def candidate_models(v):
    cats=CORE+(['GRUPO_60'] if v=='T60_solicitudes' else [])
    extended=cats+['CAS_ADSCRIPCION'];nums=['EDAD']+DEMAND+(['lab60','img60'] if v=='T60_solicitudes' else [])
    # Vitals are exploratory, missingness and time of recording not independently verified.
    return [
       ('xgb_mae_base',cats,['EDAD'],XGBRegressor(objective='reg:absoluteerror',max_depth=3,n_estimators=180,min_child_weight=30,reg_lambda=10,learning_rate=.05,n_jobs=4,tree_method='hist',random_state=42)),
       ('xgb_mae_contexto',extended,nums,XGBRegressor(objective='reg:absoluteerror',max_depth=4,n_estimators=180,min_child_weight=30,reg_lambda=10,learning_rate=.05,n_jobs=4,tree_method='hist',random_state=42)),
       ('lightgbm_l1_contexto',extended,nums,LGBMRegressor(objective='regression_l1',num_leaves=15,max_depth=5,min_child_samples=60,n_estimators=180,learning_rate=.05,reg_lambda=10,n_jobs=4,verbosity=-1,random_state=42)),
       ('catboost_mae_contexto',extended,nums,CatBoostRegressor(loss_function='MAE',iterations=180,depth=5,learning_rate=.05,thread_count=4,random_seed=42,verbose=False,allow_writing_files=False)),
       ('rf_base',cats,['EDAD'],RandomForestRegressor(n_estimators=60,max_depth=10,min_samples_leaf=40,random_state=42,n_jobs=4)),
       ('lightgbm_l1_vitales',extended,nums+VITALS,LGBMRegressor(objective='regression_l1',num_leaves=15,max_depth=5,min_child_samples=60,n_estimators=180,learning_rate=.05,reg_lambda=10,n_jobs=4,verbosity=-1,random_state=42))
    ]
def fit_eval(v,history,periods,export_dir):
    train=history[history.t.lt('2025-10-01')&history.b.lt('2025-10-01')].copy()
    selection=history[history.t.ge('2025-10-01')&history.t.lt('2025-11-01')&history.b.lt('2025-11-01')].copy()
    cal=history[history.t.ge('2025-11-01')&history.b.lt('2026-01-01')].copy()
    assert min(len(train),len(selection),len(cal))>200
    med=float(train.y.median());gm=group_med(train,['CODTOPDEST','PRIORIDAD']+(['GRUPO_60'] if v=='T60_solicitudes' else []))
    preds={'mediana_global':lambda d:np.full(len(d),med),'mediana_estratificada':gm,'cp2_original':lambda d:cp2(d,v)}
    scores={k:metrics(selection.y,f(selection)) for k,f in preds.items()}; fitted={}
    for name,cats,nums,model in candidate_models(v):
        begin=time.perf_counter()
        prep=ColumnTransformer([('num',SimpleImputer(strategy='median',add_indicator=True),nums),('cat',OneHotEncoder(handle_unknown='ignore'),cats)])
        # CatBoost uses native categorical feature handling, retaining NaN numeric values.
        if name.startswith('catboost'):
            model.fit(frame(train,cats,nums),train.y,cat_features=cats)
            def fn(d,model=model,cats=cats,nums=nums):return predict_checked(model,frame(d,cats,nums))
        else:
            model.fit(prep.fit_transform(frame(train,cats,nums)),train.y)
            def fn(d,model=model,prep=prep,cats=cats,nums=nums):return predict_checked(model,prep.transform(frame(d,cats,nums)))
        if name.startswith('lightgbm'):fitted[name]=(model,prep,cats,nums)
        preds[name]=fn;scores[name]=metrics(selection.y,fn(selection))
        print(v,name,round(scores[name]['MAE'],2),'seconds',round(time.perf_counter()-begin,1),flush=True)
    winner=min((k for k in preds if k!='cp2_original'),key=lambda k:scores[k]['MAE'])
    # Selection frozen before calling post-2025 data.
    print(v,'selected',winner,'MAE',scores[winner]['MAE'],flush=True)
    artifact=None
    if winner in fitted:
        model,prep,cats,nums=fitted[winner]
        export_dir.mkdir(parents=True,exist_ok=True)
        booster=export_dir/(v+'.txt');model.booster_.save_model(str(booster))
        it=prep.named_transformers_['num'];enc=prep.named_transformers_['cat']
        schema={'variant':v,'candidate':winner,'numeric':nums,'categorical':cats,'statistics':[float(x) if np.isfinite(x) else None for x in it.statistics_],
                'indicator_indices':it.indicator_.features_.tolist(),'categories':[list(map(str,c)) for c in enc.categories_],
                'features':int(model.booster_.num_feature()),'model_sha256':sha(booster),'fit_scope':'Jan-Sep 2025; artificial demonstration only; no auto promotion'}
        target=export_dir/(v+'.json');target.write_text(json.dumps(schema,ensure_ascii=False,indent=2),encoding='utf-8')
        # Validate exact portable preprocessing on a fixed synthetic vector constructed from fit-domain values.
        sys.path.insert(0,str(ROOT/'app'))
        from siage.candidate import portable_vector
        first={**{k:float(x) if np.isfinite(x) else None for k,x in zip(nums,it.statistics_)},**{k:str(c[0]) for k,c in zip(cats,enc.categories_)}}
        x=portable_vector(schema,first)
        direct=model.predict(prep.transform(pd.DataFrame([first])))[0]
        assert abs(float(model.booster_.predict(x)[0])-float(direct))<1e-6
        artifact={'model_sha256':sha(booster),'schema_sha256':sha(target),'portable_equivalence':'PASS'}

    names=list(dict.fromkeys(['mediana_global','mediana_estratificada','cp2_original',winner]))
    cal_q={}
    for name in ['cp2_original',winner]:
        e=np.abs(cal.y.to_numpy()-preds[name](cal))
        # Finite-sample rank for 80% marginal split-conformal style residual band.
        rank=min(len(e),int(np.ceil((len(e)+1)*.8)))
        cal_q[name]=float(np.partition(e,rank-1)[rank-1])
    results={}
    for tag,d in periods.items():
        y=d.y.to_numpy()
        pp={k:preds[k](d) for k in names}
        assert all(np.isfinite(p).all() and (p>=0).all() for p in pp.values())
        rows={k:metrics(y,p) for k,p in pp.items()}
        bands={}
        for key,q in cal_q.items():
            lo=np.maximum(0,pp[key]-q);hi=pp[key]+q
            bands[key]={'radius_min':q,'empirical_coverage':float(np.mean((y>=lo)&(y<=hi))),'median_width_min':float(np.median(hi-lo))}
        group={}
        for feature in ('CODTOPDEST','PRIORIDAD','SEXO'):
            group[feature]={}
            for value,n in d[feature].value_counts().items():
                if n<50:continue
                mask=d[feature].eq(value).to_numpy()
                group[feature][str(value)]={k:metrics(y[mask],p[mask]) for k,p in pp.items() if k in ('cp2_original',winner)}
        results[tag]={'metrics':rows,'vs_cp2':paired(y,pp[winner],pp['cp2_original'],d.id.to_numpy()),'vs_stratified_median':paired(y,pp[winner],pp['mediana_estratificada'],d.id.to_numpy()),'bands':bands,'groups':group}
    return {'split':{'fit':len(train),'selection_oct':len(selection),'calibration_nov_dec':len(cal)},'selection':scores,'candidate':winner,'calibrated_radius_min':cal_q,'periods':results,'candidate_artifact':artifact,'promotion':'NO_AUTO_PROMOTION','notes':'All candidate outputs projected nonnegative before scoring. 2026 periods previously examined; no new independent clinical proof. Candidate booster and preprocessing metadata only, private; no individual records exported.'}
def main():
    p=argparse.ArgumentParser()
    for k in ('historico','q1','q2','lab','img','examenes','lab_complemento','out'):p.add_argument('--'+k,type=Path,required=True)
    p.add_argument('--artifact-dir',type=Path,required=True)
    a=p.parse_args();salt=secrets.token_bytes(32); sources={k:sha(getattr(a,k)) for k in ('historico','q1','q2','lab','img','examenes','lab_complemento')}
    specs=[('2025',a.historico,'2025-01-01','2026-01-01'),('Q1_2026',a.q1,'2026-01-01','2026-04-01'),('Abr_Sep_2026',a.q2,'2026-04-01','2026-10-01')]
    d0={};d60={};audit={}
    for tag,path,start,end in specs:
        d,flow=reconstruct(path,start,end,salt)
        d0[tag]=d;print(tag,flow,flush=True)
        lab=[(a.lab,'SolicExam_PatCli')] if tag!='Abr_Sep_2026' else [(a.examenes,'_Pat_'),(a.lab_complemento,'_Pat_')]
        img=[(a.img,'SolicExam_Imagen')] if tag!='Abr_Sep_2026' else [(a.examenes,'_Img_')]
        t60,requests=attach_requests(d,lab,img,start,end,salt)
        print(tag,'T60',len(t60),'request coverage', {k:(x['days_with_events'],x['calendar_days'],x['linked_first_hour']) for k,x in requests.items()},flush=True)
        d60[tag]=t60;audit[tag]={'flow':flow,'requests':requests,'T60':len(t60),'groups60':t60.GRUPO_60.value_counts().to_dict()}
    # Only aggregates. Descriptive outcomes observed in the selected cohort, not emergency census.
    indicators=[]
    for tag,d in d0.items():
        for (month,topic),g in d.groupby([d.t.dt.strftime('%Y-%m'),'CODTOPDEST']):
            if len(g)<50:continue
            indicators.append({'period':month,'topic':topic,'n':int(len(g)),'median_min':float(g.y.median()),'p90_min':float(g.y.quantile(.9))})
    out={'revision':'R6','scope':'Center 002; retrospective eligible linked medical discharges in authorized topics; full period previously examined, no prospective evaluation. Small strata suppressed (<50). Counts are reconstructed eligible episodes, not ED demand or census.','source_sha256':sources,'cohort':audit,'models':{},'observed_aggregate':indicators,'split_policy':'Fit Jan-Sep 2025 with discharge before Oct1, select October with discharge before Nov1, calibrate Nov-Dec with discharge before Jan1; 2026 Q1 and Apr-Sep separate retrospective evaluation. Exclude shock/observation in linked act; date coverage only, no historical ingest timestamp. No patient IDs exported.'}
    for v in VARIANTS:
        d=d0 if v=='T0' else d60
        out['models'][v]=fit_eval(v,d['2025'],{k:d[k] for k in ('Q1_2026','Abr_Sep_2026')},a.artifact_dir)
        a.out.parent.mkdir(parents=True,exist_ok=True);a.out.write_text(json.dumps(out,ensure_ascii=False,indent=2),encoding='utf-8')
    print('BENCHMARK_COMPLETED',flush=True)
if __name__=='__main__':main()
