"""Prueba local real. No se registra texto libre generado ni se altera CP3."""
import argparse,json,time,sys
from pathlib import Path
from siage.core import Agent
from siage.local_model import LocalQwen
p=argparse.ArgumentParser();p.add_argument('--root',required=True);p.add_argument('--base');p.add_argument('--out',type=Path,default=Path('evidencias/local_qlora.json'));a=p.parse_args()
data={'status':'FAIL','scope':'prueba de conexión QLoRA y selección controlada; no evaluación completa B02/B04','cases':[]}
try:
    agent=Agent(LocalQwen(a.root,a.base))
    for mode,kw in [('calculo',{'tool':'conversion','args':{'horas':3,'minutos':15}}),('documental',{'question':'¿Qué significa horizonte T+60 para episodios abiertos?'}),('predictor',{'case':'B03-01'})]:
        start=time.perf_counter();r=agent.run(mode,**kw)
        data['cases'].append({'mode':mode,'result':r,'elapsed_s':round(time.perf_counter()-start,4)})
    data['status']='PASS' if all(x['result']['status']=='ok' and x['result']['llm_used'] and x['result']['decision']=='seleccion_llm_verificada' for x in data['cases']) else 'REVIEW'
except Exception as e:
    data['error_type']=type(e).__name__;data['error']=str(e)
a.out.parent.mkdir(parents=True,exist_ok=True);a.out.write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding='utf-8')
print(a.out);print(data['status']);sys.exit(0 if data['status']=='PASS' else 2)
