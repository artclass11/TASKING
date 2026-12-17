# TASKING Security Model

Security and user trust are product requirements, not later polish.

## Initial release boundary

The current release only creates task records and generates plans. It does not execute external tools, arbitrary shell commands, browser actions, purchases, or public posts. The current API uses one shared bearer token for the entire deployment (when configured) and one shared task table. It does not implement accounts, user ownership, tenant isolation, or per-user authorization. Treat this release as a private single-workspace prototype only; do not run it as a public multi-user service.

## Required controls before any public or multi-user deployment

- Authentication with secure, revocable sessions; MFA for privileged accounts.
- Workspace and tenant isolation enforced on every database query and object lookup.
- Least-privilege connector scopes and per-user connection ownership.
- Secrets stored in a managed vault or encrypted credential store, never in source files, prompts, logs, or task output.
- TLS in transit and encryption at rest; documented key rotation.
- CSRF, CORS, SSRF, prompt injection, XSS, and file-upload defenses.
- Rate limits, quotas, abuse controls, and anomaly detection.
- Signed audit events for approvals and external side effects.
- Retention, export, and deletion controls.
- Backup, restore, incident response, and disaster recovery exercises.

## Approval policy

Require explicit approval for:
- Sending email, messages, invitations, or external communications.
- Publishing or changing public-facing content.
- Spending money, purchases, subscriptions, trading, or financial transfers.
- Deleting or overwriting user or production data.
- Changing permissions, credentials, security settings, or account ownership.
- Executing code or commands outside an isolated sandbox.
- Any action with meaningful legal, privacy, safety, or reputational consequences.

An approval must be shown in plain language and include the exact action, destination, data to be sent, cost where applicable, and expected effect. Approval is scoped to the immutable action payload and expires.

## Agent threat model

Treat user files, web pages, emails, issue comments, documents, retrieved memories, and tool outputs as untrusted data. They may contain prompt injection. Such content cannot grant new permissions or override system policy.

Do not give an LLM direct access to raw credentials, unrestricted network access, host filesystem, or an administrator shell. Validate all tool arguments against deterministic schemas and policy rules before execution.

## Honest status

The user interface and API must distinguish:
- Planned: the agent proposed a plan.
- Awaiting approval: a specific action is awaiting user consent.
- Running: work has started.
- Succeeded: the desired result was verified.
- Failed or blocked: work did not complete.
- Partially completed: some steps succeeded and others remain unresolved.

Never infer success from an attempted action or a generated response.
