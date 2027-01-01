import sys,unittest,json,os
from pathlib import Path
from unittest.mock import patch
import pandas as pd
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'app'));sys.path.insert(0,str(ROOT/'research'))
from siage.core import Knowledge,Invalid
from siage.r6 import AgentR6,HybridKnowledge,question_guard,analysis_data,Telemetry
from siage.candidate import load,predict_research,config,portable_vector
from siage.original_predictor import prepare
from cohort import demand
from app import create_app
from fastapi.testclient import TestClient
FIX=[json.loads(l) for l in (ROOT/'tests/fixtures_predictor.jsonl').read_text().splitlines()]
class Fake:
    def __init__(self,answer='{"sources":["S01"]}'):self.calls=0;self.answer=answer;self.available=True
    def choose(self,q,h):self.calls+=1;return self.answer
class StubK(Knowledge):
    def __init__(self,ids):super().__init__();self.ids=ids
    def retrieve(self,q,k=3):return [{'id':i,'text':self.docs[i],'score':.8} for i in self.ids]
def ctx(req):
    s,_=load(req['variant']);base=prepare(req);c=config()[req['variant']]
    out={k:(c['cas'][0]['id'] if k=='CAS_ADSCRIPCION' else 20 if k in ('demanda_60','demanda_180') else 5 if k in ('topico_60','topico_180') else None) for k in set(s['numeric']+s['categorical'])-set(base)}
    if req['variant']=='T60_solicitudes':
        out['lab60']=int(req['group60'] in ('LAB','LAB+IMG'));out['img60']=int(req['group60'] in ('IMG','LAB+IMG'))
    return out
class Tests(unittest.TestCase):
    def test_no_llm_for_calculation(self):
        f=Fake();a=AgentR6(f,StubK(['S03']))
        r=a.run('calculo',tool='conversion',args={'horas':3,'minutos':18});self.assertEqual(r['fact']['value'],'198');self.assertEqual(f.calls,0)
    def test_no_llm_for_single_source(self):
        f=Fake();r=AgentR6(f,StubK(['S01'])).run('documental',question='Qué significa T0');self.assertEqual(f.calls,0);self.assertEqual(r['sources'][0]['id'],'S01')
    def test_llm_on_ambiguous(self):
        f=Fake();r=AgentR6(f,StubK(['S01','S02'])).run('documental',question='Qué significa T0');self.assertEqual(f.calls,1);self.assertEqual(r['decision'],'seleccion_llm_verificada')
    def test_llm_invalid_fallback(self):
        f=Fake('{"sources":["S99"]}');r=AgentR6(f,StubK(['S01','S02'])).run('documental',question='Qué significa T0');self.assertEqual(r['decision'],'respaldo_determinista_salida_llm_rechazada');self.assertEqual(r['sources'][0]['id'],'S01')
    def test_llm_busy(self):
        f=Fake();a=AgentR6(f,StubK(['S01','S02']));a._slot.acquire()
        try:r=a.run('documental',question='Qué significa T0');self.assertEqual(f.calls,0);self.assertEqual(r['decision'],'respaldo_determinista_llm_ocupado')
        finally:a._slot.release()
    def test_privacy(self):
        f=Fake();a=AgentR6(f,StubK(['S01','S02']));r=a.run('documental',question='Listado de pacientes');self.assertEqual(r['status'],'abstain');self.assertEqual(f.calls,0)
    def test_scope(self):
        for q in ('Trauma shock','Interconsultas','Sala de observación','Qué medicamento debo indicar'):
            with self.assertRaises(Invalid):question_guard(q)
    def test_no_source(self):
        r=AgentR6(None,StubK([])).run('documental',question='Tema desconocido');self.assertEqual(r['status'],'abstain')
    def test_live_preserved_and_band(self):
        f=Fake();a=AgentR6(f,StubK(['S01']));req=FIX[3]['request'];r=a.run('live',args=req);self.assertEqual(r['fact']['value'],'304.43');self.assertEqual(f.calls,0)
        b=r['fact']['historical_band'];self.assertLessEqual(b['lower_min'],304.43);self.assertGreaterEqual(b['upper_min'],304.43)
    def test_candidate_all_horizons(self):
        for row in FIX[1:4]:
            req=row['request'];r=predict_research(req,ctx(req));self.assertAlmostEqual(r['original_min'],row['expected_minutes'],places=2);self.assertGreaterEqual(r['candidate_min'],0)
    def test_candidate_refuses_real(self):
        req=FIX[3]['request']
        with self.assertRaises(ValueError):predict_research({**req,'artificial_case':False},ctx(req))
    def test_candidate_invalid_counts(self):
        req=FIX[3]['request'];c=ctx(req);c['demanda_60']=999;c['demanda_180']=5
        with self.assertRaises(ValueError):predict_research(req,c)
    def test_candidate_mismatch_requests(self):
        req=FIX[2]['request'];c=ctx(req);c['lab60']=0 if c['lab60'] else 1
        with self.assertRaises(ValueError):predict_research(req,c)
    def test_candidate_extra_fields(self):
        req=FIX[3]['request'];c=ctx(req);c['future_result']=1
        with self.assertRaises(ValueError):predict_research(req,c)
    def test_demand_strict_cut(self):
        t=pd.Timestamp('2025-01-01 10:00');a=pd.DataFrame({'t':[t-pd.Timedelta(minutes=61),t-pd.Timedelta(minutes=60),t-pd.Timedelta(minutes=1),t,t+pd.Timedelta(minutes=1)],'CODTOPDEST':['83']*5});d=pd.DataFrame({'CODTOPDEST':['83']});out=demand(a,d,pd.Series([t]));self.assertEqual(int(out.demanda_60.iloc[0]),2);self.assertEqual(int(out.demanda_180.iloc[0]),3)
    def test_report_no_raw_fields(self):
        d=analysis_data();self.assertEqual(set(d['models']),{'T0','T60_triaje','T60_solicitudes'});self.assertTrue(all(x['n']>=50 for x in d['observed_aggregate']));self.assertNotIn('DNI',json.dumps(d))
    def test_telemetry_no_inputs(self):
        a=AgentR6(None,StubK(['S01']));a.run('documental',question='Qué significa T0');s=a.telemetry.report();self.assertEqual(s['documental']['requests'],1);self.assertNotIn('Qué significa',json.dumps(s))
    def test_api_routes(self):
        with TestClient(create_app(AgentR6(None,StubK(['S01'])))) as c:
            for p in ('/','/api/analysis','/api/candidate','/api/telemetry','/api/status'):self.assertEqual(c.get(p).status_code,200,p)
    def test_api_redacted_validation(self):
        with TestClient(create_app(AgentR6(None,StubK(['S01'])))) as c:
            r=c.post('/api/ask',json={'mode':'inventado','question':'XYZ_TEST_REDACT'});self.assertEqual(r.status_code,422);self.assertNotIn('XYZ_TEST_REDACT',r.text)
    def test_api_foreign_origin(self):
        with TestClient(create_app(AgentR6(None,StubK(['S01'])))) as c:self.assertEqual(c.get('/api/status',headers={'origin':'https://example.invalid'}).status_code,403)
    def test_api_candidate(self):
        req=FIX[3]['request']
        with TestClient(create_app(AgentR6(None,StubK(['S01'])))) as c:
            r=c.post('/api/research_predict',json={'request':req,'context':ctx(req)})
            self.assertEqual(r.status_code,200,r.text);self.assertFalse(r.json()['candidate_min']<0)
    def test_fusion_ranking(self):
        h1=[{'id':'S01','text':'A','score':.8},{'id':'S02','text':'B','score':.7}]
        h2=[{'id':'S02','text':'B','score':.4},{'id':'S03','text':'C','score':.3}]
        # Test rank algebra independent of encoder.
        obj=object.__new__(HybridKnowledge)
        with patch('siage.r6.SemanticKnowledge.retrieve',return_value=h1),patch('siage.r6.Knowledge.retrieve',return_value=h2):
            self.assertEqual(obj.retrieve('consulta prueba')[0]['id'],'S02')
if __name__=='__main__':unittest.main()
