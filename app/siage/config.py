"""Configuración local y explícita para CP4. No contiene secretos."""
from pathlib import Path
import os

ROOT=Path(__file__).resolve().parents[2]
KEYS=('SIAGE_MODE','SIAGE_CP3_ROOT','SIAGE_BASE_MODEL','SIAGE_PORT','SIAGE_RETRIEVER','SIAGE_EMBEDDING_DIR')
def settings(path=None, environ=None):
    path=Path(path) if path is not None else ROOT/'.env'
    environ=os.environ if environ is None else environ
    values={'SIAGE_MODE':'determinista','SIAGE_CP3_ROOT':'','SIAGE_BASE_MODEL':'','SIAGE_PORT':'8765','SIAGE_RETRIEVER':'semantic','SIAGE_EMBEDDING_DIR':''}
    if path.is_file():
        for line in path.read_text(encoding='utf-8-sig').splitlines():
            line=line.strip()
            if not line or line.startswith('#'):continue
            key,sep,value=line.partition('=')
            if sep and key.strip() in KEYS:
                value=value.strip()
                if len(value)>=2 and value[0]==value[-1] and value[0] in ('"',"'"):value=value[1:-1]
                values[key.strip()]=value
    for key in KEYS:
        if key in environ:values[key]=environ[key]
    if values['SIAGE_MODE'] not in ('determinista','qlora'):raise ValueError('SIAGE_MODE debe ser determinista o qlora.')
    if values['SIAGE_RETRIEVER'] not in ('semantic','lexical'):raise ValueError('SIAGE_RETRIEVER inválido.')
    port=int(values['SIAGE_PORT'])
    if not 1024<=port<=65535:raise ValueError('SIAGE_PORT fuera de 1024–65535.')
    values['SIAGE_PORT']=port
    return values
