"""Integer accounting with atomic reservations; SQLite is the laptop profile."""
import sqlite3
import time
import uuid
from contextlib import contextmanager

class BudgetError(Exception): pass
class Conflict(Exception): pass

class Ledger:
    def __init__(self, path, clock=time.time):
        self.path, self.clock = path, clock
        with self.connect() as db:
            db.executescript('''
            CREATE TABLE IF NOT EXISTS accounts(tenant TEXT PRIMARY KEY,balance INTEGER NOT NULL CHECK(balance>=0));
            CREATE TABLE IF NOT EXISTS reservations(id TEXT PRIMARY KEY,tenant TEXT NOT NULL,key TEXT NOT NULL,fingerprint TEXT NOT NULL,amount INTEGER NOT NULL,state TEXT NOT NULL,expires REAL NOT NULL,result TEXT,UNIQUE(tenant,key));
            CREATE TABLE IF NOT EXISTS audit(id INTEGER PRIMARY KEY,tenant TEXT,reservation TEXT,event TEXT,amount INTEGER,created REAL);
            ''')
    @contextmanager
    def connect(self):
        db=sqlite3.connect(self.path, timeout=10)
        db.row_factory=sqlite3.Row
        try:
            with db:
                yield db
        finally:
            db.close()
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
            changed=db.execute('UPDATE accounts SET balance=balance-? WHERE tenant=? AND balance>=?',(amount,tenant,amount)).rowcount
            if not changed: raise BudgetError('insufficient credits')
            rid=str(uuid.uuid4())
            db.execute('INSERT INTO reservations VALUES(?,?,?,?,?,?,?,NULL)',(rid,tenant,key,fingerprint,amount,'reserved',self.clock()+300))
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
