import asyncio,json,uuid
from pathlib import Path
from redis.asyncio import Redis
from backend.rate_limit import RedisLimiter
async def main():
 c=Redis(unix_socket_path='/tmp/nexus-redis-test/redis.sock');rows=[]
 try:
  info=await c.info('server')
  for algorithm in ('token_bucket','sliding_window'):
   now=[1000];tenant='smoke-'+uuid.uuid4().hex
   limiter=RedisLimiter(c,algorithm=algorithm,capacity=10,interval_ms=1000,clock_ms=lambda:now[0])
   admitted=sum(await asyncio.gather(*(limiter.allow(tenant) for _ in range(100))))
   assert admitted==10,admitted
   now[0]=2000
   next_admitted=sum(await asyncio.gather(*(limiter.allow(tenant) for _ in range(100))))
   assert next_admitted==(1 if algorithm=='token_bucket' else 10),next_admitted
   rows.append({'algorithm':algorithm,'concurrent_attempts':100,'first_admitted':admitted,'after_1000ms_admitted':next_admitted})
  result={'kind':'live-local-redis-compatible','server_version':info.get('redis_version'),'server_name':'Valkey 9.2.1 from server startup','results':rows,'limitations':['Injected clock tests Lua atomicity/refill, not wall-clock TTL expiration','Single local server; no Redis cluster or failover experiment']}
  Path('experiments/reliability/redis.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result))
 finally:await c.aclose()
asyncio.run(main())
