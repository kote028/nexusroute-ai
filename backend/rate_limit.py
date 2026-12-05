"""Atomic Redis rate limits. Algorithms follow Redis official rate-limiter docs.
https://redis.io/docs/latest/develop/use-cases/rate-limiter/
Injected client must provide async eval(script,numkeys,key,*args). Server TIME is
used in production; clock_ms injection is for deterministic tests only.
"""
import hashlib,uuid

TOKEN_BUCKET='''
local t=redis.call('TIME');local now=tonumber(ARGV[3]);if now<0 then now=t[1]*1000+math.floor(t[2]/1000) end
local capacity=tonumber(ARGV[1]);local interval=tonumber(ARGV[2])
local values=redis.call('HMGET',KEYS[1],'tokens','updated')
local tokens=tonumber(values[1]) or capacity;local previous=tonumber(values[2]) or now
now=math.max(now,previous)
tokens=math.min(capacity,tokens+(now-previous)/interval)
local allowed=0;if tokens>=1 then tokens=tokens-1;allowed=1 end
redis.call('HSET',KEYS[1],'tokens',tokens,'updated',now)
redis.call('PEXPIRE',KEYS[1],math.ceil(capacity*interval))
return allowed
'''
SLIDING_WINDOW='''
local t=redis.call('TIME');local now=tonumber(ARGV[3]);if now<0 then now=t[1]*1000+math.floor(t[2]/1000) end
local window=tonumber(ARGV[2]);redis.call('ZREMRANGEBYSCORE',KEYS[1],'-inf',now-window)
local allowed=0
if redis.call('ZCARD',KEYS[1])<tonumber(ARGV[1]) then redis.call('ZADD',KEYS[1],now,ARGV[4]);allowed=1 end
redis.call('PEXPIRE',KEYS[1],window)
return allowed
'''

class RateLimitUnavailable(RuntimeError):pass

class RedisLimiter:
    def __init__(self,client,*,algorithm='token_bucket',capacity=60,interval_ms=1000,clock_ms=None):
        if algorithm not in ('token_bucket','sliding_window'):raise ValueError('Unknown algorithm')
        if type(capacity) is not int or not 1<=capacity<=100000:raise ValueError('Invalid capacity')
        if type(interval_ms) is not int or not 1<=interval_ms<=86400000:raise ValueError('Invalid interval')
        self.client,self.algorithm,self.capacity,self.interval,self.clock=client,algorithm,capacity,interval_ms,clock_ms
    async def allow(self,tenant):
        key='nexus:rate:'+self.algorithm+':'+hashlib.sha256(tenant.encode()).hexdigest()
        now=-1 if self.clock is None else self.clock()
        script=TOKEN_BUCKET if self.algorithm=='token_bucket' else SLIDING_WINDOW
        try:return bool(await self.client.eval(script,1,key,self.capacity,self.interval,now,uuid.uuid4().hex))
        except Exception:raise RateLimitUnavailable('Rate limiting unavailable') from None
