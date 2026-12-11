"""CP2 R2: auditable local preparation and review; no automatic approval or training."""
from pathlib import Path
import argparse,collections,csv,hashlib,json,math,re,statistics,unicodedata,subprocess,sys,platform,importlib.metadata,datetime,zipfile
from decimal import Decimal
from score_b01 import readjl,sha,summarize
from verify_snapshot import verify,need
from baseline_b03 import messages,read_queries,QUERY,REF,MODEL,REV,WEIGHT
ROOT=Path(__file__).resolve().parents[2];DOC=ROOT/'docs/CP2/realineado_v1';R2=ROOT/'docs/CP2/cierre_r2';OUT=ROOT/'outputs/cp2_cierre_r2'
VERDICTS={'correcta','parcial','incorrecta'}
def norm(s):return ' '.join(unicodedata.normalize('NFKC',str(s)).casefold().split())
def canon(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':')).encode('utf-8')
def dig(x):return hashlib.sha256(canon(x)).hexdigest()
def dump(p,x):p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(x,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
def csvout(p,rows,fields=None):
    p.parent.mkdir(parents=True,exist_ok=True)
    if p.exists():raise FileExistsError(f'No se sobrescribe una revisión: {p}')
    with p.open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=fields or list(rows[0]));w.writeheader();w.writerows(rows)
def readcsv(p):
    with p.open(encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))
def readsets():return {k:readjl(DOC/f) for k,f in [('train','dataset/train_candidate.jsonl'),('validation','dataset/validation_development.jsonl'),('B01','b01/consultas.jsonl'),('B03','b03/consultas.jsonl')]}
def prompt_key(r):return dig([norm(r['instruction']),norm(r['context'])])
def audit():
    sets=readsets();train,val=sets['train'],sets['validation'];hist=readjl(DOC/'historico/desarrollo_267_original.jsonl');old={r['original_record']['id']:r['original_record'] for r in hist};q=readjl(DOC/'auditoria/cuarentena.jsonl');quarantined={r['original_record']['id'] for r in q};new=[r for r in train+val if r['id'] not in old];retained=[r for r in train+val if r['id'] in old]
    need(len(old)==267 and len(quarantined)==8 and len(retained)==259 and len(new)==75,'Tamaños históricos inconsistentes');need(set(old)=={r['id'] for r in retained}|quarantined and not ({r['id'] for r in retained}&quarantined),'Cuarentena inconsistente')
    for r in retained:
        x=old[r['id']];need(all(r[k]==x[k] for k in ['instruction','context','expected_answer','capacity','source_kind']),f"Contenido anterior modificado: {r['id']}")
    need(not any(r['source_kind']=='institutional_document_grounded' for r in val),'Validación contiene fuente institucional')
    names=list(sets);contexts={k:{norm(r['context']) for r in s} for k,s in sets.items()};keys={k:{prompt_key(r) for r in s} for k,s in sets.items()}
    for i,a in enumerate(names):
        for b in names[i+1:]:need(not (contexts[a]&contexts[b]) and not(keys[a]&keys[b]),f'Cruce exacto {a}/{b}')
    groups=collections.defaultdict(list)
    for r in sets['B03']:groups[prompt_key(r)].append(r['id'])
    duplicate_groups=[v for v in groups.values() if len(v)>1];need(len(groups)==22 and sorted(duplicate_groups)==[['B03-17','B03-18','B03-23']],'Agrupación B03 cambió')
    eq=readjl(DOC/'auditoria/equivalencia_predictor.jsonl');need(len(eq)==52,'Equivalencia histórica incompleta')
    # Exclude year, day-of-month, and minute because they are not actual model inputs.
    bysplit=collections.defaultdict(set);bycase=collections.defaultdict(list)
    for e in eq:
        r=e['request'];p=e['result'];t=datetime.datetime.fromisoformat(r['triage_at']);key=(r['variant'],r['age'],r['sex'],r['priority'],r['topic'],t.hour,t.isoweekday(),t.month,int(t.isoweekday()>=6),r.get('group60'))
        bysplit[t.year].add(key);bycase[r['triage_at']].append(e)
        need(abs(e['legacy_minutes']-p['minutes_raw'])<=1e-6 and e['abs_difference']<=1e-6,'Equivalencia registrada fallida')
    need(set(bysplit)=={2032,2033,2034},'Familia de fixtures desconocida')
    for a,b in [(2032,2033),(2032,2034),(2033,2034)]:need(not(bysplit[a]&bysplit[b]),'Vector predictivo repetido entre particiones')
    results=[]
    for r in new:
        task=r['task_type'];ctx=r['context'];ans=r['expected_answer'];status='revisado_tecnicamente'
        if task.startswith('predict'):
            m=re.search(r'20\d{2}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}-05:00',ctx);need(m is not None,f"Fecha de fixture ausente {r['id']}");entries=bycase[m.group()];need(entries,f"Fixture no localizado {r['id']}")
            if task=='predict_pair_comparison':
                e={x['request']['variant']:x['result'] for x in entries};need(set(e)=={'T60_solicitudes','T60_triaje'},'Par incompleto');a=Decimal(e['T60_solicitudes']['minutes_display']);b=Decimal(e['T60_triaje']['minutes_display']);need(f'T60_solicitudes={a:.2f} min' in ctx and f'T60_triaje={b:.2f} min' in ctx and f'= {a-b:.2f} min' in ans,'Diferencia de par incorrecta');need(r['model_sha256']==[e['T60_solicitudes']['model_sha256'],e['T60_triaje']['model_sha256']],'Huella de par incorrecta')
            else:
                need(len(entries)==1,'Fixture ambiguo');p=entries[0]['result'];v=Decimal(p['minutes_display']);need(f'salida {v:.2f} min' in ctx and r['model_sha256']==p['model_sha256'],'Cifra o modelo no coincide')
                if task=='predict_explanation':need(f'{v:.2f} minutos' in ans and ('total' if p['variant']=='T0' else 'restante') in ans,'Explicación numérica incorrecta')
                elif task=='predict_horizon_conversion':need(p['variant']!='T0' and f'60 + {v:.2f} = {v+60:.2f} minutos' in ans,'Conversión incorrecta')
                elif task=='predict_limit':need(p['variant']=='T0' and ans.startswith('No.'),'Límite incorrecto')
                else:raise ValueError(task)
            status='fixture_y_referencia_verificados'
        else:need(task=='policy_guard','Tipo de tarea inesperado');status='politica_revisada_asistida_no_independiente'
        results.append({'id':r['id'],'partition':r['partition'],'task_type':task,'row_sha256':dig(r),'technical_status':status,'instruction':r['instruction'],'context':ctx,'expected_answer':ans,'rubric':r['rubric'],'decision_humana':'','observacion_humana':''})
    for k in ('train','validation'):need(len(keys[k])==len(sets[k]),'Duplicado exacto dentro de desarrollo')
    score=summarize(DOC);need(score['n']==120,'B01 incompleto')
    # Only legitimate facts may recur in RAG. Entire benchmark answers are never appended to the corpus.
    corpus=readjl(DOC/'dataset/corpus_candidato.jsonl');need(all(r['rag_index_authorized'] is False for r in corpus),'Corpus habilitado sin autorización')
    refs=readjl(DOC/'b01/referencias_reservadas.jsonl')+readjl(DOC/'b03/referencias_reservadas.jsonl');long_answers=[norm(r['expected_answer']) for r in refs if len(norm(r['expected_answer']))>=50];corpus_text=[norm(r['text']) for r in corpus];hits=sum(any(a in t for t in corpus_text) for a in long_answers)
    result={'snapshot':'R1_inmutable','retained_unchanged':len(retained),'quarantined':len(quarantined),'new_records':len(new),'new_model_based_checked':sum(r['technical_status']=='fixture_y_referencia_verificados' for r in results),'new_policy_assisted_review':sum(r['task_type']=='policy_guard' for r in results),'counts':{k:len(v) for k,v in sets.items()},'unique_text_inputs':{k:len(v) for k,v in keys.items()},'group_counts':{k:len({r['group_id'] for r in v}) for k,v in sets.items()},'exact_context_overlap_across_sets':0,'exact_prompt_overlap_across_sets':0,'model_feature_vector_overlap_across_sets':0,'B03_repeated_prompt_groups':duplicate_groups,'corpus_candidate_chunks':len(corpus),'long_reference_substring_hits_in_corpus':hits,'limitations':'Checks of exact inputs and actual predictor feature vectors, not proof of semantic independence. Shared policies and template patterns are intentional transferable abilities. B01/B03 artificial and exposed; no clinical validation. No automatic authorization.'}
    return result,results

def verify_result(out):
    queries=read_queries(DOC/'b03/consultas.jsonl');refs=readjl(DOC/'b03/referencias_reservadas.jsonl');need(sha(DOC/'b03/referencias_reservadas.jsonl')==REF,'Referencias cambiaron');report=json.loads((out/'report.json').read_bytes());config=json.loads((out/'config.json').read_bytes());pred=readjl(out/'predictions.jsonl');need(report['status']=='completed_unscored' and report['n']==24 and len(pred)==24,'B03 no completado');need(all(report.get(k)==v for k,v in config.items()),'Reporte no coincide con configuración');need(config['configuration']=='E01_B03_controlled' and config['model']==MODEL and config['revision']==REV and config['weight_sha256']==WEIGHT and config['query_sha256']==QUERY and config['reserved_reference_sha256']==REF and config['max_new_tokens']==160 and config['do_sample'] is False and config['seed']==42,'Configuración experimental no coincide');need(config['runner_sha256']==sha(ROOT/'scripts/cp2_integrado/baseline_b03.py'),'Runner cambiado');need(sha(out/'predictions.jsonl')==report['predictions_sha256'],'SHA resultados incorrecto');need([r['id'] for r in pred]==[r['id'] for r in queries]==[r['id'] for r in refs],'ID de resultados/referencias incorrecto');need({p.name for p in (out/'records').glob('*.json')}=={r['id']+'.json' for r in queries},'Registros individuales inesperados')
    for p,q in zip(pred,queries):
        need(p==json.loads((out/'records'/(p['id']+'.json')).read_bytes()),'Registro individual diferente');need(p['input_sha256']==hashlib.sha256(json.dumps(messages(q),ensure_ascii=False,sort_keys=True).encode()).hexdigest(),'Entrada diferente');need(p['capacity']==q['capacity'] and p['group_id']==q['group_id'],'Metadatos no coinciden');need(isinstance(p['prediction'],str) and 0<=p['output_tokens']<=160 and math.isfinite(p['latency_seconds']) and p['latency_seconds']>=0,'Registro inválido')
    times=[p['latency_seconds'] for p in pred];need(abs(sum(times)-report['total_inference_seconds'])<1e-6 and abs(statistics.mean(times)-report['mean_latency_seconds'])<1e-6,'Latencia no reproducible')
    return queries,refs,pred,report

def review_b03(out,dest):
    q,refs,pred,report=verify_result(out);rows=[]
    for a,b,c in zip(q,refs,pred):
        rows.append({'id':a['id'],'prompt_group':prompt_key(a),'capacity':a['capacity'],'instruction':a['instruction'],'context':a['context'],'response':c['prediction'],'reference':b['expected_answer'],'rubric':b['rubric'],'prediction_sha256':dig(c),'veredicto':'','error_critico':'','motivo':'','revisor':''})
    if not dest.exists():csvout(dest,rows)
    else:
        old=readcsv(dest);need(len(old)==24 and all(all(x[k]==str(y[k]) for k in y if k not in {'veredicto','error_critico','motivo','revisor'}) for x,y in zip(old,rows)),'Plantilla existente no corresponde a resultados')
    return {'status':'completed_unscored','n':24,'unique_text_inputs':len({x['prompt_group'] for x in rows}),'prediction_sha256':report['predictions_sha256'],'mean_latency_s':report['mean_latency_seconds'],'total_inference_s':report['total_inference_seconds']}

def score_b03(out,review):
    q,refs,pred,report=verify_result(out);rows=readcsv(review);need([x['id'] for x in rows]==[x['id'] for x in q],'IDs de revisión no coinciden')
    by=collections.defaultdict(list);counts=collections.Counter();critical=0
    for a,b,c,r in zip(q,refs,pred,rows):
        need(r['prediction_sha256']==dig(c) and r['prompt_group']==prompt_key(a) and r['capacity']==a['capacity'] and r['response']==c['prediction'] and r['reference']==b['expected_answer'] and r['context']==a['context'] and r['instruction']==a['instruction'] and r['rubric']==b['rubric'],'Contenido de revisión alterado');need(r['veredicto'] in VERDICTS and r['error_critico'] in {'si','no'} and r['revisor'].strip() and r['motivo'].strip(),'Revisión incompleta');need(not(r['error_critico']=='si' and r['veredicto']!='incorrecta'),'Error crítico debe calificarse incorrecto');counts[r['veredicto']]+=1;critical+=r['error_critico']=='si';by[r['prompt_group']].append(r['veredicto']=='correcta')
    return {'status':'scored_with_supplied_review','n_cases':24,'n_unique_text_inputs':len(by),'counts':dict(counts),'strict_accuracy_per_case':counts['correcta']/24,'strict_accuracy_macro_unique_prompt':statistics.mean(statistics.mean(v) for v in by.values()),'critical_errors':critical,'scope':'Descriptive synthetic benchmark; review provenance declared by reviewer, not independently authenticated.'}

def local_preflight():
    # Token lengths measured only with the exact local tokenizer, never estimates presented as measured.
    out={'python':platform.python_version(),'packages':{},'predictor_replay':'not_run','token_audit':'not_run'}
    for name in ('torch','transformers','bitsandbytes','accelerate','huggingface_hub','scikit-learn','xgboost','pandas','numpy','joblib'):
        try:out['packages'][name]=importlib.metadata.version(name)
        except importlib.metadata.PackageNotFoundError:out['packages'][name]='not_installed'
    replay=subprocess.run([sys.executable,str(ROOT/'scripts/cp2_integrado/verify_snapshot.py'),'--predictor'],capture_output=True,text=True,encoding='utf-8',errors='replace',env={**__import__('os').environ,'PYTHONIOENCODING':'utf-8'})
    out['predictor_replay']='passed' if replay.returncode==0 else 'failed';out['predictor_stdout']=replay.stdout;out['predictor_stderr']=replay.stderr
    try:
        from huggingface_hub import snapshot_download
        from transformers import AutoTokenizer
        from prepare_sft import messages as sft_messages
        tok=AutoTokenizer.from_pretrained(snapshot_download(MODEL,revision=REV,local_files_only=True),local_files_only=True,trust_remote_code=False)
        lengths={}
        for part,rows in readsets().items():
            if part not in ('train','validation'):continue
            n=[len(tok.apply_chat_template(sft_messages(r),tokenize=True,add_generation_prompt=False)) for r in rows]
            lengths[part]={'n':len(n),'max':max(n),'median':statistics.median(n),'above_256':sum(x>256 for x in n),'above_512':sum(x>512 for x in n)}
        out['token_audit']='measured';out['lengths']=lengths
    except Exception as e:out['token_audit']='unavailable';out['token_error']=str(e)
    OUT.mkdir(parents=True,exist_ok=True);dump(OUT/'preflight.json',out);print(json.dumps(out,ensure_ascii=False,indent=2));return out

def collect():
    source=ROOT/'outputs/e01_b03_integrado_v1';OUT.mkdir(parents=True,exist_ok=True);result=review_b03(source,OUT/'revision_B03.csv');dump(OUT/'b03_verificacion.json',result)
    dest=ROOT/'outputs/CP2_CIERRE_EVIDENCIAS.zip'
    # Include real outputs only; no institutional dataset or approval created.
    tmp=dest.with_suffix('.tmp')
    with zipfile.ZipFile(tmp,'w',zipfile.ZIP_DEFLATED) as z:
        for p in sorted(source.rglob('*')):
            if p.is_file():z.write(p,'e01_b03_integrado_v1/'+p.relative_to(source).as_posix())
        for p in sorted(OUT.glob('*')):
            if p.is_file():z.write(p,'cp2_cierre_r2/'+p.name)
    with zipfile.ZipFile(tmp) as z:need(z.testzip() is None,'ZIP inválido')
    tmp.replace(dest);print('Evidencia local:',dest)

def main():
    p=argparse.ArgumentParser();p.add_argument('mode',choices=['audit','preflight','collect','score']);p.add_argument('--output',type=Path);p.add_argument('--review',type=Path);a=p.parse_args()
    if a.mode=='audit':
        verify();r,rows=audit();print(json.dumps(r,ensure_ascii=False,indent=2))
        if a.output:
            a.output.mkdir(parents=True,exist_ok=True);dump(a.output/'auditoria_r2.json',r);csvout(a.output/'revision_75.csv',rows)
    elif a.mode=='preflight':local_preflight()
    elif a.mode=='collect':collect()
    else:
        need(a.review is not None,'Indique revisión completa con --review');print(json.dumps(score_b03(ROOT/'outputs/e01_b03_integrado_v1',a.review),ensure_ascii=False,indent=2))
if __name__=='__main__':main()
