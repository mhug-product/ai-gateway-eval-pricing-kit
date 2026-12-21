from datetime import datetime, timezone
from typing import List, Optional

from fastapi import FastAPI, Header, HTTPException
from pydantic import BaseModel

from gateway.policies import TENANT_POLICIES, scan_and_enforce
from gateway.router import TenantCache, select_route

app = FastAPI(title="Enterprise AI Gateway (Reference)", version="1.0.0")
cache = TenantCache()
audit_log: List[dict] = []


class ChatRequest(BaseModel):
    prompt: str


class ChatResponse(BaseModel):
    tenant_id: str
    policy_action: str
    findings: List[str]
    model: str
    cache_hit: bool
    latency_ms: int
    est_cost_usd: float
    response: str


@app.get("/health")
def health() -> dict:
    return {"status": "ok", "tenants_loaded": len(TENANT_POLICIES)}


@app.get("/v1/audit")
def get_audit() -> List[dict]:
    return audit_log[-50:]


@app.post("/v1/chat", response_model=ChatResponse)
def chat(req: ChatRequest, x_tenant_id: Optional[str] = Header(default=None)) -> ChatResponse:
    if not x_tenant_id or x_tenant_id not in TENANT_POLICIES:
        raise HTTPException(status_code=401, detail="Missing or unrecognized X-Tenant-Id header.")

    policy = scan_and_enforce(req.prompt, x_tenant_id)
    now = datetime.now(timezone.utc).isoformat()

    if policy.action == "BLOCK":
        audit_log.append({
            "timestamp": now,
            "tenant_id": x_tenant_id,
            "policy_action": "BLOCK",
            "findings": policy.findings,
            "model": None,
            "cache_hit": False,
            "latency_ms": 18,
            "est_cost_usd": 0.0,
        })
        raise HTTPException(status_code=403, detail=policy.blocked_reason)

    route = select_route(policy.sanitized_text, x_tenant_id, cache)
    audit_log.append({
        "timestamp": now,
        "tenant_id": x_tenant_id,
        "policy_action": policy.action,
        "findings": policy.findings,
        "model": route.model,
        "cache_hit": route.cache_hit,
        "latency_ms": route.latency_ms,
        "est_cost_usd": route.est_cost_usd,
    })

    return ChatResponse(
        tenant_id=x_tenant_id,
        policy_action=policy.action,
        findings=policy.findings,
        model=route.model,
        cache_hit=route.cache_hit,
        latency_ms=route.latency_ms,
        est_cost_usd=route.est_cost_usd,
        response=f"[Synthetic {route.model} response] Processed sanitized prompt ({len(policy.sanitized_text)} chars).",
    )
