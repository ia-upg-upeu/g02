"""Contratos públicos R6 sin modelos, datos privados ni descargas."""
import sys,json,unittest
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'app'),str(ROOT)]
from siage.r6 import AgentR6,HybridKnowledge,question_guard,analysis_data
from siage.core import Knowledge,Invalid
from app import create_app
from fastapi.testclient import TestClient
from test_r5 import Encoder
class Fake:
    available=True
    def __init__(self,answer='{"sources":["S01"]}'):self.calls=0;self.answer=answer
    def choose(self,*a):self.calls+=1;return self.answer
class Stub(Knowledge):
    def __init__(self,ids):super().__init__();self.ids=ids
    def retrieve(self,q,k=3):return [{'id':i,'text':self.docs[i],'score':.8} for i in self.ids]
class PublicR6(unittest.TestCase):
    def test_hybrid_contract(self):
        k=HybridKnowledge(encoder=Encoder())
        self.assertIn('FAISS',k.retriever_name);self.assertEqual(k.dense.index.ntotal,8)
        self.assertEqual(k.retrieve('T+60')[0]['id'],'S02')
    def test_exact_math(self):
        m=Fake();r=AgentR6(m,Stub(['S03'])).run('calculo',tool='conversion',args={'horas':3,'minutos':18})
        self.assertEqual(r['fact']['value'],'198');self.assertEqual(m.calls,0)
    def test_unambiguous(self):
        m=Fake();r=AgentR6(m,Stub(['S01'])).run('documental',question='Qué significa T0')
        self.assertEqual(m.calls,0);self.assertEqual(r['sources'][0]['id'],'S01')
    def test_ambiguous(self):
        m=Fake();r=AgentR6(m,Stub(['S01','S02'])).run('documental',question='Qué significa T0')
        self.assertEqual(m.calls,1);self.assertEqual(r['decision'],'seleccion_llm_verificada')
    def test_invalid_citation(self):
        m=Fake('{"sources":["S99"]}');r=AgentR6(m,Stub(['S01','S02'])).run('documental',question='Qué significa T0')
        self.assertEqual(r['decision'],'respaldo_determinista_salida_llm_rechazada')
    def test_privacy_before_retrieval(self):
        m=Fake();r=AgentR6(m,Stub(['S01'])).run('documental',question='DNI de pacientes')
        self.assertEqual(r['status'],'abstain');self.assertEqual(m.calls,0)
    def test_scope(self):
        for q in ('Trauma shock','Interconsultas','Sala de observación'):
            with self.assertRaises(Invalid):question_guard(q)
    def test_analysis_schema(self):
        d=analysis_data();self.assertEqual(set(d['models']),{'T0','T60_triaje','T60_solicitudes'})
        self.assertEqual(d['observed_aggregate'],[])
        self.assertTrue(all(not x['groups']['CODTOPDEST'] for m in d['models'].values() for x in m['periods'].values()))
    def test_no_private_files(self):
        self.assertFalse((ROOT/'private').exists());self.assertFalse((ROOT/'app/data/cas_catalog_r6.json').exists())
    def test_api(self):
        with TestClient(create_app(AgentR6(None,Stub(['S01'])))) as c:
            for p in ('/','/api/analysis','/api/telemetry','/api/status'):self.assertEqual(c.get(p).status_code,200)
            self.assertEqual(c.get('/api/status').json()['version'],'0.6.0')
            self.assertEqual(c.get('/api/candidate').status_code,503)
            self.assertEqual(c.get('/api/status',headers={'origin':'https://example.invalid'}).status_code,403)
            r=c.post('/api/ask',json={'mode':'inventado','question':'REDACT_ME'})
            self.assertEqual(r.status_code,422);self.assertNotIn('REDACT_ME',r.text)
    def test_telemetry(self):
        a=AgentR6(None,Stub(['S01']));a.run('documental',question='Qué significa T0')
        self.assertEqual(a.telemetry.report()['documental']['requests'],1)
        self.assertNotIn('Qué significa',json.dumps(a.telemetry.report()))
if __name__=='__main__':unittest.main()
