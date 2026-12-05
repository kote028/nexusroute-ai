import os
import unittest
import uuid
from backend.ledger import BudgetError, Conflict
from backend.postgres_ledger import PostgresLedger

@unittest.skipUnless(os.getenv('NEXUS_TEST_POSTGRES_DSN'), 'Supply isolated PostgreSQL test DSN')
class PostgresSettlementTests(unittest.TestCase):
    def setUp(self):
        self.now = 1769903980  # Immediately before a UTC month boundary
        self.ledger = PostgresLedger(os.environ['NEXUS_TEST_POSTGRES_DSN'], schema='test_'+uuid.uuid4().hex, clock=lambda: self.now)
        for org in ('one','two'):
            self.ledger.provision_organization(org,100)
        self.ledger.provision('alice',90,organization='one')

    def tearDown(self):
        with self.ledger.connect() as db:
            db.execute('DROP SCHEMA '+self.ledger.schema+' CASCADE')

    def test_pending_amount_blocks_limit_reduction_and_overbilling(self):
        rid,_=self.ledger.reserve('alice','a','payload',35)
        with self.assertRaises(BudgetError): self.ledger.set_organization_limits('one',monthly_microusd=34)
        with self.assertRaises(BudgetError): self.ledger.finish(rid,36,'{}')
        with self.assertRaises(ValueError): self.ledger.finish(rid,35)
        self.assertEqual(self.ledger.organization_summary('one')['balance_microusd'],65)
        self.assertEqual(self.ledger.summary('alice')['reserved_microusd'],35)
        self.ledger.finish(rid,15,'{}');self.ledger.finish(rid,15,'{}')
        self.assertEqual(self.ledger.organization_summary('one')['balance_microusd'],85)
        self.assertEqual(self.ledger.summary('alice')['requests'],1)

    def test_binding_and_expired_reservation_cannot_move_liability(self):
        self.ledger.set_limits('alice',daily_microusd=20,monthly_microusd=20)
        self.ledger.reserve('alice','key','hash',20)
        with self.assertRaises(Conflict): self.ledger.provision('alice',1,organization='two')
        with self.assertRaises(Conflict): self.ledger.reserve('alice','key','different',1)
        self.now+=301
        self.assertEqual(self.ledger.recover(),1)
        self.assertEqual(self.ledger.recover(),0)
        with self.assertRaises(Conflict): self.ledger.reserve('alice','key','hash',20)
        self.assertEqual(self.ledger.organization_summary('one')['balance_microusd'],100)
        self.assertEqual(self.ledger.summary('alice')['balance_microusd'],90)
        self.assertEqual(self.ledger.quota_summary('alice')['monthly']['used_and_reserved_microusd'],0)
