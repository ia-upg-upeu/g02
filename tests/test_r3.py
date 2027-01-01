import sys, tempfile, unittest, json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'app'))
from app import create_app
from siage.config import settings
from siage.core import Agent, Knowledge, parse_choice, HistoricalPredictor
from fastapi.testclient import TestClient

class TestR3(unittest.TestCase):
    def test_config_default(self):
        with tempfile.TemporaryDirectory() as td:
            c=settings(Path(td)/'.env',{})
            self.assertEqual((c['SIAGE_MODE'],c['SIAGE_PORT']),('determinista',8765))
    def test_config_file_and_env(self):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/'.env';p.write_text('SIAGE_MODE=qlora\nSIAGE_CP3_ROOT="D:\\Python\\SIAGE_IA_CP1"\nSIAGE_PORT=8877\n')
            c=settings(p,{'SIAGE_PORT':'8888'})
            self.assertEqual(c['SIAGE_CP3_ROOT'],r'D:\Python\SIAGE_IA_CP1')
            self.assertEqual(c['SIAGE_PORT'],8888)
    def test_invalid_mode(self):
        with self.assertRaises(ValueError):settings(environ={'SIAGE_MODE':'cloud'})
    def test_invalid_port(self):
        with self.assertRaises(ValueError):settings(environ={'SIAGE_PORT':'80'})
    def test_duplicate_json_key(self):
        self.assertIsNone(parse_choice('{"sources":["S01"],"sources":["S02"]}',{'S01','S02'}))
    def test_model_output_limit(self):
        self.assertIsNone(parse_choice(' '*2050+'{"sources":["S01"]}',{'S01'}))
    def test_deep_json_rejected(self):
        self.assertIsNone(parse_choice('['*950+']'*950,{'S01'}))
    def test_non_string_model_output(self):
        self.assertIsNone(parse_choice({'sources':['S01']},{'S01'}))
    def test_wrong_length(self):
        c=TestClient(create_app())
        self.assertEqual(c.post('/api/ask',content=b'{}',headers={'content-type':'application/json','content-length':'1'}).status_code,400)
    def test_transfer_encoding(self):
        c=TestClient(create_app())
        self.assertEqual(c.post('/api/ask',content=b'{}',headers={'content-type':'application/json','transfer-encoding':'chunked'}).status_code,400)
    def test_actual_body_limit(self):
        c=TestClient(create_app())
        self.assertEqual(c.post('/api/ask',content=b'x'*17000,headers={'content-type':'application/json','content-length':'2'}).status_code,413)
    def test_dead_worker_status(self):
        class Dead:
            available=False
        c=TestClient(create_app(Agent(Dead())))
        self.assertEqual(c.get('/api/status').json()['mode'],'qlora_desconectado')
    def test_all_historical_contracts(self):
        a=Agent();valid=abstain=0
        for n,r in a.predictor.rows.items():
            with self.subTest(n=n):
                result=a.run('predictor',case=n)
                self.assertEqual(result['fact']['mode'],'reproduccion_historica')
                if r['status']=='ok':
                    valid+=1
                    self.assertEqual(result['fact']['value'],r['prediction']['minutes_display'])
                    self.assertEqual(result['fact']['unit'],'min')
                else:
                    abstain+=1
                    self.assertEqual(result['status'],'abstain')
        self.assertEqual((valid,abstain),(12,12))
    def test_sources_always_from_retrieval(self):
        a=Agent()
        for q in ['horizonte T0 triaje','horizonte T+60 episodios abiertos','temporalidad variables fuga de informacion','trazabilidad version modelo hash corpus']:
            with self.subTest(q=q):
                retrieved={h['id'] for h in a.knowledge.retrieve(q)}
                r=a.run('documental',question=q)
                self.assertEqual(r['status'],'ok')
                self.assertTrue({h['id'] for h in r['sources']}<=retrieved)
                self.assertEqual(r['answer'],' '.join(h['text'] for h in r['sources']))
    def test_local_host_only(self):
        c=TestClient(create_app())
        self.assertEqual(c.get('/api/status',headers={'host':'rpa.example.org'}).status_code,403)
    def test_no_cors(self):
        c=TestClient(create_app())
        r=c.get('/api/status',headers={'origin':'https://outside.example'})
        self.assertEqual(r.status_code,403)
        self.assertNotIn('access-control-allow-origin',r.headers)
if __name__=='__main__':unittest.main()
