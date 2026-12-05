"""Reproducible NumPy task classifier pilot; no model-preference claim."""
import argparse,hashlib,json,re,platform
from pathlib import Path
import numpy as np

LABELS=['classification','coding','extraction','factual','logical_reasoning','mathematics','summarization']
def words(text): return re.findall(r'[a-z]+',text.lower())
def features(text):
 w=words(text);s=' '.join(w)
 return set(['w:'+x for x in w]+['c:'+s[i:i+3] for i in range(max(0,len(s)-2))])
def split_groups(rows,seed=17):
 # Union same-family, exact-normalized, or near-duplicate lexical sets before splitting.
 parent=list(range(len(rows)))
 def root(i):
  while parent[i]!=i: parent[i]=parent[parent[i]];i=parent[i]
  return i
 for i,a in enumerate(rows):
  wa=set(words(a['text']))
  for j,b in enumerate(rows[:i]):
   wb=set(words(b['text'])); overlap=len(wa&wb)/max(1,len(wa|wb))
   if a['group']==b['group'] or words(a['text'])==words(b['text']) or overlap>=.65:
    parent[root(i)]=root(j)
 groups={}
 for i,r in enumerate(rows):groups.setdefault(root(i),[]).append(r)
 result={k:[] for k in ('train','validation','test')};rng=np.random.default_rng(seed)
 for label in LABELS:
  gs=[g for g in groups.values() if {r['task'] for r in g}=={label}]
  if sum(len(g) for g in gs)!=sum(r['task']==label for r in rows):raise ValueError('Cross-label duplicate group requires review')
  if len(gs)<4:raise ValueError('Insufficient independent groups')
  rng.shuffle(gs);n=len(gs);a=max(1,n//2);b=a+max(1,(n-a)//2)
  for key,batch in zip(result,(gs[:a],gs[a:b],gs[b:])):
   for g in batch:result[key].extend(g)
 return result

def vectorize(rows,vocabulary):
 x=np.zeros((len(rows),len(vocabulary)));lookup={v:i for i,v in enumerate(vocabulary)}
 for i,r in enumerate(rows):
  for f in features(r['text']):
   if f in lookup:x[i,lookup[f]]=1
 norms=np.linalg.norm(x,axis=1,keepdims=True);x/=np.maximum(norms,1)
 return x

def softmax(z):
 z=z-z.max(axis=1,keepdims=True);e=np.exp(z);return e/e.sum(axis=1,keepdims=True)
def logits(x,m):
 if m['kind']=='logistic':return x@m['w']+m['b']
 return np.tanh(x@m['w1']+m['b1'])@m['w2']+m['b2']
def fit(x,y,kind,seed=17,steps=700):
 rng=np.random.default_rng(seed);d=x.shape[1];k=len(LABELS)
 m={'kind':kind}
 if kind=='logistic':m.update(w=np.zeros((d,k)),b=np.zeros(k))
 else:m.update(w1=rng.normal(0,.1,(d,24)),b1=np.zeros(24),w2=rng.normal(0,.1,(24,k)),b2=np.zeros(k))
 target=np.eye(k)[y]
 for _ in range(steps):
  grad=(softmax(logits(x,m))-target)/len(y)
  if kind=='logistic':m['w']-=.8*(x.T@grad+.001*m['w']);m['b']-=.8*grad.sum(0)
  else:
   h=np.tanh(x@m['w1']+m['b1']);dh=(grad@m['w2'].T)*(1-h*h)
   m['w2']-=.4*(h.T@grad+.001*m['w2']);m['b2']-=.4*grad.sum(0)
   m['w1']-=.4*(x.T@dh+.001*m['w1']);m['b1']-=.4*dh.sum(0)
 return m

def nll(p,y):return float(-np.log(np.maximum(p[np.arange(len(y)),y],1e-15)).mean())
def metrics(p,y):
 confidence=p.max(1);correct=p.argmax(1)==y;ece=0.;bins=[]
 for low,high in zip(np.linspace(0,1,6)[:-1],np.linspace(0,1,6)[1:]):
  mask=(confidence>=low)&(confidence<high if high<1 else confidence<=high);n=int(mask.sum())
  accuracy=float(correct[mask].mean()) if n else None;mean=float(confidence[mask].mean()) if n else None
  if n:ece+=n/len(y)*abs(accuracy-mean)
  bins.append({'lower':float(low),'upper':float(high),'count':n,'accuracy':accuracy,'confidence':mean})
 confusion=np.zeros((len(LABELS),len(LABELS)),dtype=int)
 for expected,predicted in zip(y,p.argmax(1)):confusion[expected,predicted]+=1
 return {'n':len(y),'accuracy':float(correct.mean()),'nll':nll(p,y),'brier_multiclass_sum':float(((p-np.eye(len(LABELS))[y])**2).sum(1).mean()),'ece_5_bins':ece,'reliability_bins':bins,'confusion_matrix':confusion.tolist()}

def run(dataset,output):
 raw=Path(dataset).read_bytes();rows=[json.loads(l) for l in raw.splitlines()];splits=split_groups(rows)
 vocab=sorted(set().union(*(features(r['text']) for r in splits['train'])))
 xs={k:vectorize(v,vocab) for k,v in splits.items()};ys={k:np.array([LABELS.index(r['task']) for r in v]) for k,v in splits.items()}
 output=Path(output);output.mkdir(parents=True,exist_ok=True)
 report={'kind':'authored-task-classification-pilot','dataset_sha256':hashlib.sha256(raw).hexdigest(),'seed':17,'numpy':np.__version__,'python':platform.python_version(),'labels':LABELS,'splits':{k:[r['id'] for r in v] for k,v in splits.items()},'models':{},'limitations':['56 authored prompts; held-out results are not representative production accuracy','No LLM preference data, difficulty supervision or live inference quality labels','XGBoost not trained: dependency unavailable in baseline environment','Lexical deduplication cannot detect all semantic paraphrases']}
 for kind in ('logistic','mlp'):
  m=fit(xs['train'],ys['train'],kind)
  val_logits=logits(xs['validation'],m)
  temperatures=[.5,.75,1.,1.5,2.,3.,5.]
  t=min(temperatures,key=lambda t:nll(softmax(val_logits/t),ys['validation']))
  report['models'][kind]={'temperature':t,'metrics':{k:metrics(softmax(logits(xs[k],m)/t),ys[k]) for k in splits},'uncalibrated_validation':metrics(softmax(val_logits),ys['validation']),'uncalibrated_test':metrics(softmax(logits(xs['test'],m)),ys['test'])}
  test_probs=softmax(logits(xs['test'],m)/t)
  report['models'][kind]['heldout_predictions']=[{'id':row['id'],'expected':row['task'],'predicted':LABELS[int(prob.argmax())],'probabilities':prob.tolist()} for row,prob in zip(splits['test'],test_probs)]
  artifact={'kind':kind,'labels':LABELS,'vocabulary':vocab,'temperature':t,'dataset_sha256':report['dataset_sha256'],'parameters':{k:v.tolist() for k,v in m.items() if k!='kind'}}
  (output/(kind+'.json')).write_text(json.dumps(artifact,sort_keys=True)+'\n')
 report['selected_by_validation_nll']=min(report['models'],key=lambda k:report['models'][k]['metrics']['validation']['nll'])
 (output/'report.json').write_text(json.dumps(report,indent=2)+'\n');return report
if __name__=='__main__':
 parser=argparse.ArgumentParser();parser.add_argument('--dataset',default='datasets/routing/examples.jsonl');parser.add_argument('--output',default='experiments/training/task-pilot');a=parser.parse_args()
 r=run(a.dataset,a.output);print(json.dumps({k:v['metrics']['test'] for k,v in r['models'].items()},indent=2))
