import tempfile,unittest
from backend.app import create_app
from tests.test_backend import TestClient

class PreviewTests(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.app=create_app(self.tmp.name+'/db',{'a':'alice','b':'bob'});self.client=TestClient(self.app)
  self.body={'predictions':[{'model':'mock-small','quality':.7,'latency_ms':10,'failure_risk':.1,'max_output_tokens':128,'source':'test fixture'},{'model':'mock-strong','quality':.9,'latency_ms':30,'failure_risk':.01,'max_output_tokens':128,'source':'test fixture'}],'input_tokens':10,'output_tokens':10,'max_cost_microusd':500,'deadline_ms':100,'mode':'maximum_quality'}
 def tearDown(self):self.tmp.cleanup()
 def post(self,body=None,key='a'):return self.client.post('/api/routing/preview',json=body or self.body,headers={'Authorization':'Bearer '+key})
 def test_quality_and_no_charge(self):
  before=self.app.state.ledger.summary('alice');r=self.post().json()
  self.assertEqual(r['selected']['model_id'],'mock-strong');self.assertTrue(r['preview_only'])
  self.assertEqual(before,self.app.state.ledger.summary('alice'))
 def test_real_tenant_balance_applied(self):
  self.app.state.ledger.reserve('alice','hold','hash',999980)
  self.assertEqual(self.post().json()['selected']['model_id'],'mock-small')
  self.assertEqual(self.post(key='b').json()['selected']['model_id'],'mock-strong')
 def test_unknown_rejected(self):
  self.body['predictions'][0]['model']='unknown';self.assertEqual(self.post().status_code,400)
 def test_no_feasible(self):self.assertEqual(self.post({**self.body,'max_cost_microusd':0}).status_code,422)
 def test_no_forged_balance(self):self.assertEqual(self.post({**self.body,'remaining_credits_microusd':9999999}).status_code,422)
 def test_auth(self):self.assertEqual(self.post(key='wrong').status_code,401)
