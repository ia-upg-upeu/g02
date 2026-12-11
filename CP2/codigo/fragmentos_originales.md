# Extractos originales de código

No ejecutar como script autónomo. Los archivos originales permanecen bajo custodia local.

### Extracto real: work/reconstruct_validation.py (auditoría temporal).
```python
 t['t']=dt(t,'FECHA_ATENCION','HORA_ATENCION')
 k=['id','t']
 n=len(t); g=t.groupby(k,dropna=False)[fields].transform('nunique',dropna=False)
 counts=[n,t.drop_duplicates(k).shape[0]]
 t=t[g.le(1).all(axis=1)].drop_duplicates(k)
 t=t[t.id.str.fullmatch(r'\d{8}',na=False)&t.t.notna()&t.TIPO_DCTO.eq('1')].sort_values('t',kind='stable')
 t['next']=t.groupby('id').t.shift(-1)
 counts.append(len(t))
```

### Extracto real: work/reconstruct_validation.py; m representa el enlace provisional.
```python
 m=p.merge_asof(t,a[a.s.eq(1)][['id','a','CODTOPICO','ACTO_MED']].sort_values('a',kind='stable'),by='id',left_on='t',right_on='a',direction='forward').dropna(subset=['a'])
 counts.append(len(m))
 m=m[m.CODTOPDEST.eq(m.CODTOPICO)&m.CODTOPDEST.notna()]
 counts.append(len(m)); m=m[m.a-m.t<=p.Timedelta(hours=48)];counts.append(len(m))
```

### Extracto real: work/reconstruct_validation.py.
```python
 m['y']=(m.b-m.t).dt.total_seconds()/60
 m['hora']=m.t.dt.hour
 m['dia']=m.t.dt.dayofweek+1
 m['mes']=m.t.dt.month
 m['fin']=m.dia.ge(6).astype(int)
```

### Extracto real: work/link_validation.py.
```python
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
```

### Extracto real: work/train_only_topics.py. Imputación mediana y one-hot se ajustan únicamente en entrenamiento.
```python
        train=d[d.t.lt('2025-10-01')&d.b.lt('2025-10-01')]
        val=d[d.t.ge('2025-10-01')&d.b.lt('2026-01-01')]
        med=float(train.remaining.median())
        prep=ColumnTransformer([('age',SimpleImputer(strategy='median'),['EDAD']),
                                ('cat',OneHotEncoder(handle_unknown='ignore'),cats)])
        xtr=prep.fit_transform(frame(train,cats))
        xv=prep.transform(frame(val,cats))
```

### Extracto real: scripts/cp2_integrado/prepare_sft.py; formato conversacional SFT.
```python
def messages(r):return [{'role':'system','content':SYSTEM},{'role':'user','content':'Contexto analítico:\n'+r['context']+'\n\nConsulta: '+r['instruction']},{'role':'assistant','content':r['expected_answer']}]
```

### Extracto real: scripts/cp2_integrado/closure_r2.py.
```python
    names=list(sets);contexts={k:{norm(r['context']) for r in s} for k,s in sets.items()};keys={k:{prompt_key(r) for r in s} for k,s in sets.items()}
    for i,a in enumerate(names):
        for b in names[i+1:]:need(not (contexts[a]&contexts[b]) and not(keys[a]&keys[b]),f'Cruce exacto {a}/{b}')
```

### Extracto real: runner_original.py (B01). Mide latencia y conserva el texto generado por consulta.
```python
            t=time.perf_counter()
            with torch.inference_mode(): seq=model.generate(**inp,do_sample=False,max_new_tokens=160,pad_token_id=tok.eos_token_id)
            elapsed=time.perf_counter()-t;new=seq[0,inp['input_ids'].shape[1]:]
            rec={'id':row['id'],'capacity':row['capacity'],'group_id':row['group_id'],'prediction':tok.decode(new,skip_special_tokens=True),'input_sha256':sha(json.dumps(msg,ensure_ascii=False,sort_keys=True).encode()),'latency_seconds':elapsed,'input_tokens':int(inp['input_ids'].shape[1]),'output_tokens':len(new),'at_token_limit':len(new)>=160,'rss_after_gib':psutil.Process().memory_info().rss/2**30}
```