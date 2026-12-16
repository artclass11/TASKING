# TASKING Architecture

## Current starter

The initial implementation is a same-origin PWA plus FastAPI service. It persists task requests in a local SQLite ledger and uses an OpenAI-compatible model endpoint to produce structured plans. The execution flag is deliberately disabled.

## Target architecture

```text
Mobile / Tablet / Desktop PWA
            |
      HTTPS + Identity
            |
     API Gateway / BFF
            |
   Tenant & Policy Service
            |
   Task Orchestrator / State Machine
      |          |           |
   Planner   Approval UI   Audit Log
      |
   Connector Runtime / Tool Gateway
   |      |       |        |
 GitHub  Email  Calendar  Files / CRM / ERP
      |
  Sandboxed Workers + Durable Queue
      |
 Verification / Evidence Collector
      |
 PostgreSQL + Object Storage + Search
```

## Core services

- **Client:** installable PWA first; native iOS/Android shells only when device APIs or distribution justify the cost.
- **Identity:** OIDC/passkeys, multi-factor support, workspace membership, session revocation.
- **API:** authenticated, rate-limited endpoints with schema validation and tenant scoping.
- **Orchestrator:** durable task state machine; idempotency keys; retries with bounded backoff; cancellation and compensation.
- **Planner:** provider-neutral model adapter; structured plans; evaluation and policy checks.
- **Tool gateway:** typed tool schemas, connector credentials, scopes, allowlists, quotas, and per-tool policies.
- **Approval service:** binds an approval to an exact action payload, target, and expiry. Any material payload change invalidates approval.
- **Workers:** isolated, short-lived execution environments. No unrestricted host shell or ambient credentials.
- **Verification:** inspect resulting state in the source system and attach evidence to the task.
- **Storage:** PostgreSQL for tenant/task state; object storage for artifacts; optional vector and full-text retrieval with access controls.
- **Observability:** traces, structured logs, metrics, per-task cost and latency, alerting, and redacted audit records.

## Task lifecycle

`received -> planning -> planned -> waiting_approval -> queued -> running -> verifying -> succeeded`

Alternate terminal or recovery states include `needs_clarification`, `blocked`, `failed`, `cancelled`, and `compensation_required`.

A successful state must mean the intended outcome was checked, not merely that a tool returned HTTP 200.

## Execution rules

1. Planning and execution are separate capabilities.
2. Every tool declares input/output schemas, risk class, required scopes, idempotency behavior, and verification strategy.
3. Read operations may run automatically within granted permissions.
4. External writes, messages, publishing, purchases, financial actions, deletion, and permission changes require explicit approval by default.
5. The runtime passes only the credentials needed for the selected connector.
6. Retries must not duplicate non-idempotent side effects.
7. A task can never claim completion without source-system evidence.
8. Model output is untrusted input; policy enforcement lives in deterministic code.

## Deployment evolution

- **Developer preview:** one container, local SQLite, one configured model.
- **Private beta:** managed PostgreSQL, HTTPS, identity, backups, rate limiting, durable queue, logs, and a narrow set of verified connectors.
- **Team SaaS:** tenant isolation, connector credential vault, worker pool, quotas, billing, admin and audit capabilities.
- **Enterprise:** SSO/SCIM, customer-managed keys where feasible, data retention controls, regional deployment, policy packs, and compliance evidence.

GitHub is the source-control and CI/CD home. It is not, by itself, an always-on production runtime.
