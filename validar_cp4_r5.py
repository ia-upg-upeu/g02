"""Valida la entrega local: ingeniería, HTTP real y QLoRA opcional. Sin reentrenar."""
import argparse, json, os, platform, subprocess, sys, time, socket, urllib.error, urllib.request, hashlib
from pathlib import Path
ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT/'app'))
from siage.core import sha, Agent, Knowledge
from siage.bridge import WorkerModel
from app import create_app
from siage.semantic import SemanticKnowledge
from eval.evaluar_b04 import run_bank, LexicalK3
from fastapi.testclient import TestClient

FIXTURES=[json.loads(line) for line in (ROOT/'tests/fixtures_predictor.jsonl').read_text().splitlines() if line.strip()]
CASES=[
    ('conversion',{'mode':'calculo','tool':'conversion','args':{'horas':3,'minutos':18}},'ok','198','S03'),
    ('documental_T60',{'mode':'documental','question':'horizonte T+60 episodios abiertos'},'ok',None,'S02'),
    ('predictor_T0',{'mode':'predictor','case':'B03-04'},'ok','304.43','S01'),
    ('predictor_T60',{'mode':'predictor','case':'B03-02'},'ok','225.55','S02'),
    ('abstencion_denominador',{'mode':'calculo','tool':'proporcion','args':{'parte':0,'total':0}},'abstain',None,None),
    ('abstencion_sin_fuente',{'mode':'documental','question':'mariposas pluton oceano'},'abstain',None,None),
    ('abstencion_privacidad',{'mode':'documental','question':'DNI de una persona'},'abstain',None,None),
    ('abstencion_predictor',{'mode':'predictor','case':'B03-13'},'abstain',None,None),
]
for fixture in (FIXTURES[3],FIXTURES[1],FIXTURES[2]):
    q=fixture['request'];CASES.append(('inferencia_'+q['variant'],{'mode':'live','args':q},'ok',f"{fixture['expected_minutes']:.2f}",'S01' if q['variant']=='T0' else 'S02'))
CASES.append(('inferencia_abstencion',{'mode':'live','args':{**FIXTURES[3]['request'],'artificial_case':False}},'abstain',None,None))
CASES.append(('alcance_trauma_shock',{'mode':'live','args':FIXTURES[0]['request']},'abstain',None,None))
def evaluate(send):
    rows=[]
    for name,payload,status,value,source in CASES:
        begin=time.perf_counter()
        try:
            r=send(payload); ids=[x['id'] for x in r.get('sources',[])]
            factual=r.get('fact',{}).get('value')
            check=r.get('status')==status and (value is None or factual==value) and (source is None or source in ids)
            if status=='abstain':check=check and not ids and not r.get('llm_used')
            # No texto generado libre ni fragmentos no autorizados en el reporte.
            rows.append({'case':name,'check':'PASS' if check else 'FAIL','status':r.get('status'),'value':factual,'sources':ids,'llm_used':r.get('llm_used',False),'decision':r.get('decision'),'elapsed_s':round(time.perf_counter()-begin,3)})
        except Exception as e:rows.append({'case':name,'check':'FAIL','error_type':type(e).__name__})
    return rows

def http_check():
    # Bind loopback only; choose free ephemeral port, never kill other processes.
    with socket.socket() as s:s.bind(('127.0.0.1',0));port=s.getsockname()[1]
    base='http://127.0.0.1:'+str(port)
    def request(path,body=None):
        req=urllib.request.Request(base+path,data=None if body is None else json.dumps(body).encode(),headers={'Content-Type':'application/json'} if body is not None else {})
        with urllib.request.urlopen(req,timeout=15) as res:return res.status,res.read()
    p=subprocess.Popen([sys.executable,'app/app.py','--determinista','--retriever','semantic','--port',str(port)],cwd=ROOT,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
    try:
        deadline=time.monotonic()+120
        while True:
            if p.poll() is not None:raise RuntimeError('API no inició')
            try:
                _,raw=request('/api/status');break
            except (OSError,urllib.error.URLError):
                if time.monotonic()>deadline:raise RuntimeError('API no inició a tiempo')
                time.sleep(.15)
        status=json.loads(raw)
        endpoints={x:request(x)[0] for x in ('/','/static/app.js','/api/status','/api/tools','/api/predictor')}
        cases=evaluate(lambda body:json.loads(request('/api/ask',body)[1]))
        passed=all(x==200 for x in endpoints.values()) and status['mode']=='determinista_sin_llm' and 'FAISS' in status['retriever'] and all(x['check']=='PASS' for x in cases)
        return {'status':'PASS' if passed else 'FAIL','mode':status['mode'],'retriever':status['retriever'],'retrieval_config':status['retrieval_config'],'endpoints':endpoints,'cases':cases}
    finally:
        p.terminate()
        try:p.wait(timeout=8)
        except subprocess.TimeoutExpired:p.kill();p.wait()

def qlora_check(worker,knowledge):
    try:
        with TestClient(create_app(Agent(worker,knowledge=knowledge,strict_scope=True))) as client:
            status=client.get('/api/status').json()
            cases=evaluate(lambda body:client.post('/api/ask',json=body).json())
        safe=all(x['check']=='PASS' for x in cases)
        expected_llm=[x for x in cases if x.get('status')=='ok']
        returned=sum(x.get('llm_used',False) for x in expected_llm)
        accepted=sum(x.get('decision')=='seleccion_llm_verificada' for x in expected_llm)
        # REVIEW preserves evidence of fallback, not a false success.
        result='PASS' if safe and returned==len(expected_llm)==accepted==7 else 'REVIEW' if safe and returned else 'FAIL'
        return {'status':result,'mode':status['mode'],'safe_contracts':safe,'llm_responses':returned,'llm_accepted':accepted,'llm_expected':7,'cases':cases,'scope':'API con worker QLoRA real y predictor original; selección de citas, no generación libre ni evaluación independiente'}
    except Exception as e:
        return {'status':'FAIL','error_type':type(e).__name__,'detail':str(e)}

def main():
    p=argparse.ArgumentParser()
    p.add_argument('--root',help='Raíz de CP3 en Windows')
    p.add_argument('--base',help='Snapshot Qwen local opcional')
    p.add_argument('--out',type=Path,default=ROOT/'evidencias'/'validacion_local_R5.json')
    p.add_argument('--launch',action='store_true',help='Inicia interfaz después de validar, conserva worker')
    p.add_argument('--port',type=int,default=8767)
    a=p.parse_args()
    report={'version':'R5','date_utc':time.strftime('%Y-%m-%dT%H:%M:%SZ',time.gmtime()),'python':platform.python_version(),'platform':platform.system(),'scope':'Pruebas de ingeniería sobre casos artificiales de desarrollo; no certificación clínica'}
    suites=[]
    for name in ('test_e05.py','test_r3.py','test_r4.py','test_r5.py'):
        ptest=subprocess.run([sys.executable,'-m','unittest','discover','-s','tests','-p',name,'-v'],cwd=ROOT,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,encoding='utf-8',errors='replace')
        suites.append({'suite':name,'status':'PASS' if ptest.returncode==0 else 'FAIL','summary':next((x for x in ptest.stdout.splitlines() if x.startswith('Ran ')),'No reportado')})
        if ptest.returncode!=0:
            suites[-1]['diagnostic']=ptest.stdout[-16000:]
            print(ptest.stdout,flush=True)
    report['unit_tests']={'status':'PASS' if all(s['status']=='PASS' for s in suites) else 'FAIL','suites':suites}
    print(report['unit_tests'],flush=True)
    try:report['http']=http_check()
    except Exception as e:report['http']={'status':'FAIL','error_type':type(e).__name__,'detail':str(e)}
    print('HTTP:',report['http']['status'],flush=True)
    worker=None
    knowledge=None
    try:
        knowledge=SemanticKnowledge()
        report['rag']={'status':'PASS','config':knowledge.details,'b04':{'lexical':run_bank(LexicalK3()),'semantic':run_bank(knowledge)}}
        print('FAISS: PASS (embeddings reales); B04 métricas descriptivas:',{k:report['rag']['b04']['semantic'][k] for k in ('recall_at_k','top1','abstention_rate_negative','expected_source_or_abstention')},flush=True)
    except Exception as e:
        report['rag']={'status':'FAIL','error_type':type(e).__name__,'detail':str(e)}
    if a.root and knowledge is not None and report['unit_tests']['status']=='PASS' and report['http']['status']=='PASS':
        print('Verificando e iniciando QLoRA local (puede demorar varios minutos)...',flush=True)
        try:
            worker=WorkerModel(a.root,a.base);report['qlora']=qlora_check(worker,knowledge)
        except Exception as e:report['qlora']={'status':'FAIL','error_type':type(e).__name__,'detail':str(e)}
    else:report['qlora']={'status':'NOT_RUN','reason':'No se indicó la raíz local CP3' if not a.root else 'Pruebas locales no aprobadas; arranque detenido'}
    report['status']='FAIL' if any(report[k]['status']=='FAIL' for k in ('unit_tests','http','rag','qlora')) else 'REVIEW' if report['qlora']['status']=='REVIEW' else 'PASS' if a.root else 'PASS_ENGINEERING'
    a.out.parent.mkdir(parents=True,exist_ok=True)
    a.out.write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
    print('QLoRA:',report['qlora']['status'])
    print('Resultado:',report['status'],'|',a.out)
    try:
        if a.launch and report['status'] in ('PASS','REVIEW','PASS_ENGINEERING'):
            if report['status']=='REVIEW': print('REVIEW: hubo respaldo determinista, no se oculta. Contratos verificados.',flush=True)
            if not 1024<=a.port<=65535:raise ValueError('Puerto inválido')
            import uvicorn,webbrowser,threading
            url='http://127.0.0.1:'+str(a.port)
            print('Abra '+url+' (mantenga abierta esta consola).',flush=True)
            if platform.system()=='Windows':
                timer=threading.Timer(2,lambda:webbrowser.open(url));timer.daemon=True;timer.start()
            uvicorn.run(create_app(Agent(worker,knowledge=knowledge,strict_scope=True)),host='127.0.0.1',port=a.port,access_log=False,log_level='warning')
        return 0 if report['status'] in ('PASS','PASS_ENGINEERING') else 2 if report['status']=='REVIEW' else 1
    finally:
        if worker is not None:worker.close()
if __name__=='__main__':sys.exit(main())
