"""Dense cosine retrieval with FAISS. No implicit download or query logging."""
from __future__ import annotations
from pathlib import Path
import hashlib, json, re, threading, unicodedata
import numpy as np

MODEL_ID = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"
MODEL_REVISION = "e8f8c211226b894fcb81acc59f3b34ba3efd5f42"
K = 3
THRESHOLD = 0.45  # predefined engineering threshold, not statistically calibrated
MAX_CHARS = 450
OVERLAP = 50

def _digest(p):
    h=hashlib.sha256()
    with Path(p).open("rb") as f:
        for b in iter(lambda:f.read(1024*1024),b""): h.update(b)
    return h.hexdigest()

def clean(text):
    return " ".join(unicodedata.normalize("NFC",text).split())

def chunk(text, max_chars=MAX_CHARS, overlap=OVERLAP):
    """Word-aware chunks, bounded by characters; short sources remain intact."""
    if not 0 <= overlap < max_chars: raise ValueError("invalid overlap")
    text=clean(text)
    while text:
        if len(text)<=max_chars:
            yield text
            break
        end=text.rfind(" ",0,max_chars+1)
        if end<=0: end=max_chars
        yield text[:end]
        start=max(1,end-overlap)
        cut=text.find(" ",start,end)
        text=text[(cut+1 if cut>=0 else end):].lstrip()

def read_snapshot(path):
    path=Path(path)
    manifest=json.loads((path/"snapshot_manifest.json").read_text(encoding="utf-8"))
    if manifest.get("model_id")!=MODEL_ID or not re.fullmatch(r"[0-9a-f]{40}",manifest.get("revision","")):
        raise ValueError("Snapshot de embeddings no identificado.")
    reference=Path(__file__).resolve().parents[2]/"data"/"embedding_manifest.json"
    if _digest(reference)!="aac4489fe408f2521de9a0de452ec1c9d21fb87f6718ad0085386f84b35569da":raise ValueError("Manifest de referencia no íntegro.")
    approved=json.loads(reference.read_text(encoding="utf-8"))
    if manifest!=approved or manifest["revision"]!=MODEL_REVISION:raise ValueError("Snapshot distinto del registrado.")
    files=manifest["files"]
    if "model.safetensors" not in files or "config.json" not in files: raise ValueError("Snapshot incompleto.")
    for name,digest in files.items():
        p=path/name
        if not p.resolve().is_relative_to(path.resolve()) or not p.is_file() or _digest(p)!=digest: raise ValueError("Snapshot no íntegro: "+name)
    return manifest

class SentenceEncoder:
    def __init__(self,path):
        self.manifest=read_snapshot(path)
        from sentence_transformers import SentenceTransformer
        import torch
        torch.set_num_threads(min(4,torch.get_num_threads()))
        self.model=SentenceTransformer(str(path),device="cpu",local_files_only=True,trust_remote_code=False,model_kwargs={"use_safetensors":True})
        self.model.eval()
        self.lock=threading.RLock()
    def encode(self,texts):
        with self.lock:
            return self.model.encode(list(texts),convert_to_numpy=True,normalize_embeddings=True,show_progress_bar=False)

class DenseRetriever:
    """Exact cosine top-k; metadata stays separate from embeddings."""
    def __init__(self,documents,encoder,threshold=THRESHOLD,k=K):
        import faiss
        if not 0<=threshold<=1 or type(k) is not int or k<1: raise ValueError("invalid retrieval settings")
        self.encoder=encoder; self.threshold=threshold; self.k=k
        self.documents=[]
        for d in documents:
            parts=list(chunk(d["text"]))
            for i,t in enumerate(parts):
                self.documents.append({**d,"id":d["id"] if len(parts)==1 else f"{d['id']}.{i+1}","text":t})
        if not self.documents or len({d["id"] for d in self.documents})!=len(self.documents):
            raise ValueError("empty corpus or duplicate IDs")
        vec=self._vectors([d["text"] for d in self.documents])
        self.index=faiss.IndexFlatIP(vec.shape[1]); self.index.add(vec)
        self.dimension=vec.shape[1]
        self.lock=threading.RLock()
    def _vectors(self,texts):
        v=np.asarray(self.encoder.encode(texts),dtype=np.float32)
        if v.ndim!=2 or len(v)!=len(texts) or not np.isfinite(v).all(): raise ValueError("invalid embeddings")
        norms=np.linalg.norm(v,axis=1,keepdims=True)
        if np.any(norms<=0): raise ValueError("zero embedding")
        return np.ascontiguousarray(v/norms,dtype=np.float32)
    def search(self,query,k=None):
        query=clean(query)
        if not query: return []
        with self.lock:
            vector=self._vectors([query])
            if vector.shape[1]!=self.dimension: raise ValueError("embedding dimension mismatch")
            scores,ids=self.index.search(vector,min(k or self.k,len(self.documents)))
        rows=[{**self.documents[int(i)],"score":round(float(s),6)} for s,i in zip(scores[0],ids[0]) if i>=0 and float(s)>=self.threshold]
        return sorted(rows,key=lambda d:(-d["score"],d["id"]))

# Compatibility with the original course template (lexical smoke tests).
# CP4 R6 uses DenseRetriever; these helpers preserve the earlier interface.
import math
from collections import Counter

def _tokenize(text: str):
    return re.findall(r"\w+", text.lower())


class Retriever:
    """Recuperador TF-IDF simple sobre documentos {"id", "text"}."""

    def __init__(self, documents):
        self.documents = documents
        self.tf = [Counter(_tokenize(d["text"])) for d in documents]
        df = Counter(t for counts in self.tf for t in counts)
        n = len(documents)
        self.idf = {t: math.log((n + 1) / (f + 1)) + 1 for t, f in df.items()}

    def search(self, query: str, k: int = 3):
        terms = _tokenize(query)
        scores = [(sum(c[t] * self.idf.get(t, 0) for t in terms), i) for i, c in enumerate(self.tf)]
        scores.sort(reverse=True)
        return [self.documents[i] for score, i in scores[:k] if score > 0]


def build_prompt(question: str, context):
    sources = "\n".join(f"[{d['id']}] {d['text']}" for d in context)
    # El prompt al modelo puede estar en el idioma de los usuarios finales
    return ("Responda solo con base en las fuentes y cite los identificadores entre corchetes. "
            "Si la información no está en las fuentes, diga que no sabe.\n\n"
            f"Fuentes:\n{sources}\n\nPregunta: {question}")
