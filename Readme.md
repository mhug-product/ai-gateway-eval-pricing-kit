# Enterprise AI Gateway, Eval Harness & Cost-to-Serve Kit

A lightweight reference implementation and interactive simulator for operating multi-tenant agentic AI products safely and profitably.

**Live Interactive Demo:** `https://<YOUR-USERNAME>.github.io/ai-gateway-eval-pricing-kit/` *(updated after Step 4)*

---

## The Problem

Enterprise teams moving from internal AI prototypes to commercial multi-tenant products consistently hit two blockers before general availability:

1. **Trust & Governance Risk:** Without tenant-scoped PII redaction, access controls, and automated evaluation gates, a single prompt leak or hallucinated response stalls security and legal sign-off.
2. **Margin Erosion:** Routing every request to a frontier model without caching, usage metering, or cost-to-serve tracking destroys gross margins as customer adoption scales.

This repository shows how to pair **runtime guardrails** and **automated CI/CD evals** directly with **unit-economics visibility** in one cohesive product surface.

## What's Included

- **Interactive Browser App (`index.html`):** Zero-setup demo with three tabs:
  - *Gateway & Governance:* Test tenant-scoped PII/API-key redaction and model routing live.
  - *Eval Harness Scorecard:* Inspect synthetic golden-dataset pass/fail release gates across accuracy, grounding, and latency.
  - *Pricing & WBR Simulator:* Model plan tiers, prepaid credits, model mix, and cache hit rates with a one-click Markdown Weekly Business Review (WBR) export.
- **Reference Backend (`gateway/`):** Inspectable FastAPI proxy demonstrating tenant header enforcement, pre-flight redaction, and cost-aware routing.
- **Automated Eval Pipeline (`evals/` + `.github/workflows/`):** Runs synthetic evaluations on every pull request and blocks merges when accuracy or latency regressions cross defined thresholds.

## Key Metrics Tracked

| Category | Metric | Target Release Gate |
| :--- | :--- | :--- |
| **Reliability** | Golden-dataset pass rate | ≥ 92% |
| **Safety** | PII / secret leakage rate | 0% |
| **Performance** | P95 gateway latency overhead | ≤ 180 ms (mocked) / ≤ 2.5s end-to-end |
| **Unit Economics** | Blended gross margin (Enterprise tier) | ≥ 70% |
| **Unit Economics** | Cache hit rate target | ≥ 25% |

## Trade-Offs & Deliberate Non-Goals (v1)

To keep the reference architecture focused and easy to inspect in under five minutes, v1 intentionally leaves out:

- **No live paid LLM calls required:** Both the browser simulator and default CI workflow use deterministic synthetic responses so anyone can run or review the repo without API keys or inference spend.
- **No persistent database:** Tenant usage ledgers live in memory rather than Postgres/Redis. In production, metering events should flow through an append-only event log (e.g., Kafka or SQS) into an OLAP store for billing reconciliation.
- **No SSO/IdP wiring:** Tenant RBAC is modeled via scoped request headers rather than a live OAuth 2.0 / SAML identity provider.

## Quick Start

**Run the interactive web app locally:**
Open `index.html` directly in any browser (or visit the live GitHub Pages link).

**Run the reference eval harness locally:**
```bash
pip install -r gateway/requirements.txt
python evals/run_evals.py