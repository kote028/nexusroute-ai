"""Optional Redis rate-limited entrypoint; accounting is still local SQLite."""
import os
from contextlib import asynccontextmanager
from redis.asyncio import Redis
from .app import create_app
from .rate_limit import RedisLimiter

def build():
    url=os.environ['NEXUS_REDIS_URL']
    client=Redis.from_url(url,socket_timeout=2,socket_connect_timeout=2)
    limiter=RedisLimiter(client,algorithm=os.getenv('NEXUS_RATE_ALGORITHM','token_bucket'),capacity=int(os.getenv('NEXUS_RATE_CAPACITY','60')),interval_ms=int(os.getenv('NEXUS_RATE_INTERVAL_MS','1000')))
    app=create_app(limiter=limiter)
    original=app.router.lifespan_context
    @asynccontextmanager
    async def lifespan(app):
        try:
            async with original(app):yield
        finally:await client.aclose()
    app.router.lifespan_context=lifespan
    return app
