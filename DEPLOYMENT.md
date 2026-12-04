# Deployment
Local backend: `python -m uvicorn backend.app:app --host 127.0.0.1 --port 8000`.
Local frontend: `cd frontend && npm install && npm run dev`.
Container configuration: `docker compose up --build`. This configuration is local-only, binds loopback, and uses a public offline demo credential. Container builds have not yet been verified. SQLite storage persists in a named volume.

No public deployment URL exists. A container host, account access and operational configuration remain required. Do not publish this demo with public demo authentication. PostgreSQL/Redis deployment, Kubernetes, Terraform, managed secrets, TLS, resource tuning, monitoring and load validation remain unfinished. Sites Worker hosting does not execute this Python backend.
