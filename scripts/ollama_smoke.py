"""Explicit local inference smoke; never a model quality benchmark."""
import json,platform,time,urllib.request
from pathlib import Path
cases=[('arithmetic','What is 17 + 25? Reply with just the integer.','42'),('classification','Classify this sentiment as positive or negative: I love this. Reply with one word.','positive'),('extraction','Extract the city from: I live in Paris. Reply with only the city.','Paris')]
records=[]
for task,prompt,expected in cases:
 start=time.monotonic()
 request=urllib.request.Request('http://127.0.0.1:11434/api/chat',data=json.dumps({'model':'llama3:8b','messages':[{'role':'user','content':prompt}],'stream':False,'options':{'num_predict':32,'temperature':0}}).encode(),headers={'Content-Type':'application/json'})
 try:
  with urllib.request.urlopen(request,timeout=120) as response:data=json.load(response)
  answer=data['message']['content'].strip()
  records.append({'task':task,'answer':answer,'expected':expected,'exact_match':answer.casefold()==expected.casefold(),'latency_seconds':time.monotonic()-start,'input_tokens':data.get('prompt_eval_count'),'output_tokens':data.get('eval_count')})
 except Exception as exc:records.append({'task':task,'error_type':type(exc).__name__,'latency_seconds':time.monotonic()-start})
 print(task,records[-1].get('exact_match',records[-1].get('error_type')),flush=True)
Path('experiments/local/smoke.json').write_text(json.dumps({'kind':'live-local-smoke','model':'llama3:8b','model_id':'365c0bd3c000','hardware':platform.platform(),'records':records,'limitations':['Three hand-written smoke cases, not a representative benchmark','No cost or baseline comparison; no quality-retention claim','Local CPU/GPU configuration not controlled']},indent=2)+'\n')
