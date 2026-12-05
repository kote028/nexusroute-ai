CREATE TABLE IF NOT EXISTS accounts (
 scope TEXT NOT NULL CHECK(scope IN ('organization','tenant')), owner TEXT NOT NULL,
 balance BIGINT NOT NULL CHECK(balance>=0), daily BIGINT CHECK(daily>=0), monthly BIGINT CHECK(monthly>=0),
 organization TEXT, PRIMARY KEY(scope,owner), CHECK(scope='tenant' OR organization IS NULL)
);
CREATE TABLE IF NOT EXISTS reservations (
 id TEXT PRIMARY KEY, tenant TEXT NOT NULL, organization TEXT, key TEXT NOT NULL,
 fingerprint TEXT NOT NULL, amount BIGINT NOT NULL CHECK(amount>=0),
 state TEXT NOT NULL CHECK(state IN ('reserved','committed','rolled_back')),
 expires DOUBLE PRECISION NOT NULL, day TEXT NOT NULL, month TEXT NOT NULL, result TEXT,
 UNIQUE(tenant,key)
);
CREATE TABLE IF NOT EXISTS quota_usage (
 scope TEXT NOT NULL, owner TEXT NOT NULL, kind TEXT NOT NULL CHECK(kind IN ('daily','monthly')),
 period TEXT NOT NULL, amount BIGINT NOT NULL CHECK(amount>=0),
 PRIMARY KEY(scope,owner,kind,period), FOREIGN KEY(scope,owner) REFERENCES accounts(scope,owner)
);
CREATE TABLE IF NOT EXISTS audit (
 id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY, tenant TEXT NOT NULL, reservation TEXT NOT NULL REFERENCES reservations(id),
 event TEXT NOT NULL, amount BIGINT NOT NULL CHECK(amount>=0), created DOUBLE PRECISION NOT NULL
);
CREATE INDEX IF NOT EXISTS audit_tenant_event ON audit(tenant,event);
CREATE INDEX IF NOT EXISTS reservations_tenant_state ON reservations(tenant,state);
CREATE TABLE IF NOT EXISTS schema_migrations(version INTEGER PRIMARY KEY);
INSERT INTO schema_migrations VALUES(1) ON CONFLICT DO NOTHING;
