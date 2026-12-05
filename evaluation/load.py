"""In-process ASGI concurrency experiment. Not a network or Locust load test."""
import argparse,asyncio,json,os,platform,resource,statistics,tempfile,time
from pathlib import Path
import httpx
from backend.app import create_app

def percentile(values,p):
    ordered=sorted(values)
    return ordered[min(len(ordered)-1,int((len(ordered)-1)*p))]

async def stage(concurrency,requests):
    with tempfile.TemporaryDirectory() as d:
        app=create_app(d+'/ledger.db',{'load-test':'load'})
        # Fixture account provisioned explicitly to fund this bounded mock workload.
        with app.state.ledger.connect() as db:
            db.execute('UPDATE accounts SET balance=? WHERE tenant=?',(100000000,'load'))
        gate=asyncio.Semaphore(concurrency);latencies=[];statuses={}
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app),base_url='http://load') as client:
            async def request(index):
                async with gate:
                    start=time.perf_counter()
                    response=await client.post('/v1/chat/completions',headers={'Authorization':'Bearer load-test','Idempotency-Key':str(index)},json={'messages':[{'role':'user','content':f'{index} + 1'}],'max_tokens':16})
                    latencies.append((time.perf_counter()-start)*1000)
                    statuses[response.status_code]=statuses.get(response.status_code,0)+1
            start=time.perf_counter()
            await asyncio.gather(*(request(i) for i in range(requests)))
            elapsed=time.perf_counter()-start
        ledger=app.state.ledger.summary('load')
        return {'concurrency_limit':concurrency,'requests':requests,'elapsed_seconds':elapsed,'requests_per_second':requests/elapsed,'latency_ms':{'p50':percentile(latencies,.5),'p95':percentile(latencies,.95),'p99':percentile(latencies,.99)},'status_counts':statuses,'committed_requests':ledger['requests'],'unreleased_reservations_microusd':ledger['reserved_microusd'],'spent_microusd':ledger['spent_microusd'],'remaining_microusd':ledger['balance_microusd']}

async def main():
    parser=argparse.ArgumentParser();parser.add_argument('--requests',type=int,default=1000);parser.add_argument('--output',default='experiments/load/asgi.json');args=parser.parse_args()
    if not 1<=args.requests<=10000:parser.error('requests must be 1..10000')
    result={'kind':'simulated-mock-asgi-load','hardware':{'platform':platform.platform(),'python':platform.python_version(),'cpus':os.cpu_count()},'stages':[],'limitations':['No sockets, browser, TLS, connection pooling or real model inference','Concurrency is pending async tasks; synchronous SQLite work serializes the event loop','Not a Locust test, soak test or production capacity guarantee','Latency excludes semaphore queue wait; each stage has one finite burst']}
    for concurrency in [10,100,500,1000]:
        outcome=await stage(concurrency,args.requests);result['stages'].append(outcome)
        print(json.dumps(outcome),flush=True)
    result['max_process_rss_kib_linux']=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    out=Path(args.output);out.parent.mkdir(parents=True,exist_ok=True);out.write_text(json.dumps(result,indent=2)+'\n')
if __name__=='__main__':asyncio.run(main())
