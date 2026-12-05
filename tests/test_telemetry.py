import asyncio,json,logging,re,unittest
from backend.telemetry import MetricsRegistry,MetricsMiddleware

class TelemetryTests(unittest.IsolatedAsyncioTestCase):
 async def invoke(self,app,path='/v1/chat/completions',method='POST'):
  registry=MetricsRegistry();sent=[];ticks=iter([5.,5.25])
  scope={'type':'http','path':path,'method':method,'query_string':b'api_key=secret','headers':[(b'x-request-id',b'SECRET-CONTROL')],'state':{}}
  async def receive():return {'type':'http.request','body':b'secret prompt'}
  async def send(message):sent.append(message)
  middleware=MetricsMiddleware(app,registry,clock=lambda:next(ticks))
  return middleware,registry,scope,receive,send,sent
 async def test_success_histogram_and_generated_id(self):
  async def app(scope,receive,send):
   await send({'type':'http.response.start','status':200,'headers':[(b'x-request-id',b'untrusted')]})
   await send({'type':'http.response.body','body':b'private'})
  m,r,s,receive,send,sent=await self.invoke(app)
  with self.assertLogs('nexus.http',logging.INFO) as logs:await m(s,receive,send)
  request_id=dict(sent[0]['headers'])[b'x-request-id'].decode()
  self.assertRegex(request_id,r'^[a-f0-9]{32}$');self.assertEqual(s['state']['request_id'],request_id)
  payload=json.loads(logs.records[0].message)
  self.assertEqual(payload['duration_ms'],250)
  metrics=r.render();self.assertIn('le="0.25"} 1',metrics);self.assertIn('nexus_http_inflight_requests 0',metrics)
  for secret in ['secret','SECRET-CONTROL','private','untrusted']:
   self.assertNotIn(secret,metrics+' '.join(logs.output))
 async def test_failure_sanitized(self):
  async def app(scope,receive,send):raise RuntimeError('secret provider key')
  m,r,s,receive,send,_=await self.invoke(app,path='/tenant/secret',method='SECRET')
  with self.assertLogs('nexus.http',logging.INFO) as logs:
   with self.assertRaises(RuntimeError):await m(s,receive,send)
  self.assertIn('route="other",status="500"} 1',r.render())
  self.assertNotIn('secret',' '.join(logs.output));self.assertNotIn('SECRET',' '.join(logs.output))
 async def test_cancellation_releases_inflight(self):
  async def app(scope,receive,send):raise asyncio.CancelledError()
  m,r,s,receive,send,_=await self.invoke(app)
  with self.assertRaises(asyncio.CancelledError):await m(s,receive,send)
  self.assertIn('status="499"} 1',r.render());self.assertIn('nexus_http_inflight_requests 0',r.render())
 async def test_cardinality_bounded(self):
  r=MetricsRegistry()
  for i in range(1000):r.begin();r.observe('CUSTOM'+str(i),'/random/'+str(i),200,.1)
  self.assertEqual(len(r._requests),1);self.assertEqual(len(r._durations),1)
 async def test_lifespan_passthrough(self):
  called=[]
  async def app(scope,receive,send):called.append(scope['type'])
  r=MetricsRegistry();await MetricsMiddleware(app,r)({'type':'lifespan'},None,None)
  self.assertEqual(called,['lifespan']);self.assertFalse(r._requests)
