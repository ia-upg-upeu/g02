import pandas as p, zipfile
for year in (2025,2026):
 with zipfile.ZipFile('recovered/2025.zip' if year==2025 else 'upload/2026_2.zip') as z:
  def get(key, cols):
   return p.concat([p.read_csv(z.open(n),dtype=str,usecols=cols,encoding='utf-8-sig') for n in z.namelist() if key in n],ignore_index=True).query("CENTRO=='002'").copy()
  fields='CODTOPDEST PRIORIDAD EDAD SEXO TIPO_DCTO'.split()
  t=get('Triaje','CENTRO NUM_DCTO FECHA_ATENCION HORA_ATENCION TOPICO_DESTINO CAS_ADSCRIPCION'.split()+fields)
  a=get('PorTopico','CENTRO DNI ACTO_MED FECHA_ATEN HORA_ATEN FECHA_ALTA HORA_ALTA SECUEN_ATEN RESULT_ATENCION CODTOPICO'.split())
 def dt(d,f,h): return p.to_datetime(d[f]+' '+d[h],format='mixed',errors='coerce')
 t['id']=t.NUM_DCTO.str.strip()
 t['t']=dt(t,'FECHA_ATENCION','HORA_ATENCION')
 k=['id','t']
 n=len(t); g=t.groupby(k,dropna=False)[fields].transform('nunique',dropna=False)
 counts=[n,t.drop_duplicates(k).shape[0]]
 t=t[g.le(1).all(axis=1)].drop_duplicates(k)
 t=t[t.id.str.fullmatch(r'\d{8}',na=False)&t.t.notna()&t.TIPO_DCTO.eq('1')].sort_values('t',kind='stable')
 t['next']=t.groupby('id').t.shift(-1)
 counts.append(len(t))
 a['id']=a.DNI.str.strip().str.replace(r'^\d+-','',regex=True)
 a['a']=dt(a,'FECHA_ATEN','HORA_ATEN')
 a['b']=dt(a,'FECHA_ALTA','HORA_ALTA')
 a['s']=p.to_numeric(a.SECUEN_ATEN,errors='coerce')
 a=a.dropna(subset=['id','ACTO_MED','a'])
 m=p.merge_asof(t,a[a.s.eq(1)][['id','a','CODTOPICO','ACTO_MED']].sort_values('a',kind='stable'),by='id',left_on='t',right_on='a',direction='forward').dropna(subset=['a'])
 counts.append(len(m))
 m=m[m.CODTOPDEST.eq(m.CODTOPICO)&m.CODTOPDEST.notna()]
 counts.append(len(m)); m=m[m.a-m.t<=p.Timedelta(hours=48)];counts.append(len(m))
 ids=['id','ACTO_MED']
 c=a[a.RESULT_ATENCION.eq('ALTA MEDICA')&a.s.notna()].sort_values(['s','a'],kind='stable').drop_duplicates(ids,keep='last')
 m=m.merge(c[ids+['a','b']].rename(columns={'a':'at_alta'}),on=ids)
 m=m[(m.b>=m.at_alta)&(m.b>m.t)]
 counts.append(len(m));m=m[m['next'].isna()|(m.b<m['next'])];counts.append(len(m))
 cut=p.Timestamp('2026-01-01' if year==2025 else '2026-10-01');m=m[m.a<cut];counts.append(len(m))
 print(year,counts,'duplicates',m.duplicated(k).sum(),m.duplicated(ids).sum(),'alta>=corte',sum(m.b>=cut))
 print('months',m.groupby(m.t.dt.month).size().to_dict(),'outcome',((m.b-m.t).dt.total_seconds()/60).quantile([0,.25,.5,.75,.9,.95,.99,1]).round(2).to_dict())
 f=a.merge(m[ids+['t','b','at_alta']],on=ids,suffixes=('_raw',''))
 flags=[f.s.gt(1)&f.a.lt(f.t),f.a.gt(f.b)&f.RESULT_ATENCION.ne('ALTA MEDICA'),f.a.gt(f.at_alta)&f.RESULT_ATENCION.ne('ALTA MEDICA')]
 for name,mask in zip(['pre','post','postrow'],flags):
  keys=f.loc[mask,ids].drop_duplicates().assign(**{name:True})
  m=m.merge(keys,on=ids,how='left')
  m[name]=m[name].eq(True)
 print('flags',year,m[['pre','post','postrow']].sum().to_dict(),flush=True)
 m['y']=(m.b-m.t).dt.total_seconds()/60
 m['hora']=m.t.dt.hour
 m['dia']=m.t.dt.dayofweek+1
 m['mes']=m.t.dt.month
 m['fin']=m.dia.ge(6).astype(int)
 # Preserve source codes and distinguish absent categories.
 m['EDAD']=p.to_numeric(m.EDAD,errors='coerce')
 m['id']=m.id.map(lambda x: __import__('hashlib').sha256((__import__('os').environ['SIAGE_LINK_SECRET']+x).encode()).hexdigest())
 m[['t','b','y','id','ACTO_MED','EDAD','SEXO','PRIORIDAD','CODTOPDEST','CAS_ADSCRIPCION','hora','dia','mes','fin','pre','post','postrow']].to_pickle(f'work/sensibilidad/{year}.pkl')
