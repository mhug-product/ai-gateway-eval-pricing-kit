import re
from dataclasses import dataclass
from typing import Dict, Tuple

from gateway.policies import TENANT_POLICIES

COST_FAST = 0.0014
COST_FRONTIER = 0.0185
COST_CACHE = 0.0001

COMPLEX_PATTERN = re.compile(
    r"architecture|trade-off|failover|compare.*cost|multi-step|compliance",
    re.IGNORECASE,
)


@dataclass
class RouteDecision:
    model: str
    reason: str
    cache_hit: bool
    latency_ms: int
    est_cost_usd: float


class TenantCache:
    """Tenant-isolated in-memory exact cache (swap for Redis in production)."""

    def __init__(self) -> None:
        self._store: Dict[Tuple[str, str], str] = {}

    def get(self, tenant_id: str, prompt: str) -> str | None:
        return self._store.get((tenant_id, prompt.strip().lower()))

    def set(self, tenant_id: str, prompt: str, model: str) -> None:
        self._store[(tenant_id, prompt.strip().lower())] = model


def select_route(prompt: str, tenant_id: str, cache: TenantCache) -> RouteDecision:
    cached_model = cache.get(tenant_id, prompt)
    if cached_model:
        return RouteDecision(
            model=cached_model,
            reason="Tenant-scoped exact cache hit.",
            cache_hit=True,
            latency_ms=28,
            est_cost_usd=COST_CACHE,
        )

    policy = TENANT_POLICIES.get(tenant_id, {"tier": "free", "allow_frontier": False})
    is_complex = len(prompt) > 140 or bool(COMPLEX_PATTERN.search(prompt))

    if is_complex and policy.get("allow_frontier", False):
        model = "frontier-reasoning"
        reason = "High reasoning complexity detected."
        latency_ms = 1420
        est_cost_usd = COST_FRONTIER
    else:
        model = "fast-low-cost"
        reason = (
            "Complexity detected, capped by plan tier."
            if is_complex
            else "Standard query routed to cost-optimized model."
        )
        latency_ms = 310
        est_cost_usd = COST_FAST

    cache.set(tenant_id, prompt, model)
    return RouteDecision(
        model=model,
        reason=reason,
        cache_hit=False,
        latency_ms=latency_ms,
        est_cost_usd=est_cost_usd,
    )
