"""Run core branch coverage with a fresh isolated Unix-socket PostgreSQL cluster."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

CORE = ['providers', 'registry', 'compute', 'optimizer', 'ledger', 'postgres_ledger']
ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'experiments/coverage'


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as temp:
        db = Path(temp) / 'data'
        subprocess.run(['initdb', '-D', str(db), '-A', 'trust', '--encoding=UTF8', '--no-locale'], check=True, stdout=subprocess.DEVNULL)
        subprocess.run(['pg_ctl', '-D', str(db), '-l', temp + '/log', '-o', f"-k {temp} -h '' -p 55432", 'start'], check=True)
        try:
            env = dict(os.environ, NEXUS_TEST_POSTGRES_DSN=f'dbname=postgres host={temp} port=55432', COVERAGE_FILE=temp+'/.coverage')
            command = [sys.executable, '-m', 'coverage']
            include = ','.join(f'backend/{name}.py' for name in CORE)
            subprocess.run(command+['run','--branch','--include',include,'-m','unittest','discover','-s','tests','-q'], cwd=ROOT, env=env, check=True)
            subprocess.run(command+['json','-o',str(OUT/'core.json')], cwd=ROOT, env=env, check=True)
        finally:
            subprocess.run(['pg_ctl','-D',str(db),'stop'],check=True)
    report = json.loads((OUT/'core.json').read_text())
    assert set(report['files']) == {f'backend/{name}.py' for name in CORE}
    print(report['totals'])

if __name__=='__main__': main()
