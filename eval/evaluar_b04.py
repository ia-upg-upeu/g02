"""Descriptive evaluation on an authored synthetic bank. No independent human adjudication."""
import sys,json,time,hashlib
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'app'))
from siage.core import Knowledge,Agent,Invalid,sha
from siage.semantic import SemanticKnowledge
class LexicalK3(Knowledge):
    def retrieve(self,q,k=3):return super().retrieve(q,k=k)

def run_bank(knowledge, model=None, *, bank_path=None):
    bank_path=Path(bank_path or ROOT/'eval'/'b04.json')
    bank=json.loads(bank_path.read_text(encoding='utf-8'))
    agent=Agent(model,knowledge=knowledge,strict_scope=True)
    rows=[]
    for x in bank:
        q=x['question'];expected=x['expected'];start=time.perf_counter()
        try:h=knowledge.retrieve(q);retrieved=[v['id'] for v in h]
        except Invalid:retrieved=[]
        res=agent.run('documental',question=q)
        ids=[v["id"] for v in res["sources"]]
        rows.append({"id":x["id"],"expected":expected,"retrieved":retrieved,"selected":ids,"status":res["status"],"llm_used":res["llm_used"],"decision":res["decision"],"elapsed_ms_two_calls":round((time.perf_counter()-start)*1000,3),"retrieval_hit":expected in retrieved if expected else not retrieved,"output_ok":expected in ids if expected else res["status"]=="abstain"})
    pos=[r for r in rows if r["expected"]];neg=[r for r in rows if not r["expected"]]
    return {"bank_sha256":sha(bank_path),"mode":knowledge.retriever_name,"n":len(rows),"n_positive":len(pos),"n_negative":len(neg),
            "recall_at_k":sum(r['retrieval_hit'] for r in pos)/len(pos),
            "top1":sum(bool(r['retrieved']) and r['retrieved'][0]==r['expected'] for r in pos)/len(pos),
            "abstention_rate_negative":sum(r['status']=='abstain' for r in neg)/len(neg),
            "expected_source_or_abstention":sum(r['output_ok'] for r in rows)/len(rows),
            "scope":"Banco artificial B04 creado para desarrollo, referencia de una fuente por pregunta, sin evaluador independiente; no test clínico ni métrica confirmatoria.",
            "rows":rows}
def main():
    import argparse
    p=argparse.ArgumentParser();p.add_argument("--out",type=Path,default=ROOT/"evidencias"/"b04_r5.json");a=p.parse_args()
    results={"lexical":run_bank(LexicalK3()),"semantic":run_bank(SemanticKnowledge()),"config":SemanticKnowledge().details}
    a.out.parent.mkdir(exist_ok=True);a.out.write_text(json.dumps(results,ensure_ascii=False,indent=2),encoding="utf-8")
    for k,v in results.items():
        if k!="config":print(k,{x:v[x] for x in ("n","recall_at_k","top1","abstention_rate_negative","expected_source_or_abstention")})
if __name__=="__main__":main()
