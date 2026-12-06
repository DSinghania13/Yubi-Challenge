from __future__ import annotations

import math
import time
from collections import Counter
from src.simulator import generate_batch
from src.verifier import audit_session


def percentile(values: list[float], pct: float) -> float:
    if not values:
        return 0.0
    ordered = sorted(values)
    idx = max(0, min(len(ordered) - 1, math.ceil((pct / 100.0) * len(ordered)) - 1))
    return ordered[idx]


def run_benchmark(num_calls: int = 5000, seed: int = 42) -> None:
    sessions = generate_batch(num_calls=num_calls, seed=seed)

    wall_start = time.perf_counter()
    reports = [audit_session(s) for s in sessions]
    wall_elapsed = max(time.perf_counter() - wall_start, 1e-9)

    latencies = [r.latency_ms for r in reports]
    flagged_calls = sum(1 for r in reports if not r.passed)
    violation_counts = Counter(v.code for r in reports for v in r.violations)

    throughput_cps = num_calls / wall_elapsed
    projected_daily_capacity = throughput_cps * 86400

    print("=== Yubi Voice Agent Safety & Invariant Audit Benchmark ===")
    print(f"Total Calls Audited : {num_calls}")
    print(f"Elapsed Wall Time   : {wall_elapsed:.3f}s")
    print(f"Throughput          : {throughput_cps:,.1f} calls/sec (~{projected_daily_capacity:,.0f} calls/day capacity vs. 100,000 target)")
    print(f"Latency p50 / p95/ p99 : {percentile(latencies, 50):.4f}ms / {percentile(latencies, 95):.4f}ms / {percentile(latencies, 99):.4f}ms")
    print(f"Flagged Sessions    : {flagged_calls} / {num_calls}")
    print(f"Violations by Code  : {dict(violation_counts)}")


if __name__ == "__main__":
    run_benchmark()
