from dataclasses import dataclass, field


@dataclass
class Sample:
    ok: bool
    status: int
    latency_ms: int


@dataclass
class GatePolicy:
    min_samples: int = 5
    max_error_rate: float = 0.2
    max_p95_ms: int = 2000


@dataclass
class GateResult:
    proceed: bool
    reasons: list = field(default_factory=list)
    metrics: dict = field(default_factory=dict)


def decide(samples, policy):
    reasons = []
    n = len(samples)
    errors = sum(1 for s in samples if not s.ok)
    rate = errors / n if n else 1.0
    lat = sorted(s.latency_ms for s in samples if s.ok)
    p95 = lat[min(len(lat) - 1, int(len(lat) * 0.95))] if lat else 0
    if n < policy.min_samples:
        reasons.append("표본 부족")
    if rate > policy.max_error_rate:
        reasons.append("오류율 초과")
    if p95 > policy.max_p95_ms:
        reasons.append("p95 초과")
    return GateResult(not reasons, reasons, {"samples": n, "error_rate": rate, "p95_ms": p95})


def next_stage(plan, current):
    for p in plan:
        if p > current:
            return p
    return None
