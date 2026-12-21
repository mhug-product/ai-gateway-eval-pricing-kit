# System Architecture

## High-Level Request & Metering Flow

```mermaid
flowchart LR
    Client[Enterprise Client / Agent] -->|POST /v1/chat + tenant_id| Auth[Auth & Tenant RBAC]
    Auth -->|Allowed| Policy[PII / Secret Redaction Gate]
    Policy -->|Blocked: 403| Audit[(Audit & Compliance Log)]
    Policy -->|Sanitized Prompt| Cache{Semantic / Exact Cache}
    Cache -->|Hit| Meter[Usage Metering & Cost Ledger]
    Cache -->|Miss| Router[Cost-Aware Model Router]
    Router -->|Simple / Low Risk| Fast[Fast / Low-Cost Model]
    Router -->|Complex / High Reasoning| Frontier[Frontier Model]
    Fast --> Eval[Inline Safety & Grounding Check]
    Frontier --> Eval
    Eval --> Meter
    Meter --> Client
    Meter --> WBR[WBR & Gross-Margin Scorecard]
```

## Core Design Principles

1. **Fail-Closed Governance Before Egress:** Prompts are inspected for tenant-specific secrets, API keys, and PII *before* reaching any external model provider. Blocked requests emit an audit record without forwarding raw payloads upstream.
2. **Explicit Tenant Isolation:** Every request carries a `tenant_id` and `plan_tier` context that scopes cache keys, rate limits, model allow-lists, and usage attribution.
3. **Cost-Aware Routing by Default:** Simple classification, extraction, and FAQ queries route to lower-cost models; multi-step reasoning queries route to frontier models only when complexity or confidence thresholds require it.
4. **Telemetry Coupled to Unit Economics:** Every completed request logs token counts, cache status, latency, and estimated inference cost alongside the tenant's commercial plan so gross margin is visible in real time rather than at month-end close.

## Production Hardening Roadmap (v2)

- Swap in-memory policy checks for a dedicated DLP/guardrail microservice with configurable tenant rule packs.
- Replace in-memory metering with asynchronous event emission for idempotent billing, prepaid credit drawdown, and invoice reconciliation.
- Add OpenTelemetry trace propagation across gateway, retrieval/MCP tool calls, and downstream LLM providers.
- Wire GitHub Actions eval results to post markdown regression diffs directly as PR comments.
