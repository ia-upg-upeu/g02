import json,sys,unittest,copy
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'app'))
from siage.live import run,integrity,version_check
from siage.core import Agent
from fastapi.testclient import TestClient
from app import create_app
from siage import original_predictor as op
from unittest.mock import patch
CASES=[json.loads(l) for l in (ROOT/'tests/fixtures_predictor.jsonl').read_text().splitlines() if l.strip()]
class R4(unittest.TestCase):
    def test_hashes(self):self.assertTrue(all(integrity().values()))
    def test_all_original_fixtures(self):
        version_check()
        for row in CASES:
            with self.subTest(row=row['id']):
                r=Agent().run('live',args=row['request'])
                self.assertEqual(r['status'],row['expected_status'])
                if r['status']=='ok':
                    self.assertEqual(r['fact']['mode'],'inferencia_original')
                    self.assertAlmostEqual(r['fact']['minutes_raw'],row['expected_minutes'],delta=1e-4)
                    self.assertFalse(r['fact']['clinical_use'])
                else:self.assertFalse(r['llm_used'])
    def test_portable_does_not_unpickle_xgboost(self):
        import joblib
        real=joblib.load
        op.load_bundle.cache_clear()
        def guarded(path,*args,**kwargs):
            self.assertTrue(str(path).endswith('.preprocessor.joblib'))
            return real(path,*args,**kwargs)
        with patch('joblib.load',side_effect=guarded):
            for row in CASES[:3]:
                r=run(row['request'])
                self.assertEqual(r['portable_model_sha256'],op.PORTABLE_DIGESTS[row['request']['variant']]['model'])
        op.load_bundle.cache_clear()
    def test_new_input_calls_original(self):
        q=copy.deepcopy(CASES[0]['request']);q['age']=51
        r=run(q)
        self.assertAlmostEqual(r['minutes_raw'],op.predict(q)['minutes_raw'],delta=1e-9)
    def test_api_schema(self):
        c=TestClient(create_app());self.assertEqual(c.get('/api/predictor').status_code,200)
        r=c.post('/api/ask',json={'mode':'live','args':CASES[0]['request']}).json()
        self.assertEqual(r['fact']['value'],'692.26')
        self.assertEqual(c.post('/api/ask',json={'mode':'live','args':{},'case':'B03-01'}).status_code,422)
    def test_no_live_patient(self):
        q=copy.deepcopy(CASES[0]['request']);q['artificial_case']=False
        with patch.object(op,'predict') as m:
            self.assertEqual(Agent().run('live',args=q)['status'],'abstain');m.assert_not_called()
    def test_no_future_fields(self):
        q=copy.deepcopy(CASES[0]['request']);q['alta']='2034'
        self.assertEqual(Agent().run('live',args=q)['status'],'abstain')
    def test_llm_cannot_change_prediction_or_drop_horizon(self):
        class M:
            def choose(self,*a):return '{"sources":["S03"]}'
        r=Agent(M()).run('live',args=CASES[0]['request'])
        self.assertEqual(r['fact']['value'],'692.26')
        self.assertEqual(r['decision'],'respaldo_determinista_salida_llm_rechazada')
        self.assertEqual(r['sources'][0]['id'],'S01')
    def test_missing_model_no_replay(self):
        with patch.object(op,'load_bundle',side_effect=op.ContractError('Artefacto original no disponible')):
            r=Agent().run('live',args=CASES[0]['request'])
            self.assertEqual(r['status'],'abstain');self.assertNotIn('fact',r)
if __name__=='__main__':unittest.main()
