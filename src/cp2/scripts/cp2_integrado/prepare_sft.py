"""Prepare candidate SFT messages without executing training. References never from B01/B03.
Default dry run is read-only. Export requires explicit project approval for exact frozen train hash.
"""
from pathlib import Path
import argparse,json,hashlib,collections,os
from score_b01 import readjl,sha
ROOT=Path(__file__).resolve().parents[2];DOC=ROOT/'docs/CP2/realineado_v1'
SYSTEM='Eres un asistente de análisis hospitalario. Usa solo el contexto analítico proporcionado. Responde en español, con unidad, periodo y población cuando corresponda. No inventes cifras ni identificadores. Si falta evidencia, abstente. No emitas decisiones clínicas.'
def messages(r):return [{'role':'system','content':SYSTEM},{'role':'user','content':'Contexto analítico:\n'+r['context']+'\n\nConsulta: '+r['instruction']},{'role':'assistant','content':r['expected_answer']}]
def main():
 p=argparse.ArgumentParser();p.add_argument('--export',action='store_true');p.add_argument('--approval',type=Path);a=p.parse_args()
 train=readjl(DOC/'dataset/train_candidate.jsonl');val=readjl(DOC/'dataset/validation_development.jsonl');digest=sha(DOC/'dataset/train_candidate.jsonl');vdigest=sha(DOC/'dataset/validation_development.jsonl')
 assert len(train)==282 and len(val)==52 and not ({r['id'] for r in train}&{r['id'] for r in val})
 for r in train+val: assert all(m['content'].strip() for m in messages(r)) and len(messages(r))==3
 print(json.dumps({'candidate_train':len(train),'validation':len(val),'train_sha256':digest,'validation_sha256':vdigest,'status':'candidate_only_no_training'},indent=2))
 if not a.export:return
 if not a.approval or not a.approval.is_file():raise SystemExit('Exportación bloqueada: falta conformidad expresa del conjunto exacto')
 approval=json.loads(a.approval.read_text(encoding='utf-8'))
 if approval.get('decision')!='approve_candidate_sft_export' or approval.get('train_sha256')!=digest or approval.get('validation_sha256')!=vdigest or not approval.get('authorized_by') or not approval.get('approval_date') or approval.get('source_use_authorized') is not True:raise SystemExit('Conformidad inválida o incompleta')
 out=ROOT/'private/cp3_sft';out.mkdir(parents=True,exist_ok=False)
 for name,rows in [('train.jsonl',train),('validation.jsonl',val)]:
  with (out/name).open('w',encoding='utf-8',newline='\n') as f:
   for r in rows:f.write(json.dumps({'id':r['id'],'group_id':r['group_id'],'messages':messages(r)},ensure_ascii=False)+'\n')
 (out/'approval.json').write_text(json.dumps(approval,ensure_ascii=False,indent=2),encoding='utf-8');(out/'.gitignore').write_text('*\n!.gitignore\n',encoding='utf-8');print('SFT exportado, NO se inició entrenamiento.')
if __name__=='__main__':main()
