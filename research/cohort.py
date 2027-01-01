"""R6 retrospective cohort. Only aggregate outputs; temporary pseudonyms stay in RAM."""
import csv,hashlib,io,secrets,zipfile
from pathlib import Path
import numpy as np
import pandas as pd
TOPICS={'02','03','05','06','08','16','19','50','83','S4','N5'}
CORE=['SEXO','PRIORIDAD','CODTOPDEST','hora','dia','mes','fin']
VITALS=['PRESARTSISTOLA','PRESARTDIASTOLICA','SATURACIONOXIGENO','PULSO','FRECRESPIRATORIA','ESCALAGLASGOW']
# Technical plausibility checks, not clinical reference limits. Zero denotes absent in extracts.
BOUNDS=dict(zip(VITALS,[(1,350),(1,250),(1,100),(1,300),(1,200),(3,15)]))
DEMAND=['demanda_60','demanda_180','topico_60','topico_180']
def sha(path):
    h=hashlib.sha256()
    with open(path,'rb') as f:
        for b in iter(lambda:f.read(1048576),b''): h.update(b)
    return h.hexdigest()
def load(path,kind,cols):
    with zipfile.ZipFile(path) as z:
        files=[n for n in z.namelist() if kind in n and n.endswith('.csv')]
        if not files: raise ValueError('No hay archivos esperados: '+kind)
        return pd.concat([pd.read_csv(z.open(n),usecols=cols,dtype=str,encoding='utf-8-sig') for n in files],ignore_index=True).query("CENTRO=='002'").copy()
def dt(d,f,h):return pd.to_datetime(d[f]+' '+d[h],format='mixed',errors='coerce')
def pseudonym(x,salt):return hashlib.sha256(salt+x.encode()).hexdigest()
def demand(arrivals, d, cutoff):
    query=cutoff.to_numpy(dtype='datetime64[ns]')
    ats=np.sort(arrivals.t.to_numpy(dtype='datetime64[ns]'))
    out={}
    for minutes in (60,180):
        delta=np.timedelta64(minutes,'m')
        out[f'demanda_{minutes}']=np.searchsorted(ats,query,'left')-np.searchsorted(ats,query-delta,'left')
        v=np.zeros(len(d),dtype='int64')
        for key in TOPICS:
            mask=d.CODTOPDEST.eq(key).to_numpy()
            seq=np.sort(arrivals.loc[arrivals.CODTOPDEST.eq(key),'t'].to_numpy(dtype='datetime64[ns]'))
            v[mask]=np.searchsorted(seq,query[mask],'left')-np.searchsorted(seq,query[mask]-delta,'left')
        out[f'topico_{minutes}']=v
    return pd.DataFrame(out,index=d.index)
def reconstruct(path,start,end,salt):
    fields=['CODTOPDEST','PRIORIDAD','EDAD','SEXO','TIPO_DCTO','CAS_ADSCRIPCION']
    t=load(path,'Triaje',['CENTRO','NUM_DCTO','FECHA_ATENCION','HORA_ATENCION']+fields+VITALS)
    a=load(path,'PorTopico','CENTRO DNI ACTO_MED FECHA_ATEN HORA_ATEN FECHA_ALTA HORA_ALTA SECUEN_ATEN RESULT_ATENCION CODTOPICO TOPICO'.split())
    flow={'triajes_raw':len(t),'filas_topicos_raw':len(a)}
    t['raw']=t.NUM_DCTO.str.strip();t['t']=dt(t,'FECHA_ATENCION','HORA_ATENCION')
    t=t[t.raw.str.fullmatch(r'\d{8}',na=False)&t.t.notna()&t.TIPO_DCTO.eq('1')].copy()
    for x in VITALS:
        v=pd.to_numeric(t[x].str.replace(',','.',regex=False),errors='coerce')
        t[x]=v.where(v.between(*BOUNDS[x]))
    # Conflicting duplicate rows fail closed, including candidate vital values.
    g=t.groupby(['raw','t'],dropna=False)[fields+VITALS].transform('nunique',dropna=False)
    t=t[g.le(1).all(axis=1)].drop_duplicates(['raw','t']).copy()
    t['id']=t.raw.map(lambda x:pseudonym(x,salt));t=t.drop(columns=['raw','NUM_DCTO']).sort_values('t',kind='stable')
    t['next']=t.groupby('id').t.shift(-1)
    flow['triajes_validos_sin_conflicto']=len(t)
    # Prior demand uses all eligible destination triages, not eventual outcome.
    arrivals=t.loc[t.CODTOPDEST.isin(TOPICS),['t','CODTOPDEST']].copy()
    raw=a.DNI.str.strip().str.replace(r'^\d+-','',regex=True)
    a['id']=raw.map(lambda x:pseudonym(x,salt) if isinstance(x,str) and len(x)==8 and x.isdigit() else None);a=a.drop(columns=['DNI'])
    a['ACTO_MED']=a.ACTO_MED.str.strip()
    a['a']=dt(a,'FECHA_ATEN','HORA_ATEN');a['b']=dt(a,'FECHA_ALTA','HORA_ALTA');a['s']=pd.to_numeric(a.SECUEN_ATEN,errors='coerce')
    a=a.dropna(subset=['id','ACTO_MED','a']);a=a[a.ACTO_MED.ne('')]
    k=['id','ACTO_MED']
    starts=a[a.s.eq(1)][['id','a','CODTOPICO','ACTO_MED']].drop_duplicates().sort_values('a',kind='stable')
    starts['ambiguous']=starts.duplicated(['id','a'],keep=False)
    m=pd.merge_asof(t,starts,by='id',left_on='t',right_on='a',direction='forward').dropna(subset=['a'])
    m=m[~m.ambiguous.astype(bool)&m.CODTOPDEST.eq(m.CODTOPICO)&m.CODTOPDEST.isin(TOPICS)&(m.a-m.t<=pd.Timedelta(hours=48))]
    flow['vinculados_topicos']=len(m)
    # Select last documented medical discharge by sequence and time. Reject tied incompatible final rows.
    c=a[a.RESULT_ATENCION.eq('ALTA MEDICA')&a.s.notna()].sort_values(['s','a'],kind='stable')
    c=c.drop_duplicates(k+['s','a','b','CODTOPICO','TOPICO'])
    conflict=c.duplicated(k+['s','a'],keep=False)
    badkeys=c.loc[conflict,k].drop_duplicates().assign(conflict=True)
    c=c.merge(badkeys,on=k,how='left');c=c[c.conflict.isna()].drop_duplicates(k,keep='last')
    c=c.assign(excl=~c.CODTOPICO.isin(TOPICS)|c.TOPICO.fillna('').str.upper().str.strip().str.contains(r'^(?:OBS|SALA OBS|SHOCK|TRAUMA SHOCK)',regex=True))
    m=m.merge(c[k+['a','b','excl']].rename(columns={'a':'at_alta'}),on=k,validate='many_to_one')
    flow['enlace_con_alta_medica']=len(m);flow['alta_fuera_topicos_permitidos']=int(m.excl.sum())
    m=m[~m.excl&(m.b>=m.at_alta)&(m.b>m.t)&(m['next'].isna()|(m.b<m['next']))]
    m=m[~m.duplicated(k,keep=False)].copy()
    flow['altas_medicas_topico_sin_reuso']=len(m)
    # Exclude observation/shock in linked act between triage and discharge, not just final row.
    other=a.loc[~a.CODTOPICO.isin(TOPICS)|a.TOPICO.fillna('').str.upper().str.strip().str.contains(r'^(?:OBS|SALA OBS|SHOCK|TRAUMA SHOCK)',regex=True),k+['a']]
    other=other.merge(m[k+['t','b']],on=k)
    other=other[other.a.ge(other.t)&other.a.le(other.b)][k].drop_duplicates().assign(excluded=True)
    m=m.merge(other,on=k,how='left');flow['exclusiones_trayecto']=int(m.excluded.notna().sum());m=m[m.excluded.isna()]
    # Explicit domain matches academic interface; not all ED admissions.
    m['EDAD']=pd.to_numeric(m.EDAD,errors='coerce')
    flow['antes_control_dominio']=len(m)
    m=m[m.EDAD.between(0,120)&m.PRIORIDAD.isin(list('12345'))&m.SEXO.isin(['M','F'])]
    flow['despues_control_dominio']=len(m)
    flow['cierres_fuera_periodo']=int(m.b.ge(end).sum())
    m=m[m.t.ge(pd.Timestamp(start)+pd.Timedelta(hours=3))&m.t.lt(end)&m.b.lt(end)].copy()
    m['y']=(m.b-m.t).dt.total_seconds()/60
    m['hora']=m.t.dt.hour;m['dia']=m.t.dt.dayofweek+1;m['mes']=m.t.dt.month;m['fin']=m.dia.ge(6).astype(int)
    d0=demand(arrivals,m,m.t)
    d60=demand(arrivals,m,m.t+pd.Timedelta(minutes=60)).add_suffix('_t60')
    m=m.join(d0).join(d60)
    flow['cohorte_final_T0']=len(m);flow['T60_abiertos']=int(m.y.gt(60).sum());flow['duracion_min_quantiles']={str(q):float(m.y.quantile(q)) for q in (.5,.9,.95,.99)};flow['mayores_7_dias']=int(m.y.gt(10080).sum())
    flow['vitales_cobertura_pct']={k:round(m[k].notna().mean()*100,2) for k in VITALS}
    return m[['t','b','y','id','ACTO_MED','EDAD','CAS_ADSCRIPCION']+CORE+VITALS+DEMAND+[x+'_t60' for x in DEMAND]].copy(),flow
def read_requests(sources,start,end,salt):
    fields=['CENTRO','AREA','NUM_ACTMED','DNI_PAC','NUM_SOLICORIGEN','FECH_SOLIC','HORSOLIC']
    blocks=[];audit={'raw_rows':0,'malformed':0}
    for path,match in sources:
        with zipfile.ZipFile(path) as z:
            for n in z.namelist():
                if not (n.endswith(('.txt','.csv')) and match in n):continue
                # Monthly text files may include date months outside this specific evaluation interval.
                if n.endswith('.txt'):
                    import re
                    v=re.search(r'002_(\d{6})',n)
                    if v and (v[1]<start[:7].replace('-','') or v[1]>=end[:7].replace('-','')):continue
                with z.open(n) as f:
                    rdr=csv.reader(io.TextIOWrapper(f,encoding='utf-8-sig',newline=''),delimiter='|' if n.endswith('.txt') else ',')
                    h=next(rdr);ix=[h.index(k) for k in fields];rows=[]
                    for row in rdr:
                        audit['raw_rows']+=1
                        if len(row)!=len(h):audit['malformed']+=1;continue
                        if row[ix[0]].strip()=='002' and row[ix[1]].strip()=='URGENCIAS / EMERGENCIA':
                            rows.append([row[i].strip() for i in ix[2:]])
                    df=pd.DataFrame(rows,columns=fields[2:]);del rows
                    if df.empty:continue
                    doc=df.DNI_PAC.str.replace(r'^\d+-','',regex=True)
                    # Explicit date formats prevent day/month reversal.
                    ds=df.FECH_SOLIC+' '+df.HORSOLIC
                    tm=pd.Series(pd.NaT,index=df.index,dtype='datetime64[ns]')
                    for fmt in ['%d/%m/%Y %H:%M','%d/%m/%Y %H:%M:%S','%Y-%m-%d %H:%M','%Y-%m-%d %H:%M:%S']:
                        missing=tm.isna()
                        tm.loc[missing]=pd.to_datetime(ds[missing],format=fmt,errors='coerce')
                    valid=doc.str.fullmatch(r'\d{8}',na=False)&df.NUM_ACTMED.ne('')&df.NUM_SOLICORIGEN.ne('')&tm.notna()
                    audit['invalid']=audit.get('invalid',0)+int((~valid).sum())
                    mask=valid&tm.ge(start)&tm.lt(end)
                    df=df[mask].copy();df['id']=doc[mask].map(lambda x:pseudonym(x,salt));df['dt']=tm[mask]
                    blocks.append(df.rename(columns={'NUM_ACTMED':'ACTO_MED'})[['id','ACTO_MED','NUM_SOLICORIGEN','dt']])
    if not blocks:raise ValueError('Sin solicitudes en periodo')
    d=pd.concat(blocks,ignore_index=True);keys=['id','ACTO_MED','NUM_SOLICORIGEN']
    bad=d.groupby(keys).dt.transform('nunique').gt(1);audit['conflicting_rows']=int(bad.sum());d=d[~bad].drop_duplicates(keys)
    audit['unique_requests']=len(d)
    days=d.dt.dt.normalize().nunique();audit['days_with_events']=int(days);audit['calendar_days']=int((pd.Timestamp(end)-pd.Timestamp(start)).days)
    if days!=audit['calendar_days']:raise ValueError('Cobertura diaria incompleta; no interpretar ausencias como cero')
    return d,audit
def attach_requests(d, lab, img, start,end,salt):
    out=d[d.y.gt(60)&(d.t+pd.Timedelta(minutes=60)).lt(end)].copy()
    audit={}
    for typ,src in [('lab',lab),('img',img)]:
        req,ac=read_requests(src,start,end,salt)
        j=req.merge(out[['id','ACTO_MED','t']],on=['id','ACTO_MED'],validate='many_to_one')
        j=j[j.dt.ge(j.t)&j.dt.le(j.t+pd.Timedelta(minutes=60))]
        counts=j.groupby(['id','ACTO_MED']).NUM_SOLICORIGEN.nunique()
        out=out.join(counts.rename(typ+'60'),on=['id','ACTO_MED']);out[typ+'60']=out[typ+'60'].fillna(0).astype(int)
        ac['linked_first_hour']=len(j);audit[typ]=ac
    out['GRUPO_60']=np.select([out.lab60.gt(0)&out.img60.gt(0),out.lab60.gt(0),out.img60.gt(0)],['LAB+IMG','LAB','IMG'],default='NINGUNO')
    out['y']=out.y-60
    for k in DEMAND:out[k]=out[k+'_t60']
    return out,audit
