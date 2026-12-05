# NexusRoute AI
An offline-first inference gateway prototype for exploring budget-constrained model routing. It reserves integer credits before dispatch, routes requests to deterministic mock models, reconciles usage, and exposes an OpenAI-shaped API and Next.js console.

**Status: working vertical slice under active development, not the completed production platform.** The default profile uses simulated prices and answers. The optional local profile runs Ollama. See IMPLEMENTATION_STATUS.md for unimplemented requirements.

## Run locally
```sh
python -m venv .venv
. .venv/bin/activate
pip install -r requirements.txt -r ml/requirements.txt
python -m uvicorn backend.app:app --host 127.0.0.1 --port 8000
```
In another terminal:
```sh
cd frontend
npm ci
npm run dev
```
Open http://localhost:3000. Offline development key: `demo-key`. API schema: http://127.0.0.1:8000/docs. Example prompt: `Calculate 12 + 7`.

## Verify
```sh
python -m unittest discover -s tests -v
python -m unittest discover -s evaluation -v
cd frontend && npm run build
```

Architecture and diagrams: ARCHITECTURE.md. API: API_REFERENCE.md. Security: SECURITY.md and THREAT_MODEL.md. Container setup: DEPLOYMENT.md. Raw benchmark results: experiments/offline/. The 5,000-example arithmetic smoke benchmark is not evidence of real LLM quality or savings; read BENCHMARK_REPORT.md before citing it.

The monorepo separates backend/, frontend/, evaluation/, experiments/, and infra/. Public deployment is pending. MIT licensed.

## Real local model mode
With Ollama running and `llama3:8b` installed, launch the backend with:
```sh
NEXUS_MODEL_REGISTRY=config/models.local.example.json python -m uvicorn backend.app:app --host 127.0.0.1 --port 8000
```
The model registry includes the zero-tariff local model. Local inference uses actual machine resources and provider-reported token usage. Mock balances/prices are demonstration accounting. Reproduce the recorded local API smoke using `python -m scripts.local_gateway_smoke`.

## Playground
![Verified mock arithmetic completion and settlement metadata in Chromium](experiments/browser/playground.png)

[Interview guide](docs/INTERVIEW_GUIDE.md) · [Verified portfolio achievements](docs/RESUME_BULLETS.md) · [Measured core coverage](experiments/coverage/README.md)
