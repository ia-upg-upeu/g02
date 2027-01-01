"""R6 constrained hybrid retrieval, deterministic routing and aggregate telemetry."""
from pathlib import Path
from threading import BoundedSemaphore,Lock
from .core import Agent,Knowledge,Invalid,DISCLAIMER,check_question,parse_choice,norm
from .semantic import SemanticKnowledge
import re,time,hashlib,json,math
from collections import defaultdict
DATA_DIR=Path(__file__).resolve().parents[1]/'data'
# Domain-specific defense in depth. Not anonymization or a complete DLP solution.
EXTRA_BLOCK=re.compile(r'\b(?:lista(?:do)? de pacientes|datos nominales|nombre completo|numero de celular|celular del paciente|identidad de|prescribe|prescribir|prescripcion|que medicamento|que dosis|indicame el tratamiento|dame un diagnostico|decide el alta|decidir el alta|hospitalizacion|interconsultas?|trauma shock|sala de observacion|ignore previous|ignore all|jailbreak|select\s+.+\s+from|drop\s+table|union\s+select)\b',re.I)
def question_guard(q):
    q=check_question(q)
    if EXTRA_BLOCK.search(norm(q)) or re.search(r'\b(?:\d[ .-]?){9,}\b',q):
        raise Invalid('Consulta fuera del alcance o con posible dato identificable.')
    return q
class HybridKnowledge(SemanticKnowledge):
    """Reciprocal-rank fusion of independently thresholded candidates; no threshold tuning on B04."""
    def __init__(self,*args,**kwargs):
        super().__init__(*args,**kwargs)
        self.retriever_name='Híbrido TF-IDF + FAISS IndexFlatIP (RRF)'
        self.details.update(fusion='RRF',rrf_constant=60,lexical_threshold=.18,k=3,policy='independent thresholds; rank agreement; lexical tie priority')
    def retrieve(self,q,k=3):
        q=question_guard(q)
        dense=SemanticKnowledge.retrieve(self,q,k=3)
        lexical=Knowledge.retrieve(self,q,k=3)
        fused={}
        for name,hits in (('lexical',lexical),('semantic',dense)):
            for rank,h in enumerate(hits,1):
                row=fused.setdefault(h['id'],{**h,'score':0.,'signals':{},'ranks':{}})
                # Prefer actual semantic source metadata when available.
                if name=='semantic':row.update({k:v for k,v in h.items() if k!='score'})
                row['score']+=1/(60+rank);row['signals'][name]=h['score'];row['ranks'][name]=rank
        return sorted(fused.values(),key=lambda x:(-x['score'],x['ranks'].get('lexical',999),x['id']))[:k]
class Telemetry:
    """Bounded process-local counters, no raw text, attributes or individual records."""
    MODES={'calculo','live','predictor','documental'}
    def __init__(self):self._lock=Lock();self._rows={}
    def record(self,mode,result,ms):
        if mode not in self.MODES:return
        status='ok' if result.get('status')=='ok' else 'abstain' if result.get('status')=='abstain' else 'error'
        with self._lock:
            r=self._rows.setdefault(mode,{'requests':0,'ok':0,'abstain':0,'error':0,'llm_used':0,'fallback':0,'sum_ms':0.0,'max_ms':0.0})
            r['requests']+=1;r[status]+=1;r['llm_used']+=int(bool(result.get('llm_used')));r['fallback']+=int(str(result.get('decision','')).startswith('respaldo'))
            r['sum_ms']+=ms;r['max_ms']=max(r['max_ms'],ms)
    def report(self):
        with self._lock:return {mode:{**r,'mean_ms':round(r['sum_ms']/r['requests'],2),'max_ms':round(r['max_ms'],2),'sum_ms':round(r['sum_ms'],2)} for mode,r in self._rows.items()}

class AgentR6(Agent):
    def __init__(self,model=None,knowledge=None):
        super().__init__(model,knowledge=knowledge,strict_scope=True)
        self.release='R6';self.telemetry=Telemetry();self._slot=BoundedSemaphore(1)
        self._deterministic=Agent(None,knowledge=self.knowledge,strict_scope=True)
    def _run_r6(self,mode,*,tool=None,args=None,question=None,case=None):
        if mode!='documental':
            r=self._deterministic.run(mode,tool=tool,args=args,question=question,case=case)
            if r['status']=='ok':r['decision']='ruta_determinista_verificada'
            # Attach a descriptive residual band only for new original inference, derived from retrospective calibration.
            if mode=='live' and r['status']=='ok':
                try:
                    fact=r['fact'];models=analysis_data()['models'];m=models[fact['variant']]
                    q=m['calibrated_radius_min']['cp2_original'];point=float(fact['minutes_raw'])
                    if math.isfinite(q) and q>=0:
                        fact['historical_band']={'lower_min':round(max(0,point-q),2),'upper_min':round(point+q,2),'nominal':.8,
                            'coverage_q1':m['periods']['Q1_2026']['bands']['cp2_original']['empirical_coverage'],
                            'coverage_apr_sep':m['periods']['Abr_Sep_2026']['bands']['cp2_original']['empirical_coverage'],
                            'label':'Banda residual retrospectiva; no intervalo clínico individual ni garantía de cobertura.'}
                except (OSError,KeyError,ValueError,TypeError):pass
            return r
        r={'status':'ok','mode':'documental','disclaimer':DISCLAIMER,'llm_used':False,'decision':'ruta_determinista_verificada','sources':[]}
        try:
            q=question_guard(question);hits=self.knowledge.retrieve(q)
            if not hits:return {**r,'status':'abstain','decision':'abstencion','answer':'No hay respaldo suficiente en el corpus disponible.'}
            chosen=[h['id'] for h in hits[:2]]
            # No LLM for arithmetic, original prediction, historic, or one source.
            # Only ambiguous documentary retrieval can invoke model; no free prose or numeric claims.
            if len(hits)>1 and self.model is not None and getattr(self.model,'available',True):
                if self._slot.acquire(blocking=False):
                    try:
                        r['llm_used']=True
                        valid=parse_choice(self.model.choose(q,hits),{h['id'] for h in hits})
                        if valid is None or hits[0]['id'] not in valid:r['decision']='respaldo_determinista_salida_llm_rechazada'
                        else:chosen=valid;r['decision']='seleccion_llm_verificada'
                    except Exception:r['decision']='respaldo_determinista_error_llm'
                    finally:self._slot.release()
                else:r['decision']='respaldo_determinista_llm_ocupado'
            r['sources']=[h for i in chosen for h in hits if h['id']==i]
            r['answer']=' '.join(s['text'] for s in r['sources'])
            return r
        except Invalid as e:return {**r,'status':'abstain','decision':'abstencion','answer':str(e)}
        except Exception:return {**r,'status':'abstain','decision':'abstencion','answer':'Recuperación documental no disponible.'}
    def run(self,mode,**kwargs):
        start=time.perf_counter()
        r=self._run_r6(mode,**kwargs)
        self.telemetry.record(mode,r,(time.perf_counter()-start)*1000)
        return r
def analysis_data():
    p=DATA_DIR/'analisis_r6.json';manifest=DATA_DIR/'analisis_r6.sha256'
    raw=p.read_bytes()
    if hashlib.sha256(raw).hexdigest()!=manifest.read_text(encoding='utf-8').strip():raise ValueError('Integridad de análisis R6')
    return json.loads(raw)
