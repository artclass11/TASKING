# TASKING Roadmap

Roadmap items are goals, not claims of completed functionality.

## Phase 0 — Foundation (this release)
- [x] Empty repository initialized.
- [x] Responsive PWA shell for phones and desktop browsers.
- [x] Browser speech-to-text where supported.
- [x] FastAPI service and persistent local task ledger.
- [x] Structured LLM planning endpoint.
- [x] Plan-only safety boundary and honest execution status.
- [x] Docker starter and CI syntax check.
- [ ] Automated tests and deployment smoke tests.

## Phase 1 — Trustworthy personal assistant
- [ ] Proper account creation, passkeys/OIDC, sessions, and recovery.
- [ ] PostgreSQL schema and migrations.
- [ ] Durable task state machine, event history, retries, cancellation, and idempotency.
- [ ] Immutable approval records and review UI.
- [ ] First read-only integrations: GitHub, calendar, and email metadata.
- [ ] First low-risk write integrations with explicit approval.
- [ ] Verification evidence and downloadable task reports.
- [ ] Mobile PWA installation and usability testing on real devices.

## Phase 2 — Professional AI employee
- [ ] Connector SDK and isolated tool runtime.
- [ ] Browser automation with domain allowlists and action-level permissions.
- [ ] File and document workflows.
- [ ] Project context and user-controlled memory.
- [ ] Voice input, streaming responses, and accessible conversation history.
- [ ] Multi-step workflows with resumability and partial completion.
- [ ] Evaluation harness, regression suite, and self-healing operational playbooks.

## Phase 3 — Teams and SaaS
- [ ] Workspaces, roles, organization policies, SSO, and admin console.
- [ ] Durable worker fleet, queue, observability, quotas, and billing.
- [ ] Tenant isolation testing and security review.
- [ ] Connectors for common productivity and business systems.
- [ ] Team templates and repeatable workflows.
- [ ] Support operations, SLAs, and incident response.

## Phase 4 — Enterprise platform
- [ ] Governance, compliance evidence, data residency, and retention controls.
- [ ] Customer-managed deployment options.
- [ ] Connector marketplace and developer APIs.
- [ ] Advanced audit, approval routing, and policy simulation.
- [ ] Independent penetration testing and formal security program.

## Release gates

No phase advances on feature count alone. Require:
- A measurable target customer problem and repeated usage.
- Automated tests and monitored production performance.
- Clear permission boundaries and a reviewed threat model.
- Verified completion rate, low duplicate side-effect rate, and acceptable unit economics.
- A support and recovery plan.
