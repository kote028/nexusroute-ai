import os
import tempfile
import unittest
import uuid
from concurrent.futures import ThreadPoolExecutor

from backend.app import create_app
from backend.ledger import BudgetError
from backend.postgres_ledger import PostgresLedger
from tests.test_backend import TestClient

@unittest.skipUnless(os.getenv('NEXUS_TEST_POSTGRES_DSN'), 'Supply an isolated PostgreSQL test DSN')
class PostgresGatewayTests(unittest.TestCase):
    def setUp(self):
        self.ledger = PostgresLedger(os.environ['NEXUS_TEST_POSTGRES_DSN'],schema='test_'+uuid.uuid4().hex)
        self.ledger.provision_organization('shared',1000)
        for tenant in ('a','b'):
            self.ledger.provision(tenant,1000,organization='shared')

    def tearDown(self):
        with self.ledger.connect() as db:
            db.execute('DROP SCHEMA '+self.ledger.schema+' CASCADE')

    def test_concurrent_shared_quota(self):
        self.ledger.set_organization_limits('shared',daily_microusd=30)
        def reserve(i):
            try: return self.ledger.reserve(('a','b')[i%2],str(i),'payload',3)[0]
            except BudgetError: return None
        with ThreadPoolExecutor(max_workers=16) as workers:
            accepted=[rid for rid in workers.map(reserve,range(100)) if rid]
        self.assertEqual(len(accepted),10)
        for rid in accepted:self.ledger.finish(rid,1,'{}')
        org=self.ledger.organization_summary('shared')
        self.assertEqual(org['balance_microusd'],990)
        self.assertEqual(org['quotas']['daily']['used_and_reserved_microusd'],10)

    def test_gateway_idempotency(self):
        c=TestClient(create_app(keys={'key':'a'},ledger=self.ledger))
        headers={'Authorization':'Bearer key','Idempotency-Key':'replay'}
        request={'messages':[{'role':'user','content':'17+25'}]}
        first=c.post('/v1/chat/completions',json=request,headers=headers)
        self.assertEqual(first.status_code,200)
        self.assertEqual(first.json(),c.post('/v1/chat/completions',json=request,headers=headers).json())
        self.assertEqual(self.ledger.summary('a')['requests'],1)
        self.assertEqual(c.get('/ready').status_code,200)
