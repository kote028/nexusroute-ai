"""Run from repository root with LOCUST_BIN pointing at Locust 2.39.1."""
import json,os,platform,resource,socket,sqlite3,subprocess,sys,tempfile,time
from pathlib import Path
from urllib.request import urlopen

out=Path('experiments/load/http');out.mkdir(parents=True,exist_ok=True)
locust=os.getenv('LOCUST_BIN','locust'); repeats=3
results=[]
with tempfile.TemporaryDirectory() as tmp:
    db=tmp+'/ledger.db'
    with socket.socket() as sock:
        sock.bind(('127.0.0.1',0));port=sock.getsockname()[1]
    host=f'http://127.0.0.1:{port}'
    env=dict(os.environ,NEXUS_DB=db,NEXUS_API_KEYS=json.dumps({'load-key':'load'}))
    env.pop('NEXUS_POSTGRES_DSN',None);env.pop('NEXUS_MODEL_REGISTRY',None)
    server=subprocess.Popen([sys.executable,'-m','uvicorn','backend.app:app','--host','127.0.0.1','--port',str(port),'--no-access-log'],env=env,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
    try:
        for _ in range(200):
            try:
                with urlopen(host+'/ready',timeout=.5):break
            except OSError:time.sleep(.05)
        else:raise RuntimeError('Gateway failed readiness')
        with sqlite3.connect(db) as conn:
            for users in (10,100,500,1000):
                prefix=out/f'users-{users}'
                before=conn.execute("SELECT COUNT(*),coalesce(sum(amount),0) FROM audit WHERE event='committed'").fetchone()
                start=time.monotonic()
                cmd=[locust,'--headless','--only-summary','--host',host,'-f','evaluation/http_load/locustfile.py','-u',str(users),'-r',str(users),'--run-time','90s']
                with open(str(prefix)+'.log','w') as log:
                    run=subprocess.run(cmd,env=dict(env,NEXUS_LOAD_USERS=str(users),NEXUS_LOAD_REPEATS=str(repeats),NEXUS_FINAL_STATS=str(prefix)+"_final.json"),stdout=log,stderr=log,timeout=105)
                elapsed=time.monotonic()-start
                row=json.loads(Path(str(prefix)+'_final.json').read_text())
                after=conn.execute("SELECT COUNT(*),coalesce(sum(amount),0) FROM audit WHERE event='committed'").fetchone()
                held=conn.execute("SELECT count(*) FROM reservations WHERE state='reserved'").fetchone()[0]
                results.append(dict(users=users,requests=int(row['Request Count']),failures=int(row['Failure Count']),p95_ms=float(row['95%']),p99_ms=float(row['99%']),rps=float(row['Requests/s']),commits=after[0]-before[0],spent_microusd=after[1]-before[1],pending=held,driver_elapsed_s=elapsed,exit_code=run.returncode))
                print(results[-1],flush=True)
    finally:
        server.terminate();server.wait(timeout=10)
report={'transport':'loopback TCP, HTTP/1.1','backend':'one Uvicorn worker, SQLite, deterministic mock','generator':'Locust 2.39.1, HttpUser, one process on same host','method':'Each user waits for full spawn, then makes three sequential requests. Short synchronized bursts.','hardware':platform.platform(),'cpu':next((line.split(":",1)[1].strip() for line in Path('/proc/cpuinfo').read_text().splitlines() if line.startswith('model name')),None),'fd_limit':resource.getrlimit(resource.RLIMIT_NOFILE)[0],'max_child_rss_kib':resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss,'results':results}
(out/'report.json').write_text(json.dumps(report,indent=2)+'\n')

for result in results:
    if result['requests'] != result['users'] * repeats or result['failures'] or result['commits'] != result['requests'] or result['spent_microusd'] != 6 * result['requests'] or result['pending'] or result['exit_code']:
        raise SystemExit('Load or reconciliation gate failed. Inspect report.json.')
