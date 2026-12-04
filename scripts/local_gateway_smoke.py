"""Real local Ollama through the actual application routing and ledger."""
import asyncio,json,tempfile,time
from pathlib import Path
import httpx
from backend.app import create_app
from backend.registry import ModelRegistry,ModelSpec

async def main():
 registry=ModelRegistry([ModelSpec('local-llama','ollama',0,0,context_window=8192,upstream_model='llama3:8b',capabilities=('chat','stream'))])
 with tempfile.TemporaryDirectory() as directory:
  app=create_app(directory+'/db',{'smoke-only':'smoke'},registry)
  headers={'Authorization':'Bearer smoke-only','Idempotency-Key':'stream-once'}
  body={'model':'local-llama','messages':[{'role':'user','content':'What is 17 + 25? Reply with just the integer.'}],'stream':True,'max_tokens':32}
  start=time.monotonic()
  async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app),base_url='http://local') as client:
   r=await client.post('/v1/local/chat/completions',headers=headers,json=body)
   assert r.status_code==200 and 'data: [DONE]' in r.text,r.text
   chunks=[json.loads(x[6:]) for x in r.text.splitlines() if x.startswith('data: ') and x!='data: [DONE]']
   answer=''.join(x['choices'][0]['delta'].get('content','') for x in chunks)
   assert answer.strip()=='42',answer
   replay=await client.post('/v1/local/chat/completions',headers=headers,json=body)
   assert replay.text==r.text
   budget=(await client.get('/api/budget',headers=headers)).json()
   assert budget['requests']==1 and budget['spent_microusd']==0
  evidence={'kind':'live-local-gateway-smoke','model':'llama3:8b','answer':answer,'usage':chunks[-1]['usage'],'elapsed_seconds':time.monotonic()-start,'idempotency_replay_equal':True,'committed_requests':budget['requests'],'transport':'ASGI application + real local Ollama HTTP','limitations':['One example; no quality/cost benchmark','ASGI buffering does not measure time to first token']}
  Path('experiments/local/gateway-smoke.json').write_text(json.dumps(evidence,indent=2)+'\n')
  print(json.dumps(evidence))
asyncio.run(main())
