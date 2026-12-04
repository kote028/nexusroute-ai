"""Integration check against running Next.js and gateway; mock inference only."""
import json
import urllib.request
import urllib.error

BASE='http://127.0.0.1:3000'
def request(path, payload=None, key='demo-key'):
    data=None if payload is None else json.dumps(payload).encode()
    req=urllib.request.Request(BASE+path,data=data,headers={'Authorization':'Bearer '+key,'Content-Type':'application/json'})
    with urllib.request.urlopen(req,timeout=15) as response:
        return response.status,response.read().decode()
assert request('/')[0]==200
prefix='/api/gateway/'
before=json.loads(request(prefix+'api/budget')[1])
payload={'messages':[{'role':'user','content':'Calculate 17 + 25'}],'stream':True}
status,body=request(prefix+'v1/chat/completions',payload)
assert status==200 and 'data: [DONE]' in body
frames=[json.loads(line[6:]) for line in body.splitlines() if line.startswith('data: ') and line!='data: [DONE]']
answer=''.join(frame['choices'][0]['delta'].get('content','') for frame in frames)
assert answer.strip()=='42',answer
assert frames[-1]['routing']['actual_cost_microusd']>0
after=json.loads(request(prefix+'api/budget')[1])
assert after['requests']==before['requests']+1
assert after['balance_microusd']<before['balance_microusd']
try:request(prefix+'api/budget',key='invalid')
except urllib.error.HTTPError as exc:assert exc.code==401
else:raise AssertionError('Invalid key accepted')
print('PASS: frontend HTML, authenticated proxy, SSE answer, usage reconciliation, rejected invalid key')
