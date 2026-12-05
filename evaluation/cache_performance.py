"""Paired cache benchmark through the ASGI chat endpoint and SQLite ledger."""
import asyncio
import json
import os
import platform
import random
import statistics
import tempfile
import time
from pathlib import Path

import httpx

from evaluation.statistics import bootstrap_mean


def workload():
    prompts = []
    for number in range(11, 27):
        alternate = number + 37
        for prompt in [f"{number}+{alternate}", f"Calculate {alternate} + {number}?",
                       f"{number}+{alternate}", f"Calculate {number}+{alternate}"]:
            prompts.append((prompt, str(number + alternate)))
    random.Random(57).shuffle(prompts)
    return prompts


async def measure(create_app, db_path, enabled, prompts):
    app = create_app(db_path=str(db_path), keys={"trial": "trial"})
    elapsed = 0
    peak = 0
    cost = 0
    headers = {"Authorization": "Bearer trial"}
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app),
                                 base_url="http://gateway", headers=headers) as client:
        for prompt, expected in prompts:
            body = {"messages": [{"role": "user", "content": prompt}], "model": "mock-small",
                    "max_tokens": 8, "semantic_cache": enabled}
            start = time.perf_counter()
            response = await client.post("/v1/chat/completions", json=body)
            elapsed += time.perf_counter() - start
            response.raise_for_status()
            result = response.json()
            if result["choices"][0]["message"]["content"] != expected:
                raise AssertionError("Gateway returned an incorrect arithmetic answer")
            cost += result["routing"]["actual_cost_microusd"]
            peak = max(peak, app.state.cache.stats()["stored_bytes"])
        budget = (await client.get("/api/budget")).json()
        if budget["spent_microusd"] != cost or budget["requests"] != len(prompts):
            raise AssertionError("Ledger disagrees with request receipts")
    stats = app.state.cache.stats()
    return {"seconds": elapsed, "req_per_second": len(prompts) / elapsed,
            "peak_payload_bytes": peak, "lookup_hits": stats["hits"], "lookup_misses": stats["misses"],
            "spent_microusd": cost, "answers_correct": len(prompts)}


async def run(directory):
    # backend.app constructs its default app at import time.
    os.environ.pop("NEXUS_POSTGRES_DSN", None)
    os.environ["NEXUS_DB"] = str(directory / "default.sqlite3")
    os.environ["NEXUS_CACHE_TTL_SECONDS"] = "60"
    from backend.app import create_app

    prompts = workload()
    trials = []
    for pair in range(8):
        trial = {}
        for mode in (["off", "on"] if pair % 2 == 0 else ["on", "off"]):
            trial[mode] = await measure(create_app, directory / f"{pair}-{mode}.sqlite3",
                                        mode == "on", prompts)
        trials.append(trial)
    throughput = [t["on"]["req_per_second"] - t["off"]["req_per_second"] for t in trials]
    spend_off = sum(t["off"]["spent_microusd"] for t in trials)
    spend_on = sum(t["on"]["spent_microusd"] for t in trials)
    cpu = next((line.split(":", 1)[1].strip() for line in Path("/proc/cpuinfo").read_text().splitlines()
                if line.startswith("model name")), platform.machine())
    return {"provider": "mock-small", "workload_seed": 57, "requests_per_trial": len(prompts),
            "cpu": cpu, "linux": platform.release(), "python": platform.python_version(),
            "simulated_savings_microusd": spend_off - spend_on,
            "simulated_savings_fraction": 1 - spend_on / spend_off,
            "mean_req_per_second": {m: statistics.mean(t[m]["req_per_second"] for t in trials)
                                    for m in ["off", "on"]},
            "paired_mean_throughput_delta": statistics.mean(throughput),
            "paired_bootstrap_ci95_delta": bootstrap_mean(throughput, seed=57, replicates=10000),
            "paired_trials": trials}


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp:
        print(json.dumps(asyncio.run(run(Path(tmp))), indent=2))
