"""Proceso de inferencia local con el Python original CP3; protocolo privado JSONL."""
import argparse, contextlib, json, sys
from siage.local_model import LocalQwen
from siage.core import Invalid
def send(obj):
    print(json.dumps(obj,ensure_ascii=True),flush=True)
def main():
    p=argparse.ArgumentParser();p.add_argument('--root',required=True);p.add_argument('--base');a=p.parse_args()
    try:
        with contextlib.redirect_stdout(sys.stderr):model=LocalQwen(a.root,a.base)
        send({'status':'ready'})
    except Exception as e:
        send({'status':'error','detail':str(e)});return 2
    for line in sys.stdin:
        try:
            if len(line)>18000:raise Invalid('Mensaje demasiado largo.')
            req=json.loads(line)
            if set(req)!={'question','hits'} or not isinstance(req['question'],str) or len(req['question'])>1500 or not isinstance(req['hits'],list) or not 1<=len(req['hits'])<=4:raise Invalid('Petición inválida.')
            with contextlib.redirect_stdout(sys.stderr):answer=model.choose(req['question'],req['hits'])
            send({'status':'ok','answer':answer})
        except Exception as e:send({'status':'error','detail':type(e).__name__})
    return 0
if __name__=='__main__':sys.exit(main())
