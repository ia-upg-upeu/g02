"""Local R6 startup; must remain loopback, not hospital deployment."""
from pathlib import Path
import argparse,sys
from app import create_app
from siage.r6 import AgentR6,HybridKnowledge
from siage.bridge import WorkerModel
from siage.config import settings
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--port',type=int);p.add_argument('--root');p.add_argument('--base');p.add_argument('--embedding-dir');a=p.parse_args()
    cfg=settings()
    port=a.port if a.port is not None else (int(cfg['SIAGE_PORT']) if (Path(__file__).resolve().parents[1]/'.env').is_file() or 'SIAGE_PORT' in __import__('os').environ else 8768)
    if not 1024<=port<=65535:p.error('Puerto inválido')
    root=a.root or (cfg['SIAGE_CP3_ROOT'] if cfg['SIAGE_MODE']=='qlora' else None)
    if cfg['SIAGE_MODE']=='qlora' and not root:p.error('Modo QLoRA requiere raíz local CP3')
    k=HybridKnowledge(path=a.embedding_dir or cfg['SIAGE_EMBEDDING_DIR'] or None)
    w=WorkerModel(root,a.base or cfg['SIAGE_BASE_MODEL'] or None,request_timeout=120) if root else None
    try:
        import uvicorn
        uvicorn.run(create_app(AgentR6(w,k)),host='127.0.0.1',port=port,access_log=False,log_level='warning',limit_concurrency=16)
    finally:
        if w:w.close()
