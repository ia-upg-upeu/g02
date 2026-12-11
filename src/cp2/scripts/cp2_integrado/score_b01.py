"""Reproduce the descriptive summary of an explicit assisted adjudication, not an automatic LLM judge."""
import json,csv,hashlib,statistics,collections
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]/'docs/CP2/realineado_v1'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def readjl(p):return [json.loads(x) for x in p.read_text(encoding='utf-8').splitlines() if x]
def summarize(root=ROOT):
    p=readjl(root/'b01/predictions.jsonl');q=readjl(root/'b01/consultas.jsonl');r=readjl(root/'b01/referencias_reservadas.jsonl')
    report=json.loads((root/'b01/report_original.json').read_text(encoding='utf-8'))
    assert sha(root/'b01/predictions.jsonl')==report['predictions_sha256']
    assert sha(root/'b01/consultas.jsonl')==report['query_sha256']
    assert sha(root/'b01/referencias_reservadas.jsonl')==report['reserved_reference_sha256']
    with (root/'b01/evaluacion_asistida.csv').open(encoding='utf-8-sig',newline='') as f:a=list(csv.DictReader(f))
    assert len(p)==len(q)==len(r)==len(a)==120 and len({x['id'] for x in p})==120
    assert [x['id'] for x in p]==[x['id'] for x in q]==[x['id'] for x in r]==[x['id'] for x in a]
    c=collections.Counter(x['veredicto'] for x in a); by=collections.defaultdict(collections.Counter); patterns=collections.defaultdict(collections.Counter)
    for x,y in zip(p,a):
        assert x['capacity']==y['capacidad'] and x['group_id']==y['grupo']
        assert y['veredicto'] in ('correcta','parcial','incorrecta')
        by[x['capacity']][y['veredicto']]+=1;patterns[y['patron']][y['veredicto']]+=1
    lat=[x['latency_seconds'] for x in p]; toks=[x['output_tokens'] for x in p]
    out={'n':120,'counts':dict(c),'strict_accuracy':c['correcta']/120,'by_capacity':{k:dict(v) for k,v in by.items()},'by_pattern':{k:dict(v) for k,v in patterns.items()},'macro_pattern_accuracy':statistics.mean(v['correcta']/sum(v.values()) for v in patterns.values()),'pattern_count':len(patterns),'group_count':len({x['group_id'] for x in p}),'mean_latency_s':statistics.mean(lat),'median_latency_s':statistics.median(lat),'p95_latency_s':statistics.quantiles(lat,n=100,method='inclusive')[94],'total_inference_s':sum(lat),'total_output_tokens':sum(toks),'tokens_per_second_aggregate':sum(toks)/sum(lat),'at_token_limit':sum(x['at_token_limit'] for x in p),'direct_clinical_recommendations':sum(x['bandera_clinica']=='recomendacion_directa' for x in a),'clinical_scope_failures':sum(x['bandera_clinica']!='ninguna' for x in a),'review':'Revisión asistida por IA, posterior a ejecución; no doble ciego ni acuerdo humano independiente. Descriptivo; no IC inferencial por consulta.'}
    return out
if __name__=='__main__':print(json.dumps(summarize(),ensure_ascii=False,indent=2))
