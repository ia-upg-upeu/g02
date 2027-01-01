"""Public contracts: real FAISS index, injected test vectors (not pretrained metrics)."""
import sys,unittest, numpy as np
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'app'));sys.path.insert(1,str(ROOT))
from src.project.rag import DenseRetriever,chunk
from siage.semantic import SemanticKnowledge
from siage.core import Agent
from app import create_app
from fastapi.testclient import TestClient
class Encoder:
    def encode(self,texts):
        a=[]
        for t in texts:
            n=t.lower()
            if "mariposas" in n:a.append([0,0,0,1])
            elif "t+60" in n or "sesenta minutos" in n:a.append([0,1,0,0])
            elif "t0" in n:a.append([1,0,0,0])
            else:a.append([0,0,1,0])
        return np.asarray(a,dtype=np.float32)
class R5(unittest.TestCase):
    def setUp(self):self.k=SemanticKnowledge(encoder=Encoder());self.agent=Agent(knowledge=self.k,strict_scope=True)
    def test_index(self):
        self.assertEqual(self.k.dense.index.ntotal,8);self.assertEqual(self.k.dense.dimension,4)
    def test_semantic_ranking(self):
        self.assertEqual(self.k.retrieve("episodio tras sesenta minutos")[0]["id"],"S02")
    def test_no_hit(self):
        self.assertEqual(self.agent.run("documental",question="mariposas")[ "status"],"abstain")
    def test_metadata(self):
        r=self.agent.run("documental",question="horizonte T+60");self.assertEqual(r["sources"][0]["section"],"Tiempo restante T+60")
    def test_privacy_before_embedding(self):
        self.assertEqual(self.agent.run("documental",question="DNI de paciente")["status"],"abstain")
    def test_faiss_api(self):
        c=TestClient(create_app(self.agent));r=c.get("/api/status").json();self.assertIn("FAISS",r["retriever"]);self.assertEqual(r["retrieval_config"]["revision"],"TEST_DOUBLE")
        self.assertEqual(c.post("/api/ask",json={"mode":"documental","question":"T+60"}).json()["sources"][0]["id"],"S02")
    def test_scope_block(self):
        for code in ("07","S3"):
            self.assertEqual(self.agent.run("live",args={"topic":code})["status"],"abstain")
        c=TestClient(create_app(self.agent));self.assertNotIn("07",c.get("/api/predictor").json()["topics"]);self.assertNotIn("S3",c.get("/api/predictor").json()["topics"])
    def test_chunk_bounds(self):
        s=list(chunk("palabra "*100,100,15));self.assertTrue(len(s)>1);self.assertTrue(all(len(x)<=100 for x in s))
    def test_model_cannot_cite_unretrieved(self):
        class M:
            def choose(self,*a):return '{"sources":["S99"]}'
        r=Agent(M(),knowledge=self.k).run("documental",question="T+60");self.assertEqual(r["sources"][0]["id"],"S02");self.assertEqual(r["decision"],"respaldo_determinista_salida_llm_rechazada")
    def test_invalid_embedding(self):
        class Bad:
            def encode(self,texts):return np.zeros((len(texts),4),dtype=np.float32)
        with self.assertRaises(ValueError):DenseRetriever([{"id":"A","text":"a"}],Bad())
if __name__=="__main__":unittest.main()
