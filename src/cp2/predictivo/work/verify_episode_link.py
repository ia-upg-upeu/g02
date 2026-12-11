from hashlib import sha256
from pathlib import Path
import json
import zipfile
import pandas as pd

KEY=['id','ACTO_MED']
C1='CENTRO NUM_DCTO FECHA_ATENCION HORA_ATENCION CODTOPDEST'.split()
C2='CENTRO DNI ACTO_MED FECHA_ATEN HORA_ATEN FECHA_ALTA HORA_ALTA SECUEN_ATEN RESULT_ATENCION CODTOPICO'.split()

def dt(f,a,b):
    return pd.to_datetime(f[a]+' '+f[b],format='mixed',errors='coerce')

def attach_id(f,source):
    v=f[source].str.strip().str.replace(r'^\d+-','',regex=True)
    f['id']=v.map({x:sha256((__import__('os').environ['SIAGE_LINK_SECRET']+x).encode()).hexdigest() for x in v.dropna().unique()})

out={}
for year,source in [(2025,'recovered/2025.zip'),(2026,'upload/2026_2.zip')]:
    with zipfile.ZipFile(source) as z:
        def load(kind,cols):
            return pd.concat([pd.read_csv(z.open(n),dtype=str,usecols=cols,encoding='utf-8-sig')
                              for n in z.namelist() if kind in n],ignore_index=True).query("CENTRO=='002'").copy()
        triage=load('Triaje',C1)
        raw=load('PorTopico',C2)
    attach_id(triage,'NUM_DCTO')
    attach_id(raw,'DNI')
    triage['t']=dt(triage,'FECHA_ATENCION','HORA_ATENCION')
    triage=triage.rename(columns={'CODTOPDEST':'dest'})
    raw['a']=dt(raw,'FECHA_ATEN','HORA_ATEN')
    raw['alta']=dt(raw,'FECHA_ALTA','HORA_ALTA')
    raw['s']=pd.to_numeric(raw.SECUEN_ATEN,errors='coerce')
    scope=pd.read_pickle(f'work/obs_scope_{year}.pkl')
    c=pd.read_pickle(f'work/sensibilidad/{year}.pkl').merge(scope,on=KEY,validate='one_to_one')
    c=c.loc[~c.obs_discharge].copy()
    c['dest']=c.CODTOPDEST
    tkeys=['id','t','dest']
    t=c[tkeys].merge(triage[tkeys].drop_duplicates(),on=tkeys,how='left',indicator=True)
    assert t._merge.eq('both').all()
    records=c[KEY+['t','b','dest','y']].merge(raw.drop(columns=['DNI','CENTRO']),on=KEY,validate='one_to_many')
    first=records[records.s.eq(1)&records.a.ge(records.t)&records.CODTOPICO.eq(records.dest)&(records.a-records.t).le(pd.Timedelta(hours=48))]
    first=first.sort_values('a',kind='stable').drop_duplicates(KEY)
    discharge=records[records.a.notna()&records.s.notna()&records.RESULT_ATENCION.eq('ALTA MEDICA')].sort_values(['s','a'],kind='stable').drop_duplicates(KEY,keep='last')
    assert len(first)==len(c)==len(discharge)
    assert discharge.alta.eq(discharge.b).all() and discharge.alta.ge(discharge.a).all()
    assert c.y.eq((c.b-c.t).dt.total_seconds()/60).all()
    points=records.loc[records.a.ge(records.t)&records.a.le(records.b),KEY+['a']]
    points=pd.concat([points,c[KEY+['t']].rename(columns={'t':'a'}),c[KEY+['b']].rename(columns={'b':'a'})]).drop_duplicates()
    points=points.sort_values('a')
    points['gap']=points.groupby(KEY).a.diff().dt.total_seconds()/3600
    gaps=points.groupby(KEY).gap.max().rename('gap')
    c=c.join(gaps,on=KEY)
    # Detect registrations for separate acts that start within the reconstructed interval.
    starts=raw.loc[raw.s.eq(1),KEY+['a']].dropna().drop_duplicates()
    left=c[KEY+['t','b']].sort_values('t')
    other=left.merge(starts,on='id',suffixes=('','_otro'))
    other=other.loc[other.ACTO_MED.ne(other.ACTO_MED_otro)&other.a.ge(other.t)&other.a.lt(other.b),KEY].drop_duplicates()
    c=c.merge(other.assign(otro_acto=True),on=KEY,how='left',validate='one_to_one')
    c['otro_acto']=c.otro_acto.eq(True)
    c[KEY+['otro_acto']].to_pickle(f'work/episode_link_flags_{year}.pkl')
    def summarize(d):
        return {'episodios':len(d),'con_acto_distinto_en_intervalo':int(d.otro_acto.sum()),
                'con_intervalo_sin_marcas_mayor_72h':int(d.gap.gt(72).sum()),
                'discordancias':int((d.pre|d.post).sum()),
                'maximo_min':float(d.y.max())}
    out[year]={'general':summarize(c),'mayor_7dias':summarize(c[c.y.gt(10080)]),
               '10_mayores':summarize(c.nlargest(10,'y'))}
    if year==2025:
        flagged=c[c.otro_acto]
        out[year]['actos_distintos_por_particion']={}
        for label,d in [('T0',flagged),('T60',flagged[flagged.y.gt(60)])]:
            out[year]['actos_distintos_por_particion'][label]={
                'ajuste':int((d.t.lt('2025-10-01')&d.b.lt('2025-10-01')).sum()),
                'seleccion':int((d.t.ge('2025-10-01')&d.b.lt('2026-01-01')).sum())}
Path('work/episode_link_audit.json').write_text(json.dumps(out,indent=2),encoding='utf-8')
print(json.dumps(out,indent=2))
