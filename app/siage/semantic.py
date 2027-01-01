"""Application adapter; verified immutable corpus and local semantic index."""
import os,sys
from pathlib import Path
from .core import Knowledge, Invalid, check_question, sha, DATA
ROOT=Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:sys.path.insert(0,str(ROOT))
from src.project.rag import DenseRetriever,SentenceEncoder,K,THRESHOLD,MODEL_ID

class SemanticKnowledge(Knowledge):
    def __init__(self,folder=DATA,encoder=None,path=None):
        super().__init__(folder)
        self.encoder=encoder if encoder is not None else SentenceEncoder(path or os.environ.get("SIAGE_EMBEDDING_DIR") or ROOT/"private"/"embedding_snapshot")
        import json
        mpath=ROOT/"data"/"corpus_metadata.json"
        if sha(mpath)!="af58258e09510137bf32a5ec6bfd5665ec7ccb1cd6dc72d7bb8b5111bf5fa69c":raise Invalid("Metadatos no íntegros.")
        meta=json.loads(mpath.read_text(encoding="utf-8"))
        if set(meta)!=set(self.docs):raise Invalid("Metadatos incompletos.")
        self.dense=DenseRetriever([{"id":i,"text":t,**meta[i]} for i,t in self.docs.items()],self.encoder)
        self.retriever_name="FAISS IndexFlatIP + embeddings multilingües"
        self.details={"backend":"FAISS IndexFlatIP","k":K,"threshold":THRESHOLD,"dimension":self.dense.dimension,"model":MODEL_ID,"revision":getattr(self.encoder,"manifest",{}).get("revision","TEST_DOUBLE"),"corpus_sha256":self.corpus_sha}
    def retrieve(self,q,k=K):
        q=check_question(q)
        try:return self.dense.search(q,k)
        except Exception as e:raise Invalid("Recuperación semántica no disponible.") from e
