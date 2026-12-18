"""R5: offline candidate audit and explicitly authorized CPU training."""
import argparse, hashlib, importlib.metadata, json, random, sys, time, statistics, os
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"cp3"))
from engine import sha, dump, groups, encode, train_group, validate, save_checkpoint, load_checkpoint
from smoke_resume import MODEL, REV, SHA, VERSIONS, ROOT
sys.path.insert(0,str(ROOT/'scripts/cp2_integrado'))
from prepare_sft import messages
DOC=ROOT/'docs/CP2/realineado_v1/dataset'
HASHES={'train':'cd7dac11a645cf980e9378665f3e298c5e5b5319139cf04ef59d7df0c9b5e17a','validation':'a7470f15f1448f8e4e7617798c664b495df3134474f689753ca4a81365277925'}
ENGINE='0bd386720e63121b9bb5fa5b428eb80cab0a60ada952c72ca14a387b724bb7b1'

def require(ok,msg):
    if not ok: raise RuntimeError(msg)

def read_candidate(doc=DOC):
    result={}
    for key,name,n in [('train','train_candidate.jsonl',282),('validation','validation_development.jsonl',52)]:
        p=doc/name; raw=p.read_bytes()
        require(hashlib.sha256(raw).hexdigest()==HASHES[key],f'Hash mismatch: {key}')
        rows=[json.loads(s) for s in raw.decode('utf-8').splitlines() if s.strip()]
        require(len(rows)==n and len({r['id'] for r in rows})==n,f'Invalid count: {key}')
        require(all(all(m['content'].strip() for m in messages(r)) for r in rows),'Empty message')
        result[key]=rows
    require(not ({r['id'] for r in result['train']} & {r['id'] for r in result['validation']}),'ID overlap')
    return result

def authorization(path):
    require(path is not None and path.is_file(),'Training blocked: explicit authorization required')
    raw=path.read_bytes(); a=json.loads(raw)
    require(a.get('decision')=='approve_research_r6' and a.get('dataset_sha256')==HASHES and a.get('source_use_authorized') is True and a.get('scientific_controls_closed') is False and a.get('b02_reserved_frozen') is True and a.get('b02_independent') is False and a.get('written_permission_pending') is True and bool(a.get('authorized_by','').strip()) and bool(a.get('approval_date','').strip()) and bool(a.get('evidence_reference','').strip()),'Training authorization incomplete')
    from common import verify_bank
    verify_bank()
    return hashlib.sha256(raw).hexdigest()

def audit_rows(tok,data):
    encoded={}; summary={}
    for k,rows in data.items():
        encoded[k]=[]
        for r in rows:
            try: encoded[k].append(encode(tok,messages(r),512))
            except ValueError as e: raise RuntimeError(f'{k} {r["id"]}: {e}') from e
        lens=[len(r['ids']) for r in encoded[k]]; targets=[len(r['ids'])-r['prefix'] for r in encoded[k]]
        summary[k]={'n':len(lens),'min':min(lens),'median':statistics.median(lens),'max':max(lens),'over_256':sum(x>256 for x in lens),'min_target_tokens':min(targets)}
    return encoded,summary

def guard():
    import psutil
    require(psutil.virtual_memory().available>=3*2**30 and psutil.Process().memory_info().rss<=24*2**30,'Cooperative RAM threshold exceeded')

def plan(n=282):
    return [(epoch,lo,hi) for epoch in range(3) for lo,hi in groups(n,8)]

def main():
    p=argparse.ArgumentParser();p.add_argument('--train',action='store_true');p.add_argument('--approval',type=Path);p.add_argument('--run');p.add_argument('--resume',action='store_true');a=p.parse_args()
    if a.resume and not a.train:p.error('--resume requires --train')
    approval_hash=authorization(a.approval) if a.train else None
    require(sha(Path(__file__).resolve().parent.parent / 'cp3' / 'engine.py')==ENGINE,'R4 engine differs')
    data=read_candidate()
    require(sys.version_info[:3]==(3,11,9),'Python 3.11.9 required')
    versions={k:importlib.metadata.version(k) for k in VERSIONS};require(versions==VERSIONS,'Environment differs from R4')
    from huggingface_hub import snapshot_download
    from transformers import AutoTokenizer
    snap=Path(snapshot_download(MODEL,revision=REV,local_files_only=True));require(sha(snap/'model.safetensors')==SHA,'Base weights mismatch')
    tok=AutoTokenizer.from_pretrained(snap,local_files_only=True,trust_remote_code=False)
    rows,stats=audit_rows(tok,data)
    cfg={'model':MODEL,'revision':REV,'weights_sha256':SHA,'versions':versions,'dataset_sha256':HASHES,'encoded_sha256':hashlib.sha256(json.dumps(rows,sort_keys=True).encode()).hexdigest(),'engine_sha256':ENGINE,'runner_sha256':sha(__file__),'seed':42,'threads':8,'rank':8,'alpha':16,'dropout':.05,'lr':.0002,'accumulation':8,'max_length':512,'epochs':3,'approval_sha256':approval_hash}
    report={'status':'passed','mode':'audit_only','full_training_enabled':False,'config':cfg,'tokenization':stats,'planned_steps':len(plan()),'limitations':'Candidate audit; no training, no clinical validation.'}
    if not a.train:
        out=ROOT/'outputs/CP3_R6_AUDIT';out.mkdir(parents=True,exist_ok=True);dump(out/'report.json',report);print(json.dumps(report,indent=2));return
    require(a.run and a.run.isascii() and a.run.replace('_','').replace('-','').isalnum(),'Safe --run required')
    import torch, psutil
    from transformers import AutoModelForCausalLM,BitsAndBytesConfig
    from peft import LoraConfig,get_peft_model,prepare_model_for_kbit_training
    out=ROOT/'outputs/CP3_R6_TRAIN'/a.run
    if a.resume: require(out.is_dir(),'Missing run')
    else: out.mkdir(parents=True,exist_ok=False)
    # Atomic exclusive lock; stale lock requires manual inspection after a crash.
    lock=out/'RUN.lock';fd=os.open(lock,os.O_CREAT|os.O_EXCL|os.O_WRONLY);os.close(fd)
    try:
        require(psutil.virtual_memory().available>=12*2**30,'Need 12 GiB available before model load')
        torch.manual_seed(42);random.seed(42);torch.set_num_threads(8)
        model=AutoModelForCausalLM.from_pretrained(snap,device_map={'':'cpu'},torch_dtype=torch.float32,trust_remote_code=False,local_files_only=True,use_safetensors=True,quantization_config=BitsAndBytesConfig(load_in_4bit=True,bnb_4bit_quant_type='nf4',bnb_4bit_compute_dtype=torch.float32,bnb_4bit_use_double_quant=True))
        require(getattr(model,'is_loaded_in_4bit',False),'NF4 inactive')
        model=prepare_model_for_kbit_training(model,use_gradient_checkpointing=False);model.config.use_cache=False
        model=get_peft_model(model,LoraConfig(r=8,lora_alpha=16,lora_dropout=.05,target_modules=['q_proj','v_proj'],task_type='CAUSAL_LM'))
        params=[p for p in model.parameters() if p.requires_grad];require(sum(p.numel() for p in params)==1089536,'Unexpected trainable count');opt=torch.optim.AdamW(params,lr=.0002)
        history=[]; evaluations=[]; completed=0; schedule=plan()
        if a.resume:
            checkpoints=sorted(out.glob('checkpoint_[0-9][0-9][0-9]'));require(bool(checkpoints),'No checkpoint')
            meta=load_checkpoint(checkpoints[-1],model,opt,cfg);completed=meta['completed_groups'];history=meta['history'];evaluations=meta['evaluations']
            require(1<=completed<=len(schedule) and len(history)==completed and checkpoints[-1].name==f'checkpoint_{completed:03d}' and len(evaluations)==completed//36,'Invalid resume position')
        orders=[random.Random(42+e).sample(range(282),282) for e in range(3)]
        for idx in range(completed,len(schedule)):
            epoch,lo,hi=schedule[idx];t=time.perf_counter();result=train_group(model,opt,params,[rows['train'][i] for i in orders[epoch][lo:hi]],guard);result.update(step=idx+1,epoch=epoch+1,seconds=time.perf_counter()-t,rss_gib=psutil.Process().memory_info().rss/2**30);history.append(result)
            if hi==282:
                v=validate(model,rows['validation'],guard);v.update(epoch=epoch+1,step=idx+1);evaluations.append(v)
            save_checkpoint(out/f'checkpoint_{idx+1:03d}',model,opt,{'config':cfg,'completed_groups':idx+1,'history':history,'evaluations':evaluations});print(json.dumps({'step':idx+1,'epoch':epoch+1,'loss':result['mean_example_loss']}),flush=True)
        best=min(evaluations,key=lambda v:v['mean_example_loss']);load_checkpoint(out/f'checkpoint_{best["step"]:03d}',model,opt,cfg)
        export=out/'adapter_best';require(not export.exists(),'Adapter already exists; inspect before retry')
        tmp=out/'adapter_pending';require(not tmp.exists(),'Pending adapter exists; inspect before retry');model.save_pretrained(tmp,safe_serialization=True);tok.save_pretrained(tmp);os.rename(tmp,export)
        dump(out/'report.json',{'status':'passed','config':cfg,'tokenization':stats,'history':history,'validation':evaluations,'best':best,'adapter_manifest':{str(f.relative_to(export)):sha(f) for f in export.rglob('*') if f.is_file()},'limitations':'Research only; verbal permission reported by investigators, written confirmation pending; B02 assisted, not independent; no clinical validation. RSS snapshots not peak.'})
    finally:lock.unlink(missing_ok=True)
if __name__=='__main__':main()
