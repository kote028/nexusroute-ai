import concurrent.futures
from datetime import datetime,timezone
import tempfile
import unittest
from backend.ledger import Ledger,BudgetError

class QuotaTests(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.path=self.tmp.name+'/db'
  self.now=[datetime(2026,1,31,23,59,tzinfo=timezone.utc).timestamp()]
  self.ledger=Ledger(self.path,clock=lambda:self.now[0]);self.ledger.provision('a');self.ledger.provision('b')
 def tearDown(self):self.tmp.cleanup()
 def test_daily_reservation_and_refund(self):
  l=self.ledger;l.set_limits('a',daily_microusd=10,monthly_microusd=100)
  rid,_=l.reserve('a','1','x',10)
  with self.assertRaises(BudgetError):l.reserve('a','2','x',1)
  l.finish(rid,3,'{}');l.reserve('a','2','x',7)
  self.assertEqual(l.quota_summary('a')['daily']['used_and_reserved_microusd'],10)
  l.reserve('b','x','x',100)
 def test_cross_month_settlement_and_replay(self):
  l=self.ledger;l.set_limits('a',daily_microusd=10,monthly_microusd=10)
  rid,_=l.reserve('a','1','x',10);self.now[0]+=120
  l.finish(rid,4,'{}')
  self.assertEqual(l.quota_summary('a')['daily']['used_and_reserved_microusd'],0)
  l.reserve('a','2','x',10)
  self.assertEqual(l.reserve('a','1','x',10),(rid,'{}'))
  with l.connect() as db:
   old=db.execute("SELECT amount FROM quota_usage WHERE tenant='a' AND kind='monthly' AND period='2026-01'").fetchone()[0]
  self.assertEqual(old,4)
 def test_month_cap_spans_days(self):
  l=self.ledger;l.set_limits('a',daily_microusd=10,monthly_microusd=12)
  self.now[0]-=86400
  rid,_=l.reserve('a','1','x',8);l.finish(rid,8,'{}');self.now[0]+=86400
  with self.assertRaises(BudgetError):l.reserve('a','2','x',5)
  l.reserve('a','3','x',4)
 def test_rollback_and_recovery(self):
  l=self.ledger;l.set_limits('a',daily_microusd=5)
  rid,_=l.reserve('a','1','x',5);l.finish(rid,0);l.finish(rid,0)
  self.assertEqual(l.quota_summary('a')['daily']['used_and_reserved_microusd'],0)
  l.reserve('a','2','x',5);self.now[0]+=301;l.recover()
  self.assertEqual(l.quota_summary('a')['monthly']['used_and_reserved_microusd'],0)
 def test_concurrent_limit(self):
  l=self.ledger;l.set_limits('a',daily_microusd=10)
  def attempt(i):
   try:l.reserve('a',str(i),'x',1);return True
   except BudgetError:return False
  with concurrent.futures.ThreadPoolExecutor(max_workers=16) as pool:accepted=sum(pool.map(attempt,range(50)))
  self.assertEqual(accepted,10);self.assertEqual(l.quota_summary('a')['daily']['used_and_reserved_microusd'],10)
 def test_existing_usage_and_restart(self):
  l=self.ledger;rid,_=l.reserve('a','1','x',5);l.finish(rid,3,'{}')
  with self.assertRaises(BudgetError):l.set_limits('a',daily_microusd=2)
  before=l.quota_summary('a');l=Ledger(self.path,clock=lambda:self.now[0])
  self.assertEqual(l.quota_summary('a'),before)
 def test_legacy_migration(self):
  l=self.ledger;rid,_=l.reserve('a','1','x',8);l.finish(rid,3,'{}')
  with l.connect() as db:db.execute('DROP TABLE reservation_periods');db.execute('DROP TABLE quota_usage');db.execute('DROP TABLE quota_limits')
  l=Ledger(self.path,clock=lambda:self.now[0]);self.assertEqual(l.quota_summary('a')['daily']['used_and_reserved_microusd'],3)
  l=Ledger(self.path,clock=lambda:self.now[0]);self.assertEqual(l.quota_summary('a')['daily']['used_and_reserved_microusd'],3)
 def test_invalid_limits(self):
  for value in [-1,1.5,True]:
   with self.assertRaises(ValueError):self.ledger.set_limits('a',daily_microusd=value)
