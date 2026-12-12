"""Canary 롤아웃 헬스 게이트.

각 롤아웃 단계(1% → 10% → 50% → 100%)에서 일정 시간 동안 헬스체크 표본을 모은 뒤,
아래 기준을 **모두** 통과해야 다음 단계로 간다. 하나라도 어기면 롤백한다.

- 표본 수 ≥ ``min_samples`` — 충분히 관찰하지 않고 넘어가지 않기
- 오류율 ≤ ``max_error_rate`` — 5xx·타임아웃 등 실패 비율
- 성공 응답 p95 지연 ≤ ``max_p95_ms`` — 느려지는 회귀도 장애로 본다
"""
import math
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Sequence


@dataclass(frozen=True)
class Sample:
    ok: bool
    status: int
    latency_ms: int


@dataclass(frozen=True)
class GatePolicy:
    min_samples: int = 5
    max_error_rate: float = 0.2
    max_p95_ms: int = 2000


@dataclass
class GateResult:
    proceed: bool
    reasons: List[str] = field(default_factory=list)
    metrics: Dict[str, float] = field(default_factory=dict)


def _percentile(values: Sequence[int], pct: float) -> int:
    """nearest-rank 방식 백분위수 (값이 없으면 0)."""
    if not values:
        return 0
    ordered = sorted(values)
    rank = max(1, math.ceil(pct / 100 * len(ordered)))
    return ordered[rank - 1]


def decide(samples: Sequence[Sample], policy: GatePolicy) -> GateResult:
    """표본으로 다음 단계 진행(proceed=True) 또는 롤백(False)을 정한다."""
    total = len(samples)
    errors = sum(1 for s in samples if not s.ok)
    error_rate = errors / total if total else 1.0
    p95 = _percentile([s.latency_ms for s in samples if s.ok], 95)

    reasons = []
    if total < policy.min_samples:
        reasons.append(f"표본 부족: {total} < {policy.min_samples}")
    if error_rate > policy.max_error_rate:
        reasons.append(f"오류율 초과: {error_rate:.0%} > {policy.max_error_rate:.0%}")
    if p95 > policy.max_p95_ms:
        reasons.append(f"p95 지연 초과: {p95}ms > {policy.max_p95_ms}ms")

    metrics = {
        "samples": total,
        "errors": errors,
        "error_rate": round(error_rate, 4),
        "p95_ms": p95,
    }
    return GateResult(proceed=not reasons, reasons=reasons, metrics=metrics)


def next_stage(plan: Sequence[float], current: float) -> Optional[float]:
    """롤아웃 계획에서 현재 비율 다음 단계. 마지막이면 None."""
    return next((stage for stage in sorted(plan) if stage > current), None)
