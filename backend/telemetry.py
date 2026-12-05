"""Process-local HTTP metrics and sanitized correlation events.

No OpenTelemetry SDK/exporter integration is claimed. Expose render() only behind
administrator authentication: aggregate service metrics are not tenant scoped.
Streaming duration runs until completion, failure or cancellation, not first token.
"""
import asyncio
from collections import defaultdict
import json
import logging
import threading
import time
import uuid

ROUTES=frozenset({'/health','/ready','/v1/models','/api/budget','/api/overview','/api/cache',
 '/api/routing/preview','/v1/chat/completions','/v1/local/chat/completions','/metrics','/api/metrics'})
METHODS=frozenset({'GET','POST','PUT','PATCH','DELETE','HEAD','OPTIONS'})
BUCKETS=(.005,.01,.025,.05,.1,.25,.5,1.,2.5,5.,10.,30.,120.)
CONTENT_TYPE='text/plain; version=0.0.4; charset=utf-8'

class MetricsRegistry:
    def __init__(self):
        self._lock=threading.Lock()
        self._requests=defaultdict(int);self._durations={};self._inflight=0
    def begin(self):
        with self._lock:self._inflight+=1
    def observe(self,method,path,status,duration):
        method=method if method in METHODS else 'OTHER'
        path=path if path in ROUTES else 'other'
        status=str(status) if type(status) is int and 100<=status<=599 else '500'
        duration=max(0.,duration)
        with self._lock:
            self._inflight-=1
            self._requests[(method,path,status)]+=1
            row=self._durations.setdefault((method,path),[0,0.,[0]*len(BUCKETS)])
            row[0]+=1;row[1]+=duration
            for i,upper in enumerate(BUCKETS):
                if duration<=upper:row[2][i]+=1
    def render(self):
        lines=['# HELP nexus_http_requests_total Completed requests including cancelled/failed requests.',
               '# TYPE nexus_http_requests_total counter',
               '# HELP nexus_http_request_duration_seconds Request duration including stream delivery.',
               '# TYPE nexus_http_request_duration_seconds histogram',
               '# HELP nexus_http_inflight_requests Currently active requests.',
               '# TYPE nexus_http_inflight_requests gauge']
        with self._lock:
            lines.append(f'nexus_http_inflight_requests {self._inflight}')
            for (method,path,status),count in sorted(self._requests.items()):
                labels=f'method="{method}",route="{path}",status="{status}"'
                lines.append(f'nexus_http_requests_total{{{labels}}} {count}')
            for (method,path),(count,total,buckets) in sorted(self._durations.items()):
                labels=f'method="{method}",route="{path}"'
                for upper,value in zip(BUCKETS,buckets):
                    lines.append(f'nexus_http_request_duration_seconds_bucket{{{labels},le="{upper:g}"}} {value}')
                lines.append(f'nexus_http_request_duration_seconds_bucket{{{labels},le="+Inf"}} {count}')
                lines.append(f'nexus_http_request_duration_seconds_count{{{labels}}} {count}')
                lines.append(f'nexus_http_request_duration_seconds_sum{{{labels}}} {total:.9f}')
        return '\n'.join(lines)+'\n'

class MetricsMiddleware:
    def __init__(self,app,registry,clock=time.monotonic,logger=None):
        self.app,self.registry,self.clock=app,registry,clock
        self.logger=logger or logging.getLogger('nexus.http')
    async def __call__(self,scope,receive,send):
        if scope['type']!='http':return await self.app(scope,receive,send)
        request_id=uuid.uuid4().hex
        scope.setdefault('state',{})['request_id']=request_id
        method=scope.get('method','OTHER');method=method if method in METHODS else 'OTHER'
        route=scope.get('path','');route=route if route in ROUTES else 'other'
        started=self.clock();status=500;outcome='failed';self.registry.begin()
        async def wrapped_send(message):
            nonlocal status
            if message['type']=='http.response.start':
                status=message['status']
                message={**message,'headers':[(k,v) for k,v in message.get('headers',[]) if k.lower()!=b'x-request-id']+[(b'x-request-id',request_id.encode())]}
            await send(message)
        try:
            await self.app(scope,receive,wrapped_send)
            outcome='completed'
        except asyncio.CancelledError:
            status=499;outcome='cancelled';raise
        except BaseException:
            status=500;raise
        finally:
            elapsed=max(0.,self.clock()-started)
            self.registry.observe(method,route,status,elapsed)
            # No URL/query, header, prompt, exception text, response or identity.
            self.logger.info(json.dumps({'event':'http_request','request_id':request_id,'method':method,
                'route':route,'status':status,'outcome':outcome,'duration_ms':round(elapsed*1000,3)},separators=(',',':')))
