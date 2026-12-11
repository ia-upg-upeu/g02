import csv,io,zipfile,hashlib,json
from pathlib import Path
import pandas as pd
root=Path('upload')
import sys
historical=sys.argv[1]=='2025'
all_requests=[]
audit={}
fields=['CENTRO','AREA','NUM_ACTMED','DNI_PAC','NUM_SOLICORIGEN','FECH_SOLIC','HORSOLIC','COD_EXAMEN']
for kind in ['Laboratorio','Imagenologia']:
 rows=[]; total=bad=0
 sources=(
  [(Path('recovered')/(kind+'.zip'),'.txt')]
  if historical else
  [(root/'Examenes.zip','_Pat_' if kind=='Laboratorio' else '_Img_')]
  + ([(root/'ayd_SolicitudesPorTipoDeExamen_Pat_202611150759.zip','_Pat_')] if kind=='Laboratorio' else [])
 )
 for source, match in sources:
  with zipfile.ZipFile(source) as archive:
   for name in archive.namelist():
    if match not in name:continue
    reader=csv.reader(io.TextIOWrapper(archive.open(name),encoding='utf-8-sig',newline=''),delimiter='|' if historical else ',')
    header=next(reader); ix=[header.index(k) for k in fields]
    for row in reader:
     total+=1
     if len(row)!=len(header):bad+=1;continue
     if row[ix[0]].strip()=='002' and row[ix[1]].strip()=='URGENCIAS / EMERGENCIA':
      rows.append([row[i].strip() for i in ix])
 d=pd.DataFrame(rows,columns=fields);del rows
 d=d[(d.CENTRO=='002')&(d.AREA=='URGENCIAS / EMERGENCIA')].copy()
 d['doc']=d.DNI_PAC.str.replace(r'^\d+-','',regex=True)
 d['dt']=pd.to_datetime(d.FECH_SOLIC+' '+d.HORSOLIC,format='%d/%m/%Y %H:%M' if historical else 'mixed',errors='coerce')
 # Accept seconds where supplied.
 missing=d.dt.isna()
 d.loc[missing,'dt']=pd.to_datetime((d.FECH_SOLIC+' '+d.HORSOLIC)[missing],format='%d/%m/%Y %H:%M:%S',errors='coerce')
 valid=d.doc.str.fullmatch(r'\d{8}',na=False)&d.NUM_ACTMED.ne('')&d.NUM_SOLICORIGEN.ne('')&d.dt.notna()
 invalid=int((~valid).sum());d=d[valid].copy()
 keys=['doc','NUM_ACTMED','NUM_SOLICORIGEN']
 ambiguous=d.groupby(keys).dt.transform('nunique').gt(1)
 conflict=int(d.loc[ambiguous,keys].drop_duplicates().shape[0])
 d=d[~ambiguous].drop_duplicates(keys)
 d['id']=d.doc.map(lambda x:hashlib.sha256((__import__('os').environ['SIAGE_LINK_SECRET']+x).encode()).hexdigest())
 d=d.rename(columns={'NUM_ACTMED':'ACTO_MED'})
 d['kind']=kind
 all_requests.append(d[['id','ACTO_MED','NUM_SOLICORIGEN','dt','kind']])
 audit[kind]={'raw_rows':total,'malformed_rows_excluded':bad,'invalid_rows_excluded':invalid,'ambiguous_requests_excluded':conflict,'unique_requests':len(d)}
requests=pd.concat(all_requests,ignore_index=True)
for year in [int(sys.argv[1])]:
 c=pd.read_pickle(f'work/sensibilidad/{year}.pkl')
 c['ACTO_MED']=c.ACTO_MED.str.strip()
 linked=requests.merge(c[['id','ACTO_MED','t','b']],on=['id','ACTO_MED'])
 eligible=linked.dt.ge(linked.t)&linked.dt.le(linked.t+pd.Timedelta(minutes=60))
 usable=linked[eligible]
 counts=usable.groupby(['id','ACTO_MED','kind']).NUM_SOLICORIGEN.nunique().unstack(fill_value=0)
 for kind,col in [('Laboratorio','lab60'),('Imagenologia','img60')]:
  series=counts[kind] if kind in counts else pd.Series(dtype=int)
  c=c.join(series.rename(col),on=['id','ACTO_MED'])
  c[col]=c[col].fillna(0).astype(int)
 c['GRUPO_60']='NINGUNO'
 c.loc[c.lab60.gt(0),'GRUPO_60']='LAB'
 c.loc[c.img60.gt(0),'GRUPO_60']='IMG'
 c.loc[c.lab60.gt(0)&c.img60.gt(0),'GRUPO_60']='LAB+IMG'
 c=c[c.y.gt(60)].copy();c['remaining']=c.y-60
 c.to_pickle(f'work/t60_{year}.pkl')
 audit[str(year)]={'eligible_t60':len(c),'groups':c.GRUPO_60.value_counts().to_dict(),'linked_requests_all_times':len(linked),'requests_first_hour':len(usable)}
Path(f'work/requests_{year}.json').write_text(json.dumps(audit,indent=2))
print(json.dumps(audit,indent=2),flush=True)
