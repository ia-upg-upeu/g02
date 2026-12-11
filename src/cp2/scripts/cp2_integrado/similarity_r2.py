"""Lexical screening only. High similarity is not a validated semantic leakage detector."""
from closure_r2 import readsets,norm,need,dump,R2,csvout
from sklearn.feature_extraction.text import TfidfVectorizer
import numpy as np, argparse

def calculate():
    sets=readsets();names=list(sets);rows=sum(list(sets.values()),[]);X=TfidfVectorizer(analyzer='char',ngram_range=(3,5),min_df=2).fit_transform([norm(r['instruction']+' '+r['context']) for r in rows]);edges=np.cumsum([0]+[len(sets[k]) for k in names]);pairs=[];summary=[]
    for i,a in enumerate(names):
        for j,b in enumerate(names):
            if j<=i:continue
            A=(X[edges[i]:edges[i+1]]@X[edges[j]:edges[j+1]].T).toarray();near=np.argwhere(A>=.80)
            summary.append({'left':a,'right':b,'pairs_at_0_80':len(near),'max_cosine':float(A.max())})
            for x,y in sorted(near,key=lambda k:A[k[0],k[1]],reverse=True):
                r,s=sets[a][x],sets[b][y];same_task=r.get('task_type') is not None and r.get('task_type')==s.get('task_type')
                pairs.append({'left_partition':a,'right_partition':b,'left_id':r['id'],'right_id':s['id'],'cosine':float(A[x,y]),'left_task':r.get('task_type',''),'right_task':s.get('task_type',''),'disposition':'shared_task_template_distinct_predictor_fixture' if a=='train' and b=='validation' and same_task and r['group_id']!=s['group_id'] else 'requires_review'})
    return {'method':'TF-IDF character ngrams 3–5, min_df 2, cosine, heuristic threshold 0.80','pairs':summary,'flagged':len(pairs),'shared_template_pairs':sum(r['disposition'].startswith('shared_task') for r in pairs),'requires_review':sum(r['disposition']=='requires_review' for r in pairs),'limitation':'Transfer across numerical inputs from shared templates, not semantic independence or out-of-distribution validation. Lower scores do not prove absence of leakage.'},pairs
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',action='store_true');a=p.parse_args();r,rows=calculate();print(r)
    if a.output:dump(R2/'similitud_lexica.json',r);csvout(R2/'pares_similares.csv',rows)
