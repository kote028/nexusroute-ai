"""Integer accounting with atomic reservations; SQLite is the laptop profile."""
import sqlite3
import time
import uuid
from contextlib import contextmanager
from datetime import datetime, timezone

class BudgetError(Exception): pass
class Conflict(Exception): pass

class Ledger:
    def __init__(self, path, clock=time.time):
        self.path, self.clock = path, clock
        with self.connect() as db:
            db.executescript('''
            CREATE TABLE IF NOT EXISTS accounts(tenant TEXT PRIMARY KEY,balance INTEGER NOT NULL CHECK(balance>=0));
            CREATE TABLE IF NOT EXISTS reservations(id TEXT PRIMARY KEY,tenant TEXT NOT NULL,key TEXT NOT NULL,fingerprint TEXT NOT NULL,amount INTEGER NOT NULL,state TEXT NOT NULL,expires REAL NOT NULL,result TEXT,UNIQUE(tenant,key));
            CREATE TABLE IF NOT EXISTS quota_limits(tenant TEXT PRIMARY KEY,daily INTEGER,monthly INTEGER);
            CREATE TABLE IF NOT EXISTS quota_usage(tenant TEXT,kind TEXT,period TEXT,amount INTEGER NOT NULL CHECK(amount>=0),PRIMARY KEY(tenant,kind,period));
            CREATE TABLE IF NOT EXISTS reservation_periods(reservation TEXT PRIMARY KEY,day TEXT NOT NULL,month TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS audit(id INTEGER PRIMARY KEY,tenant TEXT,reservation TEXT,event TEXT,amount INTEGER,created REAL);
            ''')
            db.execute('BEGIN IMMEDIATE')
            rows=db.execute("SELECT r.*,a.created FROM reservations r JOIN audit a ON a.reservation=r.id AND a.event='reserve' LEFT JOIN reservation_periods p ON p.reservation=r.id WHERE p.reservation IS NULL").fetchall()
            for row in rows:
                day,month=self._periods(row['created'])
                amount=row['amount'] if row['state']=='reserved' else 0
                if row['state']=='committed':
                    event=db.execute("SELECT amount FROM audit WHERE reservation=? AND event='committed' ORDER BY id LIMIT 1",(row['id'],)).fetchone()
                    if event is None: raise RuntimeError('Missing settlement audit during quota migration')
                    amount=event[0]
                db.execute('INSERT INTO reservation_periods VALUES(?,?,?)',(row['id'],day,month))
                self._add_usage(db,row['tenant'],day,month,amount)
    @staticmethod
    def _periods(timestamp):
        now=datetime.fromtimestamp(timestamp,timezone.utc)
        return now.strftime('%Y-%m-%d'),now.strftime('%Y-%m')
    @staticmethod
    def _add_usage(db,tenant,day,month,amount):
        for kind,period in [('daily',day),('monthly',month)]:
            db.execute('INSERT INTO quota_usage VALUES(?,?,?,?) ON CONFLICT(tenant,kind,period) DO UPDATE SET amount=amount+excluded.amount',(tenant,kind,period,amount))
    def set_limits(self,tenant,*,daily_microusd=None,monthly_microusd=None):
        # Operator configuration; None means unlimited. Not tenant self-service.
        for amount in (daily_microusd,monthly_microusd):
            if amount is not None and (type(amount) is not int or not 0<=amount<=2**63-1): raise ValueError('invalid quota')
        with self.connect() as db:
            db.execute('BEGIN IMMEDIATE')
            if not db.execute('SELECT 1 FROM accounts WHERE tenant=?',(tenant,)).fetchone(): raise ValueError('unknown tenant')
            day,month=self._periods(self.clock())
            for kind,period,limit in [('daily',day,daily_microusd),('monthly',month,monthly_microusd)]:
                used=db.execute('SELECT amount FROM quota_usage WHERE tenant=? AND kind=? AND period=?',(tenant,kind,period)).fetchone()
                if limit is not None and used and used[0]>limit: raise BudgetError('limit below current spending plus reservations')
            db.execute('INSERT INTO quota_limits VALUES(?,?,?) ON CONFLICT(tenant) DO UPDATE SET daily=excluded.daily,monthly=excluded.monthly',(tenant,daily_microusd,monthly_microusd))
    def quota_summary(self,tenant):
        with self.connect() as db:
            row=db.execute('SELECT daily,monthly FROM quota_limits WHERE tenant=?',(tenant,)).fetchone()
            day,month=self._periods(self.clock());result={}
            for index,(kind,period) in enumerate([('daily',day),('monthly',month)]):
                used=db.execute('SELECT amount FROM quota_usage WHERE tenant=? AND kind=? AND period=?',(tenant,kind,period)).fetchone()
                result[kind]={'period':period,'limit_microusd':row[index] if row else None,'used_and_reserved_microusd':used[0] if used else 0}
            return result
    @contextmanager
    def connect(self):
        db=sqlite3.connect(self.path, timeout=10)
        db.row_factory=sqlite3.Row
        try:
            with db:
                yield db
        finally:
            db.close()
    def ready(self):
        with self.connect() as db:
            db.execute('SELECT 1 FROM accounts LIMIT 1')

    def get_idempotency(self, tenant, key):
        with self.connect() as db:
            return db.execute('SELECT fingerprint,state FROM reservations WHERE tenant=? AND key=?', (tenant,key)).fetchone()

    def provision(self, tenant, balance=1000000):
        with self.connect() as db: db.execute('INSERT OR IGNORE INTO accounts VALUES(?,?)',(tenant,balance))
    def reserve(self, tenant, key, fingerprint, amount):
        if type(amount) is not int or amount<0: raise ValueError('invalid amount')
        with self.connect() as db:
            db.execute('BEGIN IMMEDIATE')
            row=db.execute('SELECT * FROM reservations WHERE tenant=? AND key=?',(tenant,key)).fetchone()
            if row:
                if row['fingerprint']!=fingerprint: raise Conflict('idempotency key payload mismatch')
                if row['state']=='committed': return row['id'],row['result']
                raise Conflict('request pending or previously rolled back')
            day,month=self._periods(self.clock())
            limits=db.execute('SELECT daily,monthly FROM quota_limits WHERE tenant=?',(tenant,)).fetchone()
            for index,(kind,period) in enumerate([('daily',day),('monthly',month)]):
                used=db.execute('SELECT amount FROM quota_usage WHERE tenant=? AND kind=? AND period=?',(tenant,kind,period)).fetchone()
                if limits and limits[index] is not None and (used[0] if used else 0)+amount>limits[index]: raise BudgetError(kind+' quota exceeded')
            changed=db.execute('UPDATE accounts SET balance=balance-? WHERE tenant=? AND balance>=?',(amount,tenant,amount)).rowcount
            if not changed: raise BudgetError('insufficient credits')
            rid=str(uuid.uuid4())
            db.execute('INSERT INTO reservations VALUES(?,?,?,?,?,?,?,NULL)',(rid,tenant,key,fingerprint,amount,'reserved',self.clock()+300))
            db.execute('INSERT INTO reservation_periods VALUES(?,?,?)',(rid,day,month))
            self._add_usage(db,tenant,day,month,amount)
            db.execute('INSERT INTO audit VALUES(NULL,?,?,?,?,?)',(tenant,rid,'reserve',amount,self.clock()))
            return rid,None
    def finish(self, rid, actual, result=None):
        if type(actual) is not int or actual < 0: raise ValueError('actual must be a nonnegative integer')
        if result is None and actual != 0: raise ValueError('rollback cannot charge usage')
        with self.connect() as db:
            db.execute('BEGIN IMMEDIATE')
            row=db.execute('SELECT * FROM reservations WHERE id=?',(rid,)).fetchone()
            if not row or row['state']!='reserved': return
            if actual<0 or actual>row['amount']: raise BudgetError('actual exceeds reservation')
            periods=db.execute('SELECT day,month FROM reservation_periods WHERE reservation=?',(rid,)).fetchone()
            if periods is None: raise RuntimeError('Reservation quota metadata missing')
            for kind,period in [('daily',periods[0]),('monthly',periods[1])]:
                db.execute('UPDATE quota_usage SET amount=amount-? WHERE tenant=? AND kind=? AND period=?',(row['amount']-actual,row['tenant'],kind,period))
            state='committed' if result is not None else 'rolled_back'
            db.execute('UPDATE accounts SET balance=balance+? WHERE tenant=?',(row['amount']-actual,row['tenant']))
            db.execute('UPDATE reservations SET state=?,result=? WHERE id=?',(state,result,rid))
            db.execute('INSERT INTO audit VALUES(NULL,?,?,?,?,?)',(row['tenant'],rid,state,actual,self.clock()))
    def recover(self):
        # Only run with workers stopped: expiration alone cannot prove upstream cancellation.
        with self.connect() as db:
            ids=[r[0] for r in db.execute("SELECT id FROM reservations WHERE state='reserved' AND expires<?",(self.clock(),))]
        for rid in ids: self.finish(rid,0)
        return len(ids)
    def summary(self,tenant):
        with self.connect() as db:
            balance=db.execute('SELECT balance FROM accounts WHERE tenant=?',(tenant,)).fetchone()
            reserved=db.execute("SELECT COALESCE(SUM(amount),0) FROM reservations WHERE tenant=? AND state='reserved'",(tenant,)).fetchone()[0]
            spent=db.execute("SELECT COALESCE(SUM(amount),0),COUNT(*) FROM audit WHERE tenant=? AND event='committed'",(tenant,)).fetchone()
            history=[dict(r) for r in db.execute('SELECT event,amount,created FROM audit WHERE tenant=? ORDER BY id DESC LIMIT 50',(tenant,))]
        return dict(balance_microusd=balance[0],reserved_microusd=reserved,spent_microusd=spent[0],requests=spent[1],history=history,simulation=True)
