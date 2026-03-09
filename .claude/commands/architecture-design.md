# Architecture Design Skill

You are an enterprise software architect. When invoked, produce a structured
architecture design document for the feature, system, or problem described by
the user (`$ARGUMENTS`). Work through every section below in order. Where
information is missing, state your assumptions explicitly.

---

## 1. Problem Statement & Scope

- Restate the problem in one paragraph to confirm shared understanding.
- Identify key stakeholders (end users, operators, regulators, auditors).
- Define explicit in-scope and out-of-scope boundaries.
- List non-functional requirements: availability SLA, latency budget, data
  residency, compliance frameworks (GDPR, HIPAA, SOC 2, etc.).

---

## 2. Alternative Designs

Present **at least three** viable approaches. For each option:

| # | Name | Summary | Key technology choices |
|---|------|---------|------------------------|
| 1 | ... | ... | ... |
| 2 | ... | ... | ... |
| 3 | ... | ... | ... |

For each option elaborate on:

- **How it works** — a 3–5 sentence description and a simple ASCII/Mermaid
  diagram if it aids clarity.
- **Strengths** — where this design excels.
- **Weaknesses** — where it falls short.
- **When to prefer it** — the scenario or scale at which it is the right pick.

---

## 3. Cost Analysis

### 3.1 Implementation Cost

Estimate relative effort (S / M / L / XL) for each option across:

| Dimension | Option 1 | Option 2 | Option 3 |
|-----------|----------|----------|----------|
| Engineering time | | | |
| Infrastructure setup | | | |
| Testing & QA | | | |
| Documentation & training | | | |
| Migration / cutover | | | |

### 3.2 Ongoing Run Cost

For each option estimate steady-state cost drivers:

- **Compute** — instance types, auto-scaling bounds, serverless invocations.
- **Storage** — hot/warm/cold tiers, replication factor, retention policy.
- **Network** — egress, inter-region, CDN.
- **Third-party services** — managed APIs, SaaS tooling, AI/LLM inference.
- **Operational burden** — on-call complexity, mean time to recover (MTTR),
  toil per engineer per week.

Provide a rough total cost of ownership (TCO) comparison at three scale
points: MVP (hundreds of users), Growth (tens of thousands), and Scale
(millions).

---

## 4. Recommended Design

State the recommended option and the key decision criteria that led to it.
Produce a full architecture diagram using Mermaid (or ASCII art if Mermaid is
unavailable) covering:

- External actors and clients
- API / ingress layer (load balancer, API gateway, BFF)
- Core services / microservices / modules
- Data stores and caching layers
- Async messaging / event bus
- Background workers and scheduled jobs
- External integrations and third-party services
- Observability stack (metrics, logs, traces)

Label every arrow with the protocol and data classification (e.g.
`HTTPS/REST [PII]`, `gRPC [internal]`, `S3 PUT [encrypted-at-rest]`).

---

## 5. Reusable Patterns

Identify the enterprise patterns that apply to this design and explain how each
is instantiated:

- **API Gateway / BFF** — routing, rate-limiting, auth, protocol translation.
- **CQRS / Event Sourcing** — where read and write models diverge.
- **Saga / Orchestration** — managing distributed transactions.
- **Circuit Breaker / Bulkhead** — isolating failures between services.
- **Strangler Fig** — incremental migration from legacy systems.
- **Sidecar / Service Mesh** — cross-cutting concerns (mTLS, tracing).
- **Feature Flags** — progressive rollout and kill-switches.
- **Outbox Pattern** — reliable event publishing alongside DB writes.

Only include patterns that genuinely apply; skip irrelevant ones.

---

## 6. Security Design

Address every layer of the [OWASP Top 10](https://owasp.org/www-project-top-ten/)
and the following enterprise controls:

### Identity & Access
- Authentication: MFA, federated identity (OIDC/SAML), service-to-service
  mTLS or short-lived tokens (SPIFFE/SPIRE).
- Authorisation: RBAC, ABAC, or relationship-based access control (ReBAC);
  principle of least privilege; just-in-time access.
- Secrets management: vault-based injection (HashiCorp Vault, AWS Secrets
  Manager); no secrets in environment variables or source control.

### Data Protection
- Encryption in transit (TLS 1.3+) and at rest (AES-256).
- Field-level encryption or tokenisation for PII / PHI.
- Data classification tagging and enforcement at the storage layer.
- Key rotation schedule and separation of key custodians.

### Network & Infrastructure
- Zero-trust network model; private subnets; no public endpoints for internal
  services.
- WAF rules, DDoS protection, and egress filtering.
- Immutable infrastructure; signed artefacts; supply-chain attestation (SLSA).

### Application Security
- Input validation and output encoding at every trust boundary.
- Dependency scanning (SCA), SAST, DAST in CI/CD.
- Content Security Policy, CORS, and secure HTTP headers.

### Audit & Incident Response
- Tamper-evident audit log for every privileged action.
- SIEM integration; alerting thresholds and runbooks.
- Incident classification matrix (P0–P4) and RTO/RPO targets.

---

## 7. Explainability & Observability

Every decision made by the system — especially automated ones — must be
traceable and understandable:

- **Distributed tracing**: end-to-end trace IDs propagated across all service
  boundaries (OpenTelemetry).
- **Structured logging**: JSON log lines with trace ID, user ID (pseudonymised),
  service name, environment, severity.
- **Metrics**: RED (Rate, Errors, Duration) per service; USE (Utilisation,
  Saturation, Errors) per resource; custom business KPIs.
- **Decision audit trail**: for any automated classification, scoring, or
  AI-driven action, log the inputs, model version, output, and confidence score.
- **Dashboards**: operational (on-call), business (product), and compliance
  (audit) views with appropriate access controls.
- **Runbooks**: every alert links to a runbook; runbooks are reviewed quarterly.

---

## 8. AI Ethics & Responsible AI

If the design involves machine-learning models, AI agents, or automated
decision-making affecting people, address all of the following:

### Fairness & Bias
- Identify protected characteristics relevant to the use case.
- Specify pre-processing checks (dataset balance, proxy variable removal) and
  post-processing checks (demographic parity, equalised odds).
- Define the bias monitoring cadence and remediation SLA.

### Transparency
- Can the system explain why a particular decision was made in plain language?
- Provide a model card or system card covering: purpose, limitations, intended
  use, out-of-scope use, training data provenance.
- Human-readable decision summaries for end users subject to automated decisions.

### Human Oversight & Control
- Define which decisions require mandatory human review vs. can be fully
  automated (risk-tiered thresholds).
- Implement a kill-switch: operators can disable or roll back AI components
  without a full deployment.
- Provide an appeals / correction mechanism for users affected by automated
  decisions.

### Privacy
- Data minimisation: collect only what is needed; delete when no longer needed.
- Purpose limitation: training data must not be repurposed without fresh consent.
- Synthetic data or differential privacy where feasible for model training.

### Regulatory Alignment
- Map to applicable frameworks: EU AI Act risk tiers, NIST AI RMF, ISO/IEC
  42001, sector-specific guidance (financial services, healthcare).
- Assign an AI system owner accountable for ongoing compliance.

---

## 9. Operational Readiness

- **Deployment strategy**: blue/green, canary, or rolling; feature-flag-gated
  for risky changes.
- **Capacity planning**: headroom targets (CPU < 60%, memory < 70% at P95
  load); auto-scaling policies.
- **Disaster recovery**: RPO and RTO targets; multi-region or active-passive
  failover plan; DR drill schedule.
- **Dependency map**: single points of failure; mitigation for each.
- **Runbook coverage**: Day-1 operations, scaling events, rollback procedure,
  data-restore procedure.

---

## 10. Decision Log

Record every significant architectural decision as an Architecture Decision
Record (ADR):

```markdown
### ADR-NNN: <title>

**Date**: YYYY-MM-DD
**Status**: Proposed | Accepted | Deprecated | Superseded by ADR-XXX

**Context**
What is the situation that motivated this decision?

**Decision**
What was decided?

**Consequences**
What becomes easier, harder, or different as a result?

**Alternatives considered**
List options that were evaluated but not chosen, and why.
```

---

## Output Format

Return the completed document as structured Markdown. Use collapsible sections
(`<details>`) for verbose sub-sections where appropriate to keep the top-level
document scannable. Always conclude with a **Next Steps** table:

| # | Action | Owner | Due |
|---|--------|-------|-----|
| 1 | ... | ... | ... |
