"""PostgreSQL transactional local/mock accounting. No paid uncertainty settlement.

Every mutation locks organization then tenant account before reservation rows.
This serializes shared-organization budgets and prevents lock-order inversion.
Connections are scoped to transactions; production pooling is a future option.
"""
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
import re,time,uuid
from .ledger import BudgetError,Conflict

MAX=2**63-1
def money(value):
    if type(value) is not int or not 0<=value<=MAX: raise ValueError('nonnegative int64 required')
    return value

def identity(value):
    if not isinstance(value,str) or not 1<=len(value)<=256:raise ValueError('invalid identity')
    return value

class PostgresLedger:
    def __init__(self,dsn,*,schema='nexusroute',clock=time.time):
        import psycopg
        from psycopg.rows import dict_row
        if not re.fullmatch(r'[a-z][a-z0-9_]{0,62}',schema):raise ValueError('invalid schema')
        self.dsn,self.schema,self.clock=dsn,schema,clock
        self.psycopg,self.dict_row=psycopg,dict_row
        with self.connect() as db:
            db.execute('SELECT pg_advisory_xact_lock(hashtext(%s))',('nexus-schema-'+schema,))
            db.execute('CREATE SCHEMA IF NOT EXISTS '+schema)
            db.execute('SET LOCAL search_path TO '+schema)
            db.execute((Path(__file__).parents[1]/'infra/postgres/001_ledger.sql').read_text())
    @contextmanager
    def connect(self):
        with self.psycopg.connect(self.dsn,row_factory=self.dict_row,connect_timeout=5,client_encoding='UTF8') as db:
            db.execute('SET LOCAL search_path TO '+self.schema)
            db.execute("SET LOCAL lock_timeout='5s'")
            yield db
    def ready(self):
        with self.connect() as db:db.execute('SELECT 1 FROM accounts LIMIT 1')
    @staticmethod
    def _periods(now):
        dt=datetime.fromtimestamp(now,timezone.utc);return dt.strftime('%Y-%m-%d'),dt.strftime('%Y-%m')
    def provision_organization(self,organization,balance=1000000):
        identity(organization);money(balance)
        with self.connect() as db:db.execute("INSERT INTO accounts(scope,owner,balance) VALUES('organization',%s,%s) ON CONFLICT DO NOTHING",(organization,balance))
    def provision(self,tenant,balance=1000000,organization=None):
        identity(tenant);money(balance)
        with self.connect() as db:
            if organization is not None:
                identity(organization)
                if not db.execute("SELECT 1 FROM accounts WHERE scope='organization' AND owner=%s FOR UPDATE",(organization,)).fetchone():raise ValueError('unknown organization')
            db.execute("INSERT INTO accounts(scope,owner,balance,organization) VALUES('tenant',%s,%s,%s) ON CONFLICT DO NOTHING",(tenant,balance,organization))
            row=db.execute("SELECT organization FROM accounts WHERE scope='tenant' AND owner=%s FOR UPDATE",(tenant,)).fetchone()
            # No implicit rebinding or removal on repeated gateway provisioning.
            if organization is not None and row['organization']!=organization:raise Conflict('organization binding is immutable')
    def _lock(self,db,tenant):
        row=db.execute("SELECT organization FROM accounts WHERE scope='tenant' AND owner=%s",(tenant,)).fetchone()
        if not row:raise BudgetError('unknown tenant')
        scopes=([('organization',row['organization'])] if row['organization'] is not None else [])+[('tenant',tenant)]
        return [db.execute('SELECT * FROM accounts WHERE scope=%s AND owner=%s FOR UPDATE',s).fetchone() for s in scopes]
    @staticmethod
    def _usage(db,scope,owner,kind,period):
        row=db.execute('SELECT amount FROM quota_usage WHERE scope=%s AND owner=%s AND kind=%s AND period=%s',(scope,owner,kind,period)).fetchone()
        return row['amount'] if row else 0
    def _set_limits(self,scope,owner,daily,monthly):
        for v in (daily,monthly):
            if v is not None:money(v)
        with self.connect() as db:
            row=db.execute('SELECT * FROM accounts WHERE scope=%s AND owner=%s FOR UPDATE',(scope,owner)).fetchone()
            if not row:raise ValueError('unknown account')
            day,month=self._periods(self.clock())
            for kind,period,limit in [('daily',day,daily),('monthly',month,monthly)]:
                if limit is not None and self._usage(db,scope,owner,kind,period)>limit:raise BudgetError('quota below current use')
            db.execute('UPDATE accounts SET daily=%s,monthly=%s WHERE scope=%s AND owner=%s',(daily,monthly,scope,owner))
    def set_limits(self,tenant,*,daily_microusd=None,monthly_microusd=None):self._set_limits('tenant',tenant,daily_microusd,monthly_microusd)
    def set_organization_limits(self,organization,*,daily_microusd=None,monthly_microusd=None):self._set_limits('organization',organization,daily_microusd,monthly_microusd)
    def get_idempotency(self,tenant,key):
        with self.connect() as db:return db.execute('SELECT id,fingerprint,state,result FROM reservations WHERE tenant=%s AND key=%s',(tenant,key)).fetchone()
    def reserve(self,tenant,key,fingerprint,amount):
        money(amount);identity(key)
        with self.connect() as db:
            accounts=self._lock(db,tenant)
            prior=db.execute('SELECT * FROM reservations WHERE tenant=%s AND key=%s',(tenant,key)).fetchone()
            if prior:
                if prior['fingerprint']!=fingerprint:raise Conflict('idempotency key payload mismatch')
                if prior['state']=='committed':return prior['id'],prior['result']
                raise Conflict('request pending or rolled back')
            day,month=self._periods(self.clock())
            for account in accounts:
                if account['balance']<amount:raise BudgetError('insufficient '+account['scope']+' credits')
                for kind,period in [('daily',day),('monthly',month)]:
                    if account[kind] is not None and self._usage(db,account['scope'],account['owner'],kind,period)+amount>account[kind]:raise BudgetError(account['scope']+' '+kind+' quota exceeded')
            rid=str(uuid.uuid4());org=accounts[-1]['organization']
            db.execute('INSERT INTO reservations VALUES(%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,NULL)',(rid,tenant,org,key,fingerprint,amount,'reserved',self.clock()+300,day,month))
            for account in accounts:
                db.execute('UPDATE accounts SET balance=balance-%s WHERE scope=%s AND owner=%s',(amount,account['scope'],account['owner']))
                for kind,period in [('daily',day),('monthly',month)]:
                    db.execute('INSERT INTO quota_usage VALUES(%s,%s,%s,%s,%s) ON CONFLICT(scope,owner,kind,period) DO UPDATE SET amount=quota_usage.amount+excluded.amount',(account['scope'],account['owner'],kind,period,amount))
            db.execute('INSERT INTO audit(tenant,reservation,event,amount,created) VALUES(%s,%s,%s,%s,%s)',(tenant,rid,'reserve',amount,self.clock()))
            return rid,None
    def finish(self,rid,actual,result=None):
        money(actual)
        if result is None and actual:raise ValueError('rollback cannot charge')
        with self.connect() as db:
            initial=db.execute('SELECT tenant FROM reservations WHERE id=%s',(rid,)).fetchone()
            if not initial:return
            accounts=self._lock(db,initial['tenant'])
            row=db.execute('SELECT * FROM reservations WHERE id=%s FOR UPDATE',(rid,)).fetchone()
            if row['state']!='reserved':return
            if actual>row['amount']:raise BudgetError('actual exceeds reservation')
            refund=row['amount']-actual
            for account in accounts:
                db.execute('UPDATE accounts SET balance=balance+%s WHERE scope=%s AND owner=%s',(refund,account['scope'],account['owner']))
                for kind,period in [('daily',row['day']),('monthly',row['month'])]:
                    db.execute('UPDATE quota_usage SET amount=amount-%s WHERE scope=%s AND owner=%s AND kind=%s AND period=%s',(refund,account['scope'],account['owner'],kind,period))
            state='committed' if result is not None else 'rolled_back'
            db.execute('UPDATE reservations SET state=%s,result=%s WHERE id=%s',(state,result,rid))
            db.execute('INSERT INTO audit(tenant,reservation,event,amount,created) VALUES(%s,%s,%s,%s,%s)',(row['tenant'],rid,state,actual,self.clock()))
    def quota_summary(self,tenant):return self._quota_summary('tenant',tenant)
    def _quota_summary(self,scope,owner):
        with self.connect() as db:
            row=db.execute('SELECT * FROM accounts WHERE scope=%s AND owner=%s',(scope,owner)).fetchone()
            if not row:raise ValueError('unknown account')
            day,month=self._periods(self.clock())
            return {kind:{'period':period,'limit_microusd':row[kind],'used_and_reserved_microusd':self._usage(db,scope,owner,kind,period)} for kind,period in [('daily',day),('monthly',month)]}
    def organization_summary(self,organization):
        with self.connect() as db:
            row=db.execute("SELECT balance FROM accounts WHERE scope='organization' AND owner=%s",(organization,)).fetchone()
            if not row:raise ValueError('unknown organization')
            return {'balance_microusd':row['balance'],'quotas':self._quota_summary('organization',organization)}
    def summary(self,tenant):
        with self.connect() as db:
            account=db.execute("SELECT balance FROM accounts WHERE scope='tenant' AND owner=%s",(tenant,)).fetchone()
            if not account:raise ValueError('unknown tenant')
            reserved=db.execute("SELECT COALESCE(SUM(amount),0) AS amount FROM reservations WHERE tenant=%s AND state='reserved'",(tenant,)).fetchone()['amount']
            spent=db.execute("SELECT COALESCE(SUM(amount),0) AS amount,COUNT(*) AS requests FROM audit WHERE tenant=%s AND event='committed'",(tenant,)).fetchone()
            history=db.execute('SELECT event,amount,created FROM audit WHERE tenant=%s ORDER BY id DESC LIMIT 50',(tenant,)).fetchall()
            return dict(balance_microusd=account['balance'],reserved_microusd=int(reserved),spent_microusd=int(spent['amount']),requests=spent['requests'],history=history,simulation=True)
    def recover(self):
        """Offline recovery only: caller must stop all dispatch workers first."""
        with self.connect() as db:rows=db.execute("SELECT id FROM reservations WHERE state='reserved' AND expires<%s",(self.clock(),)).fetchall()
        for row in rows:self.finish(row['id'],0)
        return len(rows)
