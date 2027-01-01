"""Validación local R6; prueba ingeniería real, no validez asistencial."""
import argparse, json, os, platform, subprocess, sys, time, socket, urllib.request, urllib.error, threading, webbrowser
from pathlib import Path
ROOT=Path(__file__).resolve().parent
sys.path[:0]=[str(ROOT/'app'),str(ROOT/'tests')]
from validar_cp4_r5 import evaluate, FIXTURES
from siage.r6 import AgentR6, HybridKnowledge
from siage.bridge import WorkerModel
from app import create_app
from eval.evaluar_r6 import measure
from fastapi.testclient import TestClient
from test_r6 import ctx
def http_check():
    with socket.socket() as s:s.bind(('127.0.0.1',0));port=s.getsockname()[1]
    base=f'http://127.0.0.1:{port}'
    def request(path,body=None):
        req=urllib.request.Request(base+path,data=None if body is None else json.dumps(body).encode(),headers={'Content-Type':'application/json'} if body is not None else {})
        with urllib.request.urlopen(req,timeout=35) as res:return res.status,res.read()
    p=subprocess.Popen([sys.executable,'app/r6_app.py','--port',str(port)],cwd=ROOT,env={**os.environ,'SIAGE_MODE':'determinista'})
    try:
        deadline=time.monotonic()+180
        while True:
            if p.poll() is not None:raise RuntimeError('API no inició')
            try:_,raw=request('/api/status');break
            except (OSError,urllib.error.URLError):
                if time.monotonic()>deadline:raise RuntimeError('API no inició a tiempo')
                time.sleep(.3)
        status=json.loads(raw)
        endpoints={x:request(x)[0] for x in ('/','/static/app.js','/static/style.css','/api/status','/api/tools','/api/predictor','/api/analysis','/api/candidate','/api/telemetry')}
        cases=evaluate(lambda body:json.loads(request('/api/ask',body)[1]))
        compare=[]
        for row in FIXTURES[1:4]:
            q=row['request'];c=ctx(q);r=json.loads(request('/api/research_predict',{'request':q,'context':c})[1])
            compare.append({'variant':q['variant'],'check':'PASS' if (r['status']=='ok' and abs(r['original_min']-row['expected_minutes'])<=.005 and r['candidate_min']>=0) else 'FAIL','original_min':r['original_min'],'candidate_min':r['candidate_min']})
        bad={'request':{**FIXTURES[3]['request'],'artificial_case':False},'context':ctx(FIXTURES[3]['request'])}
        try:request('/api/research_predict',bad);rejected=False
        except urllib.error.HTTPError as e:rejected=e.code==422
        passed=all(v==200 for v in endpoints.values()) and status['version']=='0.6.0' and 'FAISS' in status['retriever'] and all(x['check']=='PASS' and not x['llm_used'] for x in cases) and all(x['check']=='PASS' for x in compare) and rejected
        return {'status':'PASS' if passed else 'FAIL','retriever':status['retriever'],'endpoints':endpoints,'contracts':cases,'candidate_cases':compare,'reject_non_artificial':rejected}
    finally:
        p.terminate()
        try:p.wait(timeout=10)
        except subprocess.TimeoutExpired:p.kill();p.wait()
def qlora_check(w,k):
    bank=json.loads((ROOT/'eval'/'b04.json').read_text(encoding='utf-8'))
    ambiguous=[]
    for row in bank:
        if row['expected']:
            hits=k.retrieve(row['question'])
            if len(hits)>1 and hits[0]['id']==row['expected']:ambiguous.append(row)
    with TestClient(create_app(AgentR6(w,k))) as c:
        # Test same contracts; only ambiguous documentary choice invokes QLoRA.
        cases=evaluate(lambda b:c.post('/api/ask',json=b).json())
        probes=[]
        for row in ambiguous[:2]:
            r=c.post('/api/ask',json={'mode':'documental','question':row['question']}).json()
            ids=[x['id'] for x in r.get('sources',[])]
            probes.append({'case':row['id'],'expected':row['expected'],'sources':ids,'llm_used':r.get('llm_used',False),'decision':r.get('decision'),'check':'PASS' if r.get('status')=='ok' and row['expected'] in ids and r.get('llm_used') else 'FAIL'})
    passed=bool(probes) and w.available and all(x['check']=='PASS' for x in cases+probes) and all(not x['llm_used'] for x in cases if x['case']!='documental_T60')
    accepted=sum(x['decision']=='seleccion_llm_verificada' for x in probes)
    return {'status':'PASS' if passed and accepted==len(probes) else 'REVIEW' if passed else 'FAIL','contracts':cases,'ambiguous_documental':probes,'accepted':accepted,'scope':'Worker real CP3; selección verificable de citas únicamente.'}
def main():
    p=argparse.ArgumentParser();p.add_argument('--root');p.add_argument('--base');p.add_argument('--port',type=int,default=8768);p.add_argument('--launch',action='store_true');p.add_argument('--out',type=Path,default=ROOT/'evidencias'/'validacion_local_R6.json');a=p.parse_args()
    report={'version':'R6','date_utc':time.strftime('%Y-%m-%dT%H:%M:%SZ',time.gmtime()),'python':platform.python_version(),'platform':platform.system(),'scope':'Ingeniería y bancos artificiales; no aprobación clínica ni validación prospectiva.'}
    w=None;k=None
    try:
        proc=subprocess.run([sys.executable,'-m','unittest','discover','-s','tests','-v'],cwd=ROOT,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,encoding='utf-8',errors='replace')
        report['unit_tests']={'status':'PASS' if proc.returncode==0 else 'FAIL','summary':next((l for l in proc.stdout.splitlines() if l.startswith('Ran ')),'Sin resumen')}
        if proc.returncode:print(proc.stdout)
        print('Pruebas:',report['unit_tests'],flush=True)
        try:report['http']=http_check()
        except Exception as e:report['http']={'status':'FAIL','error_type':type(e).__name__}
        print('HTTP:',report['http']['status'],flush=True)
        try:
            k=HybridKnowledge()
            results={n:measure(k,ROOT/'eval'/f'{n}.json',True) for n in ('b04','b05')}
            baseline=json.loads((ROOT/'evidencias'/'rag_R6.json').read_text(encoding='utf-8'))
            metrics=('n','positives','negatives','hit_top3','top1','abstentions','correct')
            ok=all(all(r[m]==baseline[n]['hybrid'][m] for m in metrics) for n,r in results.items())
            report['rag']={'status':'PASS' if ok else 'REVIEW','results':{n:{m:r[m] for m in metrics} for n,r in results.items()},'config':k.details}
        except Exception as e:report['rag']={'status':'FAIL','error_type':type(e).__name__}
        print('RAG:',report['rag'],flush=True)
        if a.root and k and all(report[x]['status']!='FAIL' for x in ('unit_tests','http','rag')):
            print('Cargando el adaptador QLoRA del CP3...',flush=True)
            try:w=WorkerModel(a.root,a.base,request_timeout=120);report['qlora']=qlora_check(w,k)
            except Exception as e:report['qlora']={'status':'FAIL','error_type':type(e).__name__}
        else:report['qlora']={'status':'NOT_RUN','reason':'No se indicó CP3 o hay fallos anteriores.'}
        flags=[report[x]['status'] for x in ('unit_tests','http','rag','qlora')]
        report['status']='FAIL' if 'FAIL' in flags or (a.root and 'NOT_RUN' in flags) else 'REVIEW' if 'REVIEW' in flags else 'PASS' if a.root else 'PASS_ENGINEERING'
        a.out.parent.mkdir(parents=True,exist_ok=True);a.out.write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
        print('QLoRA:',report['qlora']['status'],'| Resultado:',report['status'],'|',a.out,flush=True)
        if a.launch and report['status']!='FAIL':
            if not 1024<=a.port<=65535:raise ValueError('Puerto inválido')
            if report['status']=='REVIEW':print('REVIEW: revise diferencias/fallback; no se ocultan.',flush=True)
            url=f'http://127.0.0.1:{a.port}';print('Abra '+url+' y mantenga esta consola abierta.',flush=True)
            if platform.system()=='Windows':
                t=threading.Timer(2,lambda:webbrowser.open(url));t.daemon=True;t.start()
            import uvicorn
            uvicorn.run(create_app(AgentR6(w,k)),host='127.0.0.1',port=a.port,access_log=False,log_level='warning',limit_concurrency=16)
        return 1 if report['status']=='FAIL' else 0
    finally:
        if w:w.close()
if __name__=='__main__':sys.exit(main())
