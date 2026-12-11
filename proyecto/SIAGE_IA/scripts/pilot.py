"""Technical pilot only. Artificial generic arithmetic examples, no hospital data."""
import argparse, json, time, threading, traceback, gc, hashlib, importlib.metadata, platform
from pathlib import Path
import psutil
from pilot_logic import batch_size_at, validate_prefix

def run(args,report,out):
    import torch
    from huggingface_hub import HfApi, snapshot_download
    from transformers import AutoTokenizer, AutoModelForCausalLM, BitsAndBytesConfig
    from peft import LoraConfig, get_peft_model, prepare_model_for_kbit_training, PeftModel
    torch.manual_seed(42);torch.set_num_threads(8)
    revision=HfApi().model_info(args.model,revision=args.revision).sha
    if not revision: raise RuntimeError('No se pudo identificar revisión del modelo')
    report['revision']=revision
    report['environment']={'python':platform.python_version(),'torch':torch.__version__,'transformers':importlib.metadata.version('transformers'),'peft':importlib.metadata.version('peft'),'accelerate':importlib.metadata.version('accelerate')}
    if args.method=='qlora': report['environment']['bitsandbytes']=importlib.metadata.version('bitsandbytes')
    t=time.perf_counter()
    snapshot=Path(snapshot_download(args.model,revision=revision,allow_patterns=['*.json','*.safetensors','*.txt','*.model','*.tiktoken','*.jinja','LICENSE*']))
    report['download_seconds']=time.perf_counter()-t
    weights=sorted(snapshot.glob('*.safetensors'))
    if not weights: raise RuntimeError('Pesos safetensors no disponibles')
    report['weights_sha256']={}
    for f in weights:
        with f.open('rb') as handle: report['weights_sha256'][f.name]=hashlib.file_digest(handle,'sha256').hexdigest()
    tok=AutoTokenizer.from_pretrained(snapshot,local_files_only=True,trust_remote_code=False)
    def base():
        kw={'device_map':{'':'cpu'},'torch_dtype':torch.float32,'trust_remote_code':False,'local_files_only':True,'use_safetensors':True}
        if args.method=='qlora': kw['quantization_config']=BitsAndBytesConfig(load_in_4bit=True,bnb_4bit_quant_type='nf4',bnb_4bit_compute_dtype=torch.float32,bnb_4bit_use_double_quant=True)
        return AutoModelForCausalLM.from_pretrained(snapshot,**kw)
    if psutil.virtual_memory().available<8*2**30: raise RuntimeError('RAM disponible insuficiente antes de carga')
    start=time.perf_counter();model=base();report['load_seconds']=time.perf_counter()-start
    if args.method=='qlora':
        if not getattr(model,'is_loaded_in_4bit',False): raise RuntimeError('NF4 no activo')
        model=prepare_model_for_kbit_training(model,use_gradient_checkpointing=False)
    model.config.use_cache=False
    model=get_peft_model(model,LoraConfig(r=8,lora_alpha=16,lora_dropout=.05,target_modules=['q_proj','v_proj'],task_type='CAUSAL_LM'))
    trainable,total=model.get_nb_trainable_parameters();report.update(trainable=trainable,total=total)
    params=[p for p in model.parameters() if p.requires_grad]
    before=[p.detach().clone() for p in params]
    opt=torch.optim.AdamW(params,lr=2e-4);model.train(); opt.zero_grad()
    times=[];losses=[];lengths=[];report.update(microbatch_seconds=times,losses=losses,sequence_tokens=lengths,optimizer_steps=0)
    for i in range(args.examples):
        if psutil.virtual_memory().available<3*2**30 or psutil.Process().memory_info().rss>24*2**30: raise RuntimeError('Límite operativo de memoria')
        prompt=[{'role':'user','content':f'Convierte {i+1} horas a minutos.'}]
        prefix=tok.apply_chat_template(prompt,tokenize=False,add_generation_prompt=True)
        full=tok.apply_chat_template(prompt+[{'role':'assistant','content':f'{(i+1)*60} minutos.'}],tokenize=False)
        x=tok(full,return_tensors='pt',add_special_tokens=False); n=validate_prefix(tok(prefix,add_special_tokens=False)['input_ids'],x['input_ids'][0].tolist())
        labels=x['input_ids'].clone();labels[:,:n]=-100
        if labels.shape[1]>256 or n>=labels.shape[1]: raise RuntimeError('Secuencia inválida')
        lengths.append(int(labels.shape[1]))
        t=time.perf_counter();loss=model(**x,labels=labels).loss
        if not torch.isfinite(loss):raise RuntimeError('Loss no finita')
        (loss/batch_size_at(i,args.examples)).backward()
        if (i+1)%8==0 or i+1==args.examples:
            if not all(p.grad is None or torch.isfinite(p.grad).all().item() for p in params): raise RuntimeError('Gradiente no finito')
            opt.step();opt.zero_grad(set_to_none=True);report['optimizer_steps']+=1
            if not all(torch.isfinite(p).all().item() for p in params): raise RuntimeError('Adaptador no finito')
        times.append(time.perf_counter()-t);losses.append(float(loss.detach()))
        print(f'Microbatch {i+1}: {times[-1]:.2f}s loss={losses[-1]:.5f}',flush=True)
    changed=any(not torch.equal(a,b.detach()) for a,b in zip(before,params))
    if not changed:raise RuntimeError('No se actualizaron adaptadores')
    report.update(losses=losses,microbatch_seconds=times,adapter_changed=changed,same_length_480_seconds=sum(times)/len(times)*480, projection_warning='Solo extrapolación de ejemplos artificiales cortos; no estima el entrenamiento definitivo de 256 tokens.')
    model.eval();test=tok('Prueba técnica',return_tensors='pt')
    with torch.no_grad(): ref=model(**test).logits.detach().cpu()
    model.save_pretrained(out/'adapter');tok.save_pretrained(out/'adapter')
    del opt,params,before,model,loss;gc.collect()
    if psutil.virtual_memory().available<8*2**30: raise RuntimeError('RAM disponible insuficiente antes de recarga')
    restored_base=base()
    if args.method=='qlora': restored_base=prepare_model_for_kbit_training(restored_base,use_gradient_checkpointing=False)
    restored_base.config.use_cache=False
    model=PeftModel.from_pretrained(restored_base,out/'adapter').eval()
    with torch.no_grad(): restored=model(**test).logits.detach().cpu()
    report['reload_max_abs_diff']=float((ref-restored).abs().max())
    if not torch.allclose(ref,restored,rtol=1e-3,atol=1e-3):raise RuntimeError('Recarga difiere')
    report['status']='passed'

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--method',choices=['qlora','lora'],required=True);p.add_argument('--model',default='Qwen/Qwen2.5-1.5B-Instruct');p.add_argument('--examples',type=int,default=8);p.add_argument('--revision',default='main');args=p.parse_args()
    if not 1<=args.examples<=20:p.error('1 a 20 ejemplos')
    out=Path('outputs')/(args.method+'_'+str(time.time_ns()));out.mkdir(parents=True)
    report={'method':args.method,'model':args.model,'examples':args.examples,'status':'failed','synthetic_technical_test':True};stop=threading.Event();peak=[0]
    def monitor():
        while not stop.is_set():
            peak[0]=max(peak[0],psutil.Process().memory_info().rss);stop.wait(.2)
    th=threading.Thread(target=monitor,daemon=True);th.start();t=time.perf_counter()
    try:run(args,report,out)
    except Exception:report['error']=traceback.format_exc();print(report['error'])
    finally:
        stop.set();th.join();report.update(peak_rss_gib=peak[0]/2**30,total_seconds=time.perf_counter()-t);(out/'report.json').write_text(json.dumps(report,indent=2));print(json.dumps(report,indent=2))
    raise SystemExit(0 if report['status']=='passed' else 1)
