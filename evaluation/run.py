"""Run with python -m evaluation.run --count 5000 --output experiments/offline."""
import argparse
import asyncio
import hashlib
import json
import platform
import os
import time
from pathlib import Path
from backend.providers import MockProvider, route
from evaluation.dataset import generate
from evaluation.statistics import bootstrap_mean, paired_difference, percentile, pareto_frontier

async def run(count, output):
    output.mkdir(parents=True, exist_ok=True)
    cases = list(generate(count))
    dataset_text = ''.join(json.dumps(c,sort_keys=True)+'\n' for c in cases)
    (output/'dataset.jsonl').write_text(dataset_text)
    policies = {'cheapest':'minimum_cost','strongest':'maximum_quality','rules':'balanced'}
    records = []
    provider = MockProvider()
    for case in cases:
        for policy, mode in policies.items():
            start = time.perf_counter_ns()
            model, metadata = route(case['prompt'],'auto',mode)
            routing_ms = (time.perf_counter_ns()-start)/1e6
            answer = await provider.complete(case['prompt'],64)
            duration_ms = (time.perf_counter_ns()-start)/1e6
            # Whitespace accounting matches the offline gateway, not a tokenizer.
            units = len(case['prompt'].split()) + len(answer.split())
            records.append(dict(case_id=case['id'],policy=policy,model=model.id,
                correct=answer.strip()==case['answer'],answer=answer,
                simulated_cost=units*model.price_per_token,accounting_units=units,
                routing_ms=routing_ms,duration_ms=duration_ms))
    (output/'raw.jsonl').write_text(''.join(json.dumps(r)+'\n' for r in records))
    summary = {}
    for policy in policies:
        rows = [r for r in records if r['policy']==policy]
        quality = [int(r['correct']) for r in rows]
        summary[policy] = dict(n=len(rows),accuracy=sum(quality)/len(rows),
            accuracy_ci95=bootstrap_mean(quality),simulated_cost=sum(r['simulated_cost'] for r in rows),
            mean_routing_ms=sum(r['routing_ms'] for r in rows)/len(rows),
            routing_p95_ms=percentile([r['routing_ms'] for r in rows],.95),
            end_to_end_p50_ms=percentile([r['duration_ms'] for r in rows],.5),
            end_to_end_p95_ms=percentile([r['duration_ms'] for r in rows],.95),
            end_to_end_p99_ms=percentile([r['duration_ms'] for r in rows],.99))
    baseline = [int(r['correct']) for r in records if r['policy']=='strongest']
    paired = {p:paired_difference([int(r['correct']) for r in records if r['policy']==p],baseline) for p in policies if p!='strongest'}
    result = dict(kind='synthetic_mock_only',hardware=dict(platform=platform.platform(),processor=next((line.split(':',1)[1].strip() for line in Path('/proc/cpuinfo').read_text().splitlines() if line.startswith('model name')), platform.processor()),logical_cpus=os.cpu_count(),python=platform.python_version()),
        dataset=dict(version='original-arithmetic-v1',seed=20261204,count=count,sha256=hashlib.sha256(dataset_text.encode()).hexdigest()),
        bootstrap=dict(seed=42,replicates=500,method='percentile paired where applicable'),
        policies=summary,paired_accuracy_difference=paired,
        limitations=['Identical deterministic arithmetic providers; no real-model quality comparison.',
        'Sequential in-process measurements exclude HTTP, database, frontend and real inference.',
        'Fixed policy ordering and shared host load may bias tiny latency measurements; no latency confidence intervals.',
        'Synthetic tariffs 1/5 per whitespace accounting unit; not dollars or real savings.',
        'One narrow task family; not 5000 diverse benchmark examples.'])
    (output/'summary.json').write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps(result,indent=2))

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--count',type=int,default=5000)
    parser.add_argument('--output',type=Path,default=Path('experiments/offline'))
    args=parser.parse_args()
    asyncio.run(run(args.count,args.output))
