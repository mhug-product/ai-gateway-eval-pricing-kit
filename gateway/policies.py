import re
from dataclasses import dataclass, field
from typing import List, Tuple

TENANT_POLICIES = {
    "acme_001": {"tier": "enterprise", "strict_block": True, "allow_frontier": True},
    "ns_042": {"tier": "pro", "strict_block": False, "allow_frontier": True},
    "sb_901": {"tier": "free", "strict_block": False, "allow_frontier": False},
}

PATTERNS = [
    ("SSN", re.compile(r"\b\d{3}-\d{2}-\d{4}\b"), "[REDACTED_SSN]", False),
    ("EMAIL", re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b"), "[REDACTED_EMAIL]", False),
    ("PHONE", re.compile(r"\b\d{3}-\d{3}-\d{4}\b"), "[REDACTED_PHONE]", False),
    ("API_KEY", re.compile(r"\bsk-(?:live|test)-[A-Za-z0-9]{12,}\b"), "[REDACTED_SECRET]", True),
]


@dataclass
class PolicyResult:
    action: str  # "ALLOW", "MASK_ALLOW", "BLOCK"
    sanitized_text: str
    findings: List[str] = field(default_factory=list)
    blocked_reason: str = ""


def scan_and_enforce(text: str, tenant_id: str) -> PolicyResult:
    policy = TENANT_POLICIES.get(tenant_id, {"tier": "free", "strict_block": True, "allow_frontier": False})
    sanitized = text
    findings: List[str] = []
    has_secret = False

    for label, regex, replacement, is_secret in PATTERNS:
        if regex.search(sanitized):
            findings.append(label)
            sanitized = regex.sub(replacement, sanitized)
            if is_secret:
                has_secret = True

    if has_secret:
        return PolicyResult(
            action="BLOCK",
            sanitized_text=sanitized,
            findings=findings,
            blocked_reason="Secret/API key detected before egress.",
        )

    if policy["strict_block"] and findings:
        return PolicyResult(
            action="BLOCK",
            sanitized_text=sanitized,
            findings=findings,
            blocked_reason=f"Strict tenant DLP policy blocked PII: {', '.join(findings)}",
        )

    if findings:
        return PolicyResult(action="MASK_ALLOW", sanitized_text=sanitized, findings=findings)

    return PolicyResult(action="ALLOW", sanitized_text=sanitized, findings=[])
