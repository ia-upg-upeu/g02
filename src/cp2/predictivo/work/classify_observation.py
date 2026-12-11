from hashlib import sha256
from pathlib import Path
import json
import zipfile
import pandas as pd

KEYS=['id','ACTO_MED']
COLUMNS='CENTRO DNI ACTO_MED FECHA_ATEN HORA_ATEN FECHA_ALTA HORA_ALTA SECUEN_ATEN RESULT_ATENCION CODTOPICO TOPICO'.split()
def timestamp(d,date,time):
    return pd.to_datetime(d[date]+' '+d[time],format='mixed',errors='coerce')

summary={}
for year,source in [(2025,'recovered/2025.zip'),(2026,'upload/2026_2.zip')]:
    episodes=pd.read_pickle(f'work/sensibilidad/{year}.pkl')
    with zipfile.ZipFile(source) as z:
        raw=pd.concat([pd.read_csv(z.open(name),usecols=COLUMNS,dtype=str,encoding='utf-8-sig')
                       for name in z.namelist() if 'PorTopico' in name],ignore_index=True)
    raw=raw[raw.CENTRO.eq('002')].copy()
    doc=raw.DNI.str.strip().str.replace(r'^\d+-','',regex=True)
    raw['id']=doc.map({v:sha256((__import__('os').environ['SIAGE_LINK_SECRET']+v).encode()).hexdigest() for v in doc.dropna().unique()})
    records=raw.merge(episodes[KEYS+['t','b']],on=KEYS,validate='many_to_one')
    records['a']=timestamp(records,'FECHA_ATEN','HORA_ATEN')
    records['alta']=timestamp(records,'FECHA_ALTA','HORA_ALTA')
    records['s']=pd.to_numeric(records.SECUEN_ATEN,errors='coerce')
    records['obs']=records.TOPICO.fillna('').str.strip().str.upper().str.match(r'^OBS(?:\b|ERVACI)')
    chosen=records[records.a.notna()&records.s.notna()&records.RESULT_ATENCION.eq('ALTA MEDICA')].sort_values(['s','a'],kind='stable').drop_duplicates(KEYS,keep='last')
    assert len(chosen)==len(episodes) and chosen.alta.eq(chosen.b).all(),year
    within=records.a.ge(records.t)&records.a.le(records.b)
    inside=records.loc[records.obs&within,KEYS].drop_duplicates().assign(obs_before=True)
    anywhere=records.loc[records.obs,KEYS].drop_duplicates().assign(obs_any=True)
    flags=chosen[KEYS+['obs']].rename(columns={'obs':'obs_discharge'}).merge(inside,on=KEYS,how='left').merge(anywhere,on=KEYS,how='left')
    for col in ['obs_before','obs_any']:
        flags[col]=flags[col].eq(True)
    flags.to_pickle(f'work/obs_scope_{year}.pkl')
    subsets={'full':episodes,'T60':episodes[episodes.y.gt(60)]}
    if year==2025:
        subsets['training_T0']=episodes[episodes.t.lt('2025-10-01')&episodes.b.lt('2025-10-01')]
        subsets['selection_T0']=episodes[episodes.t.ge('2025-10-01')&episodes.b.lt('2026-01-01')]
        for v in ('training','selection'):
            subsets[v+'_T60']=subsets[v+'_T0'][subsets[v+'_T0'].y.gt(60)]
    summary[year]={'areas_obs':records.loc[records.obs,['CODTOPICO','TOPICO']].drop_duplicates().sort_values(['CODTOPICO','TOPICO']).to_dict('records')}
    for key,df in subsets.items():
        d=df.merge(flags,on=KEYS,validate='one_to_one')
        summary[year][key]={'n':len(d),'alta_obs':int(d.obs_discharge.sum()),'obs_durante_con_alta_fuera_obs':int((d.obs_before&~d.obs_discharge).sum()),'obs_otra_fila_sin_alta_obs':int((d.obs_any&~d.obs_discharge).sum())}
Path('work/observation_audit.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps(summary,ensure_ascii=False,indent=2))
