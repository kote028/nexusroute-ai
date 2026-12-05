"""Run the built frontend with Chromium + chromedriver, using the W3C WebDriver API."""
import base64
import json
import os
from pathlib import Path
import socket
import subprocess
import sys
import tempfile
import time
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'experiments/browser'


def request(url, method='GET', data=None):
    body = None if data is None else json.dumps(data).encode()
    req = Request(url, data=body, method=method, headers={'Content-Type': 'application/json'})
    with urlopen(req, timeout=20) as response:
        return json.load(response)


def wait_for(fn, description):
    last = None
    until = time.monotonic() + 20
    while time.monotonic() < until:
        try:
            if fn(): return
        except Exception as exc:
            last = exc
        time.sleep(.1)
    raise RuntimeError(f'Timeout: {description}') from last


def ports(count):
    sockets = [socket.socket() for _ in range(count)]
    try:
        for sock in sockets: sock.bind(('127.0.0.1', 0))
        return [sock.getsockname()[1] for sock in sockets]
    finally:
        for sock in sockets: sock.close()


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    api, web, driver = ports(3)
    driver_url = f'http://127.0.0.1:{driver}'
    children = []; session = None
    with tempfile.TemporaryDirectory() as tmp:
        env = dict(os.environ, NEXUS_DB=tmp+'/ledger.db', NEXUS_API_KEYS='{"demo-key":"browser"}', GATEWAY_URL=f'http://127.0.0.1:{api}')
        for name in ['NEXUS_POSTGRES_DSN','NEXUS_MODEL_REGISTRY']: env.pop(name, None)
        try:
            for cmd, cwd in [([sys.executable,'-m','uvicorn','backend.app:app','--port',str(api)],ROOT), (['node','node_modules/next/dist/bin/next','start','-H','127.0.0.1','-p',str(web)],ROOT/'frontend'), (['chromedriver',f'--port={driver}'],ROOT)]:
                children.append(subprocess.Popen(cmd,cwd=cwd,env=env,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL))
            wait_for(lambda: request(driver_url+'/status')['value']['ready'], 'driver readiness')
            wait_for(lambda: request(env['GATEWAY_URL']+'/ready')['status']=='ready', 'gateway readiness')
            wait_for(lambda: urlopen(f'http://127.0.0.1:{web}',timeout=1).close() is None, 'frontend readiness')
            caps={'browserName':'chrome','goog:chromeOptions':{'binary':'/usr/bin/chromium','args':['--headless=new','--disable-dev-shm-usage','--window-size=1440,1000',f'--user-data-dir={tmp}/profile']}}
            result=request(driver_url+'/session','POST',{'capabilities':{'alwaysMatch':caps}})['value']
            session=driver_url+'/session/'+result['sessionId']
            def execute(script,*args):return request(session+'/execute/sync','POST',{'script':script,'args':args})['value']
            def click(text): execute("const b=[...document.querySelectorAll('button')].find(b=>b.textContent.trim()===arguments[0]);if(!b||b.disabled)throw Error('Button unavailable');b.click()",text)
            def text(selector):return execute('return document.querySelector(arguments[0])?.textContent || ""',selector)
            request(session+'/url','POST',{'url':f'http://127.0.0.1:{web}'})
            wait_for(lambda:'connected' in text('summary'), 'authenticated overview')
            click('Light theme');wait_for(lambda:execute('return !!document.querySelector(".theme-light")'),'light theme');click('Dark theme')
            click('Playground')
            execute("const e=document.querySelector('#response-cache');e.value='arithmetic';e.dispatchEvent(new Event('change',{bubbles:true}));")
            click('Run inference');wait_for(lambda:text('.response').strip()=='42','SSE answer');wait_for(lambda:'actual_cost_microusd' in text('.trace'),'settled metadata')
            (OUT/'playground.png').write_bytes(base64.b64decode(request(session+'/screenshot')['value']))
            execute("const e=document.querySelector('#budget');Object.getOwnPropertyDescriptor(HTMLInputElement.prototype,'value').set.call(e,'1');e.dispatchEvent(new Event('input',{bubbles:true}));")
            def set_prompt(value):
                execute("const e=document.querySelector('#prompt');Object.getOwnPropertyDescriptor(HTMLTextAreaElement.prototype,'value').set.call(e,arguments[0]);e.dispatchEvent(new Event('input',{bubbles:true}));",value)
            set_prompt('25+17')
            click('Run inference')
            wait_for(lambda:json.loads(text('.trace')).get('routing',{}).get('cache_hit') is True,'equivalent cache hit')
            assert json.loads(text('.trace'))['usage']['total_tokens']==0
            wait_for(lambda:execute("return [...document.querySelectorAll('button')].some(b=>b.textContent==='Run inference'&&!b.disabled)"),'completed cached request')
            set_prompt('25-17')
            click('Run inference');wait_for(lambda:'budget exceeded' in text('[role=alert]').lower(),'budget refusal')
            click('Budgets');ledger=json.loads(text('.trace'));assert ledger['requests']==2 and ledger['reserved_microusd']==0 and ledger['spent_microusd']>0,ledger
            click('Model registry');wait_for(lambda:'mock-small' in text('table'),'registry');click('Developer portal');wait_for(lambda:'curl' in text('.trace'),'portal example')
            click('Benchmark analytics');wait_for(lambda:'2300' in text('table'),'measured p95 latency')
            click('Observability');wait_for(lambda:'healthy' in text('main'),'observed provider health')
            (OUT/'report.json').write_text(json.dumps({'browser':result['capabilities']['browserVersion'],'checks':['authenticated overview','theme toggle','streamed mock arithmetic','settlement metadata','request budget refusal','equivalent arithmetic cache hit with zero usage','charged completion and free receipt after refusal','model registry','developer portal','measured HTTP load report','provider observations'],'answer':'42','ledger':{k:ledger[k] for k in ['requests','reserved_microusd','spent_microusd']},'limitations':['Single desktop Chromium session and deterministic mock inference; mobile, keyboard accessibility, cancellation and local-provider UI remain untested.']},indent=2)+'\n')
            print('Browser smoke passed')
        finally:
            if session:
                try: request(session,'DELETE')
                except Exception: pass
            for child in reversed(children):
                child.terminate();child.wait(timeout=10)

if __name__=='__main__': main()
