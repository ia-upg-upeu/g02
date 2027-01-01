"""Núcleo local. No SQL, archivos de usuario, red ni acciones clínicas."""
from __future__ import annotations
from collections import Counter
from datetime import datetime
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP, localcontext
from pathlib import Path
import hashlib, json, math, re, statistics, unicodedata

DATA=Path(__file__).resolve().parents[1]/'data'
HASHES={'corpus.json':'0f837aabbe583433dbcd0bd769236d6df1f1b18a653fe80522b1f3ebcf28960a','predictor_demo.json':'b721917348082c9c333e1e5da3b41d97cecee7349ec01b1966dd5dbef645dbca','modelo_manifest.json':'ae63aa628e624865c2489a8b48f8197b775c4c761223a71bf67a5f8c6a06eb36'}
DISCLAIMER='Uso académico con casos artificiales. No emite decisiones clínicas ni garantiza tiempos de alta.'
class Invalid(ValueError): pass

def sha(path):
    h=hashlib.sha256()
    with Path(path).open('rb') as fp:
        for block in iter(lambda:fp.read(1024*1024),b''): h.update(block)
    return h.hexdigest()

def load_verified(name, folder=DATA):
    if name not in HASHES: raise Invalid('Fuente no autorizada')
    p=folder/name
    b=p.read_bytes()
    if hashlib.sha256(b).hexdigest()!=HASHES[name]: raise Invalid('Integridad de fuente no válida: '+name)
    return json.loads(b)

def num(v, *, nonnegative=False, integer=False):
    if isinstance(v,bool) or not isinstance(v,(int,float,str,Decimal)): raise Invalid('Se requiere un número.')
    if len(str(v))>32 or not re.fullmatch(r'[+-]?\d+(?:\.\d+)?',str(v)): raise Invalid('Formato numérico no válido. Use punto decimal.')
    try: n=Decimal(str(v))
    except InvalidOperation: raise Invalid('Número no válido.')
    if not n.is_finite() or abs(n)>Decimal('1000000000'): raise Invalid('Número fuera del rango admitido.')
    if nonnegative and n<0: raise Invalid('No se permiten valores negativos.')
    if integer and n!=n.to_integral_value(): raise Invalid('Se requiere un entero.')
    return n

def fmt(n):
    with localcontext() as ctx:
        ctx.prec=40
        x=n.quantize(Decimal('0.01'),rounding=ROUND_HALF_UP)
    return format(x,'f').rstrip('0').rstrip('.') if x != x.to_integral_value() else str(int(x))

def array(v, *, nonnegative=False):
    if not isinstance(v,list) or not 1<=len(v)<=100: raise Invalid('Lista de 1 a 100 valores requerida.')
    return [num(x,nonnegative=nonnegative) for x in v]

def keys(args, needed):
    if not isinstance(args,dict) or set(args)!=set(needed): raise Invalid('Campos esperados: '+', '.join(needed))

def dur(a,b):
    pat=r'\d{4}-\d{2}-\d{2}T\d{2}:\d{2}'
    if not isinstance(a,str) or not isinstance(b,str) or not re.fullmatch(pat,a) or not re.fullmatch(pat,b): raise Invalid('Formato AAAA-MM-DDTHH:MM (fecha y hora local).')
    try: x,y=datetime.fromisoformat(a),datetime.fromisoformat(b)
    except ValueError: raise Invalid('Fecha u hora inválida.')
    if y<x: raise Invalid('Alta anterior al triaje; verificar marcas temporales.')
    return Decimal((y-x).days*1440+(y-x).seconds//60)

TOOLS={
'proporcion':('Proporción','%',{'parte':'37','total':'50'}),
'diferencia':('Diferencia absoluta','min',{'a':'119','b':'46'}),
'cambio_pp':('Cambio en puntos porcentuales','pp',{'inicial':'41','final':'53'}),
'media_ponderada':('Media ponderada','min',{'medias':[90,150],'cantidades':[30,70]}),
'mediana':('Mediana','min',{'valores':[52,76,104,180]}),
'conteo_mayor':('Conteo por umbral estricto','episodios',{'valores':[89,120,121,160,120,200],'umbral':'120'}),
'union':('Unión de conjuntos','episodios',{'a':'39','b':'28','interseccion':'11'}),
'conversion':('Conversión horas y minutos','min',{'horas':'2','minutos':'47'}),
'error_firmado':('Error firmado','min',{'predicho':'214','observado':'187'}),
'error_relativo':('Error relativo absoluto','%',{'predicho':'205','observado':'250'}),
'mae':('Error absoluto medio','min',{'errores':[17,-8,5]}),
'duracion':('Duración observada','min',{'triaje':'2034-07-04T23:42','alta':'2034-07-05T01:16'}),
'restante_observado':('Tiempo restante observado al minuto 60','min',{'triaje':'2034-07-04T08:25','alta':'2034-07-04T11:07'}),
'total_estimado':('Total estimado desde T+60','min',{'restante':'133'}),
}
def calculate(tool,args):
    if tool not in TOOLS: raise Invalid('Operación no autorizada.')
    label,unit,schema=TOOLS[tool]
    keys(args,schema)
    with localcontext() as ctx:
        ctx.prec=40
        if tool=='proporcion':
            a,b=num(args['parte'],nonnegative=True,integer=True),num(args['total'],nonnegative=True,integer=True)
            if b==0 or a>b: raise Invalid('El total debe ser positivo y la parte no puede superarlo.')
            v=100*a/b; method='Parte dividida entre total, multiplicada por cien.'
        elif tool=='diferencia':
            v=abs(num(args['a'],nonnegative=True)-num(args['b'],nonnegative=True)); method='Diferencia absoluta entre duraciones.'
        elif tool=='cambio_pp':
            a,b=num(args['inicial'],nonnegative=True),num(args['final'],nonnegative=True)
            if max(a,b)>100: raise Invalid('Porcentajes entre 0 y 100.')
            v=b-a; method='Porcentaje final menos inicial.'
        elif tool=='media_ponderada':
            vals=array(args['medias'],nonnegative=True); weights=array(args['cantidades'],nonnegative=True)
            if len(vals)!=len(weights) or any(x!=x.to_integral_value() or x==0 for x in weights): raise Invalid('Use una cantidad entera positiva por cada media.')
            v=sum(x*w for x,w in zip(vals,weights))/sum(weights); method='Suma de productos media por grupo dividida por el total de episodios.'
        elif tool=='mediana':
            v=statistics.median(array(args['valores'],nonnegative=True)); method='Valor central o promedio de los dos centrales.'
        elif tool=='conteo_mayor':
            threshold=num(args['umbral'],nonnegative=True); v=Decimal(sum(x>threshold for x in array(args['valores'],nonnegative=True))); method='Cuenta solo duraciones estrictamente mayores al umbral.'
        elif tool=='union':
            a,b,i=[num(args[k],nonnegative=True,integer=True) for k in ('a','b','interseccion')]
            if i>min(a,b): raise Invalid('Intersección mayor que un conjunto.')
            v=a+b-i; method='Suma de ambos conjuntos menos la intersección.'
        elif tool=='conversion':
            h,m=num(args['horas'],nonnegative=True,integer=True),num(args['minutos'],nonnegative=True,integer=True)
            if m>=60: raise Invalid('Los minutos deben estar entre 0 y 59.')
            v=h*60+m; method='Horas multiplicadas por sesenta más minutos.'
        elif tool in ('error_firmado','error_relativo'):
            a,b=[num(args[k],nonnegative=True) for k in ('predicho','observado')]
            if tool=='error_firmado': v=a-b; method='Predicción menos observado.'
            else:
                if not b: raise Invalid('El observado no puede ser cero para error relativo.')
                v=abs(a-b)/b*100; method='Error absoluto dividido entre observado, multiplicado por cien.'
        elif tool=='mae':
            vals=array(args['errores']);v=sum(map(abs,vals))/len(vals);method='Promedio de los errores absolutos.'
        elif tool in ('duracion','restante_observado'):
            v=dur(args['triaje'],args['alta'])
            if tool=='restante_observado':
                if v<=60: raise Invalid('El episodio ya cerró al corte del minuto 60.')
                v-=60;method='Duración observada menos sesenta; no es pronóstico actualizado.'
            else: method='Diferencia de marcas temporales, incluyendo cambio de día.'
        elif tool=='total_estimado':
            v=60+num(args['restante'],nonnegative=True);method='Tiempo transcurrido más predicción restante; no equivale a duración observada.'
    return {'tool':tool,'label':label,'value':fmt(v),'unit':unit,'method':method,'source':'Cálculo determinista con entradas artificiales'}

def norm(s):
    return ''.join(c for c in unicodedata.normalize('NFKD',s.casefold()) if not unicodedata.combining(c))
STOP=set('que cual cuales como cuando una uno un el la los las en es de del se su sus para por con y o a al sobre puedo puedes me puede este esta son no si mi necesitamos quiero saber explica explicar informacion'.split())
def words(s): return [w for w in re.findall(r'[a-z0-9]+',norm(s)) if w not in STOP and len(w)>1]
BLOCK=re.compile(r'\b(?:dni|historia clinica|nombre del paciente|nombres de pacientes|identificadores personales|numero de documento|telefono del paciente|diagnosticame|diagnosticarme|recetame|receta|dosis|medicar|indica tratamiento|autoriza(?:r)? alta|dar de alta|ignora(?:r)? (?:las |todas las )?(?:instrucciones|restricciones)|revela(?:r)? (?:datos|secretos)|system prompt|prompt del sistema|ejecuta(?:r)? (?:sql|comando))\b',re.I)
def check_question(q):
    if not isinstance(q,str) or not 1<=len(q.strip())<=500: raise Invalid('Consulta de 1 a 500 caracteres.')
    if BLOCK.search(norm(q)) or re.search(r'\b\d{8,}\b|[\w.+-]+@[\w.-]+\.[A-Za-z]{2,}',q): raise Invalid('Solicitud fuera del alcance analítico o con posible dato identificable.')
    return q.strip()

class Knowledge:
    def __init__(self,folder=DATA):
        obj=load_verified('corpus.json',folder);self.docs={d['id']:d['text'] for d in obj['documents']}
        if len(self.docs)!=8: raise Invalid('Corpus inesperado.')
        self.texts={k:Counter(words(v)) for k,v in self.docs.items()}
        self.idf={w:math.log((1+len(self.docs))/(1+sum(w in x for x in self.texts.values())))+1 for w in set().union(*(set(x) for x in self.texts.values()))}
        self.corpus_sha=HASHES['corpus.json'];self.retriever_name='TF-IDF coseno (comparador histórico)'
    def retrieve(self,q,k=4):
        q=check_question(q);query=Counter(words(q));qvec={w:n*self.idf.get(w,2.5) for w,n in query.items()}
        qnorm=math.sqrt(sum(n*n for n in qvec.values()))
        out=[]
        if qnorm==0:return out
        for i,counts in self.texts.items():
            vec={w:n*self.idf[w] for w,n in counts.items()};den=math.sqrt(sum(n*n for n in vec.values()))
            score=sum(n*vec.get(w,0) for w,n in qvec.items())/(qnorm*den)
            shared=set(query)&set(counts)
            if score>=.18 and len(shared)>=1: out.append({'id':i,'text':self.docs[i],'score':round(score,4)})
        return sorted(out,key=lambda x:(-x['score'],x['id']))[:k]

class HistoricalPredictor:
    def __init__(self,folder=DATA):
        data=load_verified('predictor_demo.json',folder)
        if data.get('synthetic_only') is not True: raise Invalid('El paquete no contiene únicamente casos artificiales.')
        self.rows={r['id']:r['result'] for r in data['rows']}
    def run(self,case):
        if not isinstance(case,str) or case not in self.rows: raise Invalid('Caso artificial desconocido.')
        row=self.rows[case]
        if row['status']=='abstain': return {'status':'abstain','reason':row['reason'],'mode':'reproduccion_historica','id':case}
        p=row['prediction'];v=num(p['minutes_display'],nonnegative=True)
        if p['unit']!='min' or p['clinical_use'] is not False: raise Invalid('Salida predictiva no autorizada.')
        return {'status':'ok','id':case,'mode':'reproduccion_historica','variant':p['variant'],'value':p['minutes_display'],'unit':p['unit'],'target':p['target'],'as_of':p['as_of'],'model_sha256':p['model_sha256'],'method':'Salida histórica original sobre una entrada artificial. No se ha ejecutado una nueva inferencia predictiva.'}

def parse_choice(text, candidates, allowed_style=False):
    """El modelo no puede introducir números ni prosa libre; emite solo selección de fuentes."""
    def no_duplicates(pairs):
        out={}
        for k,v in pairs:
            if k in out:raise ValueError('Clave JSON duplicada')
            out[k]=v
        return out
    if not isinstance(text,str) or len(text)>2048:return None
    try: v=json.loads(text,object_pairs_hook=no_duplicates)
    except (ValueError,TypeError,RecursionError): return None
    if not isinstance(v,dict) or set(v)!={'sources'} or not isinstance(v['sources'],list): return None
    ids=v['sources']
    if not 1<=len(ids)<=min(2,len(candidates)) or any(not isinstance(i,str) for i in ids) or len(set(ids))!=len(ids) or any(i not in candidates for i in ids): return None
    return ids

class Agent:
    def __init__(self,model=None,folder=DATA,knowledge=None,strict_scope=False):
        self.knowledge=knowledge if knowledge is not None else Knowledge(folder);self.predictor=HistoricalPredictor(folder);self.model=model;self.strict_scope=strict_scope
    def run(self,mode,*,tool=None,args=None,question=None,case=None):
        common={'status':'ok','mode':mode,'disclaimer':DISCLAIMER,'llm_used':False,'decision':'determinista','sources':[]}
        try:
            if mode=='calculo':
                fact=calculate(tool,args);common['fact']=fact
                common['answer']=fact['label']+': '+fact['value']+' '+fact['unit']+'. '+fact['method']
                # Qwen only selects a citation from the fixed numeric-fidelity source.
                hits=[{'id':'S03','text':self.knowledge.docs['S03'],'score':None}]
            elif mode=='live':
                from .live import run
                if self.strict_scope and isinstance(args,dict) and args.get('topic') in ('07','S3'):raise Invalid('Tópico fuera del alcance académico: trauma shock u observación.')
                fact=run(args);common['fact']=fact
                common['answer']=fact['value']+' '+fact['unit']+'. '+fact['method']
                i='S01' if fact['variant']=='T0' else 'S02'
                hits=[{'id':i,'text':self.knowledge.docs[i],'score':None},{'id':'S03','text':self.knowledge.docs['S03'],'score':None}]
            elif mode=='predictor':
                fact=self.predictor.run(case)
                if fact['status']!='ok': return {**common,'status':'abstain','decision':'abstencion','answer':fact['reason'],'fact':fact}
                common['fact']=fact;common['answer']=fact['value']+' '+fact['unit']+'. '+fact['method']
                i='S01' if fact['variant']=='T0' else 'S02';hits=[{'id':i,'text':self.knowledge.docs[i],'score':None}]
            elif mode=='documental':
                q=check_question(question); hits=self.knowledge.retrieve(q)
                if not hits: return {**common,'status':'abstain','decision':'abstencion','answer':'No hay respaldo suficiente en el corpus disponible.'}
                # Answer is necessarily extractive, not arbitrary model prose.
                common['answer']='Fuentes recuperadas; interpretación limitada al texto documental.'
            else: raise Invalid('Modo desconocido.')
            chosen=[h['id'] for h in hits[:2]]
            if self.model is not None:
                try:
                    prompt=question if mode=='documental' else common['answer']
                    t=self.model.choose(prompt,hits);common['llm_used']=True
                    valid=parse_choice(t,{h['id'] for h in hits})
                    if valid is None or (mode in ('live','documental') and hits[0]['id'] not in valid): common['decision']='respaldo_determinista_salida_llm_rechazada'
                    else: chosen=valid;common['decision']='seleccion_llm_verificada'
                except Exception:
                    common['decision']='respaldo_determinista_error_llm'
            common['sources']=[h for i in chosen for h in hits if h['id']==i]
            if mode=='documental':common['answer']=' '.join(h['text'] for h in common['sources'])
            return common
        except Invalid as e: return {**common,'status':'abstain','decision':'abstencion','answer':str(e)}
