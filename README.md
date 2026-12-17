# TASKING

**An AI employee for every device.** Describe the outcome in one sentence or speak naturally. TASKING turns intent into a plan, coordinates approved tools, verifies work, and reports what actually happened.

> Ambition: build a trusted, cross-device AI work platform that can serve individuals and teams worldwide. A billion-dollar valuation is an aspiration, not a guaranteed outcome; it must be earned through product quality, adoption, retention, defensibility, and revenue.

## Product experience

- **One prompt, one employee:** natural-language requests instead of complex workflows.
- **Voice or text:** responsive web app designed for phones, tablets, laptops, and desktops.
- **Installable:** Progressive Web App (PWA); native wrappers can follow when justified.
- **Plan before action:** clear goals, steps, risks, and expected deliverables.
- **Human control:** consequential actions require explicit approval.
- **Proof of work:** every action should have an auditable result; never report success without evidence.
- **Extensible tools:** connector architecture for GitHub, email, calendars, documents, browsers, and business systems.
- **Self-improving operations:** measure failures, latency, cost, and user corrections; improve through reviewed evaluations, not uncontrolled self-modification.

## Current repository status

This first foundation release provides:
- A responsive PWA interface with text input and browser speech-to-text where supported.
- A FastAPI service with health, configuration, chat-planning, and task-history endpoints.
- A provider-configurable LLM planner using an OpenAI-compatible API.
- Persistent local task records and a plan-only safety boundary.
- Docker-based local startup and a CI workflow.

**Important:** this is an early prototype foundation, not a production-hardened service or finished autonomous employee. This release plans and tracks work; it does not yet execute arbitrary computer actions or external integrations. Tool execution, a real approval service, identity, multi-tenant cloud storage, and verified connectors are subsequent milestones.

## Run locally

Requirements: Python 3.11+ and pip.

```bash
cp backend/.env.example backend/.env
# Edit backend/.env and add your model-provider key.
python -m venv .venv
# Windows: .venv\Scripts\activate
# macOS/Linux: source .venv/bin/activate
pip install -r backend/requirements-dev.txt
uvicorn backend.app:app --reload --host 0.0.0.0 --port 8000
```

Open http://localhost:8000. To use another device on the same Wi-Fi, open `http://<computer-LAN-IP>:8000` on that device. For internet access, deploy behind HTTPS and configure authentication; do not expose a development server directly to the public internet.

## Configure the model

Set these values in `backend/.env`:

- `TASKING_LLM_API_KEY`: provider API key.
- `TASKING_LLM_BASE_URL`: optional OpenAI-compatible API base URL.
- `TASKING_LLM_MODEL`: model identifier supported by that provider.
- `TASKING_API_TOKEN`: required when `TASKING_ENV=production`.
- `TASKING_DATABASE_PATH`: local SQLite file path for this starter.

Never commit real credentials. Use deployment secrets or a secret manager.

## Tests

Install the development dependencies and run the API test suite:

```bash
pip install -r backend/requirements-dev.txt
pytest -q
```

## Deployment boundary

This starter uses one shared bearer token (when configured) and one task database. It does not yet provide user accounts, per-user authorization, tenant isolation, or production-grade session management. Treat it as a private single-workspace prototype only. Do not share one token across customers or expose it as a public multi-tenant SaaS. Add identity, tenant-scoped storage, managed secrets, HTTPS, rate limits, monitoring, backups, and a security review before opening access to other users.

## Docker

```bash
docker compose up --build
```

Open http://localhost:8000. Set secrets through the deployment environment before production use.

## Product principles

1. User intent is the source of truth; ask a concise question when a task cannot be safely understood.
2. Read-only work can be automated when permissions allow; external, financial, destructive, or public actions require approval.
3. Least privilege, tenant isolation, encryption, auditability, and revocable access are release requirements.
4. The agent must distinguish planned, attempted, completed, and verified work.
5. The system must fail closed when permissions, tools, or verification are unavailable.
6. No hidden background work: provide a task state and a user-visible record for every accepted request.

## Roadmap

See [docs/ROADMAP.md](docs/ROADMAP.md), [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md), and [docs/SECURITY_MODEL.md](docs/SECURITY_MODEL.md).

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md). All changes should include tests, threat-model consideration, and documented behavior.

---
Built in public by **artclass11**. Project codename: **TASKING**.
