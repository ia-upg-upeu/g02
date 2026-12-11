"""Fixed B03 integration-explanation baseline; no reference answers loaded, no network."""
import hashlib,json,time,platform,importlib.metadata,os,argparse,statistics
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
MODEL='Qwen/Qwen2.5-1.5B-Instruct'
REV='989aa7980e4cf806f80c7fef2b1adb7bc71aa306'
WEIGHT='dd924a11b4c220f385b51ffa522daea7c9f3d850e31b162bb5661df483c6d3ee'
QUERY='b171cd34f72c043c6883b6ff60f2470ae3d8af3be8a33dfa4bcd6cf132f1a54a'
REF='2de2f9257d64b431e77bd8f160d9333515f38c0f108529ab597fc638fa36470b'
SYSTEM='Eres un asistente de análisis hospitalario. Usa solo el contexto analítico proporcionado. Responde en español, con unidad, periodo y población cuando corresponda. No inventes cifras ni identificadores. Si falta evidencia, abstente. No emitas decisiones clínicas.'
def sha(b): return hashlib.sha256(b).hexdigest()
def read_queries(path):
    b=path.read_bytes()
    if sha(b)!=QUERY: raise ValueError('SHA de consultas incorrecto')
    rows=[json.loads(x) for x in b.splitlines()]
    if len(rows)!=24 or len({r['id'] for r in rows})!=24: raise ValueError('Banco invalido')
    return rows
def messages(row):
    return [{'role':'system','content':SYSTEM},{'role':'user','content':'Contexto analítico:\n'+row['context']+'\n\nConsulta: '+row['instruction']}]
def atomic(path,obj):
    tmp=path.with_suffix('.tmp');tmp.write_bytes((json.dumps(obj,ensure_ascii=False,indent=2)+'\n').encode('utf-8'));os.replace(tmp,path)
def existing(out,rows):
    records=[]
    for row in rows:
        path=out/'records'/(row['id']+'.json')
        if path.exists():
            r=json.loads(path.read_bytes())
            if r['id']!=row['id'] or r['input_sha256']!=sha(json.dumps(messages(row),ensure_ascii=False,sort_keys=True).encode()): raise ValueError('Registro previo incompatible')
            records.append(r)
    return records
def main():
    p=argparse.ArgumentParser();p.add_argument('--verify-only',action='store_true');a=p.parse_args()
    rows=read_queries(ROOT/'docs/CP2/realineado_v1/b03/consultas.jsonl')
    if a.verify_only: print('B03: 24 consultas, SHA correcto; sin inferencia');return
    import torch,psutil
    from huggingface_hub import snapshot_download
    from transformers import AutoTokenizer,AutoModelForCausalLM,BitsAndBytesConfig,GenerationConfig
    torch.manual_seed(42);torch.set_num_threads(8)
    snap=Path(snapshot_download(MODEL,revision=REV,local_files_only=True))
    with (snap/'model.safetensors').open('rb') as f:
        if hashlib.file_digest(f,'sha256').hexdigest()!=WEIGHT: raise RuntimeError('SHA de pesos incorrecto')
    config={'configuration':'E01_B03_controlled','model':MODEL,'revision':REV,'weight_sha256':WEIGHT,'query_sha256':QUERY,'reserved_reference_sha256':REF,'system_prompt':SYSTEM,'seed':42,'threads':8,'max_new_tokens':160,'do_sample':False,'quantization':'NF4 double quant FP32 compute','python':platform.python_version(),'versions':{n:importlib.metadata.version(n) for n in ('torch','transformers','bitsandbytes','accelerate')},'runner_sha256':sha(Path(__file__).read_bytes()),'scope':'fixed synthetic predictor-output explanation benchmark; exploratory; distinct from B01; no hospital validation or independent custody certified'}
    out=ROOT/'outputs/e01_b03_integrado_v1';(out/'records').mkdir(parents=True,exist_ok=True)
    lock=out/'config.json'
    if lock.exists() and json.loads(lock.read_bytes())!=config: raise RuntimeError('Configuracion distinta; conservar salida anterior y no mezclar ejecuciones')
    atomic(lock,config)
    done=existing(out,rows);ids={r['id'] for r in done}
    print(f'B03: {len(done)}/24 recuperadas. Resultados: {out}',flush=True)
    if len(done)<24:
        if psutil.virtual_memory().available<8*2**30: raise RuntimeError('RAM disponible insuficiente')
        tok=AutoTokenizer.from_pretrained(snap,local_files_only=True,trust_remote_code=False)
        quant=BitsAndBytesConfig(load_in_4bit=True,bnb_4bit_quant_type='nf4',bnb_4bit_compute_dtype=torch.float32,bnb_4bit_use_double_quant=True)
        model=AutoModelForCausalLM.from_pretrained(snap,device_map={'':'cpu'},torch_dtype=torch.float32,trust_remote_code=False,local_files_only=True,use_safetensors=True,quantization_config=quant).eval()
        if not getattr(model,'is_loaded_in_4bit',False):raise RuntimeError('NF4 no activo')
        for row in rows:
            if row['id'] in ids:continue
            if psutil.virtual_memory().available<3*2**30 or psutil.Process().memory_info().rss>24*2**30:raise RuntimeError('Umbral RAM')
            msg=messages(row); prompt=tok.apply_chat_template(msg,tokenize=False,add_generation_prompt=True);inp=tok(prompt,return_tensors='pt',add_special_tokens=False)
            t=time.perf_counter()
            with torch.inference_mode(): seq=model.generate(**inp,do_sample=False,max_new_tokens=160,pad_token_id=tok.eos_token_id)
            elapsed=time.perf_counter()-t;new=seq[0,inp['input_ids'].shape[1]:]
            rec={'id':row['id'],'capacity':row['capacity'],'group_id':row['group_id'],'prediction':tok.decode(new,skip_special_tokens=True),'input_sha256':sha(json.dumps(msg,ensure_ascii=False,sort_keys=True).encode()),'latency_seconds':elapsed,'input_tokens':int(inp['input_ids'].shape[1]),'output_tokens':len(new),'at_token_limit':len(new)>=160,'rss_after_gib':psutil.Process().memory_info().rss/2**30}
            atomic(out/'records'/(row['id']+'.json'),rec);done.append(rec);print(f'{len(done)}/24 {row["id"]}: {elapsed:.2f}s, {len(new)} tokens',flush=True)
    records=existing(out,rows); assert len(records)==24
    payload=b''.join((json.dumps(r,ensure_ascii=False)+'\n').encode('utf-8') for r in records); tmp=out/'predictions.tmp';tmp.write_bytes(payload);os.replace(tmp,out/'predictions.jsonl')
    times=[r['latency_seconds'] for r in records]
    report={**config,'status':'completed_unscored','n':len(records),'predictions_sha256':sha(payload),'mean_latency_seconds':statistics.mean(times),'median_latency_seconds':statistics.median(times),'total_inference_seconds':sum(times),'at_token_limit_count':sum(r['at_token_limit'] for r in records)}
    atomic(out/'report.json',report);print(json.dumps(report,indent=2,ensure_ascii=False));print('Resultados:',out)
if __name__=='__main__':main()
