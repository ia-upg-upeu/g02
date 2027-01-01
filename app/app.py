"""API local de la demostración CP4; no utilizar en red ni con pacientes reales."""
from pathlib import Path
import argparse, json, time
from fastapi import FastAPI, Request, HTTPException
from fastapi.responses import JSONResponse, FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, ConfigDict, Field
from typing import Literal, Any
from siage.core import Agent, TOOLS, DISCLAIMER

BASE=Path(__file__).resolve().parent
class Ask(BaseModel):
    model_config=ConfigDict(extra='forbid')
    mode:Literal['calculo','documental','predictor','live']
    tool:str|None=Field(default=None,max_length=40)
    args:dict[str,Any]|None=None
    question:str|None=Field(default=None,max_length=500)
    case:str|None=Field(default=None,max_length=15)

def create_app(agent=None):
    agent=agent or Agent()
    app=FastAPI(title='SIAGE-IA CP4 · E05',version='0.6.0' if getattr(agent,'release',None)=='R6' else '0.5.0',docs_url=None,redoc_url=None,openapi_url=None)
    @app.middleware('http')
    async def local_guard(request:Request, call_next):
        # Browser DNS rebinding / cross-origin and request size protections.
        host=request.headers.get('host','').split(':')[0].lower()
        if host not in ('127.0.0.1','localhost','testserver'):return JSONResponse({'detail':'Host no permitido.'},status_code=403)
        origin=request.headers.get('origin')
        if origin and origin != 'http://'+request.headers.get('host',''):return JSONResponse({'detail':'Origen no permitido.'},status_code=403)
        if request.method=='POST':
            if request.headers.get('content-type','').split(';')[0].strip().lower()!='application/json':return JSONResponse({'detail':'Se requiere JSON.'},status_code=415)
            try: length=int(request.headers.get('content-length','-1'))
            except ValueError: length=-1
            if length<0 or length>16384:return JSONResponse({'detail':'Tamaño de petición no permitido.'},status_code=413)
            if request.headers.get('transfer-encoding'):return JSONResponse({'detail':'Transferencia no permitida.'},status_code=400)
            # La capa HTTP limita el contenido declarado; se verifica también el cuerpo real.
            body=await request.body()
            if len(body)>16384:return JSONResponse({'detail':'Tamaño de petición no permitido.'},status_code=413)
            if len(body)!=length:return JSONResponse({'detail':'Longitud de petición incorrecta.'},status_code=400)
        result=await call_next(request)
        result.headers['Cache-Control']='no-store'
        result.headers['X-Content-Type-Options']='nosniff'
        result.headers['X-Frame-Options']='DENY'
        result.headers['Referrer-Policy']='no-referrer'
        result.headers['Content-Security-Policy']="default-src 'self'; style-src 'self'; script-src 'self'; img-src 'self'; connect-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'self'"
        return result
    @app.get('/')
    def home():return FileResponse(BASE/'web'/'index.html')
    app.mount('/static',StaticFiles(directory=BASE/'web'),name='static')
    @app.get('/api/status')
    def status():return {'app':'SIAGE-IA','version':'0.6.0' if getattr(agent,'release',None)=='R6' else '0.5.0','mode':('qlora_local' if getattr(agent.model,'available',True) else 'qlora_desconectado') if agent.model is not None else 'determinista_sin_llm','predictor':'inferencia_original_y_reproduccion_historica','retriever':agent.knowledge.retriever_name,'retrieval_config':getattr(agent.knowledge,'details',{}),'strict_scope':agent.strict_scope,'corpus_sha256':agent.knowledge.corpus_sha,'docs':len(agent.knowledge.docs),'disclaimer':DISCLAIMER}
    if getattr(agent,'release',None)=='R6':
        from fastapi.exceptions import RequestValidationError
        from siage.r6 import analysis_data
        @app.exception_handler(RequestValidationError)
        async def sanitized_error(request,exc):
            return JSONResponse({'detail':'Petición no válida: revise el esquema y no ingrese datos personales.'},status_code=422)
        @app.get('/api/analysis')
        def analysis():
            try:return analysis_data()
            except (OSError,ValueError):raise HTTPException(503,'Análisis retrospectivo no disponible o no íntegro.') from None
        from siage.candidate import config as candidate_config,predict_research
        class ResearchRequest(BaseModel):
            model_config=ConfigDict(extra='forbid')
            request:dict[str,Any]
            context:dict[str,Any]
        @app.get('/api/candidate')
        def candidate():
            try:return candidate_config()
            except Exception:raise HTTPException(503,'Candidato no disponible o no íntegro.') from None
        @app.post('/api/research_predict')
        def research_predict(input:ResearchRequest):
            try:return predict_research(input.request,input.context)
            except (ValueError,TypeError,KeyError) as e:
                # No user input echoed; detailed controlled messages only from validators.
                raise HTTPException(422,'Contexto artificial inválido o fuera del dominio del candidato.') from None
            except Exception:raise HTTPException(503,'Candidato experimental no disponible.') from None
        @app.get('/api/telemetry')
        def telemetry():return {'scope':'Contadores de la sesión del servidor, sin datos individuales; se reinician al reiniciar.', 'routes':agent.telemetry.report()}
    @app.get('/api/tools')
    def tools():return {'items':[{'id':k,'label':v[0],'unit':v[1],'schema':v[2]} for k,v in TOOLS.items()],'cases':sorted(agent.predictor.rows)}
    @app.get('/api/predictor')
    def predictor_config():
        from siage.live import config
        result=config()
        if agent.strict_scope:result["topics"]=[x for x in result["topics"] if x not in ("07","S3")]
        return result
    @app.post('/api/ask')
    def ask(input:Ask):
        model=input.model_dump(); mode=model.pop('mode')
        permitted={'calculo':{'tool','args'},'documental':{'question'},'predictor':{'case'},'live':{'args'}}[mode]
        if {k for k,v in model.items() if v is not None}!=permitted:raise HTTPException(422,'Campos incompatibles con el modo elegido.')
        start=time.perf_counter(); result=agent.run(mode,**model)
        result['elapsed_ms']=round((time.perf_counter()-start)*1000,3)
        return result
    return app

app=create_app()
if __name__=='__main__':
    from siage.config import settings
    p=argparse.ArgumentParser();p.add_argument('--qlora-root');p.add_argument('--base');p.add_argument('--port',type=int);p.add_argument('--determinista',action='store_true');p.add_argument('--retriever',choices=['semantic','lexical'],default=None);a=p.parse_args()
    cfg=settings()
    if a.determinista and a.qlora_root:p.error('Seleccione un solo modo.')
    root=None if a.determinista else (a.qlora_root or (cfg['SIAGE_CP3_ROOT'] if cfg['SIAGE_MODE']=='qlora' else None))
    if not a.determinista and cfg['SIAGE_MODE']=='qlora' and not root:p.error('Configure SIAGE_CP3_ROOT.')
    port=a.port if a.port is not None else cfg['SIAGE_PORT']
    if not 1024<=port<=65535:p.error('Puerto fuera de rango.')
    retriever=a.retriever or cfg['SIAGE_RETRIEVER']
    knowledge=None
    if retriever=='semantic':
        from siage.semantic import SemanticKnowledge
        knowledge=SemanticKnowledge(path=cfg['SIAGE_EMBEDDING_DIR'] or None)
    worker=None
    if root:
        from siage.bridge import WorkerModel
        print('Verificando y cargando el checkpoint CP3 local. Espere unos minutos...')
        worker=WorkerModel(root,a.base or cfg['SIAGE_BASE_MODEL'] or None)
    app=create_app(Agent(worker,knowledge=knowledge,strict_scope=retriever=='semantic'))
    import uvicorn
    print('SIAGE-IA R5: http://127.0.0.1:'+str(port),flush=True)
    uvicorn.run(app,host='127.0.0.1',port=port,access_log=False,log_level='warning')
