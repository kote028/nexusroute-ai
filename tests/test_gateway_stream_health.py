import json
import unittest
from tests.test_backend import TestClient
from backend.app import create_app
import tempfile

class StreamHealthTests(unittest.TestCase):
 def test_observed_health_and_exact_sse(self):
  with tempfile.TemporaryDirectory() as d:
   c=TestClient(create_app(d+'/db',{'k':'t'})); headers={'Authorization':'Bearer k'}
   self.assertEqual(c.get('/api/overview',headers=headers).json()['providers'][0]['status'],'unknown')
   payload={'messages':[{'role':'user','content':'12 + 8'}]}
   expected=c.post('/v1/chat/completions',json=payload,headers=headers).json()['choices'][0]['message']['content']
   response=c.post('/v1/chat/completions',json={**payload,'stream':True},headers=headers)
   chunks=[json.loads(l[6:]) for l in response.text.splitlines() if l.startswith('data: ') and l!='data: [DONE]']
   self.assertEqual(''.join(x['choices'][0]['delta'].get('content','') for x in chunks),expected)
   h=c.get('/api/overview',headers=headers).json()['providers'][0]
   self.assertEqual((h['status'],h['successes'],h['circuit_state']),('healthy',2,'closed'))
