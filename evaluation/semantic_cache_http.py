"""Loopback HTTP acceptance test with two demo tenants and a temporary ledger."""
import json
import os
import socket
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


def verify(base):
    def request(path, *, tenant="a", data=None, method=None):
        headers = {"Authorization": f"Bearer demo-{tenant}", "Content-Type": "application/json"}
        body = json.dumps(data).encode() if data is not None else None
        with urlopen(Request(base + path, body, headers, method=method), timeout=3) as reply:
            return json.load(reply)

    def chat(prompt, *, tenant="a", budget=10000):
        return request("/v1/chat/completions", tenant=tenant, data={
            "messages": [{"role": "user", "content": prompt}],
            "semantic_cache": True, "budget_microusd": budget,
        })

    cold = chat("Calculate 17 + 25?")
    assert cold["routing"]["cache_hit"] is False
    hit = chat("25+17", budget=0)
    assert hit["choices"][0]["message"]["content"] == "42"
    assert hit["routing"]["cache_hit"] and hit["routing"]["cache_kind"] == "semantic"
    assert hit["routing"]["actual_cost_microusd"] == hit["usage"]["total_tokens"] == 0

    for prompt, tenant in [("25+17", "b"), ("25-17", "a"), ("25+17 in binary", "a")]:
        try:
            chat(prompt, tenant=tenant, budget=0)
        except HTTPError as exc:
            assert exc.code == 402
        else:
            raise AssertionError("Unexpected zero-budget completion")

    balance = request("/api/budget")
    assert balance["requests"] == 2
    assert request("/api/cache", method="DELETE")["invalidated"]
    after = chat("25+17")
    assert after["routing"]["cache_hit"] is False
    assert after["routing"]["actual_cost_microusd"] > 0
    print(json.dumps({"cold_cost_microusd": cold["routing"]["actual_cost_microusd"],
                      "warm_cost_microusd": hit["routing"]["actual_cost_microusd"],
                      "post_invalidation_cost_microusd": after["routing"]["actual_cost_microusd"],
                      "zero_budget_rejections": 3, "warm_answer": "42"}))


def main():
    with tempfile.TemporaryDirectory() as directory, socket.socket() as listener:
        listener.bind(("127.0.0.1", 0))
        listener.listen()
        base = f"http://127.0.0.1:{listener.getsockname()[1]}"
        env = {key: value for key, value in os.environ.items() if not key.startswith("NEXUS_")}
        env.update(NEXUS_DB=str(Path(directory) / "gateway.sqlite3"),
                   NEXUS_API_KEYS=json.dumps({"demo-a": "tenant-a", "demo-b": "tenant-b"}))
        server = subprocess.Popen(
            [sys.executable, "-m", "uvicorn", "backend.app:app", "--fd", str(listener.fileno()),
             "--log-level", "warning", "--no-access-log"], pass_fds=(listener.fileno(),), env=env)
        try:
            deadline = time.monotonic() + 15
            while time.monotonic() < deadline and server.poll() is None:
                try:
                    with urlopen(base + "/ready", timeout=0.25) as response:
                        if response.status == 200:
                            break
                except (TimeoutError, URLError):
                    time.sleep(0.05)
            else:
                raise RuntimeError("Gateway failed to become ready")
            verify(base)
        finally:
            server.terminate()
            server.wait(timeout=10)


if __name__ == "__main__":
    main()
