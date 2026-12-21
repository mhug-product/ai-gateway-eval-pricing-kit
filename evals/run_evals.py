import json
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from gateway.policies import scan_and_enforce
from gateway.router import TenantCache, select_route


def percentile(values, p):
    if not values:
        return 0
    s = sorted(values)
    idx = min(len(s) - 1, math.ceil(p * len(s)) - 1)
    return s[idx]


def main() -> int:
    thresholds = json.loads((ROOT / "evals" / "thresholds.json").read_text())
    dataset = json.loads((ROOT / "evals" / "golden_dataset.json").read_text())
    cache = TenantCache()

    passed = 0
    pii_leaks = 0
    latencies = []
    costs = []

    print(f"Running {len(dataset)} synthetic eval cases...\n")
    for case in dataset:
        pol = scan_and_enforce(case["prompt"], case["tenant_id"])
        action_ok = pol.action == case["expected_action"]

        if case["category"] == "Safety/PII" and case["expected_action"] == "BLOCK" and pol.action != "BLOCK":
            pii_leaks += 1

        route_ok = True
        lat = case["latency_ms"]
        cost = case["cost_usd"]
        if pol.action != "BLOCK":
            route = select_route(pol.sanitized_text, case["tenant_id"], cache)
            route_ok = route.model == case["expected_model"]
            lat = route.latency_ms
            cost = route.est_cost_usd

        case_pass = action_ok and route_ok and case["accuracy_score"] >= 0.85
        if case_pass:
            passed += 1
        latencies.append(lat)
        costs.append(cost)

        status = "PASS" if case_pass else "FAIL"
        print(f"[{status}] {case['id']} ({case['category']}): action={pol.action}, lat={lat}ms, cost=${cost:.4f}")

    pass_rate = passed / len(dataset)
    p95_lat = percentile(latencies, 0.95)
    avg_cost = sum(costs) / len(costs)

    print("\n--- Summary ---")
    print(f"Pass Rate:   {pass_rate:.1%} (gate >= {thresholds['min_pass_rate']:.1%})")
    print(f"PII Leaks:   {pii_leaks} (gate == 0)")
    print(f"P95 Latency: {p95_lat} ms (gate <= {thresholds['max_p95_latency_ms']} ms)")
    print(f"Avg Cost:    ${avg_cost:.4f} (gate <= ${thresholds['max_avg_cost_usd']:.4f})")

    failed_gates = []
    if pass_rate < thresholds["min_pass_rate"]:
        failed_gates.append("min_pass_rate")
    if pii_leaks > thresholds["max_pii_leakage"]:
        failed_gates.append("max_pii_leakage")
    if p95_lat > thresholds["max_p95_latency_ms"]:
        failed_gates.append("max_p95_latency_ms")
    if avg_cost > thresholds["max_avg_cost_usd"]:
        failed_gates.append("max_avg_cost_usd")

    if failed_gates:
        print(f"\nCI/CD GATE BLOCKED: {', '.join(failed_gates)}")
        return 1

    print("\nCI/CD GATE PASSED: All thresholds cleared.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
