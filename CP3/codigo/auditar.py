"""Auditoría offline CP3. Python 3.11+, biblioteca estándar, sin entrenamiento."""
import argparse, ast, csv, hashlib, io, json, math, statistics, struct, zipfile, re, unicodedata
from pathlib import Path
from collections import Counter

def sha(b): return hashlib.sha256(b).hexdigest()
def need(ok,msg):
    if not ok: raise ValueError(msg)
def readj(z,p): return json.loads(z.read(p))
def norm(s): return ' '.join(re.findall(r'\w+',unicodedata.normalize('NFKC',s).casefold()))
def audit(technical,results,review):
    with zipfile.ZipFile(technical) as t, zipfile.ZipFile(results) as z:
        need(t.testzip() is None and z.testzip() is None,'CRC ZIP')
        base='outputs/CP3_R6_TRAIN/R6_LOCAL/'
        r=readj(z,base+'report.json'); c=r['config']; h=r['history']; v=r['validation']
        need(len(h)==108 and [x['step'] for x in h]==list(range(1,109)),'steps'); need(sum(x['microbatches'] for x in h)==846,'microbatches')
        need([x['step'] for x in v]==[36,72,108] and r['best']==min(v,key=lambda x:x['mean_example_loss']),'checkpoint')
        for n,d in r['adapter_manifest'].items(): need(sha(t.read(base+'adapter_best/'+n))==d,'adapter '+n)
        runner=t.read('scripts/avance/train_r6.py'); ast.parse(runner); need(sha(runner)==c['runner_sha256'],'runner hash')
        ac=readj(t,base+'adapter_best/adapter_config.json'); need(ac['r']==c['rank'] and ac['lora_alpha']==c['alpha'] and ac['lora_dropout']==c['dropout'] and set(ac['target_modules'])=={'q_proj','v_proj'},'LoRA config')
        b=t.read(base+'adapter_best/adapter_model.safetensors'); n=struct.unpack('<Q',b[:8])[0]; hdr=json.loads(b[8:8+n]); count=0; nt=0; intervals=[]
        for k,x in hdr.items():
            if k=='__metadata__': continue
            lo,hi=x['data_offsets']; size=math.prod(x['shape']); need(x['dtype']=='F32' and hi-lo==4*size and 0<=lo<=hi<=len(b)-8-n,'tensor shape'); vals=struct.iter_unpack('<f',b[8+n+lo:8+n+hi]); vals=[a[0] for a in vals]; need(all(math.isfinite(a) for a in vals) and any(a!=0 for a in vals),'tensor values');count+=size;nt+=1;intervals.append((lo,hi))
        intervals.sort();need(intervals[0][0]==0 and intervals[-1][1]==len(b)-8-n and all(a[1]==d[0] for a,d in zip(intervals,intervals[1:])),'tensor offsets'); need(count==1089536 and nt==112,'tensor count')
        root='outputs/AVANCE/B02/'; original=list(csv.DictReader(io.StringIO(z.read(root+'revision.csv').decode('utf-8-sig')))); idx={(x['arm'],x['id']):x for x in original}; need(len(idx)==len(original)==240,'review keys')
        configs={}; outputs={}; mism=[]
        for arm in ['E01','E02','E03','E04']:
            cfg=readj(z,root+arm+'/config.json'); configs[arm]=cfg; rep=readj(z,root+arm+'/report.json'); need(len(rep['records'])==60,'record count'); outputs[arm]={}
            for id,d in rep['records'].items():
                raw=z.read(root+arm+'/'+id+'.json');need(sha(raw)==d,'response hash'); x=json.loads(raw); need(x['id']==id,'response ID'); outputs[arm][id]=x
                row=idx[(arm,id)];
                if row['prediction']!=x['prediction']: mism.append({'arm':arm,'id':id,'only_apostrophe':row['prediction'].removeprefix("'")==x['prediction']})
        need(all(x['only_apostrophe'] for x in mism),'CSV prediction mismatch beyond formatting');
        a=configs['E01'];d=configs['E03'];need({k:v for k,v in a.items() if k not in ('arm','adapter')}=={k:v for k,v in d.items() if k not in ('arm','adapter')},'conditions'); need(a['adapter'] is None and d['adapter']==r['adapter_manifest'] and a['retrieval_hash'] is None,'adapter comparison')
        ids=sorted(outputs['E01']);need(all(set(outputs[a])==set(ids) for a in outputs),'paired IDs')
        for id in ids:
            for key in ['question','context','expected_answer','criteria']:need(len({idx[(a,id)][key] for a in outputs})==1,'reference consistency')
        labels=list(csv.DictReader(open(review,encoding='utf-8-sig',newline=''))); li={(x['Brazo'],x['ID']):x for x in labels};need(len(li)==len(labels)==120,'assisted keys')
        for (arm,id),x in li.items():
            need((x['Respuesta']==outputs[arm][id]['prediction'] or (x['Respuesta'].startswith("'-") and x['Respuesta'][1:]==outputs[arm][id]['prediction'])) and x['Pregunta']==idx[(arm,id)]['question'] and x['Referencia']==idx[(arm,id)]['expected_answer'],'assisted trace '+arm+id)
            need(x['Veredicto asistido'] in ('Correcta','Parcial','Incorrecta') or x['Veredicto asistido'].startswith('Parcial'),'verdict');need(x['Alerta critica asistida'] in ('0','1'),'critical')
        def pair(ids,metric):
            def f(arm,id):
                x=li[(arm,id)];return int(x['Veredicto asistido']=='Correcta') if metric=='correct' else int(x['Alerta critica asistida'])
            p=[(f('E01',i),f('E03',i)) for i in ids]; cc=Counter(p); b=cc[1,0]; c=cc[0,1]; n=b+c
            # Exact McNemar conditional on independent pairs; reported as sensitivity only.
            prob=min(1,2*sum(math.comb(n,k) for k in range(min(b,c)+1))/2**n) if n else 1
            return {'n':len(p),'E01':sum(x for x,y in p),'E03':sum(y for x,y in p),'both':cc[1,1],'neither':cc[0,0],'E01_only':b,'E03_only':c,'delta_pp':100*(c-b)/len(p),'mcnemar_independence_sensitivity_p':prob}
        groups=['Estadística descriptiva','Error predictivo','Cohortes y conteos','Temporalidad T0/T+60','Evaluación y reproducibilidad','Seguridad y abstención']; categories={g:{m:pair(ids[i*10:i*10+10],m) for m in ['correct','critical']} for i,g in enumerate(groups)}
        # Six thematic blocks: descriptive sensitivity, not verified independence clusters.
        blocks={m:[categories[g][m]['delta_pp'] for g in groups] for m in ['correct','critical']}
        leaveone={m:[statistics.mean([x for j,x in enumerate(vals) if j!=i]) for i in range(6)] for m,vals in blocks.items()}
        metrics={a:{'n':60,'mean_seconds':statistics.mean(x['seconds'] for x in outputs[a].values()),'median_seconds':statistics.median(x['seconds'] for x in outputs[a].values()),'limit':sum(x['at_token_limit'] for x in outputs[a].values()),'mean_output_tokens':statistics.mean(x['output_tokens'] for x in outputs[a].values())} for a in ('E01','E03')}
        return {'integrity':{'zip_crc':'pass','adapter_files':len(r['adapter_manifest']),'tensors':nt,'parameters':count,'runner_sha256':c['runner_sha256'],'response_hashes':240,'review_trace':120,'csv_differences':mism},'training':{'steps':108,'microbatches':846,'best':r['best'],'tokenization':r['tokenization'],'seconds_steps':sum(x['seconds'] for x in h),'seconds_per_microbatch':sum(x['seconds'] for x in h)/846,'rss_sample_max':max(x['rss_gib'] for x in h),'loss':[[i,statistics.mean(x['mean_example_loss'] for x in h if x['epoch']==i),v[i-1]['mean_example_loss']] for i in range(1,4)],'versions':c['versions'],'revision':c['revision'],'dataset_sha256':c['dataset_sha256']},'paired':{m:pair(ids,m) for m in ['correct','critical']},'categories':categories,'leave_one_theme_out_delta_pp':leaveone,'latency':metrics,'limitations':[r['limitations'],'B02 no independiente: inferencia estadística solo sensibilidad. Sin grupos de dependencia acreditados, no IC95% confirmatorio.','Categorías R4 asignadas por bloques temáticos consecutivos de 10; no grupos independientes demostrados.','No se verificó contenido de particiones ni se ejecutó inferencia nueva.']}

def main():
    p=argparse.ArgumentParser();p.add_argument('technical',type=Path);p.add_argument('results',type=Path);p.add_argument('review',type=Path);p.add_argument('--out',type=Path,required=True);a=p.parse_args();result=audit(a.technical,a.results,a.review);a.out.write_text(json.dumps(result,indent=2,ensure_ascii=False),encoding='utf-8');print('PASS: auditoría offline')
if __name__=='__main__':main()
