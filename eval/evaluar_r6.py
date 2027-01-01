"""B04 and authored B05, both descriptive and without external adjudicator."""
import sys,json,time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'app'));sys.path.insert(0,str(ROOT))
from siage.r6 import AgentR6,HybridKnowledge
from siage.semantic import SemanticKnowledge
from eval.evaluar_b04 import LexicalK3
from siage.core import Agent,Invalid,sha
def measure(kn,bank,enhanced=False):
    agent=AgentR6(knowledge=kn) if enhanced else Agent(knowledge=kn,strict_scope=True)
    rows=[]
    for row in json.loads(bank.read_text(encoding='utf-8')):
        start=time.perf_counter()
        try:h=kn.retrieve(row['question'])
        except Invalid:h=[]
        r=agent.run('documental',question=row['question']);ids=[v['id'] for v in h];actual=[v['id'] for v in r['sources']];e=row['expected']
        rows.append({'id':row['id'],'expected':e,'retrieved':ids,'selected':actual,'status':r['status'],'hit':e in ids if e else not ids,'correct': e in actual if e else r['status']=='abstain','ms_two_calls':round((time.perf_counter()-start)*1000,2)})
    pos=[x for x in rows if x['expected']];neg=[x for x in rows if not x['expected']]
    return {'n':len(rows),'positives':len(pos),'negatives':len(neg),'hit_top3':sum(x['hit'] for x in pos),'top1':sum(bool(x['retrieved']) and x['retrieved'][0]==x['expected'] for x in pos),'abstentions':sum(x['status']=='abstain' for x in neg),'correct':sum(x['correct'] for x in rows),'rows':rows}
def main():
    dense=SemanticKnowledge();hybrid=HybridKnowledge(encoder=dense.encoder)
    out={}
    for name in ('b04','b05'):
        path=ROOT/'eval'/f'{name}.json';out[name]={'sha256':sha(path),'scope':'Synthetic development; no independent evaluation','lexical':measure(LexicalK3(),path),'semantic':measure(dense,path),'hybrid':measure(hybrid,path,True)}
    (ROOT/'evidencias'/'rag_R6.json').write_text(json.dumps(out,ensure_ascii=False,indent=2),encoding='utf-8')
    for n,v in out.items():
        print(n,{k:{a:b for a,b in x.items() if a!='rows'} for k,x in v.items() if isinstance(x,dict)})
if __name__=='__main__':main()
