"""Download only a public embedding model (once); capture actual resolved revision."""
import os, sys, shutil, json, tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.project.rag import MODEL_ID,MODEL_REVISION,read_snapshot,_digest
from huggingface_hub import snapshot_download
target=Path(os.environ.get("SIAGE_EMBEDDING_DIR") or ROOT/"private"/"embedding_snapshot").resolve()
if target.exists():
    print("Snapshot existente, comprobando integridad:",read_snapshot(target)["revision"]);sys.exit(0)
target.parent.mkdir(parents=True,exist_ok=True)
patterns=["*.json","*.safetensors","*.txt","*.model","README.md","LICENSE*"]
print("Descargando modelo público de embeddings; no se envían consultas ni datos hospitalarios.",flush=True)
snapshot=Path(snapshot_download(repo_id=MODEL_ID,revision=MODEL_REVISION,allow_patterns=patterns,ignore_patterns=["onnx/*","openvino/*","pytorch_model.bin","tf_model.h5","rust_model.ot"]))
revision=snapshot.name
with tempfile.TemporaryDirectory(dir=target.parent) as td:
    staging=Path(td)/"snapshot";shutil.copytree(snapshot,staging)
    files={p.relative_to(staging).as_posix():_digest(p) for p in sorted(staging.rglob("*")) if p.is_file()}
    (staging/"snapshot_manifest.json").write_text(json.dumps({"model_id":MODEL_ID,"revision":revision,"files":files},indent=2),encoding="utf-8")
    read_snapshot(staging);staging.rename(target)
print("PASS: snapshot de embeddings verificado:",revision)
